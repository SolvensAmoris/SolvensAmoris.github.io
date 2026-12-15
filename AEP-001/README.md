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


## Detached execution receipt (prototype)

`execution_receipt.py` verifies a separately signed runner receipt after an evaluation has produced its output. It is a post-run verification layer; it does **not yet gate the evaluator's `ACCEPT` verdict.

The receipt envelope uses the detached shape (`payload` + `signature`) and signs canonical UTF-8 JSON. Its payload binds:

- a full source commit ID;
- SHA-256 of the exact evidence input bytes;
- SHA-256 of the canonical signed-context envelope;
- SHA-256 of the exact evaluation-output bytes;
- runner identity, workflow reference, run ID/attempt, start/completion times and successful exit code.

The executor trust file is separate from the verifier-context trust store:

```json
{
  "executors": {
    "runner-key-id": {
      "status": "ACTIVE",
      "entity_id": "independent-runner",
      "organization_id": "independent-organization",
      "public_key_b64": "OUT_OF_BAND_ED25519_PUBLIC_KEY"
    }
  }
}
```

The verifier requires a signing key, entity and organization distinct from the context-signing evaluator identity; a valid signature; exit code 0; coherent timestamps; and matching hashes for all supplied subjects.

Example:

```bash
python AEP-001/execution_receipt.py \
  --receipt /secure/execution-receipt.json \
  --executor-trust /secure/executor-trust.json \
  --context /secure/context.envelope.json \
  --evidence AEP-001/TEST_VECTORS/TV-002.evidence.json \
  --output /secure/evaluation-output.json \
  --source-commit FULL_40_OR_64_CHARACTER_COMMIT
```

`EXECUTION_RECEIPT_SCHEMA.json` defines the envelope. `tests/test_execution_receipt.py` covers valid binding, changed evidence/output, key separation, organizational separation and payload tampering.

**Boundary:** this verifier validates a trusted executor's signed assertion and byte-level bindings. It does not independently establish that the runner actually executed the declared workflow, that the workflow definition was trustworthy, or that the evaluator was honest. The prototype does not yet obtain GitHub OIDC/Sigstore provenance, enforce branch/workflow policy, create receipts automatically, or make receipt validity a prerequisite for `ACCEPT`. Those remain NOT IMPLEMENTED / NOT DEMONSTRATED. The executor trust store also requires real out-of-band governance, rotation and revocation.

## Limitations

Ed25519 authenticates that a payload was signed by the private key corresponding to a trusted public key. It does not prove scientific correctness, verifier honesty, archive authenticity, organizational independence, or pipeline validity. The prototype still trusts the signer to report independently verified checks. A signed assertion is not proof that the signer actually executed those checks.

Production use still requires effective trust-store governance, key ownership, rotation and revocation; independently verifiable execution receipts or a trusted execution/attestation mechanism; shared durable replay storage for multi-node deployments; audit logging; archive adapters for authoritative astronomical sources; and independent review.

An ACCEPT is prohibited without a valid signed context. No telescope-level verification is implemented. This protocol remains CANDIDATE.
