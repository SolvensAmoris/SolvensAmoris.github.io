#!/usr/bin/env python3
"""AEP-001 v0.3 evaluator. ACCEPT requires an authenticated signed context."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
from jsonschema import Draft202012Validator
from verifier_context import verify_envelope
from replay_store import consume_context

ROOT = Path(__file__).resolve().parent
VERSION = "0.3.2-prototype"

def load(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def validate(data, schema):
    errors = sorted(Draft202012Validator(schema).iter_errors(data), key=lambda e: list(e.path))
    return [f"{'/'.join(map(str, e.path)) or '<root>'}: {e.message}" for e in errors]

def evaluate(record, ctx):
    errors = validate(record, load(ROOT / "AEP-001_EVIDENCE_SCHEMA.json"))
    checks = {"input_schema":"FAIL" if errors else "PASS","artifact_integrity":"UNVERIFIED",
      "source_binding":"UNVERIFIED","traceability":"UNVERIFIED","reproducibility":"UNVERIFIED",
      "claim_domain":"UNDETERMINED","independence":"UNKNOWN","context_authentication":"VERIFIED"}
    out = {"schema_version":"0.3","record_id":str(record.get("record_id","UNKNOWN")),
      "evaluation_validity":"INVALID" if errors else "VALID","claim_verdict":"INCOMPLETE",
      "checks":checks,"reasons":errors[:],
      "evaluator":{"entity_id":ctx["evaluator"]["entity_id"],
        "organization_id":ctx["evaluator"]["organization_id"],"software_version":VERSION}}
    if errors:
        out["reasons"].append("Evidence input failed schema validation.")
        return out
    a=ctx.get("artifact",{})
    checks["artifact_integrity"]=a.get("integrity","UNVERIFIED")
    checks["source_binding"]=a.get("source_binding","UNVERIFIED")
    checks["traceability"]=ctx.get("traceability","UNVERIFIED")
    checks["reproducibility"]=ctx.get("reproducibility","UNVERIFIED")
    ident=ctx.get("identity",{})
    if ident.get("organizational_independence")=="INDEPENDENT" and ident.get("crypto_distinct") is True:
        checks["independence"]="INDEPENDENT"
    elif ident.get("organizational_independence")=="SAME_ORGANIZATION":
        checks["independence"]="SAME_ORGANIZATION"
    claim=record["claim"]
    checks["claim_domain"]="IN_SCOPE" if claim["domain"].lower()=="astronomy" else "OUT_OF_SCOPE"
    if checks["artifact_integrity"]=="MISMATCH" or checks["source_binding"]=="MISMATCH":
        out["claim_verdict"]="REJECT"; out["reasons"].append("Verified artifact/source comparison mismatch.")
    elif checks["claim_domain"]=="OUT_OF_SCOPE":
        out["claim_verdict"]="REJECT"; out["reasons"].append("Astronomical evidence cannot establish this non-astronomical claim.")
    elif checks["traceability"]=="FAILED" or checks["reproducibility"]=="FAILED":
        out["claim_verdict"]="REJECT"; out["reasons"].append("A required technical chain failed verification.")
    elif checks["artifact_integrity"]=="UNVERIFIED" or checks["source_binding"]=="UNVERIFIED":
        out["claim_verdict"]="UNDETERMINED"; out["reasons"].append("Artifact or authoritative source binding remains unverified.")
    elif checks["traceability"]!="VERIFIED" or checks["reproducibility"]!="VERIFIED":
        out["claim_verdict"]="PARTIAL"; out["reasons"].append("Traceability or independent reproduction remains incomplete.")
    elif checks["independence"]!="INDEPENDENT":
        out["claim_verdict"]="PARTIAL"; out["reasons"].append("Evaluator independence is not established.")
    else:
        out["claim_verdict"]="ACCEPT"; out["reasons"].append("Authenticated context reports all prototype-required checks passed.")
    if record.get("corroboration"):
        cc=ctx.get("corroboration",{}); c=record["corroboration"][0]
        u1,u2=claim.get("uncertainty"),c.get("uncertainty")
        compatible=(claim["subject_id"]==c["subject_id"] and claim["measurand"]==c["measurand"] and claim["unit"]==c["unit"])
        if cc.get("verified") is not True:
            if out["claim_verdict"]=="ACCEPT": out["claim_verdict"]="PARTIAL"
            out["reasons"].append("Corroboration chain was not verified.")
        elif not compatible or cc.get("uncertainty_semantics")!="standard_uncertainty" or not isinstance(cc.get("coverage_factor"),(int,float)) or u1 is None or u2 is None:
            out["claim_verdict"]="INCOMPLETE"; out["reasons"].append("Cross-measurement fields or uncertainty semantics are incomplete.")
        else:
            import math
            delta=abs(float(claim["value"])-float(c["value"]))
            limit=float(cc["coverage_factor"])*math.sqrt(float(u1)**2+float(u2)**2)
            if delta>limit:
                out["claim_verdict"]="REJECT"; out["reasons"].append(f"Measurement discrepancy {delta:g} exceeds combined limit {limit:g}.")
            elif cc.get("organizational_independence")!="INDEPENDENT":
                if out["claim_verdict"]=="ACCEPT": out["claim_verdict"]="PARTIAL"
                out["reasons"].append("Compatible measurements lack verified organizational independence.")
            else: out["reasons"].append(f"Cross-measurement compatibility passed: delta={delta:g}, limit={limit:g}.")
    return out

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--evidence",required=True)
    ap.add_argument("--context",required=True,help="Detached signed context envelope.")
    ap.add_argument("--trusted-keys",required=True,help="Out-of-band trust store; never accept keys embedded in context.")
    ap.add_argument("--replay-db",required=True,help="Durable SQLite replay ledger shared by all evaluator instances in this trust domain.")
    ap.add_argument("--output")
    args=ap.parse_args()
    try:
        envelope=load(args.context); trust=load(args.trusted_keys)
        ctx=verify_envelope(envelope,trust)
        # Consume only after cryptographic and temporal authentication. The
        # unique context_id insert is atomic and fails closed on replay.
        consume_context(ctx["context_id"], envelope["signature"]["key_id"],
                        envelope["signature"]["value_b64"], args.replay_db)
        record=load(args.evidence)
        result=evaluate(record,ctx)
    except Exception as exc:
        print(json.dumps({"evaluation_validity":"INCOMPLETE","claim_verdict":"INCOMPLETE",
          "reason":"VERIFIER_CONTEXT_AUTHENTICATION_OR_REPLAY_GUARD_FAILED","detail":str(exc)},indent=2),file=sys.stderr)
        return 2
    errors=validate(result,load(ROOT/"AEP-001_EVALUATION_SCHEMA.json"))
    if errors:
        print(json.dumps({"output_schema_errors":errors,"result":result},indent=2),file=sys.stderr); return 3
    rendered=json.dumps(result,indent=2,ensure_ascii=False)+"\n"
    if args.output: Path(args.output).write_text(rendered,encoding="utf-8")
    else: print(rendered,end="")
    return 0

if __name__=="__main__": raise SystemExit(main())
