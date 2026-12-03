"""Preserve existing chart OOXML, relationships and embedded workbooks byte-for-byte.

Artifact Tool currently drops imported chart workbooks on re-export. This utility
restores only source-owned chart parts, retaining their original formulas and data.
It neither creates workbook snapshots nor estimates or redraws charts.
"""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from xml.etree import ElementTree as E
import argparse, hashlib, json, os
p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--candidate',required=True);p.add_argument('--record',required=True);a=p.parse_args()
source=Path(a.source);candidate=Path(a.candidate)
with ZipFile(source) as z: original={n:z.read(n) for n in z.namelist()}
with ZipFile(candidate) as z: current={n:z.read(n) for n in z.namelist()}
owned=[n for n in original if n.startswith('ppt/') and ('/charts/' in n or '/embeddings/' in n)]
assert owned, 'No existing chart dependencies found'
for n in owned:current[n]=original[n]
ct='http://schemas.openxmlformats.org/package/2006/content-types';oldct=E.fromstring(original['[Content_Types].xml']);newct=E.fromstring(current['[Content_Types].xml'])
keys={(e.tag,e.attrib.get('Extension'),e.attrib.get('PartName')) for e in newct}
for e in oldct:
 part=e.attrib.get('PartName','').lstrip('/')
 if part in owned or e.attrib.get('Extension')=='xlsx':
  key=(e.tag,e.attrib.get('Extension'),e.attrib.get('PartName'))
  if key not in keys:newct.append(e);keys.add(key)
E.register_namespace('',ct);current['[Content_Types].xml']=E.tostring(newct,encoding='utf-8',xml_declaration=True)
with ZipFile(candidate.with_suffix('.preserved.pptx'),'w',ZIP_DEFLATED) as z:
 for n,b in current.items():z.writestr(n,b)
os.replace(candidate.with_suffix('.preserved.pptx'),candidate)
Path(a.record).write_text(json.dumps({'existing_chart_parts_preserved':owned,'sha256':{n:hashlib.sha256(original[n]).hexdigest() for n in owned},'source':str(source),'repair':'restore original embedded chart data and formulas after importer re-export; no new snapshot'},indent=2)+'\n')
print(f'Preserved {len(owned)} existing chart/dependency parts')
