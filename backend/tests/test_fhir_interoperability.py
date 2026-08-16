import unittest
from datetime import datetime, timezone

from services.fhir_interoperability import build_fhir_document, validate_fhir_document


class FhirInteroperabilityTests(unittest.TestCase):
    def test_export_is_a_valid_review_state_document(self):
        bundle = build_fhir_document({
            "resident_reference": "room-14", "documented_at": datetime.now(timezone.utc),
            "title": "Nursing report", "observation": "Right knee pain.",
            "actions": "Cold pack applied.", "response": "Well tolerated.",
            "follow_up": "Reassess later.", "risk_flags": ["Pain"],
            "source_transcript": "Right knee pain. Cold pack applied.",
        })
        result = validate_fhir_document(bundle)
        self.assertTrue(result["valid"])
        self.assertEqual(bundle["entry"][0]["resource"]["status"], "preliminary")

    def test_validator_rejects_non_document_bundle(self):
        result = validate_fhir_document({"resourceType": "Bundle", "type": "collection", "entry": []})
        self.assertFalse(result["valid"])
        self.assertGreaterEqual(result["issue_count"], 2)


if __name__ == "__main__":
    unittest.main()
