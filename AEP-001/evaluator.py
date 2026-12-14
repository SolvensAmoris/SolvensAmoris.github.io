#!/usr/bin/env python3
"""AEP-001 v0.3 reference evaluator. Prototype: verifier context is NOT authenticated."""
from __future__ import annotations
import argparse, hashlib, json, sys
from pathlib import Path
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent
VERSION = "0.3.0-prototype"

def load(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def validate(data, schema):
    errors = sorted(Draft202012Validator(schema).iter_errors(data), key=lambda e: list(e.path))
    return [f"{'/'.join(map(str, e.path)) or '<root>'}: {e.message}" for e in errors]

def evaluate(record, ctx):
    evidence_schema = load(ROOT / "AEP-001_EVIDENCE_SCHEMA.json")
    errors = validate(record, evidence_schema)
    base_checks = {
        "input_schema": "FAIL" if errors else "PASS",
        "artifact_integrity": "UNVERIFIED",
        "source_binding": "UNVERIFIED",
        "traceability": "UNVERIFIED",
        "reproducibility": "UNVERIFIED",
        "claim_domain": "UNDETERMINED",
        "independence": "UNKNOWN"
    }
    evaluator = ctx.get("evaluator", {})
    out = {
        "schema_version": "0.3",
        "record_id": str(record.get("record_id", "UNKNOWN")),
        "evaluation_validity": "INVALID" if errors else "VALID",
        "claim_verdict": "INCOMPLETE",
        "checks": base_checks,
        "reasons": errors[:],
        "evaluator": {
            "entity_id": str(evaluator.get("entity_id", "UNSPECIFIED")),
            "organization_id": str(evaluator.get("organization_id", "UNSPECIFIED")),
            "software_version": VERSION
        }
    }
    if errors:
        out["reasons"].append("Evidence input failed schema validation; no scientific verdict was reached.")
        return out

    a = ctx.get("artifact", {})
    base_checks["artifact_integrity"] = a.get("integrity", "UNVERIFIED")
    base_checks["source_binding"] = a.get("source_binding", "UNVERIFIED")
    base_checks["traceability"] = ctx.get("traceability", "UNVERIFIED")
    base_checks["reproducibility"] = ctx.get("reproducibility", "UNVERIFIED")

    ident = ctx.get("identity", {})
    if ident.get("organizational_independence") == "INDEPENDENT" and ident.get("crypto_distinct") is True:
        base_checks["independence"] = "INDEPENDENT"
    elif ident.get("organizational_independence") == "SAME_ORGANIZATION":
        base_checks["independence"] = "SAME_ORGANIZATION"
    else:
        base_checks["independence"] = "UNKNOWN"

    claim = record["claim"]
    if claim["domain"].lower() == "astronomy":
        base_checks["claim_domain"] = "IN_SCOPE"
    else:
        base_checks["claim_domain"] = "OUT_OF_SCOPE"

    # A demonstrated contradiction is a reject; absence of a check is not a contradiction.
    if base_checks["artifact_integrity"] == "MISMATCH" or base_checks["source_binding"] == "MISMATCH":
        out["claim_verdict"] = "REJECT"
        out["reasons"].append("A verified artifact/source comparison produced a mismatch.")
    elif base_checks["claim_domain"] == "OUT_OF_SCOPE":
        out["claim_verdict"] = "REJECT"
        out["reasons"].append("Submitted astronomical evidence cannot establish a non-astronomical claim domain.")
    elif base_checks["traceability"] == "FAILED" or base_checks["reproducibility"] == "FAILED":
        out["claim_verdict"] = "REJECT"
        out["reasons"].append("A required technical chain failed verification.")
    elif base_checks["artifact_integrity"] == "UNVERIFIED" or base_checks["source_binding"] == "UNVERIFIED":
        out["claim_verdict"] = "UNDETERMINED"
        out["reasons"].append("Artifact bytes or authoritative source binding were not independently verified.")
    elif base_checks["traceability"] != "VERIFIED" or base_checks["reproducibility"] != "VERIFIED":
        out["claim_verdict"] = "PARTIAL"
        out["reasons"].append("Provenance may be bounded, but traceability or independent reproduction remains incomplete.")
    elif base_checks["independence"] != "INDEPENDENT":
        out["claim_verdict"] = "PARTIAL"
        out["reasons"].append("Evaluator independence is not established; distinct keys alone are insufficient.")
    else:
        out["claim_verdict"] = "ACCEPT"
        out["reasons"].append("All prototype-required checks passed in the supplied verifier context.")

    # Cross-corroboration compatibility is checked only when both measurements are explicit.
    if record.get("corroboration"):
        corr = ctx.get("corroboration", {})
        if corr.get("verified") is not True:
            if out["claim_verdict"] == "ACCEPT":
                out["claim_verdict"] = "PARTIAL"
            out["reasons"].append("Corroboration was declared but its independent technical chain was not verified.")
        else:
            c = record["corroboration"][0]
            semantics = corr.get("uncertainty_semantics")
            k = corr.get("coverage_factor")
            u1, u2 = claim.get("uncertainty"), c.get("uncertainty")
            compatible_fields = (
                claim["subject_id"] == c["subject_id"] and
                claim["measurand"] == c["measurand"] and
                claim["unit"] == c["unit"]
            )
            if not compatible_fields or semantics != "standard_uncertainty" or not isinstance(k, (int, float)) or u1 is None or u2 is None:
                out["claim_verdict"] = "INCOMPLETE"
                out["reasons"].append("Cross-corroboration lacks compatible subject/measurand/unit or explicit uncertainty semantics.")
            else:
                limit = float(k) * ((float(u1) ** 2 + float(u2) ** 2) ** 0.5)
                delta = abs(float(claim["value"]) - float(c["value"]))
                if delta > limit:
                    out["claim_verdict"] = "REJECT"
                    out["reasons"].append(f"Cross-measurement discrepancy {delta:g} exceeds combined limit {limit:g}.")
                elif corr.get("organizational_independence") != "INDEPENDENT":
                    if out["claim_verdict"] == "ACCEPT":
                        out["claim_verdict"] = "PARTIAL"
                    out["reasons"].append("Measurements are compatible, but organizational independence is not verified.")
                else:
                    out["reasons"].append(f"Cross-measurement compatibility passed: delta={delta:g}, limit={limit:g}.")
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--evidence", required=True)
    ap.add_argument("--context", required=True, help="Privileged verifier context; authenticate its issuer before production use.")
    ap.add_argument("--output")
    args = ap.parse_args()
    result = evaluate(load(args.evidence), load(args.context))
    errors = validate(result, load(ROOT / "AEP-001_EVALUATION_SCHEMA.json"))
    if errors:
        print(json.dumps({"output_schema_errors": errors, "result": result}, indent=2), file=sys.stderr)
        return 2
    rendered = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    if args.output:
        Path(args.output).write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
