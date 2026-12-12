import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {createRequire} from 'node:module';
import {createHash} from 'node:crypto';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
const cfgPath=path.join(root,'report/config/part4_state_slides.json');
const cfg=JSON.parse(await fs.readFile(cfgPath,'utf8'));
const hash=b=>createHash('sha256').update(b).digest('hex');
const json=async rel=>JSON.parse(await fs.readFile(path.join(root,rel),'utf8'));
const registry=await json(cfg.master_registry),audit=await json(cfg.source_audit);
const record=path.join(root,cfg.record_directory),build=path.join(root,cfg.build_directory);await fs.mkdir(path.join(record,'equations'),{recursive:true});await fs.mkdir(build,{recursive:true});
const sourceHashes=audit.source_sha256;
for(const [f,h]of Object.entries(sourceHashes))if(hash(await fs.readFile(path.join(root,f)))!==h)throw Error('Source identity mismatch '+f);
const master=path.join(root,registry.current_path),bytes=await fs.readFile(master),before=hash(bytes);
if(before!==registry.sha256||registry.slide_count!==23)throw Error('Current presentation changed; reconcile before appending');
const snapshot=path.join(root,registry.history_directory,`before_part4_${before.slice(0,12)}.pptx`);
try{await fs.writeFile(snapshot,bytes,{flag:'wx'});}catch(e){if(e.code!=='EEXIST'||hash(await fs.readFile(snapshot))!==before)throw e;}
for(const [name,f]of [['registry_before.json',cfg.master_registry],['AGENTS_before.md','AGENTS.md'],['handoff_before.md','docs/presentation_master_handoff.md']])await fs.writeFile(path.join(record,name),await fs.readFile(path.join(root,f)));
const runtime='/Users/ianwang/.cache/codex-runtimes/codex-primary-runtime/dependencies';
const skill='/Users/ianwang/.codex/plugins/cache/openai-primary-runtime/presentations/26.1013.11914/skills/presentations';
process.env.RUNTIME_NODE_MODULES=path.join(runtime,'node/node_modules');
const require=createRequire(path.join(runtime,'node/package.json'));
const {PresentationFile,FileBlob}=await import(pathToFileURL(require.resolve('@oai/artifact-tool')).href);
const {finalizePresentation,applyPresentationChartFont}=await import(pathToFileURL(path.join(skill,'container_tools/artifact_tool_utils.mjs')).href);
const sharp=require('sharp'),mathRequire=createRequire(path.join(root,'tmp/daily_fd_english_build/package.json'));
const {mathjax}=mathRequire('mathjax-full/js/mathjax.js');const {TeX}=mathRequire('mathjax-full/js/input/tex.js');const {SVG}=mathRequire('mathjax-full/js/output/svg.js');const {liteAdaptor}=mathRequire('mathjax-full/js/adaptors/liteAdaptor.js');const {RegisterHTMLHandler}=mathRequire('mathjax-full/js/handlers/html.js');const {AllPackages}=mathRequire('mathjax-full/js/input/tex/AllPackages.js');
const adaptor=liteAdaptor();RegisterHTMLHandler(adaptor);const mathDoc=mathjax.document('',{InputJax:new TeX({packages:AllPackages}),OutputJax:new SVG({fontCache:'none'})});
const p=await PresentationFile.importPptx(await FileBlob.load(master)),priorCount=p.slides.items.length;
if(p.slides.items.some(s=>s.shapes.items.some(sh=>String(sh.text??'')===cfg.titles[0])))throw Error('Part4 already present; edit current deck instead of duplicating');
function rect(s,name,x,y,w,h,fill){return s.shapes.add({geometry:'rect',name,position:{left:x,top:y,width:w,height:h},fill,line:{fill:'none',width:0}});}
function txt(s,name,value,x,y,w,h,size=28,color='#111111',bold=false,align='left'){const sh=s.shapes.add({geometry:'textbox',name,position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}});sh.text=value;sh.text.insets=0;sh.text.style={typeface:cfg.font_family,fontSize:size,color,bold,alignment:align};return sh;}
function frame(title){const s=p.slides.add();s.background.fill='#FFFFFF';rect(s,'header-gray',0,0,1200,36,'#D9D9D9');rect(s,'header-red',0,0,600,36,'#B00000');txt(s,'section','States',451,6,146,26,24,'#FFFFFF');rect(s,'title-band',0,36,1200,91,'#F2F2F2');txt(s,'title',title,27,64,1150,55,40,'#CC0000');rect(s,'footer-gray',0,871,1200,29,'#D9D9D9');rect(s,'footer-red',0,871,388,29,'#B00000');txt(s,'footer-subject','Forecasting states',26,875,355,24,20,'#FFFFFF');txt(s,'footer-section','Potential state indicators',425,875,550,24,20,'#B00000');txt(s,'page','',1105,875,85,24,20,'#B00000');return s;}
const equations=[];
async function eq(s,name,tex,cx,y,maxW,height,color='#111111'){
 const outer=adaptor.outerHTML(mathDoc.convert(tex,{display:true}));if(outer.includes('data-mjx-error'))throw Error('LaTeX error: '+name);let svg=outer.slice(outer.indexOf('<svg'),outer.lastIndexOf('</svg>')+6);const vb=svg.match(/viewBox="([^"]+)"/)[1].split(/\s+/).map(Number);const w=Math.min(maxW,height*vb[2]/vb[3]),h=w*vb[3]/vb[2];svg=svg.replace(/width="[^"]*"/,'width="'+Math.ceil(w*3)+'"').replace(/height="[^"]*"/,'height="'+Math.ceil(h*3)+'"').replaceAll('currentColor',color);const stem=path.join(record,'equations',name);await fs.writeFile(stem+'.tex',tex+'\n');await fs.writeFile(stem+'.svg',svg);const png=await sharp(Buffer.from(svg)).png().toBuffer();await fs.writeFile(stem+'.png',png);s.images.add({name,blob:png.buffer.slice(png.byteOffset,png.byteOffset+png.byteLength),contentType:'image/png',fit:'contain',alt:'LaTeX: '+tex,position:{left:cx-w/2,top:y,width:w,height:h}});equations.push({slide:p.slides.items.indexOf(s)+1,name,latex:tex,position:{left:cx-w/2,top:y,width:w,height:h}});
}

