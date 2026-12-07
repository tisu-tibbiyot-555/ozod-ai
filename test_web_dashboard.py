import http.client
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.parse import urlencode
from unittest.mock import patch
from web_dashboard import DashboardServer, execute

class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.server=DashboardServer(0,Path(self.temp.name)/'test.sqlite3')
        self.thread=threading.Thread(target=self.server.serve_forever,kwargs={'poll_interval':.01},daemon=True)
        self.thread.start()
    def tearDown(self):
        self.server.shutdown(); self.thread.join(); self.server.server_close(); self.temp.cleanup()
    def req(self,method,path,body=None,headers=None):
        c=http.client.HTTPConnection('127.0.0.1',self.server.server_port,timeout=5)
        try:
            c.request(method,path,body=body,headers=headers or {})
            r=c.getresponse(); return r.status,dict(r.getheaders()),r.read()
        finally: c.close()
    def post(self,fields,**headers):
        h={'Origin':'http://'+self.server.host,'Content-Type':'application/x-www-form-urlencoded'}; h.update(headers)
        return self.req('POST','/action',urlencode({'csrf':self.server.token,**fields}),h)
    def test_home(self):
        status,h,body=self.req('GET','/'); self.assertEqual(status,200); self.assertIn(b'OZOD AI',body); self.assertEqual(h['Cache-Control'],'no-store'); self.assertIn('frame-ancestors',h['Content-Security-Policy'])
    def test_css(self): self.assertEqual(self.req('GET','/style.css')[0],200)
    def test_missing_path(self): self.assertEqual(self.req('GET','/secret')[0],404)
    def test_host_rejected(self): self.assertEqual(self.req('GET','/',headers={'Host':'example.test'})[0],403)
    def test_origin_rejected(self): self.assertEqual(self.post({'action':'plan','task':'clinical'},Origin='http://example.test')[0],403)
    def test_csrf_rejected(self): self.assertEqual(self.post({'action':'create','name':'no','csrf':'wrong'})[0],403); self.assertEqual(self.server.store.list_projects(),[])
    def test_plan(self): self.assertIn(b'"medical"'.replace(b'"',b'&quot;'),self.post({'action':'plan','task':'clinical'})[2])
    def test_xss_escape(self):
        status,_,body=self.post({'action':'create','name':'<script>alert(1)</script>'}); self.assertEqual(status,200); self.assertNotIn(b'<script>',body); self.assertIn(b'&lt;script&gt;',body)
    def test_project_progress(self):
        self.post({'action':'create','name':'Demo'}); self.post({'action':'task','project_id':'1','title':'Review'}); self.post({'action':'status','project_id':'1','task_id':'1','status':'DONE'}); status,_,body=self.post({'action':'report','project_id':'1'}); self.assertEqual(status,200); self.assertIn(b'100.0%',body)
    def test_no_network_without_consent(self):
        with patch('web_dashboard.pubmed_search') as call:
            self.assertEqual(self.post({'action':'search','source':'pubmed','query':'test','limit':'3'})[0],400); call.assert_not_called()
    def test_search_consent(self):
        with patch('web_dashboard.pubmed_search',return_value={'records':[]}) as call:
            self.assertEqual(self.post({'action':'search','source':'pubmed','query':'test','limit':'3','online':'yes'})[0],200); call.assert_called_once_with('test',3)
    def test_bad_limit(self): self.assertEqual(self.post({'action':'search','source':'pubmed','query':'test','limit':'21','online':'yes'})[0],400)
    def test_doi(self): self.assertIn(b'syntax_only',self.post({'action':'doi','values':'10.1234/example'})[2])
    def test_ai_dry_run(self):
        status,_,body=self.post({'action':'ai','provider':'claude','model':'example','prompt':'test','max_tokens':'20','input_rate':'1','output_rate':'2','allow_paid':'true'}); self.assertEqual(status,200); self.assertIn(b'dry_run',body)
    def test_bad_format(self): self.assertEqual(self.post({'action':'document','title':'Test','heading':'Section','body':'Text','format':'../../secret'})[0],400)
    def test_export_docx(self):
        status,h,body=self.post({'action':'document','title':'Test','heading':'Section','body':'Text','format':'docx'}); self.assertEqual(status,200); self.assertEqual(h['Content-Disposition'],'attachment; filename="ozod-document.docx"'); self.assertTrue(body.startswith(b'PK'))
    def test_duplicate_fields(self):
        status,_,_=self.req('POST','/action','action=plan&action=create',{'Origin':'http://'+self.server.host,'Content-Type':'application/x-www-form-urlencoded'}); self.assertEqual(status,400)
    def test_bad_media(self): self.assertEqual(self.post({'action':'plan','task':'test'},**{'Content-Type':'text/plain'})[0],415)
    def test_oversized(self): self.assertEqual(self.post({'action':'plan','task':'x'*66000})[0],413)

if __name__=='__main__': unittest.main()
