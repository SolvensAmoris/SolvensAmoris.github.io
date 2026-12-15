"""Verification of detached AEP-001 execution receipts.

A receipt binds a completed runner assertion to exact source, evidence,
authenticated context and evaluation-output bytes. It does not prove that
the runner was honest or that the scientific result is true.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from jsonschema import Draft202012Validator

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from verifier_context import canonical_bytes


HEX64 = re.compile(r"^[a-fA-F0-9]{64}$")
COMMIT = re.compile(r"^[a-fA-F0-9]{40,64}$")


def sha256_file(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _aware_timestamp(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("Receipt timestamps must include a timezone.")
    return parsed


def verify_execution_receipt(envelope, executor_trust, context_envelope,
                             evidence_path: str, output_path: str,
                             expected_source_commit: str, now=None):
    if set(envelope) != {"payload", "signature"}:
        raise ValueError("Malformed execution receipt envelope.")
    schema = json.loads((Path(__file__).resolve().parent / "EXECUTION_RECEIPT_SCHEMA.json").read_text(encoding="utf-8"))
    schema_errors = list(Draft202012Validator(schema).iter_errors(envelope))
    if schema_errors:
        raise ValueError("Execution receipt schema validation failed: " + "; ".join(e.message for e in schema_errors))
    payload, sig = envelope["payload"], envelope["signature"]
    if sig.get("algorithm") != "Ed25519":
        raise ValueError("Unsupported execution receipt signature algorithm.")
    key_id = sig.get("key_id")
    context_sig = context_envelope.get("signature", {})
    context_payload = context_envelope.get("payload", {})
    if key_id == context_sig.get("key_id"):
        raise ValueError("Execution receipt key must differ from context-signing key.")
    entry = executor_trust.get("executors", {}).get(key_id)
    if not entry or entry.get("status") != "ACTIVE":
        raise ValueError("Execution receipt key is not trusted and active.")

    executor = payload.get("executor", {})
    if (entry.get("entity_id") != executor.get("entity_id") or
            entry.get("organization_id") != executor.get("organization_id")):
        raise ValueError("Execution receipt signer identity mismatch.")

    if (executor.get("entity_id") == context_payload.get("evaluator", {}).get("entity_id") or
            executor.get("organization_id") == context_payload.get("evaluator", {}).get("organization_id")):
        raise ValueError("Execution authority must be distinct from evaluator identity and organization.")

    try:
        public_key = base64.b64decode(entry["public_key_b64"], validate=True)
        signature = base64.b64decode(sig["value_b64"], validate=True)
        Ed25519PublicKey.from_public_bytes(public_key).verify(signature, canonical_bytes(payload))
    except Exception as exc:
        raise ValueError("Execution receipt signature invalid.") from exc

    required = {"schema_version", "receipt_id", "executor", "execution", "subjects"}
    if set(payload) != required or payload.get("schema_version") != "1.0":
        raise ValueError("Unsupported or malformed execution receipt payload.")
    execution, subjects = payload["execution"], payload["subjects"]
    if not isinstance(payload["receipt_id"], str) or not payload["receipt_id"].strip():
        raise ValueError("Missing receipt_id.")
    if not isinstance(execution.get("run_id"), str) or not execution["run_id"].strip():
        raise ValueError("Missing execution run_id.")
    if type(execution.get("run_attempt")) is not int or execution["run_attempt"] < 1:
        raise ValueError("run_attempt must be a positive integer.")
    if execution.get("exit_code") != 0:
        raise ValueError("Execution receipt does not report a successful exit.")
    started = _aware_timestamp(execution["started_at"])
    completed = _aware_timestamp(execution["completed_at"])
    current = now or datetime.now(timezone.utc)
    if completed < started or completed > current:
        raise ValueError("Invalid execution time interval.")

    if not COMMIT.fullmatch(expected_source_commit):
        raise ValueError("Expected source commit must be a full hexadecimal commit ID.")
    expected = {
        "source_commit": expected_source_commit.lower(),
        "evidence_sha256": sha256_file(evidence_path),
        "context_envelope_sha256": hashlib.sha256(canonical_bytes(context_envelope)).hexdigest(),
        "evaluation_output_sha256": sha256_file(output_path),
    }
    for field, actual in expected.items():
        supplied = subjects.get(field)
        pattern = COMMIT if field == "source_commit" else HEX64
        if not isinstance(supplied, str) or not pattern.fullmatch(supplied):
            raise ValueError(f"Malformed receipt subject: {field}.")
        if supplied.lower() != actual.lower():
            raise ValueError(f"Execution receipt subject mismatch: {field}.")
    if subjects.get("source_commit", "").lower() != expected_source_commit.lower():
        raise ValueError("Execution receipt source commit mismatch.")
    return {
        "receipt_validity": "VALID",
        "receipt_id": payload["receipt_id"],
        "executor": executor,
        "execution": execution,
        "verified_subjects": expected,
        "limitations": [
            "Signature verifies a trusted executor assertion, not runner honesty.",
            "Receipt validity does not establish scientific truth or correctness.",
            "Trust-store governance and independent runner controls remain external requirements."
        ]
    }


def main():
    parser = argparse.ArgumentParser(description="Verify a detached AEP-001 execution receipt.")
    parser.add_argument("--receipt", required=True)
    parser.add_argument("--executor-trust", required=True)
    parser.add_argument("--context", required=True)
    parser.add_argument("--evidence", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--source-commit", required=True)
    args = parser.parse_args()
    try:
        result = verify_execution_receipt(
            json.loads(Path(args.receipt).read_text(encoding="utf-8")),
            json.loads(Path(args.executor_trust).read_text(encoding="utf-8")),
            json.loads(Path(args.context).read_text(encoding="utf-8")),
            args.evidence, args.output, args.source_commit)
    except Exception as exc:
        print(json.dumps({"receipt_validity": "INVALID", "reason": str(exc)}, indent=2), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
