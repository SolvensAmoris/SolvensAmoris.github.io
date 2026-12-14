import base64, json, sys, unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
HERE=Path(__file__).resolve().parent
AEP=HERE.parent
sys.path.insert(0,str(AEP))
from evaluator import evaluate, load, validate
from verifier_context import canonical_bytes, verify_envelope
ES=load(AEP/"AEP-001_EVIDENCE_SCHEMA.json")
OS=load(AEP/"AEP-001_EVALUATION_SCHEMA.json")

class AuthenticatedEvaluatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.private=Ed25519PrivateKey.generate()
        pub=cls.private.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw)
        cls.trust={"keys":{"test-key":{"status":"ACTIVE","organization_id":"Independent Test Lab","entity_id":"fixture-evaluator",
          "public_key_b64":base64.b64encode(pub).decode()}}}

    def signed(self, payload=None):
        now=datetime.now(timezone.utc)
        p=dict(payload or {"evaluator":{"entity_id":"fixture-evaluator","organization_id":"Independent Test Lab"},
          "artifact":{"integrity":"VERIFIED","source_binding":"VERIFIED"},
          "traceability":"VERIFIED","reproducibility":"VERIFIED",
          "identity":{"crypto_distinct":True,"organizational_independence":"INDEPENDENT"}})
        p.setdefault("context_id","test-context-001")
        p.setdefault("issued_at",(now-timedelta(seconds=5)).isoformat())
        p.setdefault("expires_at",(now+timedelta(minutes=5)).isoformat())
        sig=self.private.sign(canonical_bytes(p))
        return {"payload":p,"signature":{"algorithm":"Ed25519","key_id":"test-key","value_b64":base64.b64encode(sig).decode()}}

    def test_six_synthetic_fixtures(self):
        for ep in sorted((AEP/"TEST_VECTORS").glob("*.evidence.json")):
            stem=ep.name.replace(".evidence.json","")
            with self.subTest(vector=stem):
                ev=load(ep); ctx=load(AEP/"TEST_VECTORS"/f"{stem}.context.json")
                expected=load(AEP/"TEST_VECTORS"/f"{stem}.expected.json")
                self.assertEqual(validate(ev,ES),[])
                # Fixture contexts are test data, signed at runtime by ephemeral test key.
                envelope=self.signed(ctx)
                authenticated=verify_envelope(envelope,self.trust)
                actual=evaluate(ev,authenticated)
                self.assertEqual(validate(actual,OS),[])
                self.assertEqual(actual["claim_verdict"],expected["claim_verdict"])

    def test_tampered_payload_rejected(self):
        env=self.signed(); env["payload"]["artifact"]["integrity"]="MISMATCH"
        with self.assertRaises(ValueError): verify_envelope(env,self.trust)

    def test_untrusted_key_rejected(self):
        env=self.signed()
        with self.assertRaises(ValueError): verify_envelope(env,{"keys":{}})

    def test_revoked_key_rejected(self):
        env=self.signed(); trust=json.loads(json.dumps(self.trust)); trust["keys"]["test-key"]["status"]="REVOKED"
        with self.assertRaises(ValueError): verify_envelope(env,trust)

    def test_wrong_evaluator_entity_rejected(self):
        payload=self.signed()["payload"]
        payload["evaluator"]["entity_id"]="forged-entity"
        env=self.signed(payload)
        with self.assertRaises(ValueError): verify_envelope(env,self.trust)

    def test_expired_context_rejected(self):
        p={"context_id":"expired","issued_at":"2020-01-01T00:00:00+00:00","expires_at":"2020-01-02T00:00:00+00:00",
          "evaluator":{"entity_id":"fixture-evaluator","organization_id":"Independent Test Lab"}}
        with self.assertRaises(ValueError): verify_envelope(self.signed(p),self.trust)

    def test_crypto_key_does_not_prove_org_independence(self):
        ev=load(AEP/"TEST_VECTORS/TV-002.evidence.json"); ctx=load(AEP/"TEST_VECTORS/TV-002.context.json")
        ctx["identity"]["organizational_independence"]="SAME_ORGANIZATION"
        result=evaluate(ev,verify_envelope(self.signed(ctx),self.trust))
        self.assertEqual(result["checks"]["independence"],"SAME_ORGANIZATION")
        self.assertEqual(result["claim_verdict"],"PARTIAL")

    def test_author_verdict_injection_rejected(self):
        ev=load(AEP/"TEST_VECTORS/TV-002.evidence.json"); ev["claim_verdict"]="ACCEPT"
        self.assertTrue(validate(ev,ES))

if __name__=="__main__": unittest.main()
