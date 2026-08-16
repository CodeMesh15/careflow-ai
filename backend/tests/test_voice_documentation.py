import json
import unittest

from services.voice_documentation import parse_ai_result, structure_locally


class VoiceDocumentationTests(unittest.TestCase):
    def test_german_dictation_is_structured_without_inventing_details(self):
        transcript = (
            'Frau M. klagt ueber Schmerzen im rechten Knie. '
            'Kuehlpack wurde fuer zehn Minuten aufgelegt. '
            'Massnahme gut vertragen. Weitere Kontrolle im Spaetdienst.'
        )
        result = structure_locally(transcript, 'general', 'de')

        self.assertIn('Schmerzen', result.observation)
        self.assertIn('aufgelegt', result.actions)
        self.assertIn('vertragen', result.response)
        self.assertIn('Kontrolle', result.follow_up)
        self.assertIn('Schmerz', result.risk_flags)
        self.assertNotIn('Infektionszeichen', result.risk_flags)
        self.assertEqual(result.engine, 'local-rules')

    def test_empty_sections_are_explicit(self):
        result = structure_locally('Bewohnerin sitzt im Aufenthaltsraum.', 'general', 'de')
        self.assertEqual(result.actions, 'Nicht erwaehnt')
        self.assertEqual(result.follow_up, 'Nicht erwaehnt')

    def test_ai_payload_is_normalized(self):
        payload = json.dumps({
            'title': 'Wundkontrolle',
            'observation': 'Roetung sichtbar',
            'actions': 'Nicht erwaehnt',
            'response': 'Nicht erwaehnt',
            'follow_up': 'Arzt informieren',
            'risk_flags': ['Infektionszeichen'],
        })
        result = parse_ai_result(payload, 'wound', 'de')
        self.assertEqual(result.title, 'Wundkontrolle')
        self.assertEqual(result.risk_flags, ['Infektionszeichen'])
        self.assertEqual(result.engine, 'openai')


if __name__ == '__main__':
    unittest.main()
