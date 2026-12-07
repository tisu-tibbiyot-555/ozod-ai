"""Single-user loopback dashboard; no paid AI calls or public hosting."""
import argparse
import hmac
import json
import secrets
import sqlite3
import tempfile
from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs
from ozod_ai import plan
from research_tools import doi_report, pico
from literature import pubmed_search, crossref_search, verify_doi, ServiceError
from project_memory import ProjectStore, STATUSES, NOTE_KINDS
from document_engine import export_document, FORMATS
from providers import generate, ProviderError

MAX_BODY = 65536
MIMES = {'docx':'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
         'pdf':'application/pdf','pptx':'application/vnd.openxmlformats-officedocument.presentationml.presentation',
         'xlsx':'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'}
CSS = '''*{box-sizing:border-box}body{margin:0;background:#f0f4f8;color:#21364b;font:16px system-ui,sans-serif}header{background:#15354e;color:white;padding:26px max(24px,calc((100% - 1160px)/2))}header h1{margin:0;font-size:30px}header small{color:#dae7f1}header p{margin:8px 0 0;color:#dae7f1}main{max-width:1160px;margin:auto;padding:24px}nav{display:flex;flex-wrap:wrap;gap:10px;margin-bottom:18px}nav a{color:#245e70}section{background:white;border:1px solid #d8e2eb;border-radius:12px;padding:20px;min-width:0}h2{margin:0 0 14px;font-size:20px}h3{font-size:16px;margin:20px 0 8px}p{line-height:1.5}label{display:block;margin:9px 0}textarea,input:not([type=checkbox]),select{font:inherit;width:100%;border:1px solid #aabac7;padding:9px;border-radius:6px;margin-top:4px}textarea{min-height:75px}button{background:#176775;border:0;color:white;border-radius:6px;padding:10px 16px;font:inherit;cursor:pointer;margin-top:8px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,340px),1fr));gap:16px}.notice{background:#fff9e7;border:1px solid #e8d7a4;padding:12px;border-radius:8px}pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:13px;background:#f1f5f9;padding:12px;border-radius:7px}progress{width:100%;accent-color:#176775}small{color:#586b7b}a{color:#145a70}footer{margin:20px 0;color:#586b7b}'''


def field(name, label, multi=False, value='', kind='text'):
    control = (f'<textarea name="{name}" required>{escape(value)}</textarea>' if multi else
               f'<input name="{name}" type="{kind}" value="{escape(value, quote=True)}" required>')
    return f'<label>{escape(label)}{control}</label>'


def select(name, label, options):
    return f'<label>{escape(label)}<select name="{name}">' + ''.join(
        f'<option>{escape(x)}</option>' for x in options) + '</select></label>'


def form(token, action, controls, button):
    return (f'<form method="post" action="/action"><input type="hidden" name="csrf" value="{escape(token, quote=True)}">'
            f'<input type="hidden" name="action" value="{action}">{controls}<button>{escape(button)}</button></form>')


def panel(title, body, ident):
    return f'<section id="{ident}"><h2>{escape(title)}</h2>{body}</section>'


