"""Offline, user-supplied structured text export; no invented content."""
import io
import json
import textwrap
from pathlib import Path

FORMATS = ('docx', 'pdf', 'pptx', 'xlsx')


def validate(spec):
    def clean(value, limit):
        if not isinstance(value, str) or not value.strip() or len(value) > limit:
            raise ValueError('Invalid or oversized text field')
        if any(ord(c) < 32 and c not in '\n\t\r' or 0xD800 <= ord(c) <= 0xDFFF or ord(c) in (0xFFFE, 0xFFFF) for c in value):
            raise ValueError('Unsupported control character')
        return value.strip()
    if not isinstance(spec, dict) or set(spec) != {'title', 'sections'}:
        raise ValueError('Expected title and sections')
    title = clean(spec['title'], 100)
    sections = spec['sections']
    if not isinstance(sections, list) or not 1 <= len(sections) <= 100:
        raise ValueError('Expected 1–100 sections')
    result = []
    total = len(title)
    for s in sections:
        if not isinstance(s, dict) or set(s) != {'heading', 'paragraphs'}:
            raise ValueError('Expected heading and paragraphs')
        h = clean(s['heading'], 100)
        p = s['paragraphs']
        if not isinstance(p, list) or not 1 <= len(p) <= 100:
            raise ValueError('Expected 1–100 paragraphs per section')
        p = [clean(x, 5000) for x in p]
        total += len(h) + sum(map(len, p))
        if total > 100000:
            raise ValueError('Document exceeds 100,000 characters')
        result.append({'heading': h, 'paragraphs': p})
    return {'title': title, 'sections': result}


def read_spec(path):
    with Path(path).open('rb') as f:
        raw = f.read(2_000_001)
    if len(raw) > 2_000_000:
        raise ValueError('JSON file too large')
    return validate(json.loads(raw.decode('utf-8')))


def _docx(spec, buffer):
    from docx import Document
    from docx.shared import Inches, Pt, RGBColor
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Inches(8.27), Inches(11.69)
    sec.top_margin = sec.bottom_margin = sec.left_margin = sec.right_margin = Inches(0.85)
    normal = doc.styles['Normal']
    normal.font.name, normal.font.size = 'Calibri', Pt(11)
    normal.paragraph_format.space_after = Pt(7)
    normal.paragraph_format.line_spacing = 1.15
    for name in ('Title', 'Heading 1'):
        doc.styles[name].font.color.rgb = RGBColor.from_string('173954')
    doc.add_heading(spec['title'], 0)
    for s in spec['sections']:
        doc.add_heading(s['heading'], 1)
        for p in s['paragraphs']:
            doc.add_paragraph(p)
    doc.save(buffer)


def _pdf(spec, buffer):
    from xml.sax.saxutils import escape
    import reportlab
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import SimpleDocTemplate, Paragraph
    fonts = Path(reportlab.__file__).parent / 'fonts'
    pdfmetrics.registerFont(TTFont('OzodVera', str(fonts / 'Vera.ttf')))
    pdfmetrics.registerFont(TTFont('OzodVeraBold', str(fonts / 'VeraBd.ttf')))
    # Reject unsupported glyphs rather than silently outputting missing characters.
    text = spec['title'] + ''.join(s['heading'] + ''.join(s['paragraphs']) for s in spec['sections'])
    glyphs = pdfmetrics.getFont('OzodVera').face.charToGlyph
    if any(ord(c) not in glyphs for c in text if c not in '\n\t\r'):
        raise ValueError('PDF font does not support all characters; use DOCX or adapt font')
    base = dict(fontName='OzodVera', fontSize=10.5, leading=15, spaceAfter=8, splitLongWords=1)
    body = ParagraphStyle('body', **base)
    heading = ParagraphStyle('heading', parent=body, fontName='OzodVeraBold', fontSize=14, leading=18, textColor=colors.HexColor('#173954'), spaceBefore=12, keepWithNext=True)
    title = ParagraphStyle('title', parent=heading, fontSize=22, leading=28, spaceBefore=0)
    def p(t, style):
        return Paragraph(escape(t).replace('\n', '<br/>'), style)
    flow = [p(spec['title'], title)]
    for s in spec['sections']:
        flow.append(p(s['heading'], heading))
        flow.extend(p(t, body) for t in s['paragraphs'])
    SimpleDocTemplate(buffer, pagesize=A4, leftMargin=52, rightMargin=52, topMargin=52, bottomMargin=52, title=spec['title']).build(flow)


