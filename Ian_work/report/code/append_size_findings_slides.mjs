import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {createRequire} from 'node:module';
import {createHash} from 'node:crypto';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
const cfgPath=path.join(root,'report/config/size_findings_slides.json');
const cfg=JSON.parse(await fs.readFile(cfgPath,'utf8'));
const hash=b=>createHash('sha256').update(b).digest('hex');
const json=async rel=>JSON.parse(await fs.readFile(path.join(root,rel),'utf8'));
const registry=await json(cfg.master_registry);
const signedResults=await json(cfg.signed_results),signed=signedResults.models.signed;
const absoluteResults=await json(cfg.absolute_results),absolute=absoluteResults.models;
const asymmetry=await json(cfg.asymmetry_results),primary=asymmetry.coefficient_test_at_mean_volatility;
const signDir=path.dirname(cfg.signed_results),absDir=path.dirname(cfg.absolute_results),testDir=path.dirname(cfg.asymmetry_results);
const signValidation=await json(signDir+'/independent_validation.json'),absValidation=await json(absDir+'/independent_validation.json'),testValidation=await json(testDir+'/independent_validation.json');
if([signValidation,absValidation,testValidation].some(v=>v.status!=='passed'))throw Error('Saved statistical validation required');
if(testValidation.results_sha256!==hash(await fs.readFile(path.join(root,cfg.asymmetry_results))))throw Error('Stale symmetry validation');
const coefficient=(m,t)=>{const c=m.coefficients.find(c=>c.term===t);if(!c)throw Error('Missing coefficient '+t);return c;};
const positive=(m,t)=>{const c=coefficient(m,t);return c.estimate>0&&c.p_value<.05;};
const negative=(m,t)=>{const c=coefficient(m,t);return c.estimate<0&&c.p_value<.05;};
const nonsignificant=(m,t)=>coefficient(m,t).p_value>=.05;
const assertions={signed_positive_fd_negative:negative(signed,'z_plus_100bp'),upward_positive_fd_reduces_size:negative(absolute.upward,'z_plus_100bp'),downward_positive_fd_increases_size:positive(absolute.downward,'z_plus_100bp'),signed_negative_fd_not_significant:nonsignificant(signed,'z_minus_100bp'),absolute_negative_fd_not_significant:Object.values(absolute).every(m=>nonsignificant(m,'z_minus_100bp')),absolute_overall_positive_fd_not_significant:nonsignificant(absolute.overall,'z_plus_100bp'),signed_market_positive:positive(signed,'market_return_100bp'),absolute_overall_market_positive:positive(absolute.overall,'market_return_abs_100bp'),formal_signed_absolute_effect_asymmetry:primary.p_value<.05&&primary.absolute_effect_gap>0};
if(Object.values(assertions).some(v=>!v))throw Error('Approved findings no longer match current results');
if(!signed.diagnostics.terms.includes('market_return_100bp')||!absolute.overall.diagnostics.terms.includes('market_return_abs_100bp'))throw Error('Expected different control transforms');
const record=path.join(root,cfg.record_directory),build=path.join(root,cfg.build_directory);await fs.mkdir(path.join(record,'equations'),{recursive:true});await fs.mkdir(build,{recursive:true});
const sourceFiles=[cfg.signed_results,cfg.absolute_results,cfg.asymmetry_results,signDir+'/independent_validation.json',absDir+'/independent_validation.json',testDir+'/independent_validation.json'];
const sourceHashes={};for(const f of sourceFiles)sourceHashes[f]=hash(await fs.readFile(path.join(root,f)));
const master=path.join(root,registry.current_path),bytes=await fs.readFile(master),before=hash(bytes);
const snapshot=path.join(root,registry.history_directory,`before_size_findings_${before.slice(0,12)}.pptx`);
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
if(p.slides.items.some(s=>s.shapes.items.some(sh=>String(sh.text??'')===cfg.titles[0])))throw Error('Size findings already present; edit current deck instead of duplicating');
function rect(s,name,x,y,w,h,fill){return s.shapes.add({geometry:'rect',name,position:{left:x,top:y,width:w,height:h},fill,line:{fill:'none',width:0}});}
function txt(s,name,value,x,y,w,h,size=28,color='#111111',bold=false,align='left'){const sh=s.shapes.add({geometry:'textbox',name,position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}});sh.text=value;sh.text.insets=0;sh.text.style={typeface:cfg.font_family,fontSize:size,color,bold,alignment:align};return sh;}
function frame(title){const s=p.slides.add();s.background.fill='#FFFFFF';rect(s,'header-gray',0,0,1200,36,'#D9D9D9');rect(s,'header-red',0,0,600,36,'#B00000');txt(s,'section','Findings',451,6,146,26,24,'#FFFFFF');rect(s,'title-band',0,36,1200,91,'#F2F2F2');txt(s,'title',title,27,64,1150,55,40,'#CC0000');rect(s,'footer-gray',0,871,1200,29,'#D9D9D9');rect(s,'footer-red',0,871,388,29,'#B00000');txt(s,'footer-subject','Forecast revision size',26,875,355,24,20,'#FFFFFF');txt(s,'footer-section','Net cumulative fixing deviation',425,875,550,24,20,'#B00000');txt(s,'page','',1105,875,85,24,20,'#B00000');return s;}
const equations=[];
async function eq(s,name,tex,cx,y,maxW,height,color='#111111'){
 const outer=adaptor.outerHTML(mathDoc.convert(tex,{display:true}));if(outer.includes('data-mjx-error'))throw Error('LaTeX error: '+name);let svg=outer.slice(outer.indexOf('<svg'),outer.lastIndexOf('</svg>')+6);const vb=svg.match(/viewBox="([^"]+)"/)[1].split(/\s+/).map(Number);const w=Math.min(maxW,height*vb[2]/vb[3]),h=w*vb[3]/vb[2];svg=svg.replace(/width="[^"]*"/,'width="'+Math.ceil(w*3)+'"').replace(/height="[^"]*"/,'height="'+Math.ceil(h*3)+'"').replaceAll('currentColor',color);const stem=path.join(record,'equations',name);await fs.writeFile(stem+'.tex',tex+'\n');await fs.writeFile(stem+'.svg',svg);const png=await sharp(Buffer.from(svg)).png().toBuffer();await fs.writeFile(stem+'.png',png);s.images.add({name,blob:png.buffer.slice(png.byteOffset,png.byteOffset+png.byteLength),contentType:'image/png',fit:'contain',alt:'LaTeX: '+tex,position:{left:cx-w/2,top:y,width:w,height:h}});equations.push({slide:p.slides.items.indexOf(s)+1,name,latex:tex,position:{left:cx-w/2,top:y,width:w,height:h}});
}
const s1=frame(cfg.titles[0]);
txt(s1,'main-takeaway',cfg.slide_one.takeaway,64,172,1080,118,34,'#B00000',true);
txt(s1,'finding-upward',cfg.slide_one.points[0],100,355,1040,46,33);
txt(s1,'finding-downward',cfg.slide_one.points[1],100,444,1040,46,33);
txt(s1,'finding-strong-fixing',cfg.slide_one.points[2],100,533,1030,86,30);
txt(s1,'formal-evidence',cfg.slide_one.evidence,64,704,1090,39,28,'#B00000',true);
await eq(s1,'signed-asymmetry-p',`p=${primary.p_value.toFixed(6)}`,198,761,267,33);
txt(s1,'condition-note',cfg.slide_one.condition,64,833,1100,27,22,'#555555');
const s2=frame(cfg.titles[1]);
const table=s2.tables.add({rows:3,columns:3,left:64,top:214,width:1072,height:368,columnWidths:[250,400,422],values:cfg.comparison_table});
table.styleOptions={headerRow:false,bandedRows:false,firstColumn:false};table.borders.assign({fill:'#FFFFFF',width:0});
table.cells.block({row:0,column:0,rowCount:3,columnCount:3}).assign({fill:'#FFFFFF',textStyle:{typeface:cfg.font_family,fontSize:29,color:'#111111'},margins:{left:12,right:12,top:18,bottom:18}});
for(let r=0;r<3;r++){table.rows[r].height=r===0?68:150;for(let c=0;c<3;c++){table.getCell(r,c).text.style={typeface:cfg.font_family,fontSize:r===0?27:(c===2?28:29),color:r===0?'#B00000':'#111111',bold:r===0||c===0,alignment:'left'};}}
table.cells.block({row:0,column:0,rowCount:1,columnCount:3}).assign({borders:{bottom:{fill:'#B00000',width:1.5}}});
table.cells.block({row:1,column:0,rowCount:1,columnCount:3}).assign({borders:{bottom:{fill:'#D9D9D9',width:1}}});
txt(s2,'direction-takeaway',cfg.slide_two.takeaway[0],64,647,1090,43,28,'#B00000',true);
txt(s2,'market-takeaway',cfg.slide_two.takeaway[1],64,705,1090,43,28);
txt(s2,'control-note',cfg.slide_two.control_note,64,810,1090,29,22,'#555555');
txt(s2,'sample-note',cfg.slide_two.sample_note,64,843,1090,25,21,'#555555');
const notes='Sources: '+sourceFiles.join('; ')+'. Results are read from canonical saved files without estimation.\nAll findings concern actual forecast revisions (D=1), with institution, observation-quarter and horizon FE and date-clustered inference. FD main effects and the primary absolute-coefficient equality test refer to mean standardized volatility V=0. Positive net FD means cumulative fixings above their model-implied benchmark, i.e. weaker RMB relative to that benchmark. It does not directly identify central-bank intent or an exogenous policy shock. Forecasts are USD/CNY in RMB per USD, so lower forecasts indicate stronger expected RMB. Constructed FD may contain retrospective information.\nThe signed model uses directional market and basket controls. Absolute-size models use absolute net cumulative market and basket controls. Their associations complement one another; this comparison is not an exact accounting decomposition or a common-design coefficient comparison. Size samples condition on realized revision direction and differ in composition.\n';
s1.speakerNotes.text=notes+'\nThe headline combines significant negative positive-FD association with signed revisions, smaller upward magnitudes and larger downward magnitudes. Negative-FD coefficients lack a similarly clear association at V=0. Nonsignificance does not establish zero effect or equality. The formal proof statement refers specifically to the signed-model absolute-coefficient equality null |beta_plus|=|beta_minus|, using the conservative maximum of both signed branch p-values. Exact saved p='+primary.p_value+'. Displayed p rounds to6decimals. Do not generalize this to every absolute-size or cross-direction asymmetry test.';
s2.speakerNotes.text=notes+'\nThe Positive net FD direction cell follows the current signed model and the consistent directional pattern of conditional upward/downward magnitudes. Its overall magnitude cell follows the nonsignificant overall absolute-size positive-FD coefficient. That is lack of evidence for an overall association, not evidence that the coefficient is exactly zero. The market direction cell uses signed market return in the signed model. Its magnitude cell uses absolute net market movement in the overall absolute-size model. Both coefficients are significant and positive. No effect-size equality, same-control decomposition or causal interpretation is asserted. The two conclusion sentences summarize these conditional patterns; they do not identify a structural information or policy channel.';
for(const s of [s1,s2])s.speakerNotes.append('\nLaTeX sources:\n'+equations.filter(e=>e.slide===p.slides.items.indexOf(s)+1).map(e=>e.latex).join('\n'));
const total=p.slides.items.length;if(total!==priorCount+2)throw Error('Exactly2new slides required');
for(let i=0;i<total;i++){const fields=p.slides.items[i].shapes.items.filter(sh=>['page','footer-page'].includes(sh.name));if(fields.length!==1)throw Error('Page field mismatch');fields[0].text=`${i+1} / ${total}`;}
await fs.writeFile(path.join(record,'equations.json'),JSON.stringify(equations,null,2)+'\n');await fs.writeFile(path.join(record,'finding_assertions.json'),JSON.stringify({assertions,primary_p_value:primary.p_value,comparison_table:cfg.comparison_table},null,2)+'\n');
const draft=path.join(build,'candidate.pptx');await(await PresentationFile.exportPptx(p)).save(draft);
const final=path.join(build,'validated','with_size_findings.pptx');await fs.mkdir(path.dirname(final),{recursive:true});
await finalizePresentation({workspaceDir:root,candidatePath:draft,finalPath:final,pythonExecutable:path.join(runtime,'python/bin/python3'),integrityValidatorPath:path.join(skill,'container_tools/inspect_presentation_package_integrity.py'),layoutValidatorPath:path.join(skill,'container_tools/inspect_presentation_layout_geometry.py'),layoutArgs:['--expected-slide-size-emu','11430000,8572500','--validate-bullet-geometry','--validate-heading-fit','--require-native-table-slide','12','--require-native-table-slide','15','--require-native-table-slide','17','--require-native-table-slide',String(priorCount+2)],explicitTotalSlideCount:total,requiredNativeTableOwnerSlides:[12,15,17,priorCount+2],requiredNativeChartOwnerSlides:[],fontPolicy:{basis:'design',families:[cfg.font_family]},verifyArtifactToolImport:true,receiptPath:path.join(record,'validation.json')});
const saved=await PresentationFile.importPptx(await FileBlob.load(final));for(let i=0;i<total;i++){const png=await saved.export({slide:saved.slides.items[i],format:'png',scale:1.25});await fs.writeFile(path.join(record,`slide-${i+1}.png`),new Uint8Array(await png.arrayBuffer()));}
for(const [f,h]of Object.entries(sourceHashes))if(hash(await fs.readFile(path.join(root,f)))!==h)throw Error('Protected source changed during presentation build');
await fs.writeFile(path.join(record,'source_check.json'),JSON.stringify({signed_model_id:signedResults.spec_id,absolute_model_id:absoluteResults.spec_id,all_finding_assertions_passed:true,saved_model_and_test_validations:'passed',primary_p_value:primary.p_value,source_sha256:sourceHashes,upstream_models_refitted:false},null,2)+'\n');
await fs.writeFile(path.join(record,'edit_record.json'),JSON.stringify({master_path:registry.current_path,before_sha256:before,source_matches_registered_hash:before===registry.sha256,snapshot:path.relative(root,snapshot),candidate:path.relative(root,final),after_sha256:hash(await fs.readFile(final)),prior_slide_count:priorCount,slide_count:total,added_slides:2,added_slide_titles:cfg.titles,equations:equations.length,native_table_slides:[12,15,17,priorCount+2],upstream_estimators_run:false,visual_review:'pending',code_sha256:hash(await fs.readFile(fileURLToPath(import.meta.url))),config_sha256:hash(await fs.readFile(cfgPath)),runtime:{node:process.version,artifact_tool:'2.8.94',mathjax:'3.2.2'}},null,2)+'\n');
console.log(JSON.stringify({validated_file:final,slides:total,new_slides:2}));