def render(token, projects, result=None, error=None):
    f = lambda a,c,b: form(token,a,c,b)
    online = '<label><input type="checkbox" name="online" value="yes" required> So‘rovni tashqi ilmiy bazaga yuborishga roziman.</label>'
    ids = field('project_id','Loyiha ID',kind='number')
    overview = ''.join(f'<li>{p["id"]}: {escape(p["name"])}</li>' for p in projects) or '<li>Hali loyiha yo‘q.</li>'
    summary = ''
    if isinstance(result, dict) and 'completion_percent' in result:
        pct = result['completion_percent']
        summary = ('<p>Topshiriqlar yo‘q.</p>' if pct is None else
                   f'<p>Bajarilgan: {pct}% — {result["counts"]["DONE"]}/{result["total_tasks"]}</p><progress max="100" value="{pct}"></progress>')
    outcome = ''
    if error:
        outcome = panel('Xatolik', '<p class="notice">'+escape(error)+'</p>', 'result')
    elif result is not None:
        outcome = panel('Natija', summary+'<pre>'+escape(json.dumps(result,ensure_ascii=False,indent=2))+'</pre>', 'result')
    panels = [
        panel('Master Agent — rejalashtirish', f('plan',field('task','Topshiriq',True),'Reja yaratish')+'<small>Qoidaga asoslangan tasnif; mustaqil agentlar ishga tushmaydi.</small>', 'planner'),
        panel('Ilmiy qidiruv',f('search',select('source','Baza',['pubmed','crossref'])+field('query','Kalit so‘zlar')+field('limit','Natijalar soni',value='10',kind='number')+online,'Qidirish'), 'research'),
        panel('DOI nazorati',f('doi',field('values','DOI (har qatorda bittadan)',True),'Formatni tekshirish')+'<h3>Crossref verifikatsiyasi</h3>'+f('verify',field('value','DOI')+online,'Metama’lumotni olish'),'doi'),
        panel('PICO savoli', f('pico',''.join(field(k,l) for k,l in [('population','Populyatsiya'),('intervention','Intervensiya'),('comparator','Taqqoslash'),('outcome','Natija')]),'Shakllantirish'),'pico'),
        panel('Loyihalar', '<ul>'+overview+'</ul>'+f('create',field('name','Loyiha nomi'),'Yaratish')+f('report',ids,'Hisobotni ko‘rish')+'<h3>Topshiriq</h3>'+f('task',ids+field('title','Topshiriq'),'Qo‘shish')+f('status',ids+field('task_id','Topshiriq ID',kind='number')+select('status','Holat',STATUSES),'Yangilash')+f('note',ids+select('kind','Izoh turi',NOTE_KINDS)+field('body','Izoh',True),'Saqlash'),'projects'),
        panel('Hujjat eksporti',f('document',field('title','Hujjat nomi')+field('heading','Bo‘lim')+field('body','Matn',True)+select('format','Format',FORMATS),'Yuklab olish')+'<small>Foydalanuvchi matni asosida; ilmiy mazmun generatsiya qilinmaydi.</small>','documents'),
        panel('AI provayder — dry-run',f('ai',select('provider','Provayder',['claude','openai','gemini'])+field('model','Model identifikatori')+field('prompt','Topshiriq',True)+field('max_tokens','Chiqish tokeni',value='512',kind='number')+field('input_rate','Kirish narxi ($/1 mln)',value='0')+field('output_rate','Chiqish narxi ($/1 mln)',value='0'),'Taxminiy hisob')+'<small>Pulli so‘rov yuborilmaydi; narx kafolatlanmaydi.</small>','ai')]
    return ('<!doctype html><html lang="uz"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>OZOD AI Dashboard</title><link rel="stylesheet" href="/style.css"></head><body>'
            '<header><h1>OZOD AI <small>v1.0.0</small></h1><p>Mahalliy ilmiy tadqiqot va loyiha boshqaruv paneli</p></header><main><p class="notice">Faqat localhost va ishonchli kompyuter uchun. Maxfiy yoki bemorni identifikatsiyalovchi ma’lumotlarni kiritmang. Klinik qaror tizimi emas.</p>'
            '<nav><a href="#planner">Reja</a><a href="#research">Qidiruv</a><a href="#doi">DOI</a><a href="#pico">PICO</a><a href="#projects">Loyihalar</a><a href="#documents">Hujjatlar</a><a href="#ai">AI</a></nav>'+outcome+'<div class="grid">'+''.join(panels)+'</div><footer>Mahalliy prototip · SQLite · tashqi qidiruv faqat rozilik bilan</footer></main></body></html>')


def execute(data, store):
    def get(key, limit=12000):
        value = data.get(key,'').strip()
        if not value or len(value)>limit:
            raise ValueError('Invalid field')
        return value
    def number(key):
        value = int(get(key,20))
        if not 0 < value < 2**63:
            raise ValueError('Invalid ID or count')
        return value
    action = get('action',30)
    if action == 'plan': return plan(get('task'))
    if action == 'doi': return doi_report(get('values').splitlines()[:100])
    if action == 'pico': return pico(*(get(k) for k in ('population','intervention','comparator','outcome')))
    if action in ('search','verify'):
        if data.get('online') != 'yes': raise ValueError('Explicit external lookup consent required')
        if action == 'verify': return verify_doi(get('value',1000))
        source = get('source',20)
        if source not in ('pubmed','crossref'): raise ValueError('Invalid source')
        limit=number('limit')
        if not 1 <= limit <= 20: raise ValueError('Dashboard limit: 1–20')
        return (pubmed_search if source=='pubmed' else crossref_search)(get('query',1000),limit)
    if action == 'create': return store.create_project(get('name',200))
    if action == 'report': return store.report(number('project_id'))
    if action == 'task': return store.add_task(number('project_id'),get('title',4000))
    if action == 'status': return store.set_status(number('project_id'),number('task_id'),get('status',20))
    if action == 'note': return store.add_note(number('project_id'),get('kind',30),get('body'))
    if action == 'ai': return generate(get('provider',20),get('model',128),get('prompt'),number('max_tokens'),get('input_rate',30),get('output_rate',30),allow_paid=False)
    if action == 'document':
        fmt=get('format',8)
        if fmt not in FORMATS: raise ValueError('Invalid format')
        spec={'title':get('title',100),'sections':[{'heading':get('heading',100),'paragraphs':[get('body',5000)]}]}
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/('ozod-document.'+fmt)
            export_document(spec,path)
            return (fmt,path.read_bytes())
    raise ValueError('Unknown action')


