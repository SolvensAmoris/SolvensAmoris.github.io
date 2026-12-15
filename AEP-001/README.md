# AEP-001

**Astronomical Evidence Protocol · v0.3.2-prototype**  
**Status: CANDIDATE / NOT LOCKED**

## Components

- Separate evidence-input and evaluation-output schemas.
- `evaluator.py` validates evidence, authenticates a detached Ed25519-signed verifier-context envelope, consumes its context ID in a persistent replay ledger, then evaluates the claim.
- `verifier_context.py` checks signature, active trust-store key, signer organization and validity window.
- `replay_store.py` provides an atomic SQLite uniqueness guard for context IDs. The replay database must be durable and shared by all evaluator instances in the same trust domain.
- `trust_store.example.json` is a template only; it contains no usable trusted key.
- `TEST_VECTORS/` contains synthetic fixtures.

## Trust model

The trust store is supplied separately using `--trusted-keys`. Never trust a public key supplied inside the envelope it is meant to authenticate. Production trust-store provisioning, key ownership, revocation and rotation must occur out-of-band.

The signature covers canonical UTF-8 JSON for the complete payload. Envelope:

```json
{"payload":{"context_id":"...","issued_at":"...Z","expires_at":"...Z","evaluator":{},"artifact":{},"traceability":"...","reproducibility":"...","identity":{}},"signature":{"algorithm":"Ed25519","key_id":"...","value_b64":"..."}}
```

A trusted key entry binds key ID to an ACTIVE Ed25519 public key and organization. Payload organization must match. Contexts require timezone-aware issue/expiry timestamps and a context ID.

## Replay protection

The CLI requires an explicit `--replay-db` path. A successfully authenticated context ID is inserted into a SQLite table with a primary-key uniqueness constraint inside an immediate transaction. Reuse of the same context ID fails closed, including after the process exits and restarts.

Example:

```bash
python AEP-001/evaluator.py \
  --evidence AEP-001/TEST_VECTORS/TV-002.evidence.json \
  --context /secure/context.envelope.json \
  --trusted-keys /secure/trust-store.json \
  --replay-db /var/lib/aep-001/replay.sqlite3
```

**Deployment limitation:** SQLite provides durable replay protection only when the database file is on persistent storage and all relevant evaluator processes share the same transactional database. A local ephemeral CI filesystem, per-container database, or independent per-host databases do not provide cross-deployment replay protection. A production multi-node deployment still requires a shared durable transactional backend, backup, access controls and retention policy. The prototype does not provision that infrastructure.

## Tests

```bash
python -m pip install -r AEP-001/requirements.txt
python -m unittest discover -s AEP-001/tests -v
```

## Synthetic fixture verdicts

TV-001 PARTIAL; TV-002 ACCEPT; TV-003 REJECT; TV-004 UNDETERMINED; TV-005A ACCEPT; TV-005B REJECT. All identifiers, measurements, archives and hashes are synthetic. They are not observations from MAST, JWST, Hubble, VATT, NASA, ESA, ESO or Specola.

## Limitations

Ed25519 authenticates that a payload was signed by the private key corresponding to a trusted public key. It does not prove scientific correctness, verifier honesty, archive authenticity, organizational independence, or pipeline validity. The prototype still trusts the signer to report independently verified checks. A signed assertion is not proof that the signer actually executed those checks.

Production use still requires effective trust-store governance, key ownership, rotation and revocation; independently verifiable execution receipts or a trusted execution/attestation mechanism; shared durable replay storage for multi-node deployments; audit logging; archive adapters for authoritative astronomical sources; and independent review.

An ACCEPT is prohibited without a valid signed context. No telescope-level verification is implemented. This protocol remains CANDIDATE.
