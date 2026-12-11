from pathlib import Path
import re, html
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
base=Path(__file__).resolve().parents[1]
outdir=base/'research'/'codex'
md=outdir/'RESEARCH_REVIEW_REPORT.md'
s=md.read_text(encoding='utf-8-sig')
lines=s.splitlines()

# Build editable Word report from the same source.
doc=Document(); sec=doc.sections[0]
sec.top_margin=Inches(.72); sec.bottom_margin=Inches(.72); sec.left_margin=Inches(.78); sec.right_margin=Inches(.78)
styles=doc.styles
for name in ['Normal','Title','Heading 1','Heading 2','Heading 3']:
 st=styles[name]; st.font.name='Times New Roman'; st._element.rPr.rFonts.set(qn('w:eastAsia'),'Times New Roman')
styles['Normal'].font.size=Pt(10.5); styles['Normal'].paragraph_format.space_after=Pt(5); styles['Normal'].paragraph_format.line_spacing=1.05
styles['Title'].font.size=Pt(19); styles['Title'].font.bold=True; styles['Title'].font.color.rgb=RGBColor(31,56,82)
styles['Heading 1'].font.size=Pt(14); styles['Heading 1'].font.bold=True; styles['Heading 1'].font.color.rgb=RGBColor(31,56,82); styles['Heading 1'].paragraph_format.space_before=Pt(12); styles['Heading 1'].paragraph_format.space_after=Pt(5)
styles['Heading 2'].font.size=Pt(12); styles['Heading 2'].font.bold=True; styles['Heading 2'].font.color.rgb=RGBColor(44,74,104); styles['Heading 2'].paragraph_format.space_before=Pt(8); styles['Heading 2'].paragraph_format.space_after=Pt(4)
for b in styles['Title'].element.xpath('./w:pPr/w:pBdr/w:bottom'): b.set(qn('w:val'),'nil')
def shade(c,fill):
 tc=c._tc; pr=tc.get_or_add_tcPr(); sh=pr.find(qn('w:shd'))
 if sh is None: sh=OxmlElement('w:shd'); pr.append(sh)
 sh.set(qn('w:fill'),fill)
def margins(c):
 pr=c._tc.get_or_add_tcPr(); m=OxmlElement('w:tcMar')
 for k,v in [('top','70'),('start','85'),('bottom','70'),('end','85')]:
  el=OxmlElement('w:'+k); el.set(qn('w:w'),v); el.set(qn('w:type'),'dxa'); m.append(el)
 pr.append(m)
def inline(p,t):
 pat=re.compile(r'(\*\*.*?\*\*|`[^`]+`)'); pos=0
 for x in pat.finditer(t):
  if x.start()>pos:p.add_run(t[pos:x.start()])
  tok=x.group()
  if tok.startswith('**'):p.add_run(tok[2:-2]).bold=True
  else:
   r=p.add_run(tok[1:-1]);r.font.name='Courier New';r.font.size=Pt(9)
  pos=x.end()
 if pos<len(t):p.add_run(t[pos:])
def cells(s):return [x.strip() for x in s.strip().strip('|').split('|')]
def sep(s):return all(re.fullmatch(r':?-{3,}:?',x.replace(' ','')) for x in cells(s))
def table(rows):
 if not rows:return
 h=cells(rows[0]); body=[cells(x) for x in rows[1:] if not sep(x)]
 t=doc.add_table(rows=1,cols=len(h));t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.style='Table Grid';t.autofit=True
 trp=t.rows[0]._tr.get_or_add_trPr(); rep=OxmlElement('w:tblHeader');rep.set(qn('w:val'),'true');trp.append(rep)
 for j,x in enumerate(h):
  c=t.rows[0].cells[j];c.text='';shade(c,'1F3852');margins(c);p=c.paragraphs[0];p.paragraph_format.space_after=Pt(0);inline(p,x)
  for r in p.runs:r.bold=True;r.font.color.rgb=RGBColor(255,255,255);r.font.size=Pt(8.2)
 for i,row in enumerate(body):
  row+=['']*max(0,len(h)-len(row))
  for j,x in enumerate(row[:len(h)]):
   c=t.add_row().cells[j];c.text='';margins(c);c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.TOP
   if i%2:shade(c,'F1F4F7')
   p=c.paragraphs[0];p.paragraph_format.space_after=Pt(0);p.paragraph_format.line_spacing=1.0;inline(p,x)
   for r in p.runs:r.font.size=Pt(8.1)
 doc.add_paragraph().paragraph_format.space_after=Pt(1)
