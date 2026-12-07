"""Private, owner-only Telegram interface. No paid model calls."""
import json
import os
import re
import sqlite3
import sys
import tempfile
import uuid
from pathlib import Path
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError, URLError
from ozod_ai import plan
from literature import pubmed_search, crossref_search, verify_doi, ServiceError
from project_memory import ProjectStore
from providers import generate

HELP = ('OZOD AI — educational toolkit. Do not send patient data or secrets.\n'
        '/plan TASK — local workflow plan\n/pubmed QUERY — public metadata (max 5)\n'
        '/crossref QUERY — public metadata (max 5)\n/doi DOI — Crossref lookup\n'
        '/projects — local project list\n/report ID — project report JSON\n'
        '/document FORMAT TASK — export local workflow plan (docx/pdf/pptx/xlsx)\n'
        '/ai PROVIDER MODEL TASK — request-size preview only, no model request\n'
        'Search terms are sent to the selected public service. Metadata is not clinical evidence verification.')

class BotError(Exception):
    pass

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

class Telegram:
    def __init__(self, token):
        if not re.fullmatch(r'[0-9]+:[A-Za-z0-9_-]+', token):
            raise ValueError('Invalid bot token format')
        self._base = 'https://api.telegram.org/bot' + token + '/'

    def call(self, method, fields, document=None):
        if method not in ('getUpdates', 'sendMessage', 'sendDocument'):
            raise ValueError('Unsupported method')
        if document is None:
            body = json.dumps(fields).encode('utf-8')
            content_type = 'application/json'
        else:
            name, data = document
            if method != 'sendDocument' or not re.fullmatch(r'[A-Za-z0-9_.-]+', name) or len(data) > 5_000_000:
                raise ValueError('Invalid document')
            boundary = uuid.uuid4().hex
            body = (f'--{boundary}\r\nContent-Disposition: form-data; name="chat_id"\r\n\r\n{fields["chat_id"]}\r\n'
                    f'--{boundary}\r\nContent-Disposition: form-data; name="document"; filename="{name}"\r\n'
                    'Content-Type: application/octet-stream\r\n\r\n').encode() + data + f'\r\n--{boundary}--\r\n'.encode()
            content_type = 'multipart/form-data; boundary=' + boundary
        req = Request(self._base + method, data=body, headers={'Content-Type': content_type}, method='POST')
        try:
            with build_opener(NoRedirect()).open(req, timeout=40) as response:
                raw = response.read(2_000_001)
            if len(raw) > 2_000_000:
                raise BotError('Oversized response')
            result = json.loads(raw)
            if not isinstance(result, dict) or result.get('ok') is not True or 'result' not in result:
                raise BotError('Telegram rejected request')
            return result['result']
        except HTTPError as exc:
            raise BotError(f'Telegram HTTP {exc.code}; check configuration and retry manually') from None
        except (URLError, OSError, ValueError):
            raise BotError('Telegram network or decoding failure') from None

    def send(self, chat, text):
        # Plain text; UTF-16 conservative bound for Telegram's message limit.
        for i in range(0, len(text), 1900):
            self.call('sendMessage', {'chat_id': chat, 'text': text[i:i+1900]})

    def file(self, chat, name, data):
        self.call('sendDocument', {'chat_id': chat}, document=(name, data))

