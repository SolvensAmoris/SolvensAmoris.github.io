# AEP-001 — Astronomical Evidence Protocol

**Version:** 0.3-draft  
**Status:** CANDIDATE / NOT LOCKED  
**Scope:** Evaluation of bounded astronomical claims supported by digital observational artifacts.

## Purpose

AEP-001 defines a fail-closed record format and evaluation procedure for claims derived from astronomical observations. It preserves the distinction between the observed/recorded artifact, its processed representations, and claims made about astronomical states.

AEP-001 does not certify that an institution is trustworthy, that a scientific theory is true, or that a published image faithfully exposes every property of its source data.

## Record separation

- **Evidence Record:** author-controlled input. It contains claim, provenance declarations, traceability declarations, artifact digest, and reproduction report reference. It contains no verdict or evaluator authorization.
- **Evaluation Result:** evaluator-controlled output. It contains check outcomes, reasons, evaluator identity, and bounded verdict.
- **Verifier Context:** independently obtained verification material. It is not author evidence and must be authenticated before production use.

The input and output schemas are physically separate. A field description is not an authorization mechanism.

## Four independent dimensions

1. **Provenance:** where the artifact came from and how its source binding is established.
2. **Traceability:** transformations, pipeline, calibration, configuration and execution logs.
3. **Reproducibility:** whether a stated result can be independently reproduced under recorded conditions.
4. **Corroboration:** whether a separate technical chain supports a compatible measurement.

Corroboration is not a universal prerequisite for every valid measurement. It is a distinct strengthening dimension when a claim or risk profile requires it.

## Hash semantics

A SHA-256 match establishes byte-level integrity relative to a known digest. It does not, by itself, establish who produced the bytes, which instrument generated them, or whether the artifact is scientifically valid. A hash mismatch is REJECT only when the comparison target is independently identified and the bytes were actually obtained. Missing bytes or missing source binding produce UNVERIFIED/UNDETERMINED, not an invented mismatch.

## Claim scope

Claims must identify subject, measurand, method, value, unit and scope. An astronomical FITS file cannot validate a theological proposition merely because a religious institution operates an observatory or publishes the file. A mixed publication may contain separable claims; each must be evaluated against evidence capable of supporting it.

Colorized or composited public images are representations. Their displayed colors must not be described as physical visible colors unless the transformation and scientific interpretation support that statement.

## Independence

A different cryptographic key is not proof of organizational independence. The evaluator must assess controlling organization, operational control, shared pipeline, funding/contractual relationships where relevant, and conflicts of interest. Same-organization review may be useful but cannot be represented as independent corroboration. A blanket PARTIAL ceiling may be applied by policy for specified self-review cases, but it is not a universal scientific law.

## Decision states

- Evaluation validity: VALID / INVALID / INCOMPLETE.
- Claim verdict: ACCEPT / PARTIAL / REJECT / UNDETERMINED / INCOMPLETE.

These axes must never be collapsed. See `AEP-001_EVALUATOR_PSEUDOCODE.md`.

## Current limitations

The reference Python evaluator validates local JSON schemas and applies deterministic rules to a supplied verifier-context file. It does not yet authenticate that context, retrieve MAST/ESA/ESO/VATT records, validate FITS internals, run instrument pipelines, or verify organizational ownership. Therefore its ACCEPT result is only as strong as the independently authenticated context supplied to it. Without that trust layer, ACCEPT is prohibited.

## Status policy

This specification remains CANDIDATE. It must not be marked LOCKED until schemas, fixtures, adversarial tests, independent review, and verifier-context authentication requirements have been satisfied.
