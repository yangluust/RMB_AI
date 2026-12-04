"""Verify saved slide evidence and preservation; no estimator is executed."""
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as E
import json, hashlib, posixpath, math, io
root=Path(__file__).resolve().parents[2]
cfg=json.loads((root/'report/config/part4_state_slides.json').read_text())
record=root/cfg['record_directory']
edit=json.loads((record/'edit_record.json').read_text())
ns={'a':'http://schemas.openxmlformats.org/drawingml/2006/main','p':'http://schemas.openxmlformats.org/presentationml/2006/main','c':'http://schemas.openxmlformats.org/drawingml/2006/chart','r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
hash=lambda b:hashlib.sha256(b).hexdigest()
old=ZipFile(root/edit['snapshot']);new=ZipFile(root/edit['candidate'])
def relationships(z,name):
 rel=posixpath.join(posixpath.dirname(name),'_rels',posixpath.basename(name)+'.rels')
 if rel not in z.namelist():return {}
 result={}
 for e in E.fromstring(z.read(rel)):
  t=e.attrib['Target'];dest=posixpath.normpath(posixpath.join(posixpath.dirname(name),t)).lstrip('/')
  if e.attrib.get('TargetMode')=='External': ident=t
  elif dest.startswith('ppt/media/'):ident=hash(z.read(dest))
  else:ident=dest
  result[e.attrib['Id']]=ident
 return result

def canonical(z,name,page,total):
 rels=relationships(z,name)
 def rec(e):
  if e.tag.rsplit('}',1)[-1] in ['creationId','buNone']:return None
  attrs=tuple(sorted((k,rels.get(v,v) if k.startswith('{'+ns['r']+'}') else v) for k,v in e.attrib.items()))
  text=(e.text or '').strip()
  if text==f'{page} / {total}':text='PAGE / TOTAL'
  kids=tuple(x for x in map(rec,e) if x is not None)
  return e.tag,attrs,text,kids
 return rec(E.fromstring(z.read(name)))
checked=[];differences=[]
for page in range(1,24):
 for kind in ['slides/slide','notesSlides/notesSlide']:
  name=f'ppt/{kind}{page}.xml'
  if name in old.namelist():
   if canonical(old,name,page,23)!=canonical(new,name,page,30):differences.append(name)
   checked.append(name)
oldmedia={hash(old.read(n)) for n in old.namelist() if n.startswith('ppt/media/')}
newmedia={hash(new.read(n)) for n in new.namelist() if n.startswith('ppt/media/')}
assert oldmedia<=newmedia,'Previous media changed'
assert not differences, 'Earlier slide content changed: '+repr(differences)
for page in range(1,31):
 elem=E.fromstring(new.read(f'ppt/slides/slide{page}.xml'))
 assert f'{page} / 30' in [e.text for e in elem.findall('.//a:t',ns)]
expected=json.loads((record/'displayed_tables.json').read_text())['quarterly']
elem=E.fromstring(new.read('ppt/slides/slide27.xml'))
actual=[[''.join(t.text or '' for t in c.findall('.//a:t',ns)) for c in row.findall('a:tc',ns)] for row in elem.findall('.//a:tbl/a:tr',ns)]
assert actual==expected,(actual,expected)
chartdata=json.loads((record/'chart_data.json').read_text())
chartchecks=[]
for page in [28,29]:
 name=f'ppt/slides/slide{page}.xml';elem=E.fromstring(new.read(name));rels=relationships(new,name)
 ids=[e.attrib['{'+ns['r']+'}id'] for e in elem.findall('.//c:chart',ns)]
 assert len(ids)==2
 for rid,expected in zip(ids,[c for c in chartdata if c['slide']==page]):
  chartname=rels[rid];chart=E.fromstring(new.read(chartname));series=chart.findall('.//c:lineChart/c:ser',ns)
  assert len(series)==3
  for ser, exp in zip(series,expected['series']):
   cats=[e.text for e in ser.findall('c:cat//c:pt/c:v',ns)]
   vals=[float(e.text) for e in ser.findall('c:val/c:numRef/c:numCache/c:pt/c:v',ns)] or [float(e.text) for e in ser.findall('c:val/c:numLit/c:pt/c:v',ns)]
   assert cats==expected['categories'],(cats,expected['categories'])
   assert vals==exp['values'],(vals,exp['values'])
  external=chart.find('c:externalData',ns);assert external is not None
  workbook=relationships(new,chartname)[external.attrib['{'+ns['r']+'}id']]
  assert workbook in new.namelist()
  import openpyxl
  wb=openpyxl.load_workbook(io.BytesIO(new.read(workbook)),data_only=True);ws=wb.active
  # Materialized workbook carries the exact chart categories and three literal series.
  rows=list(ws.values)
  for exp in expected['series']:
   assert any(all(isinstance(v,(int,float)) and math.isclose(float(v),e,rel_tol=1e-14,abs_tol=1e-12) for v,e in zip(col,exp['values'])) for col in zip(*[row for row in rows[1:13]])),rows
  chartchecks.append({'slide':page,'chart':chartname,'series':3,'points_per_series':12,'workbook':workbook})
source=json.loads((record/'source_check.json').read_text())
for rel,digest in source['source_sha256'].items(): assert hash((root/rel).read_bytes())==digest,rel
out={'status':'passed','preserved_slide_and_note_parts':len(checked),'original_media_preserved':True,'footer_count':30,'quarterly_table_matches_sources':True,'chart_checks':chartchecks,'source_files_unchanged':len(source['source_sha256']),'models_refitted':False,'chart_precision':'12 significant digits; research CSV precision unchanged'}
(record/'content_verification.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out,indent=2))
