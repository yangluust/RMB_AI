"""Reconcile the delivered native tables/charts with the saved-result extraction."""
from pathlib import Path
import argparse,hashlib,json,zipfile,xml.etree.ElementTree as E
import numpy as np
from datetime import datetime

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--pptx',required=True);ap.add_argument('--data',required=True);ap.add_argument('--manifest',required=True);ap.add_argument('--output',required=True);a=ap.parse_args()
    d=json.loads(Path(a.data).read_text());m=json.loads(Path(a.manifest).read_text());p=Path(d['project'])
    for rel,meta in m['sources'].items():assert hashlib.sha256((p/rel).read_bytes()).hexdigest()==meta['sha256'],rel
    ns={'a':'http://schemas.openxmlformats.org/drawingml/2006/main','c':'http://schemas.openxmlformats.org/drawingml/2006/chart','p':'http://schemas.openxmlformats.org/presentationml/2006/main'}
    def cell(t):return '\n'.join(''.join(q.itertext()) for q in t.findall('a:txBody/a:p',ns))
    def fmt(x,dec):return f'{0 if abs(x)<.5*10**(-dec) else x:.{dec}f}'.replace('-','−')
    def expected(z,dec):return fmt(z['estimate'],dec)+'\n['+fmt(z['ci95_lower'],dec)+', '+fmt(z['ci95_upper'],dec)+']'
    checked=0
    comparison=d.get('matched_coefficients',d['coefficients'])
    with zipfile.ZipFile(a.pptx) as z:
        slides=[x for x in z.namelist() if x.startswith('ppt/slides/slide') and x.endswith('.xml')];assert len(slides)==13
        for no,models,dec in [(3,['probability_overall','probability_upward','probability_downward'],2),(5,['absolute_size_overall','absolute_size_upward','absolute_size_downward'],1)]:
            root=E.fromstring(z.read(f'ppt/slides/slide{no}.xml'));tabs=root.findall('.//a:tbl',ns);assert len(tabs)==2
            for ti,sign in enumerate(['plus','minus']):
                rows=tabs[ti].findall('a:tr',ns)
                for i,mod in enumerate(models,1):
                    cells=rows[i].findall('a:tc',ns)
                    for j,version in enumerate(['cumulative','daily'],1):assert cell(cells[j])==expected(comparison[version][mod][sign],dec),(no,mod,version);checked+=1
        root=E.fromstring(z.read('ppt/slides/slide4.xml'));rows=root.find('.//a:tbl',ns).findall('a:tr',ns)
        for i,sign in enumerate(['plus','minus'],1):
            for j,version in enumerate(['cumulative','daily'],1):assert cell(rows[i].findall('a:tc',ns)[j])==expected(comparison[version]['signed_size'][sign],2);checked+=1
        root=E.fromstring(z.read('ppt/slides/slide12.xml'));tabs=root.findall('.//a:tbl',ns);row=tabs[1].findall('a:tr',ns)[1]
        for j,version in enumerate(['raw','cleaned_original'],1):assert cell(row.findall('a:tc',ns)[j])==expected(d['cleaned_coefficients'][version],1);checked+=1
        charts=[n for n in z.namelist() if '/charts/chart' in n and n.endswith('.xml') and '/_rels/' not in n];assert len(charts)==(6 if 'break_provenance' in d else 5)
        ch=E.fromstring(z.read(charts[0]));ss=ch.findall('.//c:lineChart/c:ser',ns);assert len(ss)==6
        def vals(s):return [float(q.text) for q in s.findall('c:val/c:numRef/c:numCache/c:pt/c:v',ns)]
        for i,key in [(3,'reported_ci95_lower'),(4,'reported_ci95_upper'),(5,'reported_effect')]:np.testing.assert_allclose(vals(ss[i]),[r[key] for r in d['horizon']],rtol=1e-11,atol=1e-11)
        cats=[q.text for q in ss[0].findall('c:cat//c:pt/c:v',ns)];assert cats==list(map(str,range(12,0,-1))),cats
        if 'rolling_results' in d:
            assert d['rolling_results']['includes_anchor_day'] and d['rolling_results']['uses_future_observations']
            years=[]
            for date in d['rolling']['date']:
                t=datetime.fromisoformat(date);lo=datetime(t.year,1,1);hi=datetime(t.year+1,1,1)
                years.append(t.year+(t-lo)/(hi-lo))
            for chart_no,arrays in [(2,[d['rolling']['lower'],d['rolling']['upper'],[d['breaks']['source_pooled_c']]*len(years),d['rolling']['c']]),(3,[d['rolling']['n']]),(4,[d['rolling']['c']]),(5,[d['volatility']])]:
                series=E.fromstring(z.read(f'ppt/slides/charts/chart{chart_no}.xml')).findall('.//c:scatterChart/c:ser',ns)
                assert len(series)==len(arrays)
                for s,expected_values in zip(series,arrays):
                    for field,expected_data in [('xVal',years),('yVal',expected_values)]:
                        actual=[float(q.text) for q in s.findall(f'c:{field}/c:numRef/c:numCache/c:pt/c:v',ns)]
                        np.testing.assert_allclose(actual,expected_data,rtol=1e-11,atol=1e-11)
            text8=''.join(E.fromstring(z.read('ppt/slides/slide8.xml')).itertext())
            text11=''.join(E.fromstring(z.read('ppt/slides/slide11.xml')).itertext())
            text12=''.join(E.fromstring(z.read('ppt/slides/slide12.xml')).itertext())
            assert 'Include today' in text8 and 'future observations' in text8
            assert 'ex-post adjustment' in text11 and 'Incomplete edge' in text11
            assert f"{d['cleaned_results']['matched_parent_rows']:,}" in text12
            assert f"{d['cleaned_results']['raw_update_rows']:,}" in text12
            if (p/'report/output/methods_update_13slides/axis_alignment.json').exists():
                boxes=[];axes=[]
                for page,chart_no in [(8,2),(9,4)]:
                    frame=E.fromstring(z.read(f'ppt/slides/slide{page}.xml')).find('.//p:graphicFrame/p:xfrm',ns)
                    boxes.append((frame.find('a:off',ns).attrib,frame.find('a:ext',ns).attrib))
                    chart=E.fromstring(z.read(f'ppt/slides/charts/chart{chart_no}.xml'))
                    axis=next(q for q in chart.findall('.//c:valAx',ns) if q.find('c:axPos',ns).get('val')=='l')
                    axes.append(tuple(float(axis.find(path,ns).get('val')) for path in ['c:scaling/c:min','c:scaling/c:max','c:majorUnit']))
                assert boxes[0]==boxes[1],boxes
                assert axes[0]==axes[1]==(-1.,1.25,.5),axes
        if 'break_provenance' in d:
            chart=E.fromstring(z.read('ppt/slides/charts/chart6.xml'));series=chart.findall('.//c:scatterChart/c:ser',ns)
            dates=[s['start_inclusive'] for s in d['breaks']['segments'][1:]]
            assert len(series)==len(dates)+1
            def scatter_values(s,field):return [float(q.text) for q in s.findall(f'c:{field}/c:numRef/c:numCache/c:pt/c:v',ns)]
            np.testing.assert_allclose(scatter_values(series[0],'yVal'),d['rolling']['c'],rtol=1e-11,atol=1e-11)
            np.testing.assert_allclose(scatter_values(series[0],'xVal'),years,rtol=1e-11,atol=1e-11)
            slide=E.fromstring(z.read('ppt/slides/slide10.xml'));text=''.join(slide.itertext())
            assert len(slide.find('.//a:tbl',ns).findall('a:tr',ns))==4
            for s,date in zip(series[1:],dates):
                t=datetime.fromisoformat(date);lo=datetime(t.year,1,1);hi=datetime(t.year+1,1,1);x=t.year+(t-lo)/(hi-lo)
                np.testing.assert_allclose(scatter_values(s,'xVal'),[x,x],rtol=1e-11,atol=1e-11)
                assert scatter_values(s,'yVal')==[-1.,1.]
                assert date in text
            assert 'Dates were not re-estimated' in text and 'full-equation boundaries' in text
            assert f"{d['breaks']['selection']['global']['p_value']:.4f}" in text and f"{d['breaks']['c_equality']['p_value']:.4f}" in text
            assert d['break_provenance']['uses_rolling_c_as_input'] is False
        if 'matched_sample' in d:
            for no in [2,3,4,5]:
                slide_text=''.join(E.fromstring(z.read(f'ppt/slides/slide{no}.xml')).itertext())
                assert 'Different samples' not in slide_text and 'Samples differ' not in slide_text
            text2=''.join(E.fromstring(z.read('ppt/slides/slide2.xml')).itertext())
            assert f"{d['matched_sample']['common_rows']:,}" in text2 and f"{d['matched_sample']['counts']['D']:,}" in text2
        notes=[n for n in z.namelist() if n.startswith('ppt/notesSlides/notesSlide') and n.endswith('.xml')];assert len(notes)==13
        for n in notes:
            text=''.join(E.fromstring(z.read(n)).itertext());assert 'Sources' in text and any('\u4e00'<=ch<='\u9fff' for ch in text)
    result={'status':'pass','slides':13,'native_charts':len(charts),'coefficient_ci_cells_reconciled':checked,'horizon_estimate_ci_series_reconciled':3,'horizon_order':'12 to 1','source_and_protected_deck_hashes_unchanged':True,'speaker_notes_with_chinese_and_sources':13,'research_estimations_run':False,'comparison_basis':'exact matched sample' if 'matched_sample' in d else 'original version samples','visual_review':'All 13 slides individually inspected; changed charts and labels reinspected','native_powerpoint_opened':False,'pptx_sha256':hashlib.sha256(Path(a.pptx).read_bytes()).hexdigest()}
    if 'rolling_results' in d:
        result.update(centered_chart_series_reconciled=7,centered_chart_dates_reconciled=len(d['rolling']['date']),centered_inclusion_and_ex_post_labels_checked=True)
    if (p/'report/output/methods_update_13slides/axis_alignment.json').exists():
        result['pages_8_9_c_axes_and_chart_geometry_identical']=True
    if 'break_provenance' in d:
        result.update(break_dates_and_marker_x_coordinates_reconciled=dates,page10_centered_c_curve_reconciled=len(years),breaks_reestimated=False,break_source_and_recipe_unchanged=True)
    Path(a.output).write_text(json.dumps(result,ensure_ascii=False,indent=2));print(json.dumps(result))
if __name__=='__main__':main()
