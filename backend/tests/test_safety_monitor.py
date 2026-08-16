import unittest
from datetime import datetime, timedelta, timezone

from services.safety_monitor import analyze_medications, analyze_vitals, summarize_exceptions


class SafetyMonitorTests(unittest.TestCase):
    def test_threshold_and_trend_exceptions_are_explainable(self):
        now = datetime.now(timezone.utc)
        readings = [
            {"resident_reference": "r1", "observed_at": now + timedelta(minutes=i), "vital_type": "pulse", "value": value, "unit": "bpm"}
            for i, value in enumerate([70, 72, 68, 71, 110])
        ]
        exceptions = analyze_vitals(readings)
        self.assertEqual(exceptions[-1]["kind"], "vital_trend")
        self.assertIn("z=", exceptions[-1]["reason"])

    def test_duplicate_medication_event_is_critical(self):
        now = datetime.now(timezone.utc)
        events = [
            {"resident_reference": "r1", "medication_name": "Example med", "scheduled_at": now, "administered_at": now, "status": "given", "note": ""},
            {"resident_reference": "r1", "medication_name": "Example med", "scheduled_at": now + timedelta(hours=1), "administered_at": now + timedelta(hours=1), "status": "given", "note": ""},
        ]
        exceptions = analyze_medications(events)
        self.assertTrue(any(item["kind"] == "possible_duplicate" and item["severity"] == "critical" for item in exceptions))
        self.assertEqual(summarize_exceptions(exceptions)["critical"], 1)

    def test_refused_medication_requires_follow_up(self):
        now = datetime.now(timezone.utc)
        exceptions = analyze_medications([{
            "resident_reference": "r1", "medication_name": "Example med", "scheduled_at": now,
            "administered_at": None, "status": "refused", "note": "",
        }])
        self.assertEqual(exceptions[0]["severity"], "warning")


if __name__ == "__main__":
    unittest.main()
