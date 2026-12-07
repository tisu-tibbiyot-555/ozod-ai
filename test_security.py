import http.client
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.error import HTTPError, URLError
from unittest.mock import patch, Mock
from urllib.parse import urlencode
import literature
import providers
from ozod_ai import plan
from research_tools import normalize_doi
from web_dashboard import DashboardServer


class SecurityTests(unittest.TestCase):
    def test_literature_endpoint_reject(self):
        for url in ('http://api.crossref.org/works', 'https://api.crossref.org.evil.test/works', 'https://user@api.crossref.org/works', 'https://api.crossref.org/works?secret=1'):
            with self.subTest(url=url), patch('literature.build_opener') as opener:
                with self.assertRaises(literature.ServiceError): literature.get_json(url)
                opener.assert_not_called()

    def test_literature_no_redirect(self):
        self.assertIsNone(literature.NoRedirect().redirect_request(None, None, 302, '', {}, 'https://example.org'))

    def test_literature_http_error_redacted(self):
        with patch('literature.build_opener') as opener:
            opener.return_value.open.side_effect = HTTPError('https://example.org/?api_key=SECRET',429,'SECRET',{},None)
            with self.assertRaises(HTTPError) as cm: literature.get_json(literature.CROSSREF)
            self.assertEqual(cm.exception.code,429)
            self.assertNotIn('SECRET', str(cm.exception))
            self.assertFalse(cm.exception.url)

    def test_literature_network_error_redacted(self):
        with patch('literature.build_opener') as opener:
            opener.return_value.open.side_effect = URLError('SECRET')
            with self.assertRaises(literature.ServiceError) as cm: literature.get_json(literature.CROSSREF)
            self.assertNotIn('SECRET', str(cm.exception))
            self.assertTrue(cm.exception.__suppress_context__)

    def test_malformed_metadata(self):
        with self.assertRaises(literature.ServiceError): literature.crossref_search('test', fetch=lambda *a: {'message':None})

    def test_crossref_http_error(self):
        def fail(*args): raise HTTPError('https://example.org/SECRET',429,'SECRET',{},None)
        with self.assertRaises(literature.ServiceError) as cm: literature.crossref_search('test',fetch=fail)
        self.assertNotIn('SECRET', str(cm.exception))

    def test_pubmed_invalid_ids(self):
        with self.assertRaises(literature.ServiceError): literature.pubmed_search('test',fetch=lambda *a: {'esearchresult':{'idlist':['1,2'],'count':'1'}})

    def test_pubmed_too_many_ids(self):
        with self.assertRaises(literature.ServiceError): literature.pubmed_search('test',1,fetch=lambda *a: {'esearchresult':{'idlist':['1','2'],'count':'2'}})

    def test_query_size(self):
        with self.assertRaises(ValueError): literature.crossref_search('a'*4001)

    def test_paid_consent_requires_bool(self):
        t=Mock()
        with self.assertRaises(ValueError): providers.generate('claude','model','test',allow_paid='false',transport=t)
        t.assert_not_called()

    def test_provider_endpoint_reject(self):
        with patch('providers.build_opener') as opener:
            with self.assertRaises(providers.ProviderError): providers.post('https://example.org',{'Authorization':'SECRET'}, {})
            opener.assert_not_called()

    def test_task_size_and_type(self):
        for value in (None, 'x'*100001):
            with self.assertRaises(ValueError): plan(value)

    def test_doi_size_and_type(self):
        for value in (None, '10.1234/'+'x'*4096):
            with self.assertRaises(ValueError): normalize_doi(value)

    def test_duplicate_origin_and_empty_transfer_encoding(self):
        with tempfile.TemporaryDirectory() as tmp:
            with DashboardServer(0, Path(tmp)/'test.sqlite3') as server:
                thread=threading.Thread(target=server.serve_forever, kwargs={'poll_interval':.01}, daemon=True)
                thread.start()
                try:
                    origin='http://'+server.host
                    body=urlencode({'csrf':server.token,'action':'create','name':'Should not exist'})
                    for extras, expected in [([('Origin','https://example.org')],403), ([('Transfer-Encoding','')],400)]:
                        conn=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=5)
                        try:
                            conn.putrequest('POST','/action')
                            conn.putheader('Origin',origin)
                            conn.putheader('Content-Type','application/x-www-form-urlencoded')
                            conn.putheader('Content-Length',str(len(body)))
                            for key,value in extras: conn.putheader(key,value)
                            conn.endheaders(body.encode())
                            response=conn.getresponse()
                            self.assertEqual(response.status,expected)
                            response.read()
                        finally:
                            conn.close()
                    self.assertEqual(server.store.list_projects(),[])
                finally:
                    server.shutdown(); thread.join()
