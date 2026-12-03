import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {createRequire} from 'node:module';
import {createHash} from 'node:crypto';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
const cfgPath=path.join(root,'report/config/probability_size_findings_slides.json');
const cfg=JSON.parse(await fs.readFile(cfgPath,'utf8'));
const hash=b=>createHash('sha256').update(b).digest('hex');
const json=async rel=>JSON.parse(await fs.readFile(path.join(root,rel),'utf8'));
const registry=await json(cfg.master_registry);
const probResults=await json(cfg.probability_results),prob=probResults.models;
const signedResults=await json(cfg.signed_results),signed=signedResults.models.signed;
const absoluteResults=await json(cfg.absolute_results),absolute=absoluteResults.models;
const coefficient=(m,t)=>{const c=m.coefficients.find(x=>x.term===t);if(!c)throw Error('Missing term '+t);return c;};
const pos=(m,t)=>{const c=coefficient(m,t);return c.estimate>0&&c.p_value<.05;};
const neg=(m,t)=>{const c=coefficient(m,t);return c.estimate<0&&c.p_value<.05;};
const ns=(m,t)=>coefficient(m,t).p_value>=.05;
const sourceFiles=[cfg.probability_results,cfg.signed_results,cfg.absolute_results,cfg.reference];
for(const f of [cfg.probability_results,cfg.signed_results,cfg.absolute_results]){
 const dir=path.dirname(f),v=dir+'/independent_validation.json',meta=await json(dir+'/run_metadata.json');
 if((await json(v)).status!=='passed')throw Error('Saved model validation required');
 const baseline='Baseline Regression 20261015ver net Z/';
 if(hash(await fs.readFile(path.join(root,f)))!==meta.numerical_output_sha256[f.slice(baseline.length)])throw Error('Saved result identity mismatch');
 sourceFiles.push(v);
}
const assertions={table_probability_all_positive:cfg.slide_one.rows.every(r=>pos(prob.overall,r.term)),
 table_nonmarket_magnitude_not_significant:cfg.slide_one.rows.slice(0,4).every(r=>ns(absolute.overall,r.term)),
 table_market_magnitude_positive:pos(absolute.overall,'market_return_abs_100bp'),
 directional_inputs:['z_plus_100bp','prior_forecast_log'].every(t=>pos(prob.downward,t)&&neg(signed,t)&&neg(absolute.upward,t)&&pos(absolute.downward,t)&&ns(absolute.overall,t)),
 signed_controls_directional:signed.diagnostics.terms.includes('market_return_100bp')&&signed.diagnostics.terms.includes('basket_return_100bp'),
 probability_absolute_controls:prob.overall.diagnostics.terms.includes('market_return_abs_100bp'),
 magnitude_absolute_controls:absolute.overall.diagnostics.terms.includes('market_return_abs_100bp')};
