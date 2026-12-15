"""Persistent, fail-closed replay protection for authenticated AEP-001 contexts.

The database must live on durable storage and be shared by every evaluator
instance that accepts contexts for the same trust domain.
"""
from __future__ import annotations

import hashlib
import sqlite3
from pathlib import Path


class ReplayDetected(ValueError):
    """Raised when a context identifier has already been consumed."""


def consume_context(context_id: str, key_id: str, signature_b64: str, db_path: str) -> None:
    if not all(isinstance(v, str) and v.strip() for v in (context_id, key_id, signature_b64, db_path)):
        raise ValueError("Replay protection requires context_id, key_id, signature and database path.")
    path = Path(db_path)
    if str(path) == ":memory:":
        raise ValueError("In-memory databases do not provide persistent replay protection.")

    signature_sha256 = hashlib.sha256(signature_b64.encode("ascii")).hexdigest()
    # BEGIN IMMEDIATE serializes writers; the UNIQUE context_id constraint is
    # the final arbiter if two evaluator processes race on the same context.
    with sqlite3.connect(str(path), timeout=15) as conn:
        conn.execute("PRAGMA busy_timeout = 15000")
        conn.execute(
            """CREATE TABLE IF NOT EXISTS consumed_contexts (
                context_id TEXT PRIMARY KEY,
                key_id TEXT NOT NULL,
                signature_sha256 TEXT NOT NULL,
                consumed_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
            )"""
        )
        conn.execute("BEGIN IMMEDIATE")
        try:
            conn.execute(
                "INSERT INTO consumed_contexts(context_id, key_id, signature_sha256) VALUES (?, ?, ?)",
                (context_id, key_id, signature_sha256),
            )
        except sqlite3.IntegrityError as exc:
            raise ReplayDetected(f"Verifier context already consumed: {context_id}") from exc
