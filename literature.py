"""Read-only public bibliographic APIs. No clinical or citation-quality validation."""
import json
import os
import time
from datetime import datetime, timezone
from urllib.parse import urlencode, quote, urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError, URLError
from research_tools import normalize_doi
from functools import wraps

CROSSREF = 'https://api.crossref.org/works'
PUBMED = 'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/'


class ServiceError(RuntimeError):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def get_json(url, params=None):
    parsed = urlsplit(url)
    if (parsed.scheme != 'https' or parsed.netloc not in ('api.crossref.org', 'eutils.ncbi.nlm.nih.gov')
            or parsed.query or parsed.fragment):
        raise ServiceError('Unapproved bibliographic endpoint')
    if params:
        url += '?' + urlencode(params)
    request = Request(url, headers={'User-Agent': 'OZOD-AI/0.9.0', 'Accept': 'application/json'})
    try:
        with build_opener(NoRedirect()).open(request, timeout=15) as response:
            raw = response.read(8_000_001)
            if len(raw) > 8_000_000:
                raise ServiceError('Response exceeds size limit')
            data = json.loads(raw)
            if not isinstance(data, dict) or data.get('error'):
                raise ServiceError('Unexpected or error response from provider')
            return data
    except HTTPError as exc:
        # Strip request URLs, headers, and bodies (may contain contact details/API key).
        code = exc.code
        exc.close()
        raise HTTPError('', code, 'Bibliographic request failed', {}, None) from None
    except (URLError, TimeoutError, OSError, ValueError):
        raise ServiceError('Provider connection or response failed') from None


def safe_response(fn):
    @wraps(fn)
    def guarded(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except HTTPError as exc:
            raise ServiceError(f'Bibliographic HTTP {exc.code}') from None
        except (KeyError, TypeError, AttributeError, IndexError, OverflowError):
            raise ServiceError('Unexpected bibliographic response schema') from None
    return guarded


def validate_search(query, limit):
    if not isinstance(query, str) or not query.strip() or len(query.encode('utf-8')) > 4000:
        raise ValueError('Search query must contain 1 to 4000 UTF-8 bytes')
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError('Limit must be an integer between 1 and 100')


def first(values):
    return values[0] if values else None


def crossref_record(item):
    date = (item.get('published') or item.get('issued') or {}).get('date-parts') or []
    doi = item.get('DOI')
    authors = []
    for author in item.get('author', []):
        name = author.get('name') or ' '.join(filter(None, [author.get('given'), author.get('family')]))
        if name:
            authors.append(name)
    return {'source': 'Crossref', 'title': first(item.get('title')), 'authors': authors,
            'journal': first(item.get('container-title')), 'year': str(date[0][0]) if date and date[0] else None,
            'volume': item.get('volume'), 'issue': item.get('issue'), 'pages': item.get('page'),
            'doi': doi, 'pmid': None, 'url': 'https://doi.org/' + quote(doi, safe='/') if doi else item.get('URL'),
            'type': item.get('type')}


def envelope(source, query, records, total=None):
    return {'source': source, 'query': query, 'retrieved_at': datetime.now(timezone.utc).isoformat(),
            'total_reported': total, 'returned': len(records), 'records': records,
            'limitations': 'Provider metadata only; not peer-review, full-text, retraction or evidence-quality verification.'}


@safe_response
def crossref_search(query, limit=10, *, fetch=get_json):
    validate_search(query, limit)
    params = {'query.bibliographic': query, 'rows': limit}
    if os.getenv('OZOD_CONTACT_EMAIL'):
        params['mailto'] = os.environ['OZOD_CONTACT_EMAIL']
    msg = fetch(CROSSREF, params)['message']
    return envelope('Crossref', query, [crossref_record(i) for i in msg['items']], msg.get('total-results'))


@safe_response
def verify_doi(value, *, fetch=get_json):
    doi = normalize_doi(value)
    try:
        params = {'mailto': os.environ['OZOD_CONTACT_EMAIL']} if os.getenv('OZOD_CONTACT_EMAIL') else None
        item = fetch(CROSSREF + '/' + quote(doi, safe=''), params)['message']
    except HTTPError as exc:
        if exc.code == 404:
            return {'doi': doi, 'status': 'not_found_in_crossref', 'record': None,
                    'note': 'Other DOI registration agencies may hold this DOI.'}
        raise ServiceError(f'Crossref HTTP {exc.code}') from None
    record = crossref_record(item)
    if not record['doi'] or record['doi'].casefold() != doi.casefold():
        raise ServiceError('Returned DOI does not match requested DOI')
    return {'doi': doi, 'status': 'crossref_metadata_found', 'record': record}


@safe_response
def pubmed_search(query, limit=10, *, fetch=get_json, sleep=time.sleep):
    validate_search(query, limit)
    common = {'db': 'pubmed', 'retmode': 'json', 'tool': 'ozod_ai'}
    if os.getenv('OZOD_CONTACT_EMAIL'):
        common['email'] = os.environ['OZOD_CONTACT_EMAIL']
    if os.getenv('NCBI_API_KEY'):
        common['api_key'] = os.environ['NCBI_API_KEY']
    result = fetch(PUBMED + 'esearch.fcgi', {**common, 'term': query, 'retmax': limit})['esearchresult']
    ids = result['idlist']
    if not isinstance(ids, list) or len(ids) > limit or any(not isinstance(i, str) or not i.isascii() or not i.isdecimal() for i in ids):
        raise ServiceError('Invalid PubMed identifier list')
    records = []
    if ids:
        sleep(0.4)
        summaries = fetch(PUBMED + 'esummary.fcgi', {**common, 'id': ','.join(ids)})['result']
        for pmid in ids:
            item = summaries.get(pmid)
            if not item or item.get('error'):
                raise ServiceError(f'Missing PubMed summary for PMID {pmid}')
            doi = next((a['value'] for a in item.get('articleids', []) if a.get('idtype') == 'doi'), None)
            date = item.get('pubdate', '').split()
            records.append({'source': 'PubMed', 'title': item.get('title'),
                            'authors': [a['name'] for a in item.get('authors', []) if a.get('name')],
                            'journal': item.get('fulljournalname') or item.get('source'),
                            'year': date[0] if date and date[0].isdigit() and len(date[0]) == 4 else None,
                            'volume': item.get('volume'), 'issue': item.get('issue'), 'pages': item.get('pages'),
                            'doi': doi, 'pmid': pmid, 'url': f'https://pubmed.ncbi.nlm.nih.gov/{pmid}/',
                            'type': item.get('pubtype')})
    return envelope('PubMed', query, records, int(result['count']))


def ris_export(records):
    """Export RIS records; preserve missing metadata instead of guessing."""
    lines = []
    def add(tag, value):
        if value:
            lines.append(f'{tag}  - ' + ' '.join(str(value).splitlines()))
    for row in records:
        add('TY', 'JOUR' if row.get('type') == 'journal-article' or 'Journal Article' in (row.get('type') or []) else 'GEN')
        add('TI', row.get('title'))
        for author in row.get('authors', []):
            add('AU', author)
        for tag, key in [('JO','journal'),('PY','year'),('VL','volume'),('IS','issue'),('SP','pages'),('DO','doi'),('UR','url')]:
            add(tag, row.get(key))
        lines.extend(['ER  - ', ''])
    return '\n'.join(lines) + ('\n' if lines else '')
