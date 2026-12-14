# AEP-001

**Astronomical Evidence Protocol · v0.3-draft**  
**Status: CANDIDATE / NOT LOCKED**

## Components

- Separate evidence-input and evaluation-output schemas.
- `evaluator.py` validates evidence, authenticates a detached Ed25519-signed verifier-context envelope, then evaluates the claim.
- `verifier_context.py` checks signature, active trust-store key, signer organization and validity window.
- `trust_store.example.json` is a template only; it contains no usable trusted key.
- `TEST_VECTORS/` contains synthetic fixtures.
- `.github/workflows/aep-001.yml` runs tests on pushes and pull requests.

## Trust model

The trust store is supplied separately using `--trusted-keys`. Never trust a public key supplied inside the envelope it is meant to authenticate. Production trust-store provisioning, key ownership, revocation and rotation must occur out-of-band.

The signature covers canonical UTF-8 JSON for the complete payload. Envelope:
```json
{"payload":{"context_id":"...","issued_at":"...Z","expires_at":"...Z","evaluator":{},"artifact":{},"traceability":"...","reproducibility":"...","identity":{}},"signature":{"algorithm":"Ed25519","key_id":"...","value_b64":"..."}}
```

A trusted key entry binds key ID to an ACTIVE Ed25519 public key and organization. Payload organization must match. Contexts require timezone-aware issue/expiry timestamps and a context ID.

## Run

```bash
python -m pip install -r AEP-001/requirements.txt
python -m unittest discover -s AEP-001/tests -v
python AEP-001/evaluator.py --evidence AEP-001/TEST_VECTORS/TV-002.evidence.json --context /secure/context.envelope.json --trusted-keys /secure/trust-store.json
```

## Synthetic fixture verdicts

TV-001 PARTIAL; TV-002 ACCEPT; TV-003 REJECT; TV-004 UNDETERMINED; TV-005A ACCEPT; TV-005B REJECT. All identifiers, measurements, archives and hashes are synthetic. They are not observations from MAST, JWST, Hubble, VATT, NASA, ESA, ESO or Specola.

## Limitations

Ed25519 authenticates that a payload was signed by the private key corresponding to a trusted public key. It does not prove scientific correctness, verifier honesty, archive authenticity, organizational independence, or pipeline validity. The prototype trusts the signer to report independently verified checks. Production use requires trust-store governance, signer controls, revocation, audit logging, replay controls across deployments, archive adapters and independent review.

An ACCEPT is prohibited without a valid signed context. No telescope-level verification is implemented. This protocol remains CANDIDATE.
