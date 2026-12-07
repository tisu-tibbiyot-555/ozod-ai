"""Run from the repository root. No API calls, keys, or persistent demo data."""
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]

def call(*args):
    return json.loads(subprocess.check_output([sys.executable, str(ROOT / 'cli.py'), *args], cwd=ROOT, text=True, encoding='utf-8'))

def main():
    plan = call('plan', 'Klinik tadqiqot va DOI manba')
    pico = call('pico', '--population', 'Adults (synthetic example)', '--intervention', 'Intervention A', '--comparator', 'Comparator B', '--outcome', 'Outcome C')
    with TemporaryDirectory() as directory:
        base = ('memory', '--db', str(Path(directory) / 'demo.sqlite3'))
        project = call(*base, 'create', 'Synthetic demo')['project_id']
        task = call(*base, 'task', str(project), 'Review example metadata')['task_id']
        call(*base, 'status', str(project), str(task), 'DONE')
        report = call(*base, 'report', str(project))
        assert report['total_tasks'] == 1 and report['completion_percent'] == 100.0
    print(json.dumps({'demo_only': True, 'plan': plan, 'pico': pico, 'project_report': report}, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
