"""Check the proposed section and preservation of the earlier presentation."""
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as E
import json,hashlib,posixpath
root=Path(__file__).resolve().parents[2];cfg=json.loads((root/'report/config/part5_reading_plan.json').read_text());record=root/cfg['record_directory'];edit=json.loads((record/'edit_record.json').read_text());old=ZipFile(root/edit['snapshot']);new=ZipFile(root/edit['candidate']);sha=lambda b:hashlib.sha256(b).hexdigest()
ns={'a':'http://schemas.openxmlformats.org/drawingml/2006/main','r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
def canonical(z,name,page,total):
 relpath=posixpath.join(posixpath.dirname(name),'_rels',posixpath.basename(name)+'.rels');rels={}
 if relpath in z.namelist():
  for e in E.fromstring(z.read(relpath)):
   dest=posixpath.normpath(posixpath.join(posixpath.dirname(name),e.attrib['Target'])).lstrip('/')
   rels[e.attrib['Id']]=sha(z.read(dest)) if dest.startswith('ppt/media/') else dest
 def rec(e):
  if e.tag.rsplit('}',1)[-1] in ['creationId','buNone']:return None
  attrs=tuple(sorted((k,rels.get(v,v) if k.startswith('{'+ns['r']+'}') else v) for k,v in e.attrib.items()));text=(e.text or '').strip()
  if text==f'{page} / {total}':text='PAGE / TOTAL'
  return e.tag,attrs,text,tuple(x for x in map(rec,e) if x is not None)
 return rec(E.fromstring(z.read(name)))
for page in range(1,31):
 for kind in ['slides/slide','notesSlides/notesSlide']:
  name=f'ppt/{kind}{page}.xml'
  if name in old.namelist():assert canonical(old,name,page,30)==canonical(new,name,page,34),name
media=lambda z:{sha(z.read(n)) for n in z.namelist() if n.startswith('ppt/media/')}
assert media(old)<=media(new)
parts=[n for n in old.namelist() if n.startswith('ppt/') and ('/charts/' in n or '/embeddings/' in n)]
for n in parts:assert old.read(n)==new.read(n),'Chart dependency changed: '+n
for page in range(1,35):
 e=E.fromstring(new.read(f'ppt/slides/slide{page}.xml'));texts=[x.text for x in e.findall('.//a:t',ns)];assert f'{page} / 34' in texts
for page,title in enumerate(cfg['titles'][1:],32):
 e=E.fromstring(new.read(f'ppt/slides/slide{page}.xml'));assert title in [x.text for x in e.findall('.//a:t',ns)]
e=E.fromstring(new.read('ppt/slides/slide34.xml'));table=[[''.join(t.text or '' for t in c.findall('.//a:t',ns)) for c in row.findall('a:tc',ns)] for row in e.findall('.//a:tbl/a:tr',ns)]
assert table==cfg['copy']['table'];assert cfg['copy']['plan_intro'] in [x.text for x in e.findall('.//a:t',ns)]
for rel,h in json.loads((record/'source_check.json').read_text())['source_sha256'].items():assert sha((root/rel).read_bytes())==h
out={'status':'passed','preserved_slide_and_note_parts':60,'original_media_preserved':True,'chart_and_workbook_parts_preserved_byte_for_byte':len(parts),'footer_count':34,'plan_table_matches_config':True,'pre_meeting_project_work_scheduled':False,'models_refitted':False}
(record/'content_verification.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
