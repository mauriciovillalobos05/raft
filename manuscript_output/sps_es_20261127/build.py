"""Spanish manuscript from retained content; DOCX visual adaptation and SPS TeX source.

The PDF produced through DOCX is a review adaptation, not an official-class
compilation. ieeeconf.cls is deliberately not emulated or substituted.
"""
from pathlib import Path
from copy import deepcopy
from zipfile import ZipFile, ZIP_DEFLATED
import re, hashlib, json
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.section import WD_SECTION_START
from reportlab.pdfgen import canvas
import subprocess, os

HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'A01644972_Manuscript_IEEE_Revised_Draft.docx'
DEST=HERE/'Raft_PQC_Espanol_Adaptacion_SPS.docx'
FIGS=HERE/'latex'/'images'; FIGS.mkdir(exist_ok=True)

def figure():
    pdf=FIGS/'quorum_es.pdf'
    c=canvas.Canvas(str(pdf),pagesize=(251.28,190.8))
    cases=[('3 nodos / q = 2',['X','E','C'],'1 compatible: insuficiente'),
           ('5 nodos / q = 3',['X','E','E','C','C'],'2 compatibles: insuficiente'),
           ('5 nodos / q = 3',['X','E','E','E','C'],'3 compatibles: mayoría')]
    for row,(title,nodes,result) in enumerate(cases):
        y=176-row*56
        c.setFont('Times-Bold',9);c.drawString(3,y,title)
        for i,n in enumerate(nodes):
            x=15+i*29
            c.setFillGray(.2 if n=='E' else 1);c.setStrokeGray(0)
            c.circle(x,y-20,8,fill=1,stroke=1)
            c.setFillGray(1 if n=='E' else 0);c.setFont('Times-Roman',8);c.drawCentredString(x,y-23,n)
        c.setFillGray(0);c.setFont('Times-Roman',8)
        for j,line in enumerate(result.split(': ')):c.drawString(159,y-17-j*10,line)
    c.setFont('Times-Roman',7.6);c.drawString(3,8,'E: estricto compatible   C: clásico   X: líder detenido')
    c.save()
    fc=Path('/private/tmp/raft-sps-20261127/fonts.conf')
    fc.write_text('<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "fonts.dtd"><fontconfig><dir>/System/Library/Fonts</dir><dir>/Library/Fonts</dir><cachedir>/private/tmp/raft-sps-20261127/fontcache</cachedir></fontconfig>')
    subprocess.run(['/Users/mauriciovillalobos/.cache/codex-runtimes/codex-primary-runtime/dependencies/bin/override/pdftoppm','-r','300','-png','-singlefile',str(pdf),str(FIGS/'quorum_es')],check=True,env={**os.environ,'FONTCONFIG_FILE':str(fc)},timeout=30,stderr=subprocess.PIPE)

def read_events():
    lines=(HERE/'paper.txt').read_text().splitlines();events=[];i=0
    while i<len(lines):
        k,v=lines[i].split('|',1);i+=1
        if k=='TABLE':
            title,h=v.split('|',1);headers=h.split(';');rows=[]
            while i<len(lines) and lines[i].startswith('ROW|'):
                row=lines[i][4:].split(';',len(headers)-1)
                assert len(row)==len(headers),(title,row)
                rows.append(row);i+=1
            events.append((k,(title,headers,rows)))
        else: events.append((k,v))
    return events

