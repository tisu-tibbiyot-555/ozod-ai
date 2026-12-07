import unittest
from ozod_ai import MODULES, plan


class PlannerTests(unittest.TestCase):
    def test_registry(self):
        self.assertEqual(len(MODULES), 14)

    def test_medical_research(self):
        result = plan('Klinik tadqiqot va DOI manba')
        for module in ('master', 'medical', 'research', 'citation', 'quality_control'):
            self.assertIn(module, result['modules'])
        self.assertTrue(any('clinical review' in check for check in result['checks']))

    def test_english(self):
        self.assertIn('developer', plan('Python code')['modules'])

    def test_fallback(self):
        self.assertEqual(plan('hello')['modules'], ['master', 'project', 'quality_control'])

    def test_empty(self):
        with self.assertRaises(ValueError):
            plan('  ')

    def test_statistics(self):
        self.assertTrue(any('reproducibility' in check for check in plan('statistika')['checks']))

    def test_no_execution_claim(self):
        self.assertEqual(plan('clinical')['mode'], 'rule_based_planning')


if __name__ == '__main__':
    unittest.main()
