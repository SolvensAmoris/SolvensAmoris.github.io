"""Detached Ed25519 authentication for privileged AEP-001 verifier contexts."""
from __future__ import annotations
import base64, json
from datetime import datetime, timezone
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

def canonical_bytes(payload):
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")

def verify_envelope(envelope, trust_store, now=None):
    if set(envelope) != {"payload", "signature"}:
        raise ValueError("Malformed signed context envelope.")
    payload, sig = envelope["payload"], envelope["signature"]
    if sig.get("algorithm") != "Ed25519":
        raise ValueError("Unsupported signature algorithm.")
    key_id = sig.get("key_id")
    entry = trust_store.get("keys", {}).get(key_id)
    if not entry or entry.get("status") != "ACTIVE":
        raise ValueError("Signing key is not trusted and active.")
    evaluator = payload.get("evaluator", {})
    if entry.get("organization_id") != evaluator.get("organization_id"):
        raise ValueError("Signer organization does not match evaluator organization.")
    if entry.get("entity_id") != evaluator.get("entity_id"):
        raise ValueError("Signing key is not bound to this evaluator entity.")
    try:
        pub = base64.b64decode(entry["public_key_b64"], validate=True)
        signature = base64.b64decode(sig["value_b64"], validate=True)
        Ed25519PublicKey.from_public_bytes(pub).verify(signature, canonical_bytes(payload))
    except Exception as exc:
        raise ValueError("Verifier-context signature invalid.") from exc
    issued = datetime.fromisoformat(payload["issued_at"].replace("Z", "+00:00"))
    expires = datetime.fromisoformat(payload["expires_at"].replace("Z", "+00:00"))
    current = now or datetime.now(timezone.utc)
    if issued.tzinfo is None or expires.tzinfo is None:
        raise ValueError("Context timestamps must include timezone.")
    if issued > current or expires <= current or expires <= issued:
        raise ValueError("Verifier context is expired or not yet valid.")
    if not payload.get("context_id"):
        raise ValueError("Missing context_id.")
    return payload