if(Object.values(assertions).some(v=>!v))throw Error('Approved findings no longer hold');
const evidence={assertions,coefficient_rows:cfg.slide_one.rows.map(r=>({label:r.label,term:r.term,probability:coefficient(prob.overall,r.term),absolute_size:coefficient(absolute.overall,r.term)})),directional_inputs:['z_plus_100bp','prior_forecast_log'].map(t=>({term:t,downward_probability:coefficient(prob.downward,t),signed:coefficient(signed,t),upward_magnitude:coefficient(absolute.upward,t),downward_magnitude:coefficient(absolute.downward,t)}))};
const record=path.join(root,cfg.record_directory),build=path.join(root,cfg.build_directory);await fs.mkdir(path.join(record,'equations'),{recursive:true});await fs.mkdir(build,{recursive:true});
const sourceHashes={};for(const f of sourceFiles)sourceHashes[f]=hash(await fs.readFile(path.join(root,f)));
const master=path.join(root,registry.current_path),bytes=await fs.readFile(master),before=hash(bytes);
const snapshot=path.join(root,registry.history_directory,`before_probability_size_findings_${before.slice(0,12)}.pptx`);
try{await fs.writeFile(snapshot,bytes,{flag:'wx'});}catch(e){if(e.code!=='EEXIST'||hash(await fs.readFile(snapshot))!==before)throw e;}
for(const [name,f]of [['registry_before.json',cfg.master_registry],['AGENTS_before.md','AGENTS.md'],['handoff_before.md','docs/presentation_master_handoff.md']])await fs.writeFile(path.join(record,name),await fs.readFile(path.join(root,f)));
const runtime='/Users/ianwang/.cache/codex-runtimes/codex-primary-runtime/dependencies';
const skill='/Users/ianwang/.codex/plugins/cache/openai-primary-runtime/presentations/26.1013.11914/skills/presentations';
process.env.RUNTIME_NODE_MODULES=path.join(runtime,'node/node_modules');
const require=createRequire(path.join(runtime,'node/package.json'));
const {PresentationFile,FileBlob}=await import(pathToFileURL(require.resolve('@oai/artifact-tool')).href);
const {finalizePresentation}=await import(pathToFileURL(path.join(skill,'container_tools/artifact_tool_utils.mjs')).href);
const sharp=require('sharp'),mathRequire=createRequire(path.join(root,'tmp/daily_fd_english_build/package.json'));
const {mathjax}=mathRequire('mathjax-full/js/mathjax.js');const {TeX}=mathRequire('mathjax-full/js/input/tex.js');const {SVG}=mathRequire('mathjax-full/js/output/svg.js');const {liteAdaptor}=mathRequire('mathjax-full/js/adaptors/liteAdaptor.js');const {RegisterHTMLHandler}=mathRequire('mathjax-full/js/handlers/html.js');const {AllPackages}=mathRequire('mathjax-full/js/input/tex/AllPackages.js');
const adaptor=liteAdaptor();RegisterHTMLHandler(adaptor);const mathDoc=mathjax.document('',{InputJax:new TeX({packages:AllPackages}),OutputJax:new SVG({fontCache:'none'})});
const p=await PresentationFile.importPptx(await FileBlob.load(master)),priorCount=p.slides.items.length;
if(p.slides.items.some(s=>s.shapes.items.some(sh=>String(sh.text??'')===cfg.titles[0])))throw Error('Probability-size findings already present; edit current deck instead of duplicating');
function rect(s,name,x,y,w,h,fill){return s.shapes.add({geometry:'rect',name,position:{left:x,top:y,width:w,height:h},fill,line:{fill:'none',width:0}});}
function txt(s,name,value,x,y,w,h,size=28,color='#111111',bold=false,align='left'){const sh=s.shapes.add({geometry:'textbox',name,position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}});sh.text=value;sh.text.insets=0;sh.text.style={typeface:cfg.font_family,fontSize:size,color,bold,alignment:align};return sh;}
function frame(title){const s=p.slides.add();s.background.fill='#FFFFFF';rect(s,'header-gray',0,0,1200,36,'#D9D9D9');rect(s,'header-red',0,0,600,36,'#B00000');txt(s,'section','Findings',451,6,146,26,24,'#FFFFFF');rect(s,'title-band',0,36,1200,91,'#F2F2F2');txt(s,'title',title,27,64,1150,55,40,'#CC0000');rect(s,'footer-gray',0,871,1200,29,'#D9D9D9');rect(s,'footer-red',0,871,388,29,'#B00000');txt(s,'footer-subject','Forecast revision behavior',26,875,355,24,20,'#FFFFFF');txt(s,'footer-section','Net cumulative fixing deviation',425,875,550,24,20,'#B00000');txt(s,'page','',1105,875,85,24,20,'#B00000');return s;}
const equations=[];
async function eq(s,name,tex,cx,y,maxW,height,color='#111111'){
 const outer=adaptor.outerHTML(mathDoc.convert(tex,{display:true}));if(outer.includes('data-mjx-error'))throw Error('LaTeX error: '+name);let svg=outer.slice(outer.indexOf('<svg'),outer.lastIndexOf('</svg>')+6);const vb=svg.match(/viewBox="([^"]+)"/)[1].split(/\s+/).map(Number);const w=Math.min(maxW,height*vb[2]/vb[3]),h=w*vb[3]/vb[2];svg=svg.replace(/width="[^"]*"/,'width="'+Math.ceil(w*3)+'"').replace(/height="[^"]*"/,'height="'+Math.ceil(h*3)+'"').replaceAll('currentColor',color);const stem=path.join(record,'equations',name);await fs.writeFile(stem+'.tex',tex+'\n');await fs.writeFile(stem+'.svg',svg);const png=await sharp(Buffer.from(svg)).png().toBuffer();await fs.writeFile(stem+'.png',png);s.images.add({name,blob:png.buffer.slice(png.byteOffset,png.byteOffset+png.byteLength),contentType:'image/png',fit:'contain',alt:'LaTeX: '+tex,position:{left:cx-w/2,top:y,width:w,height:h}});equations.push({slide:p.slides.items.indexOf(s)+1,name,latex:tex,position:{left:cx-w/2,top:y,width:w,height:h}});
}

