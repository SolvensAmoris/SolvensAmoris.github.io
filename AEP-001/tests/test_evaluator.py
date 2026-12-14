import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
AEP = HERE.parent
sys.path.insert(0, str(AEP))
from evaluator import evaluate, load, validate

EVIDENCE_SCHEMA = load(AEP / "AEP-001_EVIDENCE_SCHEMA.json")
OUTPUT_SCHEMA = load(AEP / "AEP-001_EVALUATION_SCHEMA.json")

class EvaluatorFixtures(unittest.TestCase):
    def test_fixture_verdicts_and_schemas(self):
        vectors = AEP / "TEST_VECTORS"
        for evidence_path in sorted(vectors.glob("*.evidence.json")):
            stem = evidence_path.name.replace(".evidence.json", "")
            with self.subTest(vector=stem):
                evidence = load(evidence_path)
                context = load(vectors / f"{stem}.context.json")
                expected = load(vectors / f"{stem}.expected.json")
                self.assertEqual(validate(evidence, EVIDENCE_SCHEMA), [])
                actual = evaluate(evidence, context)
                self.assertEqual(validate(actual, OUTPUT_SCHEMA), [])
                self.assertEqual(actual["claim_verdict"], expected["claim_verdict"])
                self.assertEqual(actual["evaluation_validity"], expected["evaluation_validity"])

    def test_author_cannot_inject_verdict(self):
        evidence = load(AEP / "TEST_VECTORS/TV-002.evidence.json")
        evidence["claim_verdict"] = "ACCEPT"
        errors = validate(evidence, EVIDENCE_SCHEMA)
        self.assertTrue(errors)

    def test_crypto_distinction_does_not_prove_org_independence(self):
        evidence = load(AEP / "TEST_VECTORS/TV-002.evidence.json")
        context = load(AEP / "TEST_VECTORS/TV-002.context.json")
        context["identity"]["organizational_independence"] = "SAME_ORGANIZATION"
        result = evaluate(evidence, context)
        self.assertEqual(result["checks"]["independence"], "SAME_ORGANIZATION")
        self.assertEqual(result["claim_verdict"], "PARTIAL")

    def test_incompatible_cross_measurement_is_rejected(self):
        evidence = load(AEP / "TEST_VECTORS/TV-005A.evidence.json")
        context = load(AEP / "TEST_VECTORS/TV-005A.context.json")
        evidence["corroboration"][0]["value"] = 0.05
        result = evaluate(evidence, context)
        self.assertEqual(result["claim_verdict"], "REJECT")

if __name__ == "__main__":
    unittest.main()
