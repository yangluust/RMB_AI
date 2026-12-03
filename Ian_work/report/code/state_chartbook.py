"""Assemble verified saved vector state plots and a readable HTML gallery. No estimation."""
from pathlib import Path
from io import BytesIO
import argparse
import hashlib
import html
import json
import importlib.metadata
import platform
import sys
from urllib.parse import quote

from pypdf import PdfReader, PdfWriter, Transformation
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4

ROOT=Path(__file__).resolve().parents[2]


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--config',type=Path,required=True)
    args=parser.parse_args();config=json.loads(args.config.read_text());base=ROOT/config['module_root'];out=base/'output'
    metadata=json.loads((out/'results.json').read_text());label=config['indicator_label']
    assert json.loads((out/'independent_validation.json').read_text())['passed']
    pages=[('Revision Frequency','revision_frequency','Revision Frequency'),('Revision Size','revision_size','Absolute Revision Size'),
           ('Consensus Alignment','consensus_upward_effect','Consensus Alignment: Upward'),('Consensus Alignment','consensus_downward_effect','Consensus Alignment: Downward'),
           ('Forecast Accuracy','forecast_accuracy','Forecast Accuracy (RMSE)'),('Forecast Disagreement','forecast_disagreement','Forecast Disagreement')]
    writer=PdfWriter();source_records=[]
    gallery=['<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
             '<title>'+label+' state 图表</title><style>body{max-width:1100px;margin:36px auto;padding:0 20px;color:#243345;font:17px/1.65 system-ui}h1,h2{color:#17365d}img{width:100%;height:auto}section{border-top:1px solid #d8dee7;margin-top:36px;padding-top:16px}.note{background:#edf3f8;padding:16px 20px;border-radius:8px}a{color:#246493}table{border-collapse:collapse}td,th{padding:8px 18px;border-bottom:1px solid #ddd}</style>',
             f'<h1>{label} state：预测行为图表</h1>',
             '<p class="note">每组上图按季度、下图按期限与 state。Low / Mid / High 是指标有符号数值的最低25% / 中间50% / 最高25%，不表示波动强弱。<br>只使用截至昨天的完整20个定盘交易日；缺失窗口不补零。新图与原波动率图的样本可能不同。</p>',
             '<p>'+('FD 输入：插值＋样本内 warm-up 残差填补＋28观测短段填补。部分构造使用事后信息，不能解释为机构当时已知的实时政策冲击。' if config['indicator']=='fd20' else 'Trend20 = log(P[t-1]) - log(P[t-21])。USD/CNY为每美元对应的人民币数；正值表示人民币净贬值。')+'</p>',
             '<p><a href="pdf/state_chartbook.pdf">下载六页 PDF 图集</a> · <a href="state_daily.csv">每日 state 指标</a> · <a href="codebook.csv">数据字典</a></p>',
             '<table><tr><th>模块</th><th>实际估计行数</th><th>日期数</th></tr>']
    gallery.extend(f'<tr><td>{html.escape(m)}</td><td>{v["rows"]:,}</td><td>{v["dates"]:,}</td></tr>' for m,v in metadata['modules'].items());gallery.append('</table>')
    for number,(module,stem,title) in enumerate(pages,1):
        buf=BytesIO();c=canvas.Canvas(buf,pagesize=A4);w,h=A4
        c.setFont('Helvetica-Bold',15);c.setFillColorRGB(.09,.21,.36);c.drawString(20,h-30,title)
        c.setFont('Helvetica',9);c.drawString(20,h-47,f'USD/CNY | {label} state | signed q25 / q75 groups')
        c.setFont('Helvetica-Bold',9);c.drawString(20,778,'By decision quarter');c.drawString(20,393,f'By horizon and {label} state')
        c.setFont('Helvetica',8);c.drawRightString(w-20,15,f'{number} / {len(pages)}');c.showPage();c.save()
        page=PdfReader(BytesIO(buf.getvalue())).pages[0]
        gallery.append('<section><h2>'+title+'</h2>')
        for suffix,box in [('across_quarters_h252',(15,420,565,350)),('by_horizon_state_h252',(15,30,565,350))]:
            path=base/module/'output'/f'{stem}_{suffix}.pdf';figure=PdfReader(path).pages[0]
            fw,fh=float(figure.mediabox.width),float(figure.mediabox.height);left,bottom,bw,bh=box
            scale=min(bw/fw,bh/fh);x=left+(bw-fw*scale)/2;y=bottom+(bh-fh*scale)/2
            assert 0<=x and x+fw*scale<=w and 0<=y and y+fh*scale<=h
            transform=Transformation().translate(-float(figure.mediabox.left),-float(figure.mediabox.bottom)).scale(scale).translate(x,y)
            page.merge_transformed_page(figure,transform,expand=False)
            source_records.append({'path':str(path.relative_to(ROOT)),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
            image=base/module/'output'/f'{stem}_{suffix}.png'
            gallery.append(f'<img alt="{html.escape(title)}" src="{quote("../"+str(image.relative_to(base)))}">')
        gallery.append('</section>');writer.add_page(page)
    destination=out/'pdf/state_chartbook.pdf';destination.parent.mkdir(parents=True,exist_ok=True)
    writer.add_metadata({'/Title':f'USD/CNY Forecast Behavior | {label} State'})
    with destination.open('wb') as handle:writer.write(handle)
    pdf=PdfReader(destination);assert len(pdf.pages)==6
    assert all(label in p.extract_text() for p in pdf.pages)
    (out/'index.html').write_text('\n'.join(gallery)+'</html>\n')
    (out/'assembly_metadata.json').write_text(json.dumps({'pages':6,'source_figures':source_records,'visual_qa':'pending','estimation_run':False,
        'code_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'command':sys.argv,
        'runtime':{'python':platform.python_version(),'executable':sys.executable,'packages':{p:importlib.metadata.version(p) for p in ['pypdf','reportlab']}},
        'config_sha256':hashlib.sha256(args.config.read_bytes()).hexdigest(),'results_sha256':hashlib.sha256((out/'results.json').read_bytes()).hexdigest()},indent=2)+'\n')
    print(destination)


if __name__=='__main__':main()
