import unittest

from services.shift_scheduling import generate_schedule


class ShiftSchedulingTests(unittest.TestCase):
    def test_scheduler_covers_required_qualification(self):
        result = generate_schedule(
            [
                {"id": "a", "name": "Anna", "qualifications": ["registered_nurse"], "available_shifts": ["early"], "preferred_shifts": ["early"], "max_assignments": 2},
                {"id": "b", "name": "Ben", "qualifications": ["care_assistant"], "available_shifts": ["early"], "preferred_shifts": [], "max_assignments": 2},
            ],
            [{"id": "early", "label": "Early", "required_staff": 2, "required_qualifications": ["registered_nurse"]}],
        )
        self.assertEqual(result["status"], "ready")
        self.assertEqual(result["uncovered_positions"], 0)

    def test_scheduler_reports_uncovered_positions(self):
        result = generate_schedule(
            [{"id": "a", "name": "Anna", "qualifications": [], "available_shifts": ["night"], "preferred_shifts": [], "max_assignments": 1}],
            [{"id": "night", "label": "Night", "required_staff": 2, "required_qualifications": ["registered_nurse"]}],
        )
        self.assertEqual(result["status"], "review")
        self.assertEqual(result["uncovered_positions"], 1)
        self.assertEqual(result["assignments"][0]["missing_qualifications"], ["registered_nurse"])


if __name__ == "__main__":
    unittest.main()
