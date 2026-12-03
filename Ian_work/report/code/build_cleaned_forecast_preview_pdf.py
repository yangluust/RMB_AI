"""Create a PDF preview from inspected slide renders; PPTX remains editable."""
import argparse
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader

def main():
 p=argparse.ArgumentParser();p.add_argument('--preview-dir',required=True);p.add_argument('--output',required=True);a=p.parse_args()
 images=[Path(a.preview_dir)/f'slide-{i:02d}.png' for i in range(1,11)]
 assert all(x.is_file() for x in images)
 target=Path(a.output);target.parent.mkdir(parents=True,exist_ok=True)
 if target.exists():raise FileExistsError(target)
 c=canvas.Canvas(str(target),pagesize=(720,540));c.setTitle('Year-Specific Forecast Cleansing');c.setAuthor('Ian Wang')
 for img in images:c.drawImage(ImageReader(str(img)),0,0,width=720,height=540);c.showPage()
 c.save()
if __name__=='__main__':main()