foot=sec.footer.paragraphs[0];foot.alignment=WD_ALIGN_PARAGRAPH.LEFT;rr=foot.add_run('Research review report  |  9 December 2026');rr.font.size=Pt(8)
tab=OxmlElement('w:ptab')
for a,v in [('alignment','right'),('relativeTo','margin'),('leader','none')]:tab.set(qn('w:'+a),v)
foot.add_run()._r.append(tab);fld=OxmlElement('w:fldSimple');fld.set(qn('w:instr'),'PAGE');foot._p.append(fld)
i=0
while i<len(lines):
 x=lines[i].rstrip()
 if not x.strip() or x.strip()=='---':i+=1;continue
 if x.startswith('|'):
  rr=[]
  while i<len(lines) and lines[i].strip().startswith('|'):rr.append(lines[i].strip());i+=1
  table(rr);continue
 if x.startswith('# '):p=doc.add_paragraph(style='Title');inline(p,x[2:]);i+=1;continue
 if x.startswith('## '):p=doc.add_paragraph(style='Heading 1');p.paragraph_format.keep_with_next=True;inline(p,x[3:]);i+=1;continue
 if x.startswith('### '):p=doc.add_paragraph(style='Heading 2');p.paragraph_format.keep_with_next=True;inline(p,x[4:]);i+=1;continue
 if x.startswith('> '):p=doc.add_paragraph();p.paragraph_format.left_indent=Inches(.25);p.paragraph_format.right_indent=Inches(.2);inline(p,x[2:]);[setattr(r,'italic',True) for r in p.runs];i+=1;continue
 if re.match(r'^[-*] ',x):p=doc.add_paragraph(style='List Bullet');inline(p,x[2:]);i+=1;continue
 if re.match(r'^\d+\. ',x):p=doc.add_paragraph(style='List Number');inline(p,re.sub(r'^\d+\. ','',x));i+=1;continue
 pp=[x.strip()];i+=1
 while i<len(lines):
  z=lines[i].rstrip()
  if not z.strip() or z.strip()=='---' or z.startswith(('#','|','>')) or re.match(r'^[-*] |^\d+\. ',z):break
  pp.append(z.strip());i+=1
 p=doc.add_paragraph();inline(p,' '.join(pp))
doc.core_properties.title='Research Review Report: Stock-Strategy Research, Results, and Limitations';doc.core_properties.subject='Financial machine-learning research review';doc.core_properties.author='Student research project'
docx=outdir/'RESEARCH_REVIEW_REPORT.docx';doc.save(docx)

# Build browser/PDF companion from same Markdown.
def hinline(t):
 t=html.escape(t);t=re.sub(r'\*\*(.+?)\*\*',r'<strong>\1</strong>',t);return re.sub(r'`([^`]+)`',r'<code>\1</code>',t)
out=['<!doctype html><html><head><meta charset="utf-8"><title>Research Review Report</title><style>@page{size:letter;margin:.72in}body{font-family:Georgia,"Times New Roman",serif;font-size:11pt;line-height:1.38;color:#17212b}h1{font-size:20pt;color:#1f3852;margin:0 0 14pt}h2{font-size:15pt;color:#1f3852;margin:18pt 0 6pt;page-break-after:avoid}h3{font-size:12pt;color:#2c4a68;margin:12pt 0 5pt;page-break-after:avoid}p{margin:0 0 7pt}table{border-collapse:collapse;width:100%;font-size:8.3pt;margin:8pt 0 12pt;page-break-inside:auto}thead{display:table-header-group}tr{page-break-inside:avoid}th{background:#1f3852;color:white;text-align:left}th,td{border:1px solid #c6cdd4;padding:5px;vertical-align:top}tbody tr:nth-child(even){background:#f1f4f7}blockquote{border-left:3px solid #53728f;padding-left:12px;margin:10px 18px;color:#394b5c}li{margin-bottom:4pt}code{font-family:Consolas,monospace;font-size:9pt}</style></head><body>']
i=0
while i<len(lines):
 x=lines[i].strip()
 if not x or x=='---':i+=1;continue
 if x.startswith('|'):
  rr=[]
  while i<len(lines) and lines[i].strip().startswith('|'):rr.append(cells(lines[i].strip()));i+=1
  rr=[r for r in rr if not all(re.fullmatch(r':?-{3,}:?',v.replace(' ','')) for v in r)]
  out.append('<table><thead><tr>'+''.join('<th>'+hinline(v)+'</th>' for v in rr[0])+'</tr></thead><tbody>')
  for row in rr[1:]:out.append('<tr>'+''.join('<td>'+hinline(v)+'</td>' for v in row)+'</tr>')
  out.append('</tbody></table>');continue
 if x.startswith('# '):out.append('<h1>'+hinline(x[2:])+'</h1>');i+=1;continue
 if x.startswith('## '):out.append('<h2>'+hinline(x[3:])+'</h2>');i+=1;continue
 if x.startswith('### '):out.append('<h3>'+hinline(x[4:])+'</h3>');i+=1;continue
 if x.startswith('> '):out.append('<blockquote>'+hinline(x[2:])+'</blockquote>');i+=1;continue
 if x.startswith('- '):out.append('<ul>');
 if x.startswith('- '):
  while i<len(lines) and lines[i].strip().startswith('- '):out.append('<li>'+hinline(lines[i].strip()[2:])+'</li>');i+=1
  out.append('</ul>');continue
 if re.match(r'^\d+\. ',x):
  out.append('<ol>')
  while i<len(lines) and re.match(r'^\d+\. ',lines[i].strip()):out.append('<li>'+hinline(re.sub(r'^\d+\. ','',lines[i].strip()))+'</li>');i+=1
  out.append('</ol>');continue
 pp=[x];i+=1
 while i<len(lines) and lines[i].strip() and lines[i].strip()!='---' and not lines[i].strip().startswith(('#','|','>','- ')) and not re.match(r'^\d+\. ',lines[i].strip()):pp.append(lines[i].strip());i+=1
 out.append('<p>'+hinline(' '.join(pp))+'</p>')
out.append('</body></html>')
(outdir/'RESEARCH_REVIEW_REPORT.html').write_text('\n'.join(out),encoding='utf-8')
print('Built research review report in Markdown, DOCX, and HTML.')