function notes(s,text){s.speakerNotes.text=text+'\nSources and exact arrays: '+cfg.source_audit+'.\n'+equations.filter(e=>e.slide===p.slides.items.indexOf(s)+1).map(e=>e.latex).join('\n');}
function table(s,name,values,x,y,w,h,widths,highlight=()=>false){
 const t=s.tables.add({rows:values.length,columns:values[0].length,left:x,top:y,width:w,height:h,columnWidths:widths,values});t.name=name;
 t.styleOptions={headerRow:false,bandedRows:false,firstColumn:false};t.borders.assign({fill:'#FFFFFF',width:0});
 t.cells.block({row:0,column:0,rowCount:values.length,columnCount:values[0].length}).assign({fill:'#FFFFFF',textStyle:{typeface:cfg.font_family,fontSize:28,color:'#111111'},margins:{left:12,right:12,top:5,bottom:5}});
 for(let r=0;r<values.length;r++){
  t.rows[r].height=h/values.length;
  for(let c=0;c<values[r].length;c++){const hi=highlight(r,c);t.getCell(r,c).text.style={typeface:cfg.font_family,fontSize:r===0?26:29,color:r===0||hi?'#B00000':'#111111',bold:r===0||hi,alignment:c===0?'left':'center'};}
  t.cells.block({row:r,column:0,rowCount:1,columnCount:values[0].length}).assign({borders:{bottom:{fill:r===0?'#B00000':'#DDDDDD',width:r===0?1.5:1}}});
 }
 return t;
}
const common='USD/CNY is RMB per USD. These are descriptive adjusted-series comparisons, not identified causal effects or tests establishing a latent state. A state-dependent mechanism need not affect all four outcomes. Original metric-specific samples, weights, FE normalization and cutoffs are retained; no common sample is imposed. Institution, observation-quarter and horizon FE apply to revision frequency, size and accuracy; disagreement is date-by-target dispersion with quarter/horizon FE only. Higher RMSE means lower accuracy. Revision size is absolute and conditional on a revision.\n';
const literature='Baley, Turén and Bordini, State-Dependent Forecasting in Volatile Times, February27,2026, Section2.5, printedpp9–13. Local reference PDF in source audit. The paper has five facts including consensus alignment; this presentation focuses on four. High-volatility inflation episodes differ in frequency, size, accuracy and disagreement. Original time FE use years and episode classifications; our quarter FE and quantile states are an adaptation, not an exact replication.\n';
const divider=frame('');
// Preserve the reference deck’s restrained section-divider composition.
divider.shapes.items.find(sh=>sh.name==='title').text='';
txt(divider,'part-number','Part 4',100,270,1000,90,57,'#B00000',true,'center');
txt(divider,'part-title','Potential State Indicators\nfor Forecasting',60,402,1080,160,48,'#B00000',true,'center');
notes(divider,common+literature);

