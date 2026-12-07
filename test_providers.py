import unittest
from unittest.mock import patch, Mock
from providers import generate, prepare, parse, ProviderError, NoRedirect

class ProviderTests(unittest.TestCase):
    def test_dry_run_no_network(self):
        t=Mock(); r=generate('openai','model','hello',transport=t)
        self.assertEqual(r['mode'],'dry_run'); t.assert_not_called()
    def test_openai_body(self):
        url,h,b=prepare('openai','model','text',512,'secret')
        self.assertEqual(b['max_output_tokens'],512); self.assertFalse(b['store']); self.assertIn('/responses',url)
    def test_claude_body(self):
        url,h,b=prepare('claude','model','text',512,'secret')
        self.assertEqual(h['x-api-key'],'secret'); self.assertEqual(b['messages'][0]['content'],'text')
    def test_gemini_body(self):
        url,h,b=prepare('gemini','model','text',512,'secret')
        self.assertNotIn('secret',url); self.assertEqual(b['generationConfig']['candidateCount'],1)
    def test_reject_url_model(self):
        with self.assertRaises(ValueError): prepare('gemini','../x','text',512)
    def test_reject_empty(self):
        with self.assertRaises(ValueError): prepare('openai','m','  ',512)
    def test_reject_limit(self):
        with self.assertRaises(ValueError): prepare('openai','m','text',9000)
    def test_reject_nan(self):
        with self.assertRaises(ValueError): generate('openai','m','text',input_rate='NaN')
    def test_budget_blocks(self):
        t=Mock()
        with self.assertRaises(ValueError): generate('openai','m','text',input_rate='100',output_rate='100',budget='0.00001',allow_paid=True,transport=t)
        t.assert_not_called()
    def test_missing_key(self):
        with patch.dict('os.environ',{},clear=True):
            with self.assertRaises(ValueError): generate('openai','m','text',input_rate='1',output_rate='1',budget='1',allow_paid=True)
    def test_zero_rates_block_live(self):
        with self.assertRaises(ValueError): generate('openai','m','text',allow_paid=True)
    def test_openai_parse(self):
        data={'output':[{'type':'message','content':[{'type':'output_text','text':'answer'}]}],'usage':{'input_tokens':5,'output_tokens':6},'status':'completed'}
        self.assertEqual(parse('openai',data)['text'],'answer')
    def test_claude_cache_usage(self):
        data={'content':[{'type':'text','text':'answer'}],'usage':{'input_tokens':5,'output_tokens':6,'cache_read_input_tokens':7}}
        self.assertEqual(parse('claude',data)['input_tokens'],12)
    def test_gemini_thoughts(self):
        data={'candidates':[{'content':{'parts':[{'text':'hidden','thought':True},{'text':'answer'}]}}],'usageMetadata':{'promptTokenCount':5,'candidatesTokenCount':6,'thoughtsTokenCount':7}}
        r=parse('gemini',data); self.assertEqual(r['output_tokens'],13); self.assertEqual(r['text'],'answer')
    def test_missing_usage(self):
        self.assertIsNone(parse('gemini',{})['input_tokens'])
    def test_live_mock(self):
        with patch.dict('os.environ',{'OPENAI_API_KEY':'secret'}):
            t=Mock(return_value={'output':[],'usage':{'input_tokens':100,'output_tokens':100}})
            r=generate('openai','m','text',input_rate='1',output_rate='2',budget='1',allow_paid=True,transport=t)
            self.assertEqual(r['usage_cost_estimate_usd'],'0.0003'); self.assertNotIn('secret',str(r)); t.assert_called_once()
    def test_no_redirect(self):
        self.assertIsNone(NoRedirect().redirect_request(None,None,302,'',{},'https://example.com'))
    def test_malformed_response(self):
        with patch.dict('os.environ',{'OPENAI_API_KEY':'secret'}):
            with self.assertRaises(ProviderError): generate('openai','m','text',input_rate='1',output_rate='2',budget='1',allow_paid=True,transport=lambda *a: [])