def _pptx(spec, buffer):
    from pptx import Presentation
    from pptx.util import Inches, Pt
    from pptx.dml.color import RGBColor
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    def slide(heading, lines):
        s = prs.slides.add_slide(prs.slide_layouts[6])
        s.background.fill.solid()
        s.background.fill.fore_color.rgb = RGBColor.from_string('F5F7FA')
        for x,y,w,h,text,size,bold,color in [(.7,.5,11.9,1.5,heading,27,True,'173954'),(.8,2.1,11.7,4.8,'\n'.join(lines),19,False,'263746')]:
            tf = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)).text_frame
            tf.word_wrap = True
            for i, line in enumerate(text.split('\n')):
                p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
                p.text = line
                p.font.name, p.font.size, p.font.bold = 'Calibri', Pt(size), bold
                p.font.color.rgb = RGBColor.from_string(color)
                p.space_after = Pt(3)
                p.line_spacing = 1.0
    slide(spec['title'], [])
    for s in spec['sections']:
        lines = []
        for p in s['paragraphs']:
            for line in p.splitlines() or ['']:
                lines.extend(textwrap.wrap(line, width=68, break_long_words=True) or [''])
            lines.append('')
        pages = [lines[i:i+10] for i in range(0, len(lines), 10)]
        for i, page in enumerate(pages, 1):
            label = s['heading'] + (f' ({i}/{len(pages)})' if len(pages)>1 else '')
            slide(label, page)
    prs.save(buffer)


def _xlsx(spec, buffer):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    wb = Workbook()
    ws = wb.active
    ws.title = 'Content'
    ws.append(['Document title', 'Section', 'Paragraph', 'Content'])
    for s in spec['sections']:
        for i, p in enumerate(s['paragraphs'], 1):
            ws.append([spec['title'], s['heading'], i, p])
            # Force literal text, including user content starting with '='.
            for j in (1, 2, 4):
                ws.cell(ws.max_row, j).data_type = 's'
    for c in ws[1]:
        c.font = Font(bold=True, color='FFFFFF')
        c.fill = PatternFill('solid', fgColor='173954')
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(vertical='top', wrap_text=True)
        ws.row_dimensions[row[0].row].height = min(409, max(32, 15 * sum(max(1, (len(l)+79)//80) for l in row[3].value.splitlines())))
    for col,w in [('A',30),('B',30),('C',12),('D',85)]:
        ws.column_dimensions[col].width = w
    ws.freeze_panes = 'A2'
    ws.auto_filter.ref = ws.dimensions
    wb.save(buffer)


def export_document(spec, output):
    spec = validate(spec)
    path = Path(output)
    kind = path.suffix.lower().lstrip('.')
    if kind not in FORMATS:
        raise ValueError('Unsupported output extension')
    if path.exists():
        raise FileExistsError('Output already exists')
    buffer = io.BytesIO()
    try:
        {'docx': _docx, 'pdf': _pdf, 'pptx': _pptx, 'xlsx': _xlsx}[kind](spec, buffer)
    except ImportError as exc:
        raise ValueError('Install requirements-documents.txt for document export') from exc
    with path.open('xb') as f:
        f.write(buffer.getvalue())
    return {'format': kind, 'sections': len(spec['sections']), 'paragraphs': sum(len(s['paragraphs']) for s in spec['sections']), 'output': str(path), 'bytes': len(buffer.getvalue())}
