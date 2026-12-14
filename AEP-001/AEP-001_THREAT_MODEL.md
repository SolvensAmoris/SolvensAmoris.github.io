# AEP-001 — Threat Model

**Version:** 0.3-draft  
**Status:** CANDIDATE / OPEN

| ID | Threat | Attack / failure mode | Required mitigation |
|---|---|---|---|
| T-01 | Author verdict injection | Author inserts ACCEPT/REJECT or evaluator identity into evidence input. | Strict evidence schema; reject unknown fields; separate output schema. |
| T-02 | Hash laundering | Author supplies a digest without the artifact or an authoritative comparison target. | Recompute digest from obtained bytes; distinguish integrity from source authenticity. |
| T-03 | Metadata assertion laundering | Author labels metadata VERIFIED without independent validation. | Treat author metadata status as non-authoritative; verifier context must record checks and source. |
| T-04 | Authority Conflation | Moral, religious, governmental or institutional authority is treated as scientific evidence. | Evaluate claim-to-evidence fit and technical provenance only. Authority is not a substitute for a measurement chain. |
| T-05 | Provenance Mixing | A press release or composite image merges institutional statements with an observational artifact, implying that one validates the other. | Split claims by domain and evidentiary support. Do not rely on keyword-only rejection. |
| T-06 | Pipeline opacity | Pipeline version, calibration, configuration or logs are absent or unverifiable. | Traceability status remains PARTIAL/UNVERIFIED; do not silently promote to ACCEPT. |
| T-07 | Reproduction assertion | Author reports SUCCEEDED without reproducible artifacts or an independent run. | Reproduction status must come from verifier context, not author declaration. |
| T-08 | False independence | Different keys or institutional names are treated as proof of independence. | Assess cryptographic identity and organizational/operational independence separately. |
| T-09 | Method mismatch | Measurement method cannot support the claimed measurand (e.g. imaging presented as spectroscopy without a justified estimation method). | Require method-specific claim scope and supporting artifacts. |
| T-10 | Tolerance laundering | Author selects permissive tolerance or evaluator combines uncertainty intervals incorrectly. | Require explicit semantics, units, comparison rule, and independent acceptance criterion. |
| T-11 | Representation reification | Press image, color mapping or processed visualization is described as raw physical state. | Preserve transformation metadata and bound claims to what the data and processing support. |
| T-12 | Missing-source overclaim | Inaccessible archive or missing file is called a hash mismatch or proof of fabrication. | Missing/unavailable => UNVERIFIED or UNDETERMINED; mismatch only after a real comparison. |\n| T-13 | Verifier-context forgery | Attacker alters verification outcomes or supplies a self-signed context/key. | Detached Ed25519 signature; key resolved only from separately provisioned trust store; signer organization binding. |\n| T-14 | Stale/revoked verifier context | A valid old context is replayed after expiry or key revocation. | Enforce validity window and active key status; production still needs durable replay/audit controls and revocation distribution. |

## T-04 / T-05 boundary

A statement such as “God is not a magician” is a theological/philosophical claim. It is not an astronomical measurement. A Vatican Observatory FITS file may support a separate astronomical claim if its provenance, traceability and method are verified. Neither claim validates the other.

AEP-001 evaluates the relation between a particular claim and the evidence submitted for it. It does not prohibit an author from discussing theology, philosophy or institutional context elsewhere.

## Trust boundaries

- Author-supplied Evidence Record: untrusted input.
- Archive and instrument artifacts: external sources requiring source binding.
- Verifier Context: privileged input; must be authenticated and attributable using a detached signature and out-of-band trust store. A valid signature authenticates origin/integrity of the context payload, not the truth of its contents.
- Evaluator implementation: must be versioned, tested and independently reviewed.
- Evaluator identity: must be distinguished from author identity and organization.
- Public image/press statement: a representation or publication, not a substitute for raw data.

## Residual risks

The current prototype does not authenticate verifier-context signatures, establish beneficial ownership or organizational control, or run telescope-specific pipelines. These are explicit unresolved risks, not implied capabilities.
