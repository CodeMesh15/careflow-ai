import unittest
from datetime import datetime, timezone

from services.quality_assurance import audit_documentation, handover_priority


class QualityAssuranceTests(unittest.TestCase):
    def test_complete_documentation_is_ready(self):
        result = audit_documentation(
            resident_reference='Frau M. / Zi. 14',
            documented_at=datetime.now(timezone.utc),
            observation='Frau M. berichtet Schmerzen im rechten Knie beim Aufstehen.',
            actions='Kuehlpack wurde fuer zehn Minuten aufgelegt.',
            response='Massnahme wurde gut vertragen.',
            follow_up='Weitere Kontrolle im Spaetdienst.',
            risk_flags=['Schmerz'],
            locale='de',
        )
        self.assertEqual(result.level, 'ready')
        self.assertGreaterEqual(result.score, 85)
        self.assertFalse(result.recommendations)

    def test_high_risk_requires_follow_up(self):
        result = audit_documentation(
            resident_reference='Herr K.',
            documented_at=datetime.now(timezone.utc),
            observation='Herr K. ist heute Morgen im Badezimmer gestuerzt.',
            actions='Vitalzeichen wurden kontrolliert und Hilfe wurde geleistet.',
            response='Herr K. ist ansprechbar und berichtet Schmerzen.',
            follow_up='Nicht erwaehnt',
            risk_flags=['Sturzrisiko'],
            locale='de',
        )
        self.assertNotEqual(result.level, 'ready')
        self.assertTrue(any('Risikohinweis' in item for item in result.recommendations))

    def test_handover_prioritizes_safety_signals(self):
        self.assertEqual(handover_priority('Bewohner hat Atemnot.', '', ['Atemnot']), 'urgent')
        self.assertEqual(handover_priority('Bewohnerin mobilisiert.', 'Spaeter kontrollieren.', []), 'watch')
        self.assertEqual(handover_priority('Fruehstueck vollstaendig gegessen.', '', []), 'routine')


if __name__ == '__main__':
    unittest.main()
