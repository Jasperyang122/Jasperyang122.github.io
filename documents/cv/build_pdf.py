"""Build the public-facing academic CV from cv.md and the site configuration."""
from pathlib import Path
from xml.sax.saxutils import escape
import argparse
import datetime
import re
import tomllib

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_RIGHT
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate, Frame, HRFlowable, KeepTogether, PageBreak, PageTemplate,
    Paragraph, Spacer, Table, TableStyle,
)

ROOT = Path(__file__).resolve().parents[2]
PAGE_W, PAGE_H = 595.32, 841.92
LEFT, RIGHT, TOP, BOTTOM = 52.0, 52.0, 52.0, 61.0
WIDTH = PAGE_W - LEFT - RIGHT
DEFAULT_UPDATED = '2026-12-11'
DEFAULT_OUTPUT = ROOT / 'public/cv/Jielun-Yang-CV-Website-2026-12-11.pdf'
SITE_URL = 'https://jasperyang122.github.io/'
INK = colors.HexColor('#202932')
HEADING = colors.HexColor('#182E40')
MUTED = colors.HexColor('#465868')
LINE = colors.HexColor('#C4CFD8')
LINK_COLOR = '#24577C'


def make_styles():
    body = ParagraphStyle('Body', fontName='CVTimes', fontSize=11.5, leading=15,
                          alignment=TA_LEFT, spaceAfter=6, textColor=INK,
                          allowWidows=0, allowOrphans=0)
    return {
        'body': body,
        'title': ParagraphStyle('Title', parent=body, fontName='CVTimesBold',
                                fontSize=29, leading=34, textColor=HEADING,
                                spaceAfter=12, keepWithNext=True),
        'contact': ParagraphStyle('Contact', parent=body, fontSize=11.5, leading=16,
                                  spaceAfter=0),
        'section': ParagraphStyle('Section', parent=body, fontName='CVTimesBold',
                                  fontSize=15, leading=19, spaceBefore=17, spaceAfter=3,
                                  textColor=HEADING, keepWithNext=True),
        'subsection': ParagraphStyle('Subsection', parent=body,
                                     fontName='CVTimesBoldItalic',
                                     spaceBefore=9, spaceAfter=4, textColor=HEADING,
                                     keepWithNext=True),
        'entry': ParagraphStyle('Entry', parent=body, spaceAfter=0),
        'date': ParagraphStyle('Date', parent=body, fontSize=10.5,
                               alignment=TA_RIGHT, textColor=MUTED, spaceAfter=0),
        'citation': ParagraphStyle('Citation', parent=body, leftIndent=15,
                                   firstLineIndent=-15, spaceAfter=6),
        'detail': ParagraphStyle('Detail', parent=body, spaceAfter=0),
        'skill': ParagraphStyle('Skill', parent=body, spaceAfter=4),
        'note': ParagraphStyle('Note', parent=body, fontSize=10, leading=13,
                               textColor=MUTED, spaceAfter=0),
    }


TOKEN = re.compile(r'\\\*|\*\*(.+?)\*\*|\*([^*]+)\*|\[([^\]]+)\]\(([^)]+)\)')


def inline(text):
    result, pos = [], 0
    for match in TOKEN.finditer(text):
        result.append(escape(text[pos:match.start()].replace('–', '-').replace('—', '-')))
        if match.group(0) == r'\*':
            result.append('*')
        elif match.group(1) is not None:
            result.append('<b>' + inline(match.group(1)) + '</b>')
        elif match.group(2) is not None:
            result.append('<i>' + inline(match.group(2)) + '</i>')
        else:
            result.append('<link href="' + escape(match.group(4), {'"': '&quot;'})
                          + '" color="' + LINK_COLOR + '"><u>'
                          + inline(match.group(3)) + '</u></link>')
        pos = match.end()
    result.append(escape(text[pos:].replace('–', '-').replace('—', '-')))
    return ''.join(result)


def entry_blocks(text):
    return [part.strip() for part in re.split(r'(?m)^- ', text)[1:]]


def entries(text):
    return [re.sub(r'\s*\n\s*', ' ', part) for part in entry_blocks(text)]


def read_sections(path):
    sections = {}
    for part in re.split(r'(?m)^## ', path.read_text(encoding='utf-8'))[1:]:
        title, content = part.split('\n', 1)
        sections[title.strip()] = content.strip()
    return sections