const lit=frame(cfg.titles[1]);
txt(lit,'reference','Baley, Turén and Bordini (2026), Section 2.5',64,170,1080,46,28,'#555555');
txt(lit,'context','U.S. inflation: behavior differs in volatile times.',64,235,1080,51,34,'#111111',true);
table(lit,'literature-patterns',[
 ['Forecast behavior','High inflation volatility'],
 ['Revision frequency','More frequent revisions'],
 ['Absolute revision size','Larger revisions'],
 ['Forecast error (RMSE)','Higher forecast error'],
 ['Forecast disagreement','Greater disagreement']
],64,327,1072,355,[525,547]);
txt(lit,'research-question','Can observable indicators reveal similar patterns\nin USD/CNY forecasts?',64,747,1080,86,34,'#B00000',true);
notes(lit,literature+common);

const approach=frame(cfg.titles[2]);
txt(approach,'candidate-heading','Three candidate indicators',64,168,1080,42,32,'#B00000',true);
txt(approach,'vol-definition','Volatility: lagged 20-fixing-day market-return volatility',64,231,1080,42,28);
txt(approach,'trend-label','Trend20: signed market returns',64,287,530,37,26);
txt(approach,'fd-label','FD20: signed fixing deviations',620,287,520,37,26);
await eq(approach,'trend20-definition',String.raw`\mathrm{Trend20}_t=\sum_{j=1}^{20}r_{t-j}`,333,337,510,70);
await eq(approach,'fd20-definition',String.raw`\mathrm{FD20}_t=\sum_{j=1}^{20}FD_{t-j}`,860,337,510,70);
txt(approach,'window-note','Both sums use the previous 20 fixing days.',64,416,1080,37,25,'#555555');
rect(approach,'approach-rule',64,467,1072,2,'#DDDDDD');
txt(approach,'four-outcomes','Four outcomes',64,500,1080,43,32,'#B00000',true);
txt(approach,'outcome-left','Revision frequency\nAbsolute revision size',64,563,530,91,29);
txt(approach,'outcome-right','Forecast error (RMSE)\nForecast disagreement',620,563,520,91,29);
txt(approach,'state-split','High: top 25%     Mid: middle 50%     Low: bottom 25%',64,694,1080,43,29,'#111111',true);
txt(approach,'fe-design','Fixed effects: institution, observation quarter and horizon.\nDisagreement uses quarter and horizon effects only.',64,793,1080,65,23,'#555555');
notes(approach,common+'Market return r is the signed log change in the market exchange rate. The window is canonical fixing-calendar t−20,...,t−1 and requires all20 components. Trend20=log(P[t−1])−log(P[t−21]). FD is actual-minus-model-implied daily fixing residual. Positive Trend20 denotes RMB depreciation; positive FD20 denotes weaker-than-benchmark fixing. FD20 is a rolling20-day signed sum, not the institution-specific reset-interval net FD of Part3. Daily FD includes inherited retrospective warmup, interpolation and28-observation short-segment estimates, so FD20 is not a clean realtime policy innovation. Threshold low<=q25, high>q75; middle is the remainder. Cutoffs use each module’s own unique-date population; size cutoffs use the full eligible prior-forecast risk set before conditioning on revision. High/low for signed Trend20 and FD20 mean signed quantile ranks, not absolute magnitudes. RMSE=root mean squared forecast error. The four measures retain their source transformations and weights; exact source code/specifications are recorded with the source hashes.');

const quarterly=frame(cfg.titles[3]);
txt(quarterly,'correlation-definition','Pearson correlations of the existing quarterly series',64,174,1080,44,28,'#555555');
const indicators=['Trend20','FD20','Volatility'];
const values=[['Forecast behavior',...indicators],...audit.correlations.map(row=>[row.metric,...indicators.map(k=>row.values[k].toFixed(3).replace('-','−'))])];
table(quarterly,'quarterly-correlation-matrix',values,64,278,1072,370,[451,207,207,207],(r,c)=>c===3&&(r===2||r===4));
txt(quarterly,'correlation-takeaway','Volatility co-moves with revision size and disagreement.\nThe relationship is weak for frequency and forecast error.',64,708,1080,94,31,'#B00000',true);
txt(quarterly,'correlation-limits','Descriptive correlations; original samples. Trend20 / volatility: 24 quarters; FD20: 20.',64,829,1080,32,21,'#555555');
notes(quarterly,common+JSON.stringify(audit.correlations,null,2)+'\nCorrelations recomputed from saved quarterly plotting CSVs. Three-decimal values are not p-values; red cells emphasize magnitude only and do not claim statistical significance. Differences in correlations are not formal tests of coefficient equality. FD20 coverage starts later; no matched-sample ranking was estimated.');

