import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from telegram_bot import Bot, Telegram, BotError

class Fake:
    def __init__(self): self.messages=[]; self.files=[]; self.calls=[]; self.updates=[]
    def send(self, chat, text): self.messages.append((chat,text))
    def file(self, chat, name, data): self.files.append((chat,name,data))
    def call(self, method, fields): self.calls.append((method,fields)); return self.updates

def update(text='/help', user=123, chat=123, kind='private', bot=False, uid=10):
    return {'update_id':uid,'message':{'text':text,'chat':{'id':chat,'type':kind},'from':{'id':user,'is_bot':bot}}}

class TelegramTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.api=Fake(); self.bot=Bot(self.api,123,Path(self.temp.name)/'db.sqlite3')
    def test_help(self):
        self.bot.handle(update()); self.assertIn('/plan',self.api.messages[0][1])
    def test_unauthorized(self):
        self.bot.handle(update(user=124)); self.assertFalse(self.api.messages)
    def test_group(self):
        self.bot.handle(update(kind='group')); self.assertFalse(self.api.messages)
    def test_other_chat(self):
        self.bot.handle(update(chat=124)); self.assertFalse(self.api.messages)
    def test_bot_sender(self):
        self.bot.handle(update(bot=True)); self.assertFalse(self.api.messages)
    def test_invalid_owner(self):
        with self.assertRaises(ValueError): Bot(self.api,0,'db')
    def test_malformed(self):
        self.bot.handle({'message':{'chat':[]}}); self.assertFalse(self.api.messages)
    def test_plan(self):
        self.bot.handle(update('/plan clinical research')); self.assertIn('medical',self.api.messages[0][1])
    def test_search_limit(self):
        with patch('telegram_bot.pubmed_search',return_value={'records':[]}) as search:
            self.bot.handle(update('/pubmed stroke')); search.assert_called_once_with('stroke',5)
    def test_unauthorized_no_search(self):
        with patch('telegram_bot.crossref_search') as search:
            self.bot.handle(update('/crossref stroke',user=124)); search.assert_not_called()
    def test_ai_preview(self):
        with patch('telegram_bot.generate',return_value={'mode':'dry_run'}) as gen:
            self.bot.handle(update('/ai claude model example')); gen.assert_called_once_with('claude','model','example',allow_paid=False)
    def test_preview_has_no_fake_price(self):
        self.bot.handle(update('/ai claude model example')); data=json.loads(self.api.messages[0][1]); self.assertNotIn('estimated_cost_usd',data); self.assertEqual(data['mode'],'dry_run')
    def test_projects(self):
        self.bot.handle(update('/projects')); self.assertEqual(json.loads(self.api.messages[0][1]),[])
    def test_unknown(self):
        self.bot.handle(update('/foo')); self.assertIn('Unknown',self.api.messages[0][1])
    def test_bad_document(self):
        self.bot.handle(update('/document ../secret task')); self.assertFalse(self.api.files); self.assertIn('failed',self.api.messages[0][1])
    def test_document(self):
        self.bot.handle(update('/document docx clinical research')); self.assertEqual(self.api.files[0][1],'workflow.docx'); self.assertTrue(self.api.files[0][2].startswith(b'PK'))
    def test_offset(self):
        self.api.updates=[update(uid=11), update(uid=12,user=124)]; self.assertEqual(self.bot.poll_once(10),13); self.assertEqual(self.api.calls[0][1]['offset'],10)
    def test_bad_updates(self):
        self.api.updates={}; self.assertRaises(BotError,self.bot.poll_once)
    def test_token_validation(self):
        with self.assertRaises(ValueError): Telegram('https://example.com')
    def test_long_input(self):
        self.bot.handle(update('/plan '+'x'*4000)); self.assertIn('too long',self.api.messages[0][1])

if __name__=='__main__': unittest.main()
