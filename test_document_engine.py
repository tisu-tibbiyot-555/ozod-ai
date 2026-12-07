import tempfile
import unittest
import zipfile
from pathlib import Path
from document_engine import validate, read_spec, export_document

SPEC = {'title': 'Ilmiy loyiha', 'sections': [{'heading': 'Maqsad', 'paragraphs': ['O‘zbekcha matn & <test>.', '=1+1']}]}


class ValidationTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(validate(SPEC), SPEC)
    def test_missing(self):
        with self.assertRaises(ValueError): validate({'title': 'x'})
    def test_empty(self):
        with self.assertRaises(ValueError): validate({'title': 'x', 'sections': []})
    def test_control(self):
        with self.assertRaises(ValueError): validate({'title': 'x\x00', 'sections': SPEC['sections']})
    def test_oversized(self):
        with self.assertRaises(ValueError): validate({'title': 'x'*101, 'sections': SPEC['sections']})
    def test_example(self):
        self.assertEqual(len(read_spec(Path(__file__).resolve().parents[1]/'docs/example-document.json')['sections']), 2)
    def test_unknown_extension(self):
        with self.assertRaises(ValueError): export_document(SPEC, 'bad.txt')
    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'file.docx';p.write_bytes(b'keep')
            with self.assertRaises(FileExistsError): export_document(SPEC,p)
            self.assertEqual(p.read_bytes(),b'keep')


class ExportTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
    def test_docx(self):
        from docx import Document
        p=self.root/'a.docx';r=export_document(SPEC,p)
        self.assertEqual(r['paragraphs'],2)
        self.assertIn(SPEC['sections'][0]['paragraphs'][0],[x.text for x in Document(p).paragraphs])
    def test_pdf(self):
        p=self.root/'a.pdf';export_document(SPEC,p)
        self.assertTrue(p.read_bytes().startswith(b'%PDF-'))
        self.assertIn(b'%%EOF',p.read_bytes()[-30:])
    def test_pptx(self):
        from pptx import Presentation
        p=self.root/'a.pptx';export_document(SPEC,p)
        prs=Presentation(p); self.assertEqual(len(prs.slides),2)
        self.assertIn('=1+1',' '.join(sh.text for s in prs.slides for sh in s.shapes if sh.has_text_frame))
    def test_long_pptx(self):
        from pptx import Presentation
        p=self.root/'a.pptx';export_document({'title':'Test','sections':[{'heading':'Text','paragraphs':['word '*600]}]},p)
        self.assertGreater(len(Presentation(p).slides),2)
    def test_xlsx_literal(self):
        from openpyxl import load_workbook
        p=self.root/'a.xlsx';export_document(SPEC,p)
        wb=load_workbook(p);self.addCleanup(wb.close)
        self.assertEqual(wb.active['D3'].value,'=1+1');self.assertEqual(wb.active['D3'].data_type,'s')
    def test_zip_integrity(self):
        for ext in ('docx','pptx','xlsx'):
            p=self.root/('test.'+ext);export_document(SPEC,p)
            with zipfile.ZipFile(p) as z: self.assertIsNone(z.testzip())

if __name__=='__main__': unittest.main()
