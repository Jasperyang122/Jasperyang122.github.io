"""Check source coverage, links, author marks, fonts and page bounds."""
from pathlib import Path
import argparse
import datetime
import json
import re
import unicodedata

import pdfplumber
from pypdf import PdfReader
from build_pdf import DEFAULT_OUTPUT, DEFAULT_UPDATED, SITE_URL, LEFT, RIGHT, TOP, BOTTOM, PAGE_W, PAGE_H

SOURCE = Path(__file__).with_name('cv.md')
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--pdf', type=Path, default=DEFAULT_OUTPUT)
parser.add_argument('--updated', type=datetime.date.fromisoformat,
                    default=datetime.date.fromisoformat(DEFAULT_UPDATED))
parser.add_argument('--pages', type=int)
args = parser.parse_args()
PDF = args.pdf


def plain(text):
    text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text)
    return text.replace('\\*', '').replace('*', '')


def normalized(text):
    text = unicodedata.normalize('NFKC', plain(text)).replace('–', '-').replace('—', '-')
    return re.sub(r'\s+', '', text)


reader = PdfReader(PDF)
if args.pages is not None:
    assert len(reader.pages) == args.pages, f'Expected {args.pages} pages.'
with pdfplumber.open(PDF) as document:
    texts = [p.extract_text() for p in document.pages]
    all_text = '\n'.join(texts)
    for page in document.pages:
        body_chars = [c for c in page.chars if TOP - 1 < c['top'] < PAGE_H - BOTTOM]
        assert len(body_chars) > 100, f'Page {page.page_number} lacks substantive content.'
        assert min(c['x0'] for c in body_chars) >= LEFT - 0.2
        assert max(c['x1'] for c in body_chars) <= PAGE_W - RIGHT + 0.2
        assert max(c['bottom'] for c in body_chars) < PAGE_H - BOTTOM
        assert abs(page.width - PAGE_W) < 0.01 and abs(page.height - PAGE_H) < 0.01
    assert '\ufffd' not in all_text
    assert 'Germà Bel' not in all_text and 'Barcelona' not in all_text
    assert 'Joint doctoral training' not in all_text
    assert 'Policy Mixes in Time' not in all_text
    assert 'From Promises to Outcomes' not in all_text
    assert normalized('How Do Different Modes of Village Committee Intervention') in normalized(all_text)
    assert normalized('Contiguous Farmland Operations?') in normalized(all_text)
    updated_label = 'Last updated: ' + args.updated.strftime('%B %d, %Y').replace(' 0', ' ')
    assert all(updated_label in page_text for page_text in texts)
    star_count = sum(c['text'] == '*' for p in document.pages for c in p.chars)
    bold_chars = ''.join(c['text'] for p in document.pages for c in p.chars
                         if 'TimesNewRomanPS-BoldMT' in c['fontname'])
    bold_author_count = normalized(bold_chars).count('JielunYang')
    normal = [c for p in document.pages for c in p.chars
              if 'TimesNewRomanPSMT' in c['fontname'] and TOP - 1 < c['top'] < PAGE_H - BOTTOM]
    assert normal and all(round(c['size'], 2) in (10, 10.5, 11.5) for c in normal)
    assert sum(abs(c['size'] - 11.5) < 0.01 for c in normal) > 1000
    assert all('TimesNewRoman' in c['fontname'] for p in document.pages for c in p.chars)
    assert 'Research Interests' in all_text
    assert 'Urban-rural integration and rural economics' in all_text
    assert 'Policy implementation and collective action' not in all_text
    headings = ('Research Interests', 'Education', 'Publications and Manuscripts',
                'Conference Presentations', 'Research Experience', 'Selected Honors',
                'Research Methods and Skills')
    assert [all_text.index(h) for h in headings] == sorted(all_text.index(h) for h in headings)
    assert 'Conference Presentations' not in texts[0] and 'Corresponding author.' in texts[0]
    assert '72474181' in all_text
    assert 'Shaanxi Province' in all_text
    assert 'Participate in the National Natural Science Foundation' not in all_text
    assert 'Collected and organized platform enforcement' not in all_text
    assert 'Undergraduate Innovation' not in all_text
    assert 'Research Assistant, Harbin Institute of Technology' in all_text
    assert 'Research Assistant, Northwest A&F University' in all_text
    assert 'Accepted for in-person presentation; presenting author.' in all_text
    assert 'Accepted for in-person oral presentation.' in all_text
    assert normalized('Research Methods: Econometric analysis, machine learning, spatial analysis, and agent-based modeling') in normalized(all_text)
    assert normalized('Software: Python, Stata, SPSS, ArcGIS, NetLogo, and Excel') in normalized(all_text)
    assert 'MATLAB' not in all_text
    assert 'quantitative policy-text analysis' not in all_text

source = SOURCE.read_text(encoding='utf-8')
assert bold_author_count == source.count('**Jielun Yang**')
assert star_count == source.count(r'\*')
checked = 0
for line in source.splitlines():
    line = line.strip()
    if not line or line.startswith('#'):
        continue
    if line.startswith('- '):
        line = line[2:]
    if re.match(r'^\*\*.+, \d{2}/\d{4}', line):
        clean = plain(line)
        if clean.startswith('Research Assistant, '):
            chunks = clean.rsplit(', ', 2)
        else:
            chunks = clean.rsplit(', ', 1)
    elif re.match(r'^\*\*.+?\*\*, ', line):
        label, detail = line.split('**, ', 1)
        chunks = [plain(label), detail]
    else:
        chunks = [plain(line)]
    for chunk in chunks:
        assert normalized(chunk) in normalized(all_text), chunk
        checked += 1

links = {annotation.get_object().get('/A', {}).get('/URI')
         for page in reader.pages for annotation in page.get('/Annots', [])}
expected = set(re.findall(r'\[[^\]]+\]\(([^)]+)\)', source))
assert expected <= links
assert 'mailto:yjl02122@163.com' in links
assert 'https://orcid.org/0009-0002-2563-597X' in links
assert SITE_URL in links
assert not any(url and 'doi.org' in url for url in links)
assert 'https://web.ub.edu/en/' not in links
assert 'https://www.ub.edu/school-economics/researcher/bel-germa/' not in links
assert 'DOI' not in all_text
assert normalized('[SSCI, JCR Q1]') in normalized(all_text)
assert normalized('[SCIE, JCR Q1]') in normalized(all_text)
assert 'ABS' not in all_text
assert all_text.index('From Digital Rural Development') < all_text.index('Coupling Coordination')
assert 'Under review at Systems' not in all_text
assert 'GPA' not in all_text and 'Selected coursework' not in all_text
assert 'Wong' not in all_text and 'Mathew' not in all_text
print(json.dumps({'pages': len(reader.pages), 'source_checks': checked,
                  'bold_author_names': bold_author_count, 'correspondence_markers': star_count,
                  'distinct_clickable_urls': len(links),
                  'pdf_bytes': PDF.stat().st_size}, indent=2))
