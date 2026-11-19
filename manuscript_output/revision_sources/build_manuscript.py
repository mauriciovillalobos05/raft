"""Clone retained IEEE paragraph/table patterns; preserve unrelated package parts."""
from copy import deepcopy
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph
from docx.shared import Inches

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'manuscript_output'
SOURCE = OUT / 'A01644972_Manuscript_IEEE_Template.docx'
DEST = OUT / 'A01644972_Manuscript_IEEE_Revised_Draft.docx'

def main():
    doc = Document(SOURCE)
    patterns = {key: deepcopy(doc.paragraphs[i]._p) for key,i in
                [('TITLE',0),('AUTHOR',1),('ABSTRACT',3),('KEYWORDS',4),('H1',5),('P',6),('H2',10),('REF',71)]}
    refs = [p.text for p in doc.paragraphs[71:]]
    # Retain existing scholarly entries; new citations describe completed artifacts.
    refs.extend([
        '[14] Raft project, “Randomized baseline and confidence intervals,” benchmarks/revised-results/REPORT.md, CONFIDENCE_INTERVALS.md, raw.csv, handshakes.csv, and manifest.json, Nov. 5, 2026.',
        '[15] Raft project, “Focused PQC scenario results,” benchmarks/scenario-results/REPORT.md; benchmarks/scenarios.py and per-trial JSON, Nov. 4, 2026.',
        '[16] Raft project, “Staged PQC migration and peer link recovery,” benchmarks/migration-results/REPORT.md, manifest.json and per-trial JSON; benchmarks/migration.py and migration_node.py, Nov. 5, 2026.'
    ])
    table_pattern = deepcopy(doc.tables[0]._tbl)
    break_p = next(deepcopy(p._p) for p in doc.paragraphs if p._p.find('w:pPr/w:sectPr',p._p.nsmap) is not None)
    final_section = deepcopy(doc._element.body.sectPr)
    body = doc._element.body
    for node in list(body): body.remove(node)
    body.append(final_section)

    def paragraph(kind, text, keep=False):
        node = deepcopy(patterns[kind])
        for child in list(node):
            if child.tag != qn('w:pPr'): node.remove(child)
        # Clone run properties, then create a single text run.
        r = OxmlElement('w:r')
        src = patterns[kind].find('w:r/w:rPr',node.nsmap)
        if src is not None: r.append(deepcopy(src))
        t = OxmlElement('w:t'); t.text = text; r.append(t); node.append(r)
        if keep:
            pp=node.find(qn('w:pPr')); e=OxmlElement('w:keepNext'); pp.append(e)
        body.insert(len(body)-1,node)
        return Paragraph(node,doc._body)

    def caption(text):
        p=paragraph('P',text,True)
        p.paragraph_format.first_line_indent=Inches(0)
        p.paragraph_format.space_before=Inches(.05)
        p.paragraph_format.space_after=Inches(.04)
        p.alignment=1
        for r in p.runs:r.font.size=__import__('docx').shared.Pt(8)

    def table(headers, rows):
        node=deepcopy(table_pattern)
        for tr in list(node.findall(qn('w:tr'))): node.remove(tr)
        grid=node.find(qn('w:tblGrid'))
        for c in list(grid):grid.remove(c)
        widths=[int(4860/len(headers))]*len(headers)
        for w in widths:
            g=OxmlElement('w:gridCol');g.set(qn('w:w'),str(w));grid.append(g)
        src_rows=table_pattern.findall(qn('w:tr'))
        for idx,values in enumerate([headers]+rows):
            tr=deepcopy(src_rows[0 if idx==0 else 1])
            cells=tr.findall(qn('w:tc'))
            first=deepcopy(cells[0])
            for c in cells:tr.remove(c)
            for value,w in zip(values,widths):
                tc=deepcopy(first)
                tc.find('w:tcPr/w:tcW',tc.nsmap).set(qn('w:w'),str(w))
                p=tc.find(qn('w:p'))
                for child in list(p):
                    if child.tag!=qn('w:pPr'):p.remove(child)
                # prevent splitting the complete small table across columns
                pp=p.find(qn('w:pPr'))
                if idx<len(rows):
                    if pp.find(qn('w:keepNext')) is None:pp.append(OxmlElement('w:keepNext'))
                else:
                    for x in list(pp.findall(qn('w:keepNext'))):pp.remove(x)
                r=OxmlElement('w:r'); rp=deepcopy(first.find('w:p/w:r/w:rPr',first.nsmap))
                for b in list(rp.findall(qn('w:b'))):rp.remove(b)
                if idx==0:rp.append(OxmlElement('w:b'))
                r.append(rp);t=OxmlElement('w:t');t.text=value;r.append(t);p.append(r);tr.append(tc)
            node.append(tr)
        body.insert(len(body)-1,node)

    lines=Path(__file__).with_name('paper.txt').read_text().splitlines()
    i=0
    while i<len(lines):
        kind, payload = lines[i].split('|', 1);i+=1
        if kind=='TABLE':
            title,header=payload.split('|',1);rows=[]
            while i<len(lines) and lines[i].startswith('ROW|'):
                rows.append(lines[i][4:].split(';'));i+=1
            caption(title);table(header.split(';'),rows)
        elif kind=='FIG':
            name,cap=payload.split('|',1)
            p=paragraph('P','',True);p.paragraph_format.first_line_indent=Inches(0);p.alignment=1
            p.add_run().add_picture(str(OUT/'figures'/f'{name}.png'),width=Inches(3.375))
            caption(cap)
            p.paragraph_format.keep_with_next=True
        elif kind=='REFS':
            for ref in refs:
                if ref.startswith('[5] '):
                    p=paragraph('P','')
                    p.paragraph_format.first_line_indent=Inches(0)
                    p.add_run().add_break(__import__('docx').enum.text.WD_BREAK.COLUMN)
                paragraph('REF',ref)
        else:
            p=paragraph(kind,payload)
            if kind=='ABSTRACT':
                for r in p.runs:r.italic=False
            if kind=='AUTHOR':body.insert(len(body)-1,deepcopy(break_p))
    temp=OUT/'revision_sources/working.docx';doc.save(temp)
    with ZipFile(SOURCE) as src,ZipFile(temp) as made,ZipFile(DEST,'w',ZIP_DEFLATED) as out:
        changed={'word/document.xml','word/_rels/document.xml.rels','[Content_Types].xml'}
        for name in src.namelist():out.writestr(name,made.read(name) if name in changed else src.read(name))
        for name in made.namelist():
            if name not in src.namelist():out.writestr(name,made.read(name))
    temp.unlink()
    print(DEST)

if __name__=='__main__':main()