def build(output, updated, font_dir):
    for name, filename in [
        ('CVTimes', 'times.ttf'), ('CVTimesBold', 'timesbd.ttf'),
        ('CVTimesItalic', 'timesi.ttf'), ('CVTimesBoldItalic', 'timesbi.ttf'),
    ]:
        pdfmetrics.registerFont(TTFont(name, str(font_dir / filename)))
    pdfmetrics.registerFontFamily('CVTimes', normal='CVTimes', bold='CVTimesBold',
                                  italic='CVTimesItalic', boldItalic='CVTimesBoldItalic')
    styles = make_styles()
    sections = read_sections(Path(__file__).with_name('cv.md'))
    config = tomllib.loads((ROOT / 'content/config.toml').read_text(encoding='utf-8'))
    name = config['author']['name']
    email = config['social']['email']
    orcid = re.search(r'\d{4}-\d{4}-\d{4}-[\dX]{4}', config['social']['orcid']).group(0)

    def para(text, style='body'):
        markup = inline(text)
        markup = re.sub(r'(<b>\[(?:SSCI|SCIE), JCR Q1\]</b>)',
                        r'<nobr>\1</nobr>', markup)
        return Paragraph(markup, styles[style])

    def chrome(canvas, doc):
        canvas.saveState()
        canvas.setFillColor(MUTED)
        canvas.setStrokeColor(LINE)
        canvas.setLineWidth(0.5)
        canvas.setFont('CVTimes', 10)
        if doc.page > 1:
            canvas.drawString(LEFT, PAGE_H - 33, name)
            canvas.drawRightString(PAGE_W - RIGHT, PAGE_H - 33, 'Curriculum Vitae')
        canvas.line(LEFT, 48, PAGE_W - RIGHT, 48)
        canvas.drawString(LEFT, 33, str(doc.page))
        canvas.drawRightString(PAGE_W - RIGHT, 33,
                               'Last updated: ' + updated.strftime('%B %d, %Y').replace(' 0', ' '))
        canvas.restoreState()

    output.parent.mkdir(parents=True, exist_ok=True)
    doc = BaseDocTemplate(str(output), pagesize=(PAGE_W, PAGE_H),
                          leftMargin=LEFT, rightMargin=RIGHT,
                          topMargin=TOP, bottomMargin=BOTTOM,
                          title='Jielun Yang Curriculum Vitae', author='Jielun Yang')
    frame = Frame(LEFT, BOTTOM, WIDTH, PAGE_H - TOP - BOTTOM,
                  leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0,
                  id='body')
    doc.addPageTemplates(PageTemplate(id='Academic', frames=[frame], onPage=chrome))
    story = [para(name, 'title')]

    zero_padding = TableStyle([('LEFTPADDING', (0, 0), (-1, -1), 0),
                               ('RIGHTPADDING', (0, 0), (-1, -1), 0),
                               ('TOPPADDING', (0, 0), (-1, -1), 0),
                               ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
                               ('VALIGN', (0, 0), (-1, -1), 'TOP')])
    contact_left = [para('**Ph.D. Student**', 'contact'),
                    para('School of Management, Harbin Institute of Technology', 'contact'),
                    para('Harbin, China', 'contact')]
    contact_right = [para(f'Email: [{email}](mailto:{email})', 'contact'),
                     para(f'ORCID: [{orcid}](https://orcid.org/{orcid})', 'contact'),
                     para(f'Website: [jasperyang122.github.io]({SITE_URL})', 'contact')]
    contact = Table([[contact_left, contact_right]], colWidths=[274, WIDTH - 274])
    contact.setStyle(zero_padding)
    story.append(contact)

    def section(title):
        rule = HRFlowable(width='100%', thickness=0.5, color=LINE, spaceAfter=8)
        rule.keepWithNext = True
        story.extend([para(title, 'section'), rule])

    def dated_entry(title, dates, details, gap=13):
        table = Table([[para(title, 'entry'), para(dates, 'date')]],
                      colWidths=[WIDTH - 105, 105])
        table.setStyle(zero_padding)
        return KeepTogether([table, *[para(item, 'detail') for item in details],
                             Spacer(1, gap)])

    def dated_list(title):
        section(title)
        for item in entry_blocks(sections[title]):
            label, detail = item.split('\n', 1)
            label, dates = re.fullmatch(r'\*\*(.+?)\*\*, (.+)', label).groups()
            story.append(dated_entry(f'**{label}**', dates, [' '.join(detail.split())]))

    section('Research Interests')
    interests = entries(sections['Research Interests'])
    story.append(Paragraph('<br/>'.join(inline(item) for item in interests), styles['body']))

    section('Education')

    for record in re.split(r'(?m)^### ', sections['Education'])[1:]:
        institution, content = record.split('\n', 1)
        degree, dates = re.search(r'\*\*(.+), (\d{2}/\d{4}.+?)\*\*', content).groups()
        story.append(dated_entry(f'**{degree}**', dates,
                                 [institution.strip(), *entries(content)], gap=6))

    section('Publications and Manuscripts')
    for group in re.split(r'(?m)^### ', sections['Publications and Manuscripts'])[1:]:
        title, content = group.split('\n', 1)
        content = content.split(r'\* Corresponding author.')[0]
        story.append(para(title.strip(), 'subsection'))
        for item in entries(content):
            story.append(KeepTogether([para(item, 'citation')]))
    story.append(para(r'\* Corresponding author.', 'note'))

    story.append(PageBreak())
    dated_list('Conference Presentations')

    section('Research Experience')
    records = re.split(r'(?m)^### ', sections['Research Experience'])[1:]
    for record in records:
        institution, content = record.split('\n', 1)
        role, unit, dates = re.search(r'\*\*(Research Assistant), (.+), (\d{2}/\d{4}.+?)\*\*', content).groups()
        story.append(dated_entry(f'**{role}, {institution.strip()}**', dates,
                                 [unit, *entries(content)]))

    dated_list('Selected Honors')

    section('Research Methods and Skills')
    for item in entries(sections['Research Methods and Skills']):
        story.append(para(item, 'skill'))
    doc.build(story)
    print('Created:', output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--updated', default=DEFAULT_UPDATED)
    parser.add_argument('--font-dir', type=Path, default=Path('C:/Windows/Fonts'))
    parser.add_argument('--output', type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    build(args.output, datetime.date.fromisoformat(args.updated), args.font_dir)