const s1=frame(cfg.titles[0]);
txt(s1,'main-takeaway',cfg.slide_one.takeaway,64,180,1080,83,34,'#B00000',true);
const values=[['Factor','Revision\nprobability','Absolute size\n(if revised)'],...cfg.slide_one.rows.map(r=>[r.label,'Higher',pos(absolute.overall,r.term)?'Higher':'n.s.'])];
const table=s1.tables.add({rows:6,columns:3,left:64,top:286,width:1072,height:394,columnWidths:[440,300,332],values});
table.styleOptions={headerRow:false,bandedRows:false,firstColumn:false};table.borders.assign({fill:'#FFFFFF',width:0});
table.cells.block({row:0,column:0,rowCount:6,columnCount:3}).assign({fill:'#FFFFFF',textStyle:{typeface:cfg.font_family,fontSize:28,color:'#111111'},margins:{left:12,right:12,top:6,bottom:6}});
for(let r=0;r<6;r++){
 table.rows[r].height=r===0?74:64;
 for(let c=0;c<3;c++)table.getCell(r,c).text.style={typeface:cfg.font_family,fontSize:r===0?26:28,color:r===0||r===5?'#B00000':'#111111',bold:r===0||r===5,alignment:c===0?'left':'center'};
}
table.cells.block({row:0,column:0,rowCount:1,columnCount:3}).assign({margins:{left:12,right:12,top:0,bottom:0},borders:{bottom:{fill:'#B00000',width:1.5}}});
for(let r=1;r<6;r++)table.cells.block({row:r,column:0,rowCount:1,columnCount:3}).assign({borders:{bottom:{fill:'#DDDDDD',width:1}}});
for(let i=0;i<cfg.slide_one.rows.length;i++){
 const row=cfg.slide_one.rows[i];if(row.latex)await eq(s1,'factor-'+i,row.latex,453,286+74+i*64+16,row.latex_width??68,29,i===4?'#B00000':'#111111');
}
txt(s1,'market-conclusion',cfg.slide_one.conclusion,64,728,1080,77,29,'#B00000',true);
txt(s1,'significance-note','n.s. = not significant at 5%. Size is conditional on revision.',64,815,1090,28,22,'#555555');
txt(s1,'reference-note','FD effects at reference volatility. Conditional associations.',64,845,1090,24,21,'#555555');
const s2=frame(cfg.titles[1]);
txt(s2,'input-fixing',cfg.slide_two.inputs[0],70,184,460,48,33,'#B00000',true,'center');
await eq(s2,'weaker-fixing-Zplus','Z^+',300,240,80,33,'#B00000');
txt(s2,'input-prior',cfg.slide_two.inputs[1],650,184,500,48,33,'#B00000',true,'center');
txt(s2,'prior-units','USD/CNY',650,241,500,36,25,'#555555',false,'center');
rect(s2,'left-input-link',299,289,2,27,'#B00000');rect(s2,'right-input-link',899,289,2,27,'#B00000');rect(s2,'joined-inputs',300,314,600,2,'#B00000');
s2.shapes.add({geometry:'downArrow',name:'joint-response-arrow',position:{left:588,top:315,width:24,height:38},fill:'#B00000',line:{fill:'none',width:0}});
txt(s2,'probability-response',cfg.slide_two.probability,90,377,1020,55,37,'#111111',true,'center');
txt(s2,'signed-response',cfg.slide_two.signed,90,440,1020,42,27,'#555555',false,'center');
for(let i=0;i<2;i++){
 const x=i===0?72:628;
 s2.shapes.add({geometry:'rect',name:'magnitude-outcome-'+i,position:{left:x,top:535,width:500,height:137},fill:'#FFFFFF',line:{fill:'#D9D9D9',width:1.3}});
 txt(s2,'magnitude-heading-'+i,cfg.slide_two.cards[i][0],x+20,552,460,45,31,'#B00000',true,'center');
 txt(s2,'magnitude-result-'+i,cfg.slide_two.cards[i][1],x+20,609,460,44,32,'#111111',false,'center');
}
txt(s2,'direction-conclusion',cfg.slide_two.conclusion,64,722,1080,87,31,'#B00000',true);
txt(s2,'condition-note','FD effects at reference volatility. Conditional associations.',64,838,1090,29,22,'#555555');
const commonNotes='Canonical saved sources: '+sourceFiles.join('; ')+'.\nRevision probability uses the full unchanged eligible parent (163,419 rows). Signed and overall absolute size condition on D=1 (3,172 revisions). Upward/downward magnitude models condition on their respective realized directions (1,225/1,947 rows). All fits retain institution, observation-quarter and horizon fixed effects, with date-clustered CR1 inference.\nUSD/CNY is RMB per USD. Raising a forecast means weaker expected RMB. A downward revision means stronger expected RMB. FD is actual fixing minus model-implied fixing, accumulated as a signed net sum before splitting. Zplus=max(Z,0) denotes weaker-than-benchmark fixings; Zminus=max(-Z,0) is nonnegative strength of stronger-than-benchmark fixings. FD coefficients refer to the original standardized-volatility reference V=0.\nProbability and absolute-size models use |R| and |B| (absolute values of accumulated net changes), whereas signed size uses directional R and B. Differences in conditional samples and transformations prevent exact coefficient decomposition or direct effect-size comparisons. These are conditional associations, not identified causal effects. Nonsignificance does not establish zero effect, and significance differences are not tests of coefficient differences across margins. Constructed FD retains inherited retrospective-information/timing limitations.\nBaley and Turen (2026-08), Lumpy Forecasts, pp.10-12 distinguishes the extensive and intensive adjustment margins. This motivates separate reporting, not a claim that decisions occur in a proven temporal order or are independent.\n';
s1.speakerNotes.text=commonNotes+'The native table loads significance and signs from the canonical overall-probability and overall-absolute-size models. Higher denotes a positive coefficient significant at 5%; n.s. denotes p>=0.05. The last row is the one factor in this displayed set with significant positive associations at both margins. The other rows can have significant direction-specific magnitude effects, shown on the next slide. Do not describe them as affecting only the revision decision. Volatility and interaction terms remain outside this summary because their effects depend on FD/volatility references.\n'+JSON.stringify(evidence.coefficient_rows,null,2);
s2.speakerNotes.text=commonNotes+'Both positive net FD and log own prior forecast have a significant positive association with downward revision probability, a negative signed-size coefficient, negative upward-size coefficient and positive downward-size coefficient. Their overall absolute-size coefficients are not significant. The diagram groups parallel empirical associations. More downward revisions does not itself cause either magnitude response. Signed revision combines directional composition and conditional magnitude; its negative coefficient does not mean smaller absolute changes. The direction-specific OLS coefficients do not mechanically aggregate to the overall result.\n'+JSON.stringify(evidence.directional_inputs,null,2);
for(const s of [s1,s2])s.speakerNotes.append('\nLaTeX sources:\n'+equations.filter(e=>e.slide===p.slides.items.indexOf(s)+1).map(e=>e.latex).join('\n'));
const total=p.slides.items.length;if(total!==priorCount+2)throw Error('Exactly 2 additional slides required');
for(let i=0;i<total;i++){const fields=p.slides.items[i].shapes.items.filter(sh=>['page','footer-page'].includes(sh.name));if(fields.length!==1)throw Error('Page field mismatch');fields[0].text=`${i+1} / ${total}`;}
await fs.writeFile(path.join(record,'equations.json'),JSON.stringify(equations,null,2)+'\n');
await fs.writeFile(path.join(record,'finding_assertions.json'),JSON.stringify({...evidence,table_values:values},null,2)+'\n');
const draft=path.join(build,'candidate.pptx');await(await PresentationFile.exportPptx(p)).save(draft);
const final=path.join(build,'validated','with_probability_size_findings.pptx');await fs.mkdir(path.dirname(final),{recursive:true});
const tables=[12,15,17,19,priorCount+1];
await finalizePresentation({workspaceDir:root,candidatePath:draft,finalPath:final,pythonExecutable:path.join(runtime,'python/bin/python3'),integrityValidatorPath:path.join(skill,'container_tools/inspect_presentation_package_integrity.py'),layoutValidatorPath:path.join(skill,'container_tools/inspect_presentation_layout_geometry.py'),layoutArgs:['--expected-slide-size-emu','11430000,8572500','--validate-bullet-geometry','--validate-heading-fit',...tables.flatMap(n=>['--require-native-table-slide',String(n)])],explicitTotalSlideCount:total,requiredNativeTableOwnerSlides:tables,requiredNativeChartOwnerSlides:[],fontPolicy:{basis:'design',families:[cfg.font_family]},verifyArtifactToolImport:true,receiptPath:path.join(record,'validation.json')});
const saved=await PresentationFile.importPptx(await FileBlob.load(final));for(let i=0;i<total;i++){const png=await saved.export({slide:saved.slides.items[i],format:'png',scale:1.25});await fs.writeFile(path.join(record,`slide-${i+1}.png`),new Uint8Array(await png.arrayBuffer()));}
for(const [f,h]of Object.entries(sourceHashes))if(hash(await fs.readFile(path.join(root,f)))!==h)throw Error('Source changed during presentation build');
await fs.writeFile(path.join(record,'source_check.json'),JSON.stringify({model_ids:[probResults.spec_id,signedResults.spec_id,absoluteResults.spec_id],assertions_passed:true,source_sha256:sourceHashes,models_refitted:false},null,2)+'\n');
await fs.writeFile(path.join(record,'edit_record.json'),JSON.stringify({master_path:registry.current_path,before_sha256:before,source_matches_registered_hash:before===registry.sha256,snapshot:path.relative(root,snapshot),candidate:path.relative(root,final),after_sha256:hash(await fs.readFile(final)),prior_slide_count:priorCount,slide_count:total,added_slides:2,added_slide_titles:cfg.titles,equations:equations.length,native_table_slides:tables,estimators_run:false,visual_review:'pending',code_sha256:hash(await fs.readFile(fileURLToPath(import.meta.url))),config_sha256:hash(await fs.readFile(cfgPath)),runtime:{node:process.version,artifact_tool:'2.8.94',mathjax:'3.2.2'}},null,2)+'\n');
console.log(JSON.stringify({validated_file:final,slides:total,new_slides:2}));
