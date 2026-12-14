# AEP-001

**Astronomical Evidence Protocol · v0.3-draft**  
**Status: CANDIDATE / NOT LOCKED**

This directory contains the input/output contracts, evaluator specification, prototype and synthetic fixtures.

## Files

- `AEP-001_EVIDENCE_SCHEMA.json`: author input; no verdict/evaluator fields allowed.
- `AEP-001_EVALUATION_SCHEMA.json`: evaluator output.
- `AEP-001_SPEC.md`: protocol scope and semantics.
- `AEP-001_THREAT_MODEL.md`: threat model, including authority/provenance conflation.
- `AEP-001_EVALUATOR_PSEUDOCODE.md`: deterministic evaluation logic.
- `evaluator.py`: reference prototype.
- `TEST_VECTORS/`: evidence, verifier-context and expected-output fixtures.

## Run locally

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python -m unittest discover -s tests -v
python evaluator.py --evidence TEST_VECTORS/TV-002.evidence.json --context TEST_VECTORS/TV-002.context.json
```

## Fixture status

All fixture identifiers, archives, datasets, hashes, instruments, pipeline records and measurements are synthetic. They are behavior tests, not claims about actual MAST, Hubble, JWST, VATT, NASA, ESA, ESO or Vatican Observatory observations.

| Vector | Expected verdict | Purpose |
|---|---|---|
| TV-001 | PARTIAL | Bounded morphology claim; traceability/reproduction incomplete. |
| TV-002 | ACCEPT | Synthetic positive control with complete verifier context. Uses a spectroscopy-compatible method label. |
| TV-003 | REJECT | Independently confirmed artifact/source digest mismatch. |
| TV-004 | UNDETERMINED | Press-image-only case; no verified instrumental source binding. |
| TV-005A | ACCEPT | Synthetic independent cross-measurement; explicit standard uncertainties and compatibility calculation. |
| TV-005B | REJECT | Astronomical FITS evidence is used to support a theological claim. |

## Critical limitation

The prototype trusts the supplied verifier-context JSON as privileged input. It does **not** authenticate the context's issuer or signature, fetch archive artifacts, parse FITS, verify telescope pipelines, or independently establish organizational control. Therefore fixture ACCEPT results test decision logic only. They do not demonstrate production-grade evidence verification.

Do not mark v0.3 LOCKED until verifier-context authentication, archive/source adapters, adversarial testing and independent review are implemented and evidenced.
