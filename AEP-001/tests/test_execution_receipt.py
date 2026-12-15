import base64
import hashlib
import json
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

AEP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AEP))
from execution_receipt import verify_execution_receipt
from verifier_context import canonical_bytes
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat


class ExecutionReceiptTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.evidence = root / "evidence.json"
        self.output = root / "output.json"
        self.evidence.write_text('{"record_id":"fixture"}', encoding="utf-8")
        self.output.write_text('{"claim_verdict":"PARTIAL"}', encoding="utf-8")
        self.context = {
            "payload": {"evaluator": {"entity_id": "evaluator-A", "organization_id": "Lab-A"}},
            "signature": {"key_id": "context-key"}
        }
        self.private = Ed25519PrivateKey.generate()
        public = self.private.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
        self.trust = {"executors": {"runner-key": {
            "status": "ACTIVE", "entity_id": "runner-B", "organization_id": "Lab-B",
            "public_key_b64": base64.b64encode(public).decode()
        }}}
        now = datetime.now(timezone.utc)
        self.payload = {
            "schema_version": "1.0", "receipt_id": "receipt-001",
            "executor": {"entity_id": "runner-B", "organization_id": "Lab-B"},
            "execution": {"runner_id": "github-hosted-runner", "workflow_ref": "owner/repo/.github/workflows/test.yml@refs/heads/main",
                "run_id": "123456", "run_attempt": 1,
                "started_at": (now - timedelta(seconds=10)).isoformat(),
                "completed_at": (now - timedelta(seconds=1)).isoformat(), "exit_code": 0},
            "subjects": {"source_commit": "a" * 40,
                "evidence_sha256": hashlib.sha256(self.evidence.read_bytes()).hexdigest(),
                "context_envelope_sha256": hashlib.sha256(canonical_bytes(self.context)).hexdigest(),
                "evaluation_output_sha256": hashlib.sha256(self.output.read_bytes()).hexdigest()}
        }

    def envelope(self, payload=None, key_id="runner-key"):
        value = payload if payload is not None else self.payload
        signature = self.private.sign(canonical_bytes(value))
        return {"payload": value, "signature": {"algorithm": "Ed25519", "key_id": key_id,
                "value_b64": base64.b64encode(signature).decode()}}

    def verify(self, envelope=None, context=None):
        return verify_execution_receipt(envelope or self.envelope(), self.trust,
            context or self.context, str(self.evidence), str(self.output), "a" * 40)

    def test_valid_receipt_binds_all_subjects(self):
        result = self.verify()
        self.assertEqual(result["receipt_validity"], "VALID")
        self.assertEqual(len(result["verified_subjects"]), 4)

    def test_evidence_change_rejected(self):
        self.evidence.write_text('{"record_id":"changed"}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "evidence_sha256"):
            self.verify()

    def test_output_change_rejected(self):
        self.output.write_text('{"claim_verdict":"ACCEPT"}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "evaluation_output_sha256"):
            self.verify()

    def test_context_signing_key_cannot_sign_receipt(self):
        with self.assertRaisesRegex(ValueError, "must differ"):
            self.verify(self.envelope(key_id="context-key"))

    def test_same_organization_executor_rejected(self):
        payload = json.loads(json.dumps(self.payload))
        payload["executor"]["organization_id"] = "Lab-A"
        self.trust["executors"]["runner-key"]["organization_id"] = "Lab-A"
        with self.assertRaisesRegex(ValueError, "distinct"):
            self.verify(self.envelope(payload))

    def test_tampered_receipt_rejected(self):
        envelope = self.envelope()
        envelope["payload"]["execution"]["run_id"] = "tampered"
        with self.assertRaisesRegex(ValueError, "signature invalid"):
            self.verify(envelope)


if __name__ == "__main__":
    unittest.main()