def build_docx(events):
    doc=Document(BASE)
    patterns={k:deepcopy(doc.paragraphs[i]._p) for k,i in [('TITLE',0),('AUTHOR',1),('ABSTRACT',3),('KEYWORDS',4),('H1',5),('P',6),('REF',82)]}
    patterns['H2']=deepcopy(next(p._p for p in doc.paragraphs if p.style.name=='Heading 2'))
    sect_break=deepcopy(next(p._p for p in doc.paragraphs if p._p.find('w:pPr/w:sectPr',p._p.nsmap) is not None))
    final=deepcopy(doc._element.body.sectPr);body=doc._element.body
    for x in list(body):body.remove(x)
    body.append(final)
    fresh_section=True
    def para(kind,text,keep=False):
        nonlocal fresh_section
        node=deepcopy(patterns.get(kind,patterns['P']))
        for x in list(node):
            if x.tag!=qn('w:pPr'):node.remove(x)
        body.insert(len(body)-1,node);p=Paragraph(node,doc._body)
        pf=p.paragraph_format
        pf.left_indent=Pt(0);pf.right_indent=Pt(0);pf.first_line_indent=Inches(.15)
        pf.space_before=Pt(0);pf.space_after=Pt(0);pf.line_spacing=Pt(11.8)
        pf.keep_with_next=keep;pf.keep_together=False;pf.widow_control=True
        p.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
        r=p.add_run(text);r.font.name='Times New Roman';r.font.size=Pt(10)
        r.font.bold=False;r.font.italic=False;r.font.small_caps=False;r.font.color.rgb=RGBColor(0,0,0)
        r._r.get_or_add_rPr().append(OxmlElement('w:lang'));r._r.rPr[-1].set(qn('w:val'),'es-MX')
        if kind=='TITLE':
            pf.first_line_indent=Pt(0);pf.space_before=Pt(23.76);pf.space_after=Pt(10)
            pf.line_spacing=Pt(22);p.alignment=1;r.font.size=Pt(20);pf.keep_with_next=True
        elif kind=='AUTHOR':
            pf.first_line_indent=Pt(0);pf.space_after=Pt(12);pf.line_spacing=Pt(14)
            p.alignment=1;r.font.size=Pt(12);r.italic=True;pf.keep_with_next=True
        elif kind in ['H1','H2']:
            pf.first_line_indent=Pt(0);pf.space_before=Pt(8 if kind=='H1' else 5)
            pf.space_after=Pt(4 if kind=='H1' else 3);pf.line_spacing=Pt(15 if kind=='H1' else 11.8)
            p.alignment=0;r.bold=True;r.font.size=Pt(14 if kind=='H1' else 10);pf.keep_with_next=True;fresh_section=True
        elif kind in ['ABSTRACT','KEYWORDS']:
            pf.first_line_indent=Pt(0)
            if kind=='KEYWORDS':pf.space_before=Pt(6);pf.space_after=Pt(3);r.italic=True
        elif kind=='REF':
            pf.left_indent=Inches(.16);pf.first_line_indent=Inches(-.16);pf.space_after=Pt(3)
            pf.line_spacing=Pt(9.3);r.font.size=Pt(8);pf.keep_together=True
        elif kind=='CAP':
            pf.first_line_indent=Pt(0);pf.space_before=Pt(5);pf.space_after=Pt(4)
            pf.line_spacing=Pt(9.2);r.font.size=Pt(8);pf.keep_together=True
        elif kind=='EQ':
            pf.first_line_indent=Pt(0);p.alignment=1;pf.space_before=Pt(5);pf.space_after=Pt(5)
        elif fresh_section:
            pf.first_line_indent=Pt(0);fresh_section=False
        return p
    def table(title,headers,rows):
        para('CAP',title,True)
        table=doc.add_table(rows=1,cols=len(headers))
        body.remove(table._tbl);body.insert(len(body)-1,table._tbl)
        table.alignment=WD_TABLE_ALIGNMENT.CENTER;table.autofit=False
        ratios=([.61,.195,.195] if 'Tabla 1.' in title else [.30,.26,.20,.24] if len(headers)==4 else [.10,.61,.29] if 'Tabla 3.' in title else [.45,.19,.36])
        widths=[Inches(3.487*x) for x in ratios]
        for c,w in zip(table.columns,widths):c.width=w
        for idx,vals in enumerate([headers]+rows):
            cells=table.rows[0].cells if idx==0 else table.add_row().cells
            trpr=table.rows[idx]._tr.get_or_add_trPr();trpr.append(OxmlElement('w:cantSplit'))
            if idx==0:trpr.append(OxmlElement('w:tblHeader'))
            for j,(c,val,w) in enumerate(zip(cells,vals,widths)):
                c.width=w;c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
                p=c.paragraphs[0];p.alignment=0 if j==0 or ('Tabla 3.' in title and j==1) else 1
                p.paragraph_format.space_after=Pt(3);p.paragraph_format.space_before=Pt(3)
                p.paragraph_format.line_spacing=Pt(9.1);p.paragraph_format.keep_with_next=idx<len(rows)
                p.paragraph_format.first_line_indent=Pt(0)
                r=p.add_run(val);r.font.name='Times New Roman';r.font.size=Pt(8);r.bold=idx==0
                tcpr=c._tc.get_or_add_tcPr();b=OxmlElement('w:tcBorders')
                for edge in ['top','bottom','left','right']:
                    e=OxmlElement('w:'+edge);e.set(qn('w:val'),'single');e.set(qn('w:sz'),'4');e.set(qn('w:color'),'D9D9D9');b.append(e)
                tcpr.append(b)
                mar=OxmlElement('w:tcMar')
                for edge in ['left','right']:
                    e=OxmlElement('w:'+edge);e.set(qn('w:w'),'55');e.set(qn('w:type'),'dxa');mar.append(e)
                tcpr.append(mar)
                if idx==0:
                    e=OxmlElement('w:shd');e.set(qn('w:fill'),'EAEAEA');tcpr.append(e)
    refs=False
    for k,v in events:
        if k=='TABLE':table(*v)
        elif k=='FIG':
            name,caption=v.split('|',1);p=para('P','',True);p.paragraph_format.first_line_indent=Pt(0);p.alignment=1
            p.paragraph_format.line_spacing=1.0
            p.add_run().add_picture(str(FIGS/f'{name}.png'),width=Inches(3.487));para('CAP',caption)
        elif k=='REF':
            if not refs:para('H1','Referencias');refs=True
            # Allow line wrapping in local artifact paths without changing visible content.
            para('REF',v.replace('/', '/\u200b').replace('_','_\u200b'))
        else:
            if k=='ABSTRACT':para('H2','Resumen')
            para(k,('Palabras clave: ' if k=='KEYWORDS' else '')+v)
            if k=='AUTHOR':body.insert(len(body)-1,deepcopy(sect_break))
    doc.add_section(WD_SECTION_START.CONTINUOUS)
    for i,s in enumerate(doc.sections):
        s.page_width=Inches(8.5);s.page_height=Inches(11)
        s.top_margin=Inches(.65);s.bottom_margin=Inches(1.04);s.left_margin=Inches(.68);s.right_margin=Inches(.68)
        cols=s._sectPr.find(qn('w:cols'));cols.set(qn('w:num'),'1' if i==0 else '2');cols.set(qn('w:space'),'239')
    doc.core_properties.title='Transporte híbrido poscuántico y disponibilidad del quórum en Raft'
    doc.core_properties.author='Mauricio Gael Villalobos Aguayo'
    doc.core_properties.subject='Revisión en español con resultados de tres y cinco nodos'
    tmp=HERE/'working.docx';doc.save(tmp)
    changed={'word/document.xml','word/_rels/document.xml.rels','[Content_Types].xml','docProps/core.xml'}
    with ZipFile(BASE) as src,ZipFile(tmp) as made,ZipFile(DEST,'w',ZIP_DEFLATED) as z:
        for n in src.namelist():z.writestr(n,made.read(n) if n in changed else src.read(n))
        for n in made.namelist():
            if n not in src.namelist():z.writestr(n,made.read(n))
    tmp.unlink()
    return DEST

