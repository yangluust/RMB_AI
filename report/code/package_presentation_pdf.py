"""Package the source-identified high-resolution slide renders as a PDF view."""
from pathlib import Path
import json,hashlib
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from pypdf import PdfReader
root=Path(__file__).resolve().parents[2];registry=json.loads((root/'report/config/presentation_master.json').read_text());source=root/registry['current_path'];sha=lambda b:hashlib.sha256(b).hexdigest();h=sha(source.read_bytes());record=root/'report/output/presentation_master/pdf_export'/h[:12];meta=json.loads((record/'faithful_render_record.json').read_text());assert h==meta['source_sha256']
output=record/'faithful_export.pdf';c=canvas.Canvas(str(output),pagesize=(900,675),pageCompression=1);c.setTitle('Fixing Deviation and Forecast Revisions');c.setSubject('Complete research presentation; faithful high-resolution slide view')
for i in range(1,meta['slide_count']+1):
 image=record/'slides'/f'slide-{i:02d}.png';assert image.exists()
 c.drawImage(ImageReader(str(image)),0,0,width=900,height=675)
 c.bookmarkPage(f'slide{i}');c.addOutlineEntry(f'{i}. '+registry['slide_order'][i-1],f'slide{i}',level=0,closed=False);c.showPage()
c.save();pdf=PdfReader(str(output));assert len(pdf.pages)==meta['slide_count']==34
assert all(abs(float(p.mediabox.width)-900)<.01 and abs(float(p.mediabox.height)-675)<.01 for p in pdf.pages)
assert sha(source.read_bytes())==h
meta.update(candidate=str(output.relative_to(root)),pdf_sha256=sha(output.read_bytes()),pages=34,dimensions_points=[900,675],searchable_text=False,bookmarks=True,pptx_modified=False,status='pending visual verification');(record/'faithful_export_record.json').write_text(json.dumps(meta,indent=2)+'\n');print(json.dumps({'pdf':str(output),'pages':34,'bytes':output.stat().st_size}))
