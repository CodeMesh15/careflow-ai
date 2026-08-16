import unittest

from services.clinical_evaluation import evaluate_grounding, run_benchmark


class ClinicalEvaluationTests(unittest.TestCase):
    def test_copied_source_fields_are_supported(self):
        result = evaluate_grounding(
            source_transcript="Ms M. reports right knee pain. A cold pack was applied.",
            observation="Ms M. reports right knee pain.", actions="A cold pack was applied.",
            response="Not mentioned", follow_up="Not mentioned", risk_flags=["Schmerz"],
        )
        self.assertEqual(result.unsupported_fields, 0)
        self.assertGreaterEqual(result.groundedness, 0.9)

    def test_invented_action_requires_review(self):
        result = evaluate_grounding(
            source_transcript="Ms M. reports right knee pain.", observation="Ms M. reports right knee pain.",
            actions="Morphine was administered.", response="Not mentioned", follow_up="Not mentioned", risk_flags=[],
        )
        self.assertTrue(result.review_required)
        self.assertEqual(result.unsupported_fields, 1)

    def test_resident_initial_does_not_truncate_source_quote(self):
        result = evaluate_grounding(
            source_transcript="Frau M. berichtet Schmerzen im rechten Knie.",
            observation="Frau M. berichtet Schmerzen im rechten Knie.",
            actions="Nicht erwaehnt", response="Nicht erwaehnt", follow_up="Nicht erwaehnt",
            risk_flags=["Schmerz"],
        )
        observation = next(item for item in result.evidence if item.field == "observation")
        self.assertEqual(observation.source_quote, "Frau M. berichtet Schmerzen im rechten Knie.")

    def test_benchmark_reports_risk_metrics(self):
        result = run_benchmark([
            {"case_id": "fall", "transcript": "Herr K. ist gestuerzt.", "expected_risk_flags": ["Sturzrisiko"]},
            {"case_id": "routine", "transcript": "Frau S. hat gefruehstueckt.", "expected_risk_flags": []},
        ])
        self.assertEqual(result["case_count"], 2)
        self.assertEqual(result["risk_recall"], 1.0)


if __name__ == "__main__":
    unittest.main()
