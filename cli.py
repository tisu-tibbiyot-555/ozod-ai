"""OZOD AI command line interface."""
import argparse
import json
import sys
import sqlite3
from pathlib import Path
from urllib.error import HTTPError
from ozod_ai import plan
from release_info import VERSION, environment_report
from project_memory import ProjectStore, STATUSES, NOTE_KINDS
from providers import generate, ProviderError
from research_tools import doi_report, pico
from literature import crossref_search, pubmed_search, verify_doi, ris_export, ServiceError


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--version', action='version', version='OZOD AI ' + VERSION)
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('doctor', help='Check local environment without accessing the network')
    route = sub.add_parser('plan')
    route.add_argument('task')
    doi = sub.add_parser('doi', help='Offline syntax check')
    doi.add_argument('values', nargs='+')
    question = sub.add_parser('pico')
    for field in ('population', 'intervention', 'comparator', 'outcome'):
        question.add_argument('--' + field, required=True)
    verify = sub.add_parser('verify-doi', help='Look up Crossref metadata')
    verify.add_argument('value')
    for name in ('pubmed', 'crossref'):
        search = sub.add_parser(name, help='Search public bibliographic metadata online')
        search.add_argument('query')
        search.add_argument('--limit', type=int, default=10)
        search.add_argument('--ris', type=Path, help='Save RIS export to a new file')
    ai = sub.add_parser('ai', help='Preview or explicitly authorize a paid text request')
    ai.add_argument('provider', choices=['openai', 'claude', 'gemini'])
    ai.add_argument('--model', required=True)
    ai.add_argument('--prompt-file', required=True, type=Path)
    ai.add_argument('--max-tokens', type=int, default=512)
    ai.add_argument('--input-rate', default='0', help='USD per million input tokens')
    ai.add_argument('--output-rate', default='0', help='USD per million output tokens')
    ai.add_argument('--budget', default='0', help='Estimated USD budget for this request')
    ai.add_argument('--allow-paid', action='store_true')
    memory = sub.add_parser('memory', help='Local project state (no network)')
    memory.add_argument('--db', type=Path, default=Path.home() / '.ozod-ai' / 'projects.sqlite3')
    actions = memory.add_subparsers(dest='action', required=True)
    actions.add_parser('list')
    create = actions.add_parser('create')
    create.add_argument('name')
    task = actions.add_parser('task')
    task.add_argument('project_id', type=int)
    task.add_argument('title')
    status = actions.add_parser('status')
    status.add_argument('project_id', type=int)
    status.add_argument('task_id', type=int)
    status.add_argument('status', choices=STATUSES)
    note = actions.add_parser('note')
    note.add_argument('project_id', type=int)
    note.add_argument('kind', choices=NOTE_KINDS)
    note.add_argument('body')
    report = actions.add_parser('report')
    report.add_argument('project_id', type=int)
    report.add_argument('--export', type=Path, help='Write to a new JSON file only')
    document = sub.add_parser('document', help='Export a structured JSON document offline')
    document.add_argument('spec', type=Path)
    document.add_argument('output', type=Path)
    args = parser.parse_args()
    try:
        if args.command == 'doctor':
            result = environment_report()
        elif args.command == 'document':
            from document_engine import read_spec, export_document
            result = export_document(read_spec(args.spec), args.output)
        elif args.command == 'memory':
            store = ProjectStore(args.db)
            if args.action == 'create':
                result = store.create_project(args.name)
            elif args.action == 'list':
                result = store.list_projects()
            elif args.action == 'task':
                result = store.add_task(args.project_id, args.title)
            elif args.action == 'status':
                result = store.set_status(args.project_id, args.task_id, args.status)
            elif args.action == 'note':
                result = store.add_note(args.project_id, args.kind, args.body)
            else:
                result = store.report(args.project_id)
                if args.export:
                    with args.export.open('x', encoding='utf-8') as handle:
                        json.dump(result, handle, ensure_ascii=False, indent=2)
        elif args.command == 'ai':
            with args.prompt_file.open('rb') as handle:
                prompt = handle.read(100001).decode('utf-8')
            result = generate(args.provider, args.model, prompt, args.max_tokens, args.input_rate, args.output_rate, args.budget, args.allow_paid)
        elif args.command == 'plan':
            result = plan(args.task)
        elif args.command == 'doi':
            result = doi_report(args.values)
        elif args.command == 'pico':
            result = pico(args.population, args.intervention, args.comparator, args.outcome)
        elif args.command == 'verify-doi':
            result = verify_doi(args.value)
        else:
            result = (pubmed_search if args.command == 'pubmed' else crossref_search)(args.query, args.limit)
            if args.ris:
                with args.ris.open('x', encoding='utf-8') as handle:
                    handle.write(ris_export(result['records']))
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (ValueError, ServiceError, ProviderError, OSError, KeyError, TypeError, sqlite3.Error) as exc:
        # Avoid printing provider URLs which could contain API keys.
        print(f'Error: {type(exc).__name__}. Check input, provider availability, or output file.', file=sys.stderr)
        if isinstance(exc, HTTPError):
            print(f'HTTP status: {exc.code}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
