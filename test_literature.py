import unittest
from urllib.error import HTTPError
from literature import crossref_search, pubmed_search, verify_doi, ris_export, ServiceError

# Synthetic fixtures, not real publications.
ITEM = {'DOI':'10.1234/example','title':['Fixture title'], 'author':[{'given':'A','family':'Example'}],
        'published':{'date-parts':[[2024,1]]}, 'type':'journal-article'}

class LiteratureTests(unittest.TestCase):
    def test_crossref(self):
        result = crossref_search('query', 2, fetch=lambda u,p: {'message':{'items':[ITEM],'total-results':5}})
        self.assertEqual(result['returned'],1)
        self.assertEqual(result['total_reported'],5)
        self.assertEqual(result['records'][0]['year'],'2024')
    def test_verify(self):
        self.assertEqual(verify_doi('doi:10.1234/example',fetch=lambda u,p:{'message':ITEM})['status'],'crossref_metadata_found')
    def test_mismatch(self):
        with self.assertRaises(ServiceError):
            verify_doi('10.1234/other',fetch=lambda u,p:{'message':ITEM})
    def test_not_found(self):
        def missing(u,p):
            raise HTTPError(u,404,'Missing',{},None)
        self.assertEqual(verify_doi('10.1234/example',fetch=missing)['status'],'not_found_in_crossref')
    def test_rate_limit(self):
        def limited(u,p):
            raise HTTPError(u,429,'Limited',{},None)
        with self.assertRaises(ServiceError):
            verify_doi('10.1234/example',fetch=limited)
    def test_pubmed(self):
        def fetch(u,p):
            if 'esearch' in u:
                return {'esearchresult':{'idlist':['123'],'count':'4'}}
            return {'result':{'123':{'title':'Synthetic fixture','pubdate':'2025 Jan','articleids':[{'idtype':'doi','value':'10.1234/example'}]}}}
        result = pubmed_search('query',fetch=fetch,sleep=lambda s:None)
        self.assertEqual(result['records'][0]['pmid'],'123')
        self.assertEqual(result['records'][0]['doi'],'10.1234/example')
    def test_pubmed_empty(self):
        result=pubmed_search('query',fetch=lambda u,p:{'esearchresult':{'idlist':[],'count':'0'}})
        self.assertEqual(result['returned'],0)
    def test_pubmed_missing_summary(self):
        def fetch(u,p):
            return {'esearchresult':{'idlist':['123'],'count':'1'}} if 'esearch' in u else {'result':{}}
        with self.assertRaises(ServiceError):
            pubmed_search('query',fetch=fetch,sleep=lambda s:None)
    def test_limit(self):
        for limit in (0,101,True):
            with self.assertRaises(ValueError):
                crossref_search('query',limit)
    def test_empty_query(self):
        with self.assertRaises(ValueError):
            pubmed_search(' ')
    def test_ris(self):
        records=crossref_search('query',fetch=lambda u,p:{'message':{'items':[ITEM]}})['records']
        result=ris_export(records)
        self.assertIn('TY  - JOUR',result)
        self.assertIn('DO  - 10.1234/example',result)
        self.assertIn('ER  - ',result)
        self.assertNotIn('JO  - ',result)
    def test_empty_ris(self):
        self.assertEqual(ris_export([]),'')
