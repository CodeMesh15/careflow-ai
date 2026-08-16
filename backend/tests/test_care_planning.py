import unittest

from services.care_planning import evaluate_sis_draft, generate_sis_draft


class CarePlanningTests(unittest.TestCase):
    def test_sis_keeps_source_quotes_and_open_questions(self):
        plan = generate_sis_draft("Frau M. geht mit dem Rollator. Sie berichtet Schmerzen.", "de", "room-14")
        mobility = next(item for item in plan["domains"] if item["key"] == "mobility")
        self.assertFalse(mobility["needs_assessment"])
        self.assertTrue(mobility["source_quotes"])
        self.assertGreater(len(plan["open_questions"]), 0)

    def test_sis_evaluation_is_reviewable(self):
        plan = generate_sis_draft("Mr K. walks independently and eats without assistance.", "en")
        result = evaluate_sis_draft(plan)
        self.assertEqual(result["total_domains"], 6)
        self.assertTrue(result["human_review_required"])


if __name__ == "__main__":
    unittest.main()