const chartEvidence=[];
function chart(s,data,x,y,w,h,ytitle){
 const colors=['#3266A6','#999999','#B00000'],labels=['Low (bottom 25%)','Mid (middle 50%)','High (top 25%)'];
 const ch=s.charts.add('line',{position:{left:x,top:y,width:w,height:h},categories:data.categories,
  series:data.series.map((ser,i)=>({name:labels[i],values:ser.values.map(v=>Number(v.toPrecision(12))),fill:colors[i],line:{fill:colors[i],width:2.7},marker:{symbol:['circle','square','triangle'][i],size:5,fill:colors[i]},valuesFormatCode:'0.0'})),
  hasLegend:true,legend:{position:'bottom',overlay:false,textStyle:{fontSize:16,fill:'#555555'}},lineOptions:{grouping:'standard',smooth:false,varyColors:false},
  xAxis:{visible:true,title:{text:'Forecast horizon (months)',textStyle:{fontSize:20,fill:'#555555'}},textStyle:{fontSize:18,fill:'#555555'},line:{fill:'#999999',width:1},majorGridlines:null},
  yAxis:{visible:true,title:{text:ytitle,textStyle:{fontSize:20,fill:'#555555'}},textStyle:{fontSize:18,fill:'#555555'},numberFormatCode:data.metric==='Revision frequency'?'0.0':'0',line:{fill:'#999999',width:1},majorGridlines:{fill:'#E4E4E4',width:1}},
  chartFill:'#FFFFFF',plotAreaFill:'#FFFFFF',chartLine:{fill:'none',width:0},plotAreaLine:{fill:'none',width:0}});
 applyPresentationChartFont(ch,{fontFamily:cfg.font_family});
 chartEvidence.push({slide:p.slides.items.indexOf(s)+1,...data,series:data.series.map(ser=>({...ser,values:ser.values.map(v=>Number(v.toPrecision(12)))})),display_precision:'12 significant digits for portable Excel chart workbook'});return ch;
}
const revision=frame(cfg.titles[4]);
txt(revision,'states-intro','Low, mid and high market-volatility states',64,167,1080,43,28,'#555555');
txt(revision,'frequency-title','Revision frequency',68,241,510,43,30,'#111111',true,'center');
txt(revision,'size-title','Absolute revision size',623,241,510,43,30,'#111111',true,'center');
chart(revision,audit.charts[0],45,300,545,390,'Frequency (%)');
chart(revision,audit.charts[1],610,300,545,390,'Revision size (log bp)');
txt(revision,'revision-pattern','Volatility states separate revision size\nmore consistently than revision frequency.',64,737,1080,84,32,'#B00000',true);
txt(revision,'point-estimate-note','Adjusted point estimates; no confidence bands. One-month estimates have sparse support.',64,835,1080,28,21,'#555555');
notes(revision,common+'Native editable charts reproduce the original by-horizon volatility-state plotting values to 12 significant digits, including middle-state curves and sparse one-month endpoints. Frequency is the saved revision_frequency_percent, already multiplied by100; size is revision_size_fe_bp, conditional on revision. High-volatility size exceeds low-volatility size at all12 plotted horizons, a descriptive comparison without interval inference. The original four metric tables provide no confidence intervals; confidence-band overlap cannot be claimed. One-month frequency support high361observations/8revisions and low232/5, and size sample high8versuslow5, must be visible in interpretation. Original Trend20 and FD20 horizon figures are supporting material in their existing modules; not reproduced in this seven-page main section.');

const outcomes=frame(cfg.titles[5]);
txt(outcomes,'states-intro','Low, mid and high market-volatility states',64,167,1080,43,28,'#555555');
txt(outcomes,'rmse-title','Forecast error (RMSE)',68,241,510,43,30,'#111111',true,'center');
txt(outcomes,'disagreement-title','Forecast disagreement',623,241,510,43,30,'#111111',true,'center');
chart(outcomes,audit.charts[2],45,300,545,390,'RMSE (log bp)');
chart(outcomes,audit.charts[3],610,300,545,390,'Disagreement (log bp)');
txt(outcomes,'outcome-pattern','State differences in forecast error and disagreement\nvary across horizons.',64,737,1080,84,32,'#B00000',true);
txt(outcomes,'point-estimate-note','Adjusted point estimates; no confidence bands. One-month estimates have sparse support.',64,835,1080,28,21,'#555555');
notes(outcomes,common+'Native charts retain all12horizons and three states. RMSE is saved rmse_fe_bp and disagreement forecast_disagreement_fe_bp. No confidence intervals are available for these curves; visual ordering or crossing neither tests state effects nor establishes equality. Quarterly co-movement can be strong for disagreement even when state ordering across horizons is unstable, because the aggregations and conditional comparisons differ. Supporting Trend20/FD20 figures remain at their source modules.');

