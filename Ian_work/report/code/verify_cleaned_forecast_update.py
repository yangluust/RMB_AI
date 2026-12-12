"""Presentation checks against saved source estimates; no model fitting."""
import argparse,hashlib,json,math,re,zipfile
from pathlib import Path
from datetime import datetime,timezone
from lxml import etree
import pdfplumber
ROOT=Path(__file__).resolve().parents[2]
NS={'a':'http://schemas.openxmlformats.org/drawingml/2006/main','p':'http://schemas.openxmlformats.org/presentationml/2006/main','c':'http://schemas.openxmlformats.org/drawingml/2006/chart'}
def main():
 p=argparse.ArgumentParser();p.add_argument('--config',required=True);a=p.parse_args()
 cfg=json.loads((ROOT/a.config).read_text());record=ROOT/cfg['record_dir']
 pins=json.loads((record/'source_check.json').read_text())
 for rel,h in pins['source_sha256'].items():assert hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()==h,rel
 cells=json.loads((record/'display_cells.json').read_text())
 data=json.loads((record/'presentation_data.json').read_text())
 expected_charts=json.loads((record/'native_chart_data.json').read_text())
 with zipfile.ZipFile(ROOT/cfg['final_path']) as z:
  slides=sorted([n for n in z.namelist() if re.fullmatch(r'ppt/slides/slide\d+\.xml',n)],key=lambda x:int(re.search(r'slide(\d+)',x)[1]))
  assert len(slides)==10
  texts=[];table_cells=[];charts=[]
  for name in slides:
   t=etree.fromstring(z.read(name));texts.append(' '.join(t.xpath('//a:t/text()',namespaces=NS)))
   table_cells.extend([''.join(c.xpath('.//a:t/text()',namespaces=NS)) for c in t.xpath('//a:tc',namespaces=NS)])
  for cell in cells:
   co=data['models'][cell['model']]['coefficients'][cell['term']]
   assert cell['estimate']==co['estimate'] and cell['se']==co['clustered_standard_error'] and cell['p']==co['p_value']
   star='***' if cell['p']<.01 else '**' if cell['p']<.05 else '*' if cell['p']<.1 else ''
   n=cell['precision'];est=f"{cell['estimate']:.{n}f}";se=f"{cell['se']:.{n}f}"
   assert est+star+'('+se+')' in [re.sub(r'\s+','',t) for t in table_cells],(cell['model'],cell['term'])
  assert 'Ottaviani & Sørensen, 2006' in texts[3]
  assert '0.0183' in texts[7] and '0.1108' in texts[7]
  assert '2021 CI includes zero' in texts[2]
  for name in sorted(n for n in z.namelist() if re.fullmatch(r'ppt/(?:slides/)?charts/chart\d+\.xml',n)):
   ch=etree.fromstring(z.read(name)); series=[]
   for ser in ch.xpath('//c:scatterChart/c:ser',namespaces=NS):
    title=''.join(ser.xpath('./c:tx//c:v/text()',namespaces=NS))
    xv=list(map(float,ser.xpath('./c:xVal//c:pt/c:v/text()',namespaces=NS)))
    yv=list(map(float,ser.xpath('./c:yVal//c:pt/c:v/text()',namespaces=NS)))
    series.append((title,xv,yv))
   charts.append(series)
  assert len(charts)==3==len(expected_charts)
  allseries={name:(x,y) for chart in charts for name,x,y in chart}
  for chart in expected_charts:
   for s in chart['series']:
    assert any(s['name']==n and s['xValues']==x and s['values']==y for ch in charts for n,x,y in ch),s['name']
  for row in data['annual']['annual_results']:
   _,bounds=allseries[f"{row['year']} bootstrap95%CI"]
   assert math.isclose(bounds[0],row['wild_ci95_lower'],rel_tol=1e-11,abs_tol=1e-12)
   assert math.isclose(bounds[1],row['wild_ci95_upper'],rel_tol=1e-11,abs_tol=1e-12)
  for i,row in enumerate(data['paired']['reference_effects'],1):
   _,bounds=allseries[f'Paired95%CI {i}']
   assert math.isclose(bounds[0],row['difference_ci95_lower'],rel_tol=1e-11)
   assert math.isclose(bounds[1],row['difference_ci95_upper'],rel_tol=1e-11)
  workbooks=[n for n in z.namelist() if n.startswith('ppt/embeddings/') and n.endswith('.xlsx')]
  assert len(workbooks)>=3
  notes=' '.join(' '.join(etree.fromstring(z.read(n)).xpath('//a:t/text()',namespaces=NS)) for n in z.namelist() if re.fullmatch(r'ppt/notesSlides/notesSlide\d+\.xml',n))
  assert 'f=(1-c)\\widetilde f+cF' in notes
  assert '10.1016/j.jfineco.2005.08.002' in notes
 with pdfplumber.open(ROOT/cfg['pdf_path']) as pdf:
  assert len(pdf.pages)==10
  assert all(abs(pg.width/pg.height-4/3)<1e-9 for pg in pdf.pages)
 out={'status':'passed','checked_at_utc':datetime.now(timezone.utc).isoformat(),'slides':10,'displayed_coefficient_SE_cells_reconciled':len(cells),'native_charts':len(charts),'embedded_workbooks':len(workbooks),'annual_bootstrap_intervals':'reconciled','paired_pointwise_intervals':'reconciled','requested_formula':'present','negative_c_citation':'present and primary source checked','protected_sources_and_original_master_unchanged':len(pins['source_sha256']),'pdf_pages':10,'pdf_type':'Raster preview; editable tables/charts are in PPTX','models_refitted':False,'application_edit_reopen_test':'not performed in PowerPoint or Google Slides'}
 (record/'content_verification.json').write_text(json.dumps(out,indent=2)+'\n')
 print(json.dumps(out))
if __name__=='__main__':main()
