import unittest
from research_tools import normalize_doi, doi_report, pico


class ResearchTests(unittest.TestCase):
    def test_normalize(self):
        self.assertEqual(normalize_doi(' https://doi.org/10.1234/example '), '10.1234/example')

    def test_bad_doi(self):
        for value in ('bad', '10.123/abc', '10.1234/', '10.1234/a b'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                normalize_doi(value)

    def test_duplicates(self):
        rows = doi_report(['10.1234/ABC', 'doi:10.1234/abc', 'invalid'])
        self.assertFalse(rows[0]['duplicate'])
        self.assertTrue(rows[1]['duplicate'])
        self.assertEqual(rows[2]['status'], 'invalid_syntax')

    def test_no_registration_claim(self):
        self.assertEqual(doi_report(['10.1234/example'])[0]['status'], 'syntax_only')

    def test_url_escaping(self):
        self.assertTrue(doi_report(['10.1234/a#b'])[0]['url'].endswith('a%23b'))

    def test_pico(self):
        result = pico('Adults', 'Intervention A', 'Comparator B', 'Outcome C')
        self.assertEqual(result['status'], 'draft_question')
        self.assertEqual(result['population'], 'Adults')

    def test_pico_empty(self):
        with self.assertRaises(ValueError):
            pico('Adults', '', 'B', 'C')
