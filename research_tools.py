"""Offline research helpers; no network access or bibliographic verification."""
import re
from urllib.parse import quote, unquote


def normalize_doi(value: str) -> str:
    """Normalize a plausible DOI; syntax alone does not establish registration."""
    if not isinstance(value, str) or len(value) > 4096:
        raise ValueError('Invalid DOI input')
    value = value.strip()
    value = re.sub(r'^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)', '', value, flags=re.I)
    value = unquote(value)
    if not re.fullmatch(r'10\.\d{4,9}/[^\s<>"\x00-\x1f]+', value):
        raise ValueError('Invalid DOI syntax')
    return value


def doi_report(values):
    """Report format and duplicates, never imply a DOI was resolved."""
    seen = set()
    rows = []
    for value in values:
        try:
            doi = normalize_doi(value)
            key = doi.casefold()
            rows.append({'input': value, 'doi': doi, 'duplicate': key in seen,
                         'status': 'syntax_only', 'url': 'https://doi.org/' + quote(doi, safe='/')})
            seen.add(key)
        except ValueError:
            rows.append({'input': value, 'status': 'invalid_syntax'})
    return rows


def pico(population, intervention, comparator, outcome):
    """Create a research question worksheet, without fabricating study details."""
    fields = {'population': population, 'intervention': intervention,
              'comparator': comparator, 'outcome': outcome}
    if any(not isinstance(v, str) or not v.strip() for v in fields.values()):
        raise ValueError('All four PICO fields are required')
    fields = {k: v.strip() for k, v in fields.items()}
    return {'framework': 'PICO', **fields, 'status': 'draft_question',
            'next_steps': ['Define eligibility criteria', 'Choose databases and search terms',
                           'Predefine screening and risk-of-bias methods']}