class Bot:
    def __init__(self, api, owner, db):
        if type(owner) is not int or owner <= 0:
            raise ValueError('Set a positive Telegram owner user ID')
        self.api, self.owner, self.db = api, owner, Path(db)

    def handle(self, update):
        if not isinstance(update, dict):
            return
        message = update.get('message')
        if not isinstance(message, dict):
            return
        chat, sender = message.get('chat'), message.get('from')
        if not isinstance(chat, dict) or not isinstance(sender, dict):
            return
        if (chat.get('type') != 'private' or chat.get('id') != self.owner
                or sender.get('id') != self.owner or sender.get('is_bot') is not False):
            return
        text = message.get('text')
        if not isinstance(text, str) or not text.strip():
            return
        if len(text) > 4000:
            self.api.send(self.owner, 'Input too long (max 4000 characters).')
            return
        parts = text.strip().split(maxsplit=1)
        command = parts[0].lower()
        arg = parts[1].strip() if len(parts)>1 else ''
        try:
            if command in ('/start', '/help'):
                self.api.send(self.owner, HELP); return
            if command == '/plan':
                result = plan(arg)
            elif command in ('/pubmed', '/crossref'):
                result = (pubmed_search if command == '/pubmed' else crossref_search)(arg, 5)
            elif command == '/doi':
                result = verify_doi(arg)
            elif command in ('/projects', '/report'):
                store = ProjectStore(self.db)
                result = store.list_projects() if command == '/projects' else store.report(int(arg))
            elif command == '/ai':
                provider, model, prompt = arg.split(maxsplit=2)
                result = generate(provider, model, prompt, allow_paid=False)
                # No pricing configured in the bot: do not present zero as a price.
                result.pop('estimated_cost_usd', None)
                result.pop('budget_usd', None)
                result['pricing'] = 'Not configured; use the CLI for cost estimates.'
            elif command == '/document':
                kind, task = arg.split(maxsplit=1)
                if kind not in ('docx', 'pdf', 'pptx', 'xlsx'):
                    raise ValueError('Unsupported format')
                from document_engine import export_document
                p = plan(task)
                spec = {'title': 'OZOD AI workflow plan', 'sections': [
                    {'heading': 'Task', 'paragraphs': [p['task']]},
                    {'heading': 'Suggested modules', 'paragraphs': p['modules']},
                    {'heading': 'Steps', 'paragraphs': p['steps']},
                    {'heading': 'Checks', 'paragraphs': p['checks']}]}
                with tempfile.TemporaryDirectory() as temp:
                    path = Path(temp) / ('workflow.'+kind)
                    export_document(spec, path)
                    self.api.file(self.owner, path.name, path.read_bytes())
                return
            else:
                self.api.send(self.owner, 'Unknown command. /help'); return
            data = json.dumps(result, ensure_ascii=False, indent=2)
            if len(data) > 1900:
                self.api.file(self.owner, 'result.json', data.encode('utf-8'))
            else:
                self.api.send(self.owner, data)
        except (ValueError, TypeError, KeyError, AttributeError, OSError, sqlite3.Error, ServiceError):
            self.api.send(self.owner, 'Command failed. Check input, dependencies or service availability. /help')

    def poll_once(self, offset=None):
        fields = {'timeout': 20, 'limit': 20, 'allowed_updates': ['message']}
        if offset is not None:
            fields['offset'] = offset
        updates = self.api.call('getUpdates', fields)
        if not isinstance(updates, list):
            raise BotError('Invalid update list')
        for update in updates:
            if not isinstance(update, dict) or type(update.get('update_id')) is not int:
                raise BotError('Invalid update ID')
            self.handle(update)
            offset = max(offset or 0, update['update_id'] + 1)
        return offset

def main():
    try:
        api = Telegram(os.environ.get('TELEGRAM_BOT_TOKEN', ''))
        owner = int(os.environ.get('OZOD_TELEGRAM_OWNER_ID', ''))
        db = (os.environ.get('OZOD_TELEGRAM_DB') or str(Path.home()/'.ozod-ai'/'projects.sqlite3'))
        bot = Bot(api, owner, db)
        offset = None
        print('OZOD AI private bot running; Ctrl+C to stop.')
        while True:
            offset = bot.poll_once(offset)
    except KeyboardInterrupt:
        return 0
    except (ValueError, BotError):
        print('Bot stopped. Check token, owner ID, network or webhook configuration. No token logged.', file=sys.stderr)
        return 1

if __name__ == '__main__':
    raise SystemExit(main())
