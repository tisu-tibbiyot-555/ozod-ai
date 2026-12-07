import json
from contextlib import closing
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from project_memory import ProjectStore


class MemoryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'state.sqlite3'
        self.store = ProjectStore(self.path)
        self.pid = self.store.create_project('Tadqiqot')['project_id']

    def task(self, title='Audit'):
        return self.store.add_task(self.pid, title)['task_id']

    def test_persistence(self):
        self.task('Maqola')
        self.assertEqual(ProjectStore(self.path).report(self.pid)['tasks'][0]['title'], 'Maqola')

    def test_empty_percent(self):
        self.assertIsNone(self.store.report(self.pid)['completion_percent'])

    def test_counts(self):
        a, b, c = self.task('A'), self.task('B'), self.task('C')
        self.store.set_status(self.pid, a, 'DONE')
        self.store.set_status(self.pid, b, 'BLOCKED')
        report = self.store.report(self.pid)
        self.assertEqual(report['completion_percent'], 33.33)
        self.assertEqual(report['counts'], {'TODO':1,'IN_PROGRESS':0,'DONE':1,'BLOCKED':1})

    def test_history(self):
        a = self.task()
        self.store.set_status(self.pid, a, 'IN_PROGRESS')
        self.store.set_status(self.pid, a, 'DONE')
        events = self.store.report(self.pid)['history']
        self.assertEqual([e['new_status'] for e in events], ['TODO','IN_PROGRESS','DONE'])
        self.assertEqual(events[-1]['old_status'], 'IN_PROGRESS')

    def test_same_status_no_event(self):
        a = self.task()
        self.assertFalse(self.store.set_status(self.pid, a, 'TODO')['changed'])
        self.assertEqual(len(self.store.report(self.pid)['history']), 1)

    def test_wrong_project(self):
        a = self.task()
        other = self.store.create_project('Other')['project_id']
        with self.assertRaises(ValueError):
            self.store.set_status(other, a, 'DONE')
        self.assertEqual(self.store.report(other)['total_tasks'], 0)

    def test_notes(self):
        for kind in ('DECISIONS','QUALITY_CONTROL','NEXT_ACTION'):
            self.store.add_note(self.pid, kind, 'Test')
        self.assertEqual(len(self.store.report(self.pid)['notes']), 3)
        self.assertEqual(self.store.report(self.pid)['total_tasks'], 0)

    def test_invalid(self):
        with self.assertRaises(ValueError): self.store.add_task(self.pid, ' ')
        with self.assertRaises(ValueError): self.store.add_note(self.pid, 'INVALID', 'x')
        with self.assertRaises(ValueError): self.store.set_status(self.pid, self.task(), 'INVALID')
        with self.assertRaises(ValueError): self.store.report(999)

    def test_duplicate_project(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.store.create_project('Tadqiqot')
        self.assertEqual(len(self.store.list_projects()), 1)

    def test_sql_literal(self):
        title = "'); DROP TABLE projects; --"
        self.task(title)
        self.assertEqual(self.store.report(self.pid)['tasks'][0]['title'], title)

    def test_report_not_verified(self):
        self.assertEqual(self.store.report(self.pid)['verification'], 'user_reported_status_not_independently_verified')

    def test_unsupported_schema(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('PRAGMA user_version=99')
        with self.assertRaises(ValueError): ProjectStore(self.path)

    def test_cli_export_no_overwrite(self):
        dest = Path(self.tmp.name) / 'report.json'
        cmd = [sys.executable, 'cli.py', 'memory', '--db', str(self.path), 'report', str(self.pid), '--export', str(dest)]
        self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
        self.assertEqual(json.loads(dest.read_text())['project']['id'], self.pid)
        original = dest.read_bytes()
        self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
        self.assertEqual(dest.read_bytes(), original)