class DashboardServer(HTTPServer):
    def __init__(self, port, db):
        super().__init__(('127.0.0.1',port),Handler)
        self.token=secrets.token_urlsafe(32)
        self.store=ProjectStore(db)
        self.host=f'127.0.0.1:{self.server_port}'
    def get_request(self):
        sock,addr=super().get_request()
        sock.settimeout(10)
        return sock,addr


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass  # Do not log queries or submitted information.
    def reply(self,status,body,mime='text/html; charset=utf-8',filename=None):
        if isinstance(body,str): body=body.encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Security-Policy',"default-src 'none'; style-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'")
        if filename: self.send_header('Content-Disposition',f'attachment; filename="{filename}"')
        self.end_headers()
        self.wfile.write(body)
    def trusted(self):
        return self.headers.get_all('Host') == [self.server.host]
    def do_GET(self):
        if not self.trusted(): return self.reply(403,'Forbidden','text/plain')
        if self.path=='/style.css': return self.reply(200,CSS,'text/css; charset=utf-8')
        if self.path!='/': return self.reply(404,'Not found','text/plain')
        self.reply(200,render(self.server.token,self.server.store.list_projects()))
    def do_POST(self):
        if not self.trusted() or self.path!='/action': return self.reply(403,'Forbidden','text/plain')
        if self.headers.get_all('Origin') != ['http://'+self.server.host]: return self.reply(403,'Forbidden origin','text/plain')
        if self.headers.get_all('Transfer-Encoding') is not None or len(self.headers.get_all('Content-Length',[]))!=1:
            return self.reply(400,'Invalid request','text/plain')
        if self.headers.get_content_type()!='application/x-www-form-urlencoded': return self.reply(415,'Unsupported media','text/plain')
        try:
            size=int(self.headers['Content-Length'])
            if not 0<size<=MAX_BODY: return self.reply(413,'Body size invalid','text/plain')
            raw=self.rfile.read(size)
            if len(raw)!=size: raise ValueError('Incomplete request')
            parsed=parse_qs(raw.decode('utf-8'),keep_blank_values=True,max_num_fields=30,errors='strict')
            if any(len(v)!=1 for v in parsed.values()): raise ValueError('Duplicate fields')
            data={k:v[0] for k,v in parsed.items()}
            if not hmac.compare_digest(data.get('csrf','').encode('utf-8'),self.server.token.encode('ascii')):
                return self.reply(403,'Invalid CSRF token','text/plain')
            result=execute(data,self.server.store)
            if isinstance(result,tuple):
                fmt,body=result
                return self.reply(200,body,MIMES[fmt],'ozod-document.'+fmt)
            self.reply(200,render(self.server.token,self.server.store.list_projects(),result=result))
        except (ValueError,TypeError,KeyError,ServiceError,ProviderError,OSError,sqlite3.Error):
            self.reply(400,render(self.server.token,self.server.store.list_projects(),error='So‘rov bajarilmadi. Kiritilgan qiymatlar, ruxsat, kutubxonalar yoki tarmoqni tekshiring.'))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--port',type=int,default=8765)
    p.add_argument('--db',type=Path,default=Path.home()/'.ozod-ai'/'projects.sqlite3')
    a=p.parse_args()
    with DashboardServer(a.port,a.db) as server:
        print('Open http://'+server.host+' — Ctrl+C to stop')
        try: server.serve_forever()
        except KeyboardInterrupt: pass


if __name__=='__main__': main()
