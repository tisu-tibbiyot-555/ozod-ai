"""Local SQLite project register. Explicit user updates only; no automatic collection."""
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from datetime import datetime, timezone

STATUSES = ('TODO', 'IN_PROGRESS', 'DONE', 'BLOCKED')
NOTE_KINDS = ('DECISIONS', 'QUALITY_CONTROL', 'NEXT_ACTION')


def clean(value, label, limit=4000):
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > limit:
        raise ValueError(f'Invalid {label}')
    return value.strip()


def now():
    return datetime.now(timezone.utc).isoformat()


class ProjectStore:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            version = db.execute('PRAGMA user_version').fetchone()[0]
            if version not in (0, 1):
                raise ValueError('Unsupported database schema version')
            db.executescript('''
                CREATE TABLE IF NOT EXISTS projects (
                    id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE,
                    created_at TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY, project_id INTEGER NOT NULL REFERENCES projects(id),
                    title TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ('TODO','IN_PROGRESS','DONE','BLOCKED')),
                    updated_at TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS notes (
                    id INTEGER PRIMARY KEY, project_id INTEGER NOT NULL REFERENCES projects(id),
                    kind TEXT NOT NULL CHECK(kind IN ('DECISIONS','QUALITY_CONTROL','NEXT_ACTION')),
                    body TEXT NOT NULL, created_at TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY, project_id INTEGER NOT NULL REFERENCES projects(id),
                    task_id INTEGER REFERENCES tasks(id), action TEXT NOT NULL,
                    old_status TEXT, new_status TEXT, created_at TEXT NOT NULL);
                PRAGMA user_version = 1;
            ''')

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=5)
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA foreign_keys = ON')
        try:
            with db:
                yield db
        finally:
            db.close()

    def create_project(self, name):
        name = clean(name, 'project name', 200)
        with self.connect() as db:
            row = db.execute('INSERT INTO projects(name, created_at) VALUES (?, ?)', (name, now()))
            return {'project_id': row.lastrowid, 'name': name}

    def list_projects(self):
        with self.connect() as db:
            return [dict(r) for r in db.execute('SELECT * FROM projects ORDER BY id')]

    @staticmethod
    def _require_project(db, project_id):
        row = db.execute('SELECT * FROM projects WHERE id=?', (project_id,)).fetchone()
        if row is None:
            raise ValueError('Project not found')
        return row

    def add_task(self, project_id, title):
        title = clean(title, 'task title')
        with self.connect() as db:
            self._require_project(db, project_id)
            stamp = now()
            row = db.execute('INSERT INTO tasks(project_id,title,status,updated_at) VALUES (?,?,?,?)',
                             (project_id, title, 'TODO', stamp))
            task_id = row.lastrowid
            db.execute('INSERT INTO events(project_id,task_id,action,new_status,created_at) VALUES (?,?,?,?,?)',
                       (project_id, task_id, 'task_created', 'TODO', stamp))
            return {'task_id': task_id, 'status': 'TODO'}

    def set_status(self, project_id, task_id, status):
        if status not in STATUSES:
            raise ValueError('Invalid status')
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute('SELECT status FROM tasks WHERE id=? AND project_id=?', (task_id, project_id)).fetchone()
            if row is None:
                raise ValueError('Task not found in project')
            old = row['status']
            if old != status:
                stamp = now()
                db.execute('UPDATE tasks SET status=?, updated_at=? WHERE id=? AND project_id=?',
                           (status, stamp, task_id, project_id))
                db.execute('INSERT INTO events(project_id,task_id,action,old_status,new_status,created_at) VALUES (?,?,?,?,?,?)',
                           (project_id, task_id, 'status_changed', old, status, stamp))
            return {'task_id': task_id, 'status': status, 'changed': old != status}

    def add_note(self, project_id, kind, body):
        if kind not in NOTE_KINDS:
            raise ValueError('Invalid note kind')
        body = clean(body, 'note', 12000)
        with self.connect() as db:
            self._require_project(db, project_id)
            row = db.execute('INSERT INTO notes(project_id,kind,body,created_at) VALUES (?,?,?,?)',
                             (project_id, kind, body, now()))
            return {'note_id': row.lastrowid, 'kind': kind}

    def report(self, project_id):
        with self.connect() as db:
            db.execute('BEGIN')
            project = dict(self._require_project(db, project_id))
            tasks = [dict(r) for r in db.execute('SELECT * FROM tasks WHERE project_id=? ORDER BY id', (project_id,))]
            notes = [dict(r) for r in db.execute('SELECT * FROM notes WHERE project_id=? ORDER BY id', (project_id,))]
            history = [dict(r) for r in db.execute('SELECT * FROM events WHERE project_id=? ORDER BY id', (project_id,))]
        counts = {status: sum(t['status'] == status for t in tasks) for status in STATUSES}
        return {'project': project, 'counts': counts, 'total_tasks': len(tasks),
                'completion_percent': round(100 * counts['DONE'] / len(tasks), 2) if tasks else None,
                'tasks': tasks, 'notes': notes, 'history': history,
                'verification': 'user_reported_status_not_independently_verified'}
