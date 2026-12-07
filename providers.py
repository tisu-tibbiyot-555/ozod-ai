"""Opt-in text generation adapters; no autonomous tool execution."""
import json
import os
import re
from decimal import Decimal, InvalidOperation
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError, URLError

PROVIDERS = {'openai': 'OPENAI_API_KEY', 'claude': 'ANTHROPIC_API_KEY', 'gemini': 'GEMINI_API_KEY'}

class ProviderError(RuntimeError):
    pass

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def post(url, headers, body):
    if url not in ('https://api.openai.com/v1/responses', 'https://api.anthropic.com/v1/messages') and not re.fullmatch(r'https://generativelanguage\.googleapis\.com/v1beta/models/[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}:generateContent', url):
        raise ProviderError('Unapproved provider endpoint.')
    request = Request(url, data=json.dumps(body).encode('utf-8'),
                      headers={'Content-Type': 'application/json', **headers}, method='POST')
    try:
        with build_opener(NoRedirect()).open(request, timeout=60) as response:
            raw = response.read(4_000_001)
        if len(raw) > 4_000_000:
            raise ProviderError('Provider response too large.')
        return json.loads(raw)
    except HTTPError as exc:
        raise ProviderError(f'Provider HTTP status {exc.code}; no automatic retry.') from None
    except (URLError, OSError, ValueError):
        raise ProviderError('Network or response decoding failure; billing may still occur.') from None


def money(value):
    try:
        result = Decimal(str(value))
        if not result.is_finite() or result < 0 or result > 1_000_000:
            raise ValueError('Invalid pricing or budget.')
        return result
    except (InvalidOperation, TypeError):
        raise ValueError('Invalid pricing or budget.') from None


def cost(input_tokens, output_tokens, input_rate, output_rate):
    return (Decimal(input_tokens)*money(input_rate) + Decimal(output_tokens)*money(output_rate))/1_000_000


def prepare(provider, model, prompt, max_tokens, key=''):
    if provider not in PROVIDERS:
        raise ValueError('Unknown provider.')
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}', model):
        raise ValueError('Use a valid provider model identifier.')
    if not prompt.strip() or len(prompt.encode('utf-8')) > 100_000:
        raise ValueError('Prompt must contain 1 to 100000 UTF-8 bytes.')
    if type(max_tokens) is not int or not 1 <= max_tokens <= 8192:
        raise ValueError('Output token limit must be 1 to 8192.')
    if provider == 'openai':
        return ('https://api.openai.com/v1/responses', {'Authorization': 'Bearer '+key},
                {'model': model, 'input': prompt, 'max_output_tokens': max_tokens, 'store': False})
    if provider == 'claude':
        return ('https://api.anthropic.com/v1/messages', {'x-api-key': key, 'anthropic-version': '2023-06-01'},
                {'model': model, 'max_tokens': max_tokens, 'messages': [{'role':'user','content':prompt}]})
    return (f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent',
            {'x-goog-api-key': key}, {'contents':[{'role':'user','parts':[{'text':prompt}]}],
                                    'generationConfig':{'maxOutputTokens':max_tokens,'candidateCount':1}})


def _count(n):
    return n if type(n) is int and n >= 0 else None


def parse(provider, data):
    if provider == 'openai':
        text = '\n'.join(c['text'] for item in data.get('output', []) if item.get('type') == 'message'
                         for c in item.get('content', []) if c.get('type') == 'output_text' and isinstance(c.get('text'), str))
        u = data.get('usage') or {}; i = _count(u.get('input_tokens')); o = _count(u.get('output_tokens'))
        status = data.get('status', 'unknown')
    elif provider == 'claude':
        text = '\n'.join(c['text'] for c in data.get('content', []) if c.get('type') == 'text' and isinstance(c.get('text'), str))
        u = data.get('usage') or {}; i = _count(u.get('input_tokens')); o = _count(u.get('output_tokens'))
        if i is not None:
            for field in ('cache_creation_input_tokens', 'cache_read_input_tokens'):
                n = _count(u.get(field, 0))
                i = None if n is None else i+n
                if i is None: break
        status = data.get('stop_reason', 'unknown')
    else:
        candidates = data.get('candidates') or []
        candidate = candidates[0] if candidates else {}
        text = '\n'.join(p['text'] for p in candidate.get('content', {}).get('parts', [])
                         if not p.get('thought') and isinstance(p.get('text'), str))
        u = data.get('usageMetadata') or {}; i = _count(u.get('promptTokenCount')); o = _count(u.get('candidatesTokenCount'))
        thought = _count(u.get('thoughtsTokenCount', 0))
        o = None if o is None or thought is None else o+thought
        status = candidate.get('finishReason', 'no_candidate')
    return {'text': text, 'status': status, 'input_tokens': i, 'output_tokens': o}


def generate(provider, model, prompt, max_tokens=512, input_rate='0', output_rate='0',
             budget='0', allow_paid=False, transport=post):
    # Byte count plus overhead is a heuristic, not a provider token count or hard cost bound.
    prepare(provider, model, prompt, max_tokens)
    ir, out, limit = map(money, (input_rate, output_rate, budget))
    estimated_input = len(prompt.encode('utf-8')) + 256
    estimate = cost(estimated_input, max_tokens, ir, out)
    result = {'provider':provider, 'model':model, 'estimated_input_tokens':estimated_input,
              'max_output_tokens_requested':max_tokens, 'estimated_cost_usd':str(estimate),
              'budget_usd':str(limit), 'estimate_is_not_hard_cap':True, 'mode':'dry_run'}
    if type(allow_paid) is not bool:
        raise ValueError('Explicit boolean consent required.')
    if not allow_paid:
        return result
    if ir <= 0 or out <= 0 or limit <= 0:
        raise ValueError('Live requests require positive user-supplied rates and budget.')
    if estimate > limit:
        raise ValueError('Estimated cost exceeds request budget.')
    key = os.environ.get(PROVIDERS[provider], '').strip()
    if not key:
        raise ValueError('Provider API key missing from environment.')
    url, headers, body = prepare(provider, model, prompt, max_tokens, key)
    try:
        response = parse(provider, transport(url, headers, body))
    except (KeyError, TypeError, AttributeError, IndexError):
        raise ProviderError('Unexpected provider response schema; billing may still occur.') from None
    i, o = response['input_tokens'], response['output_tokens']
    actual = cost(i, o, ir, out) if i is not None and o is not None else None
    return {**result, **response, 'mode':'live', 'usage_cost_estimate_usd':str(actual) if actual is not None else None,
            'estimated_budget_exceeded':actual > limit if actual is not None else None}
