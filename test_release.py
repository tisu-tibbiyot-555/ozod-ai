import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from importlib.metadata import PackageNotFoundError
from release_info import environment_report, VERSION, OPTIONAL

ROOT = Path(__file__).resolve().parents[1]


class ReleaseTests(unittest.TestCase):
    def cli(self, *args):
        return subprocess.run([sys.executable, 'cli.py', *args], cwd=ROOT,
                              capture_output=True, text=True, encoding='utf-8',
                              env={**os.environ, 'PYTHONUTF8': '1'}, timeout=10)

    def test_version(self):
        self.assertEqual(self.cli('--version').stdout.strip(), 'OZOD AI 1.0.0')

    def test_doctor(self):
        result = self.cli('doctor')
        self.assertEqual(result.returncode, 0)
        report = json.loads(result.stdout)
        self.assertEqual(report['version'], VERSION)
        self.assertEqual(set(report['optional_document_packages']), set(OPTIONAL))
        self.assertFalse(report['network_tested'])

    def test_missing_optional_packages(self):
        with patch('release_info.version', side_effect=PackageNotFoundError):
            report = environment_report()
        self.assertFalse(report['document_packages_present'])
        self.assertTrue(all(v is None for v in report['optional_document_packages'].values()))

    def test_no_secret_in_diagnostics(self):
        with patch.dict(os.environ, {'ANTHROPIC_API_KEY': 'private-fake-key'}):
            self.assertNotIn('private-fake-key', json.dumps(environment_report()))

    def test_cli_planner_regression(self):
        result = self.cli('plan', 'Klinik tadqiqot va DOI')
        self.assertEqual(result.returncode, 0)
        self.assertIn('research', json.loads(result.stdout)['modules'])

    def test_dashboard_version(self):
        from web_dashboard import render
        page = render('test-token', [])
        self.assertIn('v1.0.0', page.decode('utf-8') if isinstance(page, bytes) else page)