def esc(s):
    s=s.replace('−','-').replace('–','--').replace('—','---')
    for a,b in [('&',r'\&'),('%',r'\%'),('_',r'\_'),('#',r'\#')]:s=s.replace(a,b)
    s=s.replace('“','``').replace('”',"''")
    for a,b in [('⌊',r'\ensuremath{\lfloor}'),('⌋',r'\ensuremath{\rfloor}'),('≥',r'\ensuremath{\geq}'),('≤',r'\ensuremath{\leq}')]:s=s.replace(a,b)
    return s

def build_tex(events):
    lines=[r'% Requiere la clase oficial IEEE SPS ieeeconf.cls v1.1 (2026/11/02).',
           r'% No sustituir por la clase homónima de otras sociedades IEEE.',
           r'\documentclass{ieeeconf}',r'\usepackage[T1]{fontenc}',r'\usepackage[spanish,es-tabla]{babel}',
           r'\usepackage{booktabs,tabularx,graphicx}',r'\usepackage{amsmath}',
           r'\title{'+esc(events[0][1])+'}',r'\addauthor{'+esc(events[1][1])+'}{}',
           r'\begin{document}',r'\maketitle']
    in_refs=False
    for k,v in events[2:]:
        if k=='ABSTRACT':lines += [r'\begin{abstract}',esc(v),r'\end{abstract}']
        elif k=='KEYWORDS':lines += [r'\noindent\textit{Palabras clave: '+esc(v)+'}', '']
        elif k in ['H1','H2']:
            title=re.sub(r'^\d+(?:\.\d+)?\. ?','',v)
            if k=='H2':title=re.sub(r'^\d+\.\d+\.\s*','',v)
            lines.append(('\\section{' if k=='H1' else '\\subsection{')+esc(title)+'}')
        elif k=='EQ':lines += [r'\begin{equation}',r'q=\left\lfloor N/2\right\rfloor+1,\qquad |M|-f\geq q.',r'\end{equation}']
        elif k=='TABLE':
            cap,heads,rows=v
            spec='@{}X'+('c'*(len(heads)-1))+'@{}'
            if cap.startswith('Tabla 3.'):spec='@{}lXl@{}'
            lines += [r'\begin{table}[t]',r'\caption{'+esc(re.sub(r'^Tabla \d+\.\s*','',cap))+'}',r'\centering',r'\begin{tabularx}{\columnwidth}{'+spec+'}',r'\toprule', ' & '.join(r'\textbf{'+esc(h)+'}' for h in heads)+r' \\',r'\midrule']
            lines += [' & '.join(esc(x) for x in row)+r' \\' for row in rows]
            lines += [r'\bottomrule',r'\end{tabularx}',r'\end{table}']
        elif k=='FIG':
            name,cap=v.split('|',1)
            lines += [r'\begin{figure}[t]',r'\centering',r'\includegraphics[width=\columnwidth]{images/'+name+'.pdf}',r'\caption{'+esc(re.sub(r'^Fig\. \d+\.\s*','',cap))+'}',r'\end{figure}']
        elif k=='REF':
            if not in_refs:lines.append(r'\begin{thebibliography}{10}');in_refs=True
            m=re.match(r'\[(\d+)\] (.*)',v);lines.append(r'\bibitem{r'+m[1]+'} '+esc(m[2]))
        else:
            text=esc(v)
            text=re.sub(r'\[(\d+)\]',lambda m:r'\cite{r'+m[1]+'}',text)
            lines += [text,'']
    lines += [r'\end{thebibliography}',r'\end{document}']
    (HERE/'latex'/'main.tex').write_text('\n'.join(lines)+'\n')

if __name__=='__main__':
    figure();events=read_events();print(build_docx(events));build_tex(events)