const finding=frame(cfg.titles[6]);
const findingRows=[['Most promising candidate','Volatility shows the clearest overall associations.'],['Strongest pattern','Revision size separates most consistently by volatility state.'],['Still an open question','A broader state-dependent pattern remains to be established.']];
for(let i=0;i<3;i++){
 const y=193+i*186;
 txt(finding,'finding-label-'+i,findingRows[i][0],64,y,1080,47,32,'#B00000',true);
 txt(finding,'finding-body-'+i,findingRows[i][1],64,y+64,1080,80,31);
 if(i<2)rect(finding,'finding-rule-'+i,64,y+153,1072,1.5,'#DDDDDD');
}
txt(finding,'open-question','The relevant state indicator may differ across behaviors.',64,787,1080,65,32,'#B00000',true);
notes(finding,common+'Among the three candidates examined, volatility is a descriptive starting point, not a formally selected or proven unique state variable. Quarterly evidence is strongest for size and disagreement, while horizon separation is most consistent for conditional absolute size. Lack of broad separation does not reject state dependence, establish no effects, or imply that all four outcomes must move together. Further identification of state and formal inference remains open; this reporting task adds no new tests.');
const total=p.slides.items.length;if(total!==priorCount+7)throw Error('Exactly seven new slides required');
for(let i=0;i<total;i++){const fields=p.slides.items[i].shapes.items.filter(sh=>['page','footer-page'].includes(sh.name));if(fields.length!==1)throw Error('Page field mismatch');fields[0].text=`${i+1} / ${total}`;}
await fs.writeFile(path.join(record,'equations.json'),JSON.stringify(equations,null,2)+'\n');
await fs.writeFile(path.join(record,'displayed_tables.json'),JSON.stringify({quarterly:values},null,2)+'\n');
await fs.writeFile(path.join(record,'chart_data.json'),JSON.stringify(chartEvidence,null,2)+'\n');
const draft=path.join(build,'candidate.pptx');await(await PresentationFile.exportPptx(p)).save(draft);
const final=path.join(build,'validated','with_part4.pptx');await fs.mkdir(path.dirname(final),{recursive:true});const tables=[13,16,18,20,21,25,27],charts=[28,29];
await finalizePresentation({workspaceDir:root,candidatePath:draft,finalPath:final,pythonExecutable:path.join(runtime,'python/bin/python3'),integrityValidatorPath:path.join(skill,'container_tools/inspect_presentation_package_integrity.py'),layoutValidatorPath:path.join(skill,'container_tools/inspect_presentation_layout_geometry.py'),layoutArgs:['--expected-slide-size-emu','11430000,8572500','--validate-bullet-geometry','--validate-heading-fit',...tables.flatMap(n=>['--require-native-table-slide',String(n)])],explicitTotalSlideCount:total,requiredNativeTableOwnerSlides:tables,requiredNativeChartOwnerSlides:charts,materializeLiteralChartWorkbooks:true,fontPolicy:{basis:'design',families:[cfg.font_family]},verifyArtifactToolImport:true,receiptPath:path.join(record,'validation_v2.json')});
const saved=await PresentationFile.importPptx(await FileBlob.load(final));for(let i=0;i<total;i++){const png=await saved.export({slide:saved.slides.items[i],format:'png',scale:1.25});await fs.writeFile(path.join(record,`slide-${i+1}.png`),new Uint8Array(await png.arrayBuffer()));}
for(const [f,h]of Object.entries(sourceHashes))if(hash(await fs.readFile(path.join(root,f)))!==h)throw Error('Source changed during presentation build');
await fs.writeFile(path.join(record,'edit_record.json'),JSON.stringify({master_path:registry.current_path,before_sha256:before,snapshot:path.relative(root,snapshot),candidate:path.relative(root,final),after_sha256:hash(await fs.readFile(final)),prior_slide_count:priorCount,slide_count:total,added_slides:7,added_slide_titles:cfg.titles,models_refitted:false,visual_review:'pending',code_sha256:hash(await fs.readFile(fileURLToPath(import.meta.url))),config_sha256:hash(await fs.readFile(cfgPath)),native_table_slides:tables,native_chart_slides:charts},null,2)+'\n');
console.log(JSON.stringify({validated_file:final,slides:total,new_slides:7}));
