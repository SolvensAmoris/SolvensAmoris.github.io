# AEP-001 — Evaluator pseudocode v0.3

**Status:** SPECIFIED / NOT YET INDEPENDENTLY VERIFIED  
**Normative boundary:** author input and evaluator output are separate artifacts.

## Inputs

1. One author-supplied Evidence Record conforming to `AEP-001_EVIDENCE_SCHEMA.json`.
2. A verifier context produced outside the author-controlled record. It contains independently obtained artifact digests, source bindings, pipeline/log checks, reproduction results, and identity/organization findings.
3. The evaluator's own identity and software version.

The verifier context is a trust boundary. A JSON file is not trustworthy merely because the evaluator reads it. Production deployment must authenticate its issuer and integrity; the reference implementation documents this limitation.

## Deterministic procedure

```text
EVALUATE(record, verifier_context, evaluator_identity):

  1. Validate record against EVIDENCE_SCHEMA.
     If invalid:
       return evaluation_validity=INVALID,
              claim_verdict=INCOMPLETE,
              reason=INPUT_SCHEMA_FAILURE

  2. Authenticate the privileged Verifier Context BEFORE evaluation.
     Verify detached Ed25519 signature over canonical payload bytes.
     Resolve key_id only from an out-of-band trust store.
     Require ACTIVE key, matching signer/evaluator organization,
     timezone-aware issued_at/expires_at, and non-expired context_id.
     Missing, revoked, unknown, expired or invalid signature =>
     evaluation_validity=INCOMPLETE; claim_verdict=INCOMPLETE.
     The context's own public key is never a trust anchor.

  3. Reject author-supplied evaluator fields or verdicts.
     (The strict input schema already forbids unknown properties.)

  4. Resolve artifact bytes independently.
     If bytes unavailable:
       artifact_integrity=UNVERIFIED
     Else compute SHA-256(bytes).
       If computed digest != declared digest:
         artifact_integrity=MISMATCH
       Else:
         artifact_integrity=VERIFIED

  5. Verify that the artifact is bound to the declared archive
     dataset/instrument using an authoritative source receipt.
     A matching hash alone proves byte integrity, not origin.
     Missing receipt => source_binding=UNVERIFIED.

  6. Verify pipeline identity/version, configuration, calibration
     references, and execution log against retained artifacts.
     Missing components => PARTIAL or UNVERIFIED.
     Contradiction => FAILED.

  7. Verify reproduction from retained inputs and environment.
     A status string supplied by the author is not proof.
     No independent run => UNVERIFIED.

  8. Check claim-domain fit.
     If the evidence is astronomical but the claim is theological,
     metaphysical, or otherwise not operationally measurable by
     the submitted method, mark OUT_OF_SCOPE.
     Do not use keyword-only detection as the decision rule.
     Split separable claims; do not let one dataset validate all.

  9. Check identity and independence.
     Different key fingerprints establish cryptographic distinction
     only. They do not establish organizational independence.
     Same organization => SAME_ORGANIZATION.
     Unknown ownership/control => UNKNOWN.

  10. If any verified artifact/source contradiction exists:
       claim_verdict=REJECT
     Else if claim is OUT_OF_SCOPE:
       claim_verdict=REJECT
     Else if required checks are unavailable:
       claim_verdict=UNDETERMINED or INCOMPLETE
     Else if provenance and claim are supported but traceability
       or reproduction is partial:
       claim_verdict=PARTIAL
     Else if every required check passes:
       claim_verdict=ACCEPT

 10. Apply cross-corroboration only after checking that both records
     refer to the same subject, measurand, compatible method and unit.
     Combine uncertainties only when their semantics and dependence
     assumptions are explicit. Never add tolerances blindly.
     A second source is not independent merely because its key differs.

 12. Emit an Evaluation Result. Never modify the Evidence Record.
```

## Verdict semantics

| Verdict | Meaning |
|---|---|
| ACCEPT | The defined claim is supported within scope by verified evidence and all required checks. |
| PARTIAL | Some bounded part is supported; material checks or claim components remain unresolved. |
| REJECT | A material contradiction, invalid scope inference, or demonstrated integrity failure defeats this submitted claim/evidence relation. |
| UNDETERMINED | Available evidence cannot decide the claim either way. |
| INCOMPLETE | Required input or evaluation material is missing or structurally insufficient. |

`evaluation_validity` is independent of `claim_verdict`. An evaluation can be structurally VALID while its scientific verdict is UNDETERMINED.

## Non-equivalences

- HASH MATCH ≠ AUTHENTICITY
- CRYPTOGRAPHIC SEPARATION ≠ ORGANIZATIONAL INDEPENDENCE
- REPRODUCIBILITY ≠ TRUTH
- INSTITUTIONAL AUTHORITY ≠ SCIENTIFIC EVIDENCE
- IMAGE PUBLICATION ≠ INSTRUMENTAL PROVENANCE
- VALID EVALUATION ≠ ACCEPTED CLAIM

## Acceptance guard

The reference evaluator MUST fail closed. In the absence of independently authenticated verifier context, it cannot emit ACCEPT. The current implementation is a prototype and does not authenticate verifier-context signatures or retrieve observatory archives.
