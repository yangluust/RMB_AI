import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {createRequire} from 'node:module';
import {createHash} from 'node:crypto';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
const cfgPath=path.join(root,'report/config/normalized_absolute_fd_slide.json');
const cfg=JSON.parse(await fs.readFile(cfgPath,'utf8'));
const hash=b=>createHash('sha256').update(b).digest('hex');
const json=async rel=>JSON.parse(await fs.readFile(path.join(root,rel),'utf8'));
const registry=await json(cfg.master_registry),results=await json(cfg.results),metadata=await json(cfg.run_metadata),validation=await json(cfg.validation),design=await json(cfg.design);
if(validation.status!=='passed'||validation.run_metadata_sha256!==hash(await fs.readFile(path.join(root,cfg.run_metadata))))throw Error('Saved validation identity mismatch');
if(metadata.numerical_output_sha256[cfg.results]!==hash(await fs.readFile(path.join(root,cfg.results))))throw Error('Saved result identity mismatch');
if(design.focal_variable.variant!=='daily_absolute_intensity'||design.duration_control.include)throw Error('Unexpected focal variable or duration controls');
const models=Object.values(results.models),mainTerm='fd_intensity_bp_per_fixing_day',interactionTerm='fd_intensity_x_volatility';
const coefficient=(m,t)=>{const c=m.coefficients.find(x=>x.term===t);if(!c)throw Error('Missing '+t);return c;};
const mainSig=models.filter(m=>coefficient(m,mainTerm).p_value<.05),interSig=Object.entries(results.models).filter(([k,m])=>coefficient(m,interactionTerm).p_value<.05);
if(models.length!==7||mainSig.length!==0||interSig.length!==1||interSig[0][0]!=='signed_revision')throw Error('Approved findings no longer hold');
const interaction=coefficient(results.models.signed_revision,interactionTerm);
const record=path.join(root,cfg.record_directory),build=path.join(root,cfg.build_directory);await fs.mkdir(path.join(record,'equations'),{recursive:true});await fs.mkdir(build,{recursive:true});
const sourceFiles=[cfg.results,cfg.run_metadata,cfg.validation,cfg.design,cfg.meeting_notes,cfg.meeting_transcript];
const sourceHashes={};for(const f of sourceFiles)sourceHashes[f]=hash(await fs.readFile(path.join(root,f)));
const master=path.join(root,registry.current_path),bytes=await fs.readFile(master),before=hash(bytes);
const snapshot=path.join(root,registry.history_directory,`before_normalized_absolute_fd_${before.slice(0,12)}.pptx`);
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
if(p.slides.items.some(s=>s.shapes.items.some(sh=>String(sh.text??'')===cfg.titles[0])))throw Error('Alternative FD slide already present; edit current deck instead of duplicating');
function rect(s,name,x,y,w,h,fill){return s.shapes.add({geometry:'rect',name,position:{left:x,top:y,width:w,height:h},fill,line:{fill:'none',width:0}});}
function txt(s,name,value,x,y,w,h,size=28,color='#111111',bold=false,align='left'){const sh=s.shapes.add({geometry:'textbox',name,position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}});sh.text=value;sh.text.insets=0;sh.text.style={typeface:cfg.font_family,fontSize:size,color,bold,alignment:align};return sh;}
function frame(title){const s=p.slides.add();s.background.fill='#FFFFFF';rect(s,'header-gray',0,0,1200,36,'#D9D9D9');rect(s,'header-red',0,0,600,36,'#B00000');txt(s,'section','Baseline',451,6,146,26,24,'#FFFFFF');rect(s,'title-band',0,36,1200,91,'#F2F2F2');txt(s,'title',title,27,64,1150,55,40,'#CC0000');rect(s,'footer-gray',0,871,1200,29,'#D9D9D9');rect(s,'footer-red',0,871,388,29,'#B00000');txt(s,'footer-subject','Alternative FD measure',26,875,355,24,20,'#FFFFFF');txt(s,'footer-section','Net cumulative fixing deviation',425,875,550,24,20,'#B00000');txt(s,'page','',1105,875,85,24,20,'#B00000');return s;}
const equations=[];
async function eq(s,name,tex,cx,y,maxW,height,color='#111111'){
 const outer=adaptor.outerHTML(mathDoc.convert(tex,{display:true}));if(outer.includes('data-mjx-error'))throw Error('LaTeX error: '+name);let svg=outer.slice(outer.indexOf('<svg'),outer.lastIndexOf('</svg>')+6);const vb=svg.match(/viewBox="([^"]+)"/)[1].split(/\s+/).map(Number);const w=Math.min(maxW,height*vb[2]/vb[3]),h=w*vb[3]/vb[2];svg=svg.replace(/width="[^"]*"/,'width="'+Math.ceil(w*3)+'"').replace(/height="[^"]*"/,'height="'+Math.ceil(h*3)+'"').replaceAll('currentColor',color);const stem=path.join(record,'equations',name);await fs.writeFile(stem+'.tex',tex+'\n');await fs.writeFile(stem+'.svg',svg);const png=await sharp(Buffer.from(svg)).png().toBuffer();await fs.writeFile(stem+'.png',png);s.images.add({name,blob:png.buffer.slice(png.byteOffset,png.byteOffset+png.byteLength),contentType:'image/png',fit:'contain',alt:'LaTeX: '+tex,position:{left:cx-w/2,top:y,width:w,height:h}});equations.push({slide:p.slides.items.indexOf(s)+1,name,latex:tex,position:{left:cx-w/2,top:y,width:w,height:h}});
}

const slide=frame(cfg.titles[0]);
txt(slide,'setup',cfg.copy.setup,64,166,1080,48,28);
await eq(slide,'normalized-absolute-fd',String.raw`Z^{\mathrm{abs,avg}}_{iTt}=\frac{\sum_{\tau\in I_{iTt}}\lvert FD_\tau\rvert}{N_{iTt}}`,600,238,730,88);
await eq(slide,'fixing-days-definition',String.raw`N_{iTt}:\ \text{number of fixing days in the interval}`,600,346,900,27,'#555555');
txt(slide,'main-result',cfg.copy.main,64,428,1080,48,32,'#111111',true);
txt(slide,'interaction-result',cfg.copy.interaction,64,501,1080,47,29);
await eq(slide,'signed-interaction',String.raw`Z^{\mathrm{abs,avg}}\!\times V:\quad\widehat{\delta}=`+interaction.estimate.toFixed(2)+String.raw`,\quad p=`+interaction.p_value.toFixed(4),600,565,900,39);
txt(slide,'multiple-testing-caution',cfg.copy.chance,64,638,1080,43,25,'#555555');
txt(slide,'conclusion',cfg.copy.takeaway,64,748,1080,55,34,'#B00000',true);
txt(slide,'comparison-limits',cfg.copy.footnote,64,837,1080,29,21,'#555555');
slide.speakerNotes.text='Source results: '+cfg.results+'. Saved run and independent validation identities were checked. Exact settings: '+cfg.design+'.\nThe alternative uses the sum of DAILY absolute FD divided by expected fixing days in the same reset interval. It is not the absolute value of the net cumulative sum. Units are log bp per fixing day. N is positive interval_expected_days and I is the previously defined included fixing-day interval. No extra duration regressor or second normalization is used. There are seven models: overall/upward/downward revision probabilities, signed conditional revision, and overall/upward/downward conditional absolute size. V is the inherited standardized lagged 20-fixing-day market volatility.\nAll seven FD main-coefficient p-values exceed0.05 at V=0. Among the seven interaction coefficients, only signed_revision is nominally significant. Exact coefficient='+interaction.estimate+', SE='+interaction.clustered_standard_error+', unadjusted p='+interaction.p_value+'. Displayed coefficient rounds to2decimals and p to4decimals. The interaction does not establish a significant total FD marginal effect at any particular positive V. Full interaction covariance is needed for that inference.\nThe fourteen coefficient tests (seven main plus seven interaction) are correlated, and this slide does not assume independence, compute an adjusted p-value, or report a newly conducted multiple-testing test. An isolated nominal result may reflect sampling variation. It is not evidence of p-hacking, which is an inference about an undisclosed analysis-selection process. No such behavior has been established. Nonsignificance does not prove zero response.\nComparison with net cumulative FD is suggestive. Parent samples differ (normalized probability N=158132 versus net N=163419, conditional signed/overall magnitude3165versus3172). Net signed revision uses directional R/B while this alternative signed model retains absolute R/B. This is not a matched-sample, common-control coefficient test, identified causal policy response, or proof of exclusive explanatory power. The alternative also removes sign information and normalizes by duration, so their separate contributions are not isolated.\nMeeting motivation is based on saved transcription '+cfg.meeting_transcript+' at52:00-54:01 and '+cfg.meeting_notes+': the professor asks for signed net accumulation and accumulation of daily absolute deviations. Duration normalization is the later user-confirmed choice, not a separately verified instruction attributed to the recording.\nLaTeX sources:\n'+equations.map(e=>e.latex).join('\n');
const total=p.slides.items.length;if(total!==priorCount+1)throw Error('Exactly one new slide required');
for(let i=0;i<total;i++){const fields=p.slides.items[i].shapes.items.filter(sh=>['page','footer-page'].includes(sh.name));if(fields.length!==1)throw Error('Page field mismatch');fields[0].text=`${i+1} / ${total}`;}
await fs.writeFile(path.join(record,'equations.json'),JSON.stringify(equations,null,2)+'\n');
await fs.writeFile(path.join(record,'source_check.json'),JSON.stringify({model_count:models.length,significant_main_coefficients:mainSig.length,significant_interactions:interSig.map(([k])=>k),signed_interaction:interaction,unadjusted_tests:models.length*2,source_sha256:sourceHashes,models_refitted:false,comparison:'suggestive; different samples and signed controls',p_hacking_established:false},null,2)+'\n');
const draft=path.join(build,'candidate.pptx');await(await PresentationFile.exportPptx(p)).save(draft);const final=path.join(build,'validated','with_normalized_absolute_fd.pptx');await fs.mkdir(path.dirname(final),{recursive:true});const tables=[13,16,18,20,21];
await finalizePresentation({workspaceDir:root,candidatePath:draft,finalPath:final,pythonExecutable:path.join(runtime,'python/bin/python3'),integrityValidatorPath:path.join(skill,'container_tools/inspect_presentation_package_integrity.py'),layoutValidatorPath:path.join(skill,'container_tools/inspect_presentation_layout_geometry.py'),layoutArgs:['--expected-slide-size-emu','11430000,8572500','--validate-bullet-geometry','--validate-heading-fit',...tables.flatMap(n=>['--require-native-table-slide',String(n)])],explicitTotalSlideCount:total,requiredNativeTableOwnerSlides:tables,requiredNativeChartOwnerSlides:[],fontPolicy:{basis:'design',families:[cfg.font_family]},verifyArtifactToolImport:true,receiptPath:path.join(record,'validation_v2.json')});
const saved=await PresentationFile.importPptx(await FileBlob.load(final));for(let i=0;i<total;i++){const png=await saved.export({slide:saved.slides.items[i],format:'png',scale:1.25});await fs.writeFile(path.join(record,`slide-${i+1}.png`),new Uint8Array(await png.arrayBuffer()));}
for(const [f,h]of Object.entries(sourceHashes))if(hash(await fs.readFile(path.join(root,f)))!==h)throw Error('Source changed during presentation build');
await fs.writeFile(path.join(record,'edit_record.json'),JSON.stringify({master_path:registry.current_path,before_sha256:before,source_matches_registered_hash:before===registry.sha256,snapshot:path.relative(root,snapshot),candidate:path.relative(root,final),after_sha256:hash(await fs.readFile(final)),prior_slide_count:priorCount,slide_count:total,added_slide:total,title:cfg.titles[0],models_refitted:false,visual_review:'pending',code_sha256:hash(await fs.readFile(fileURLToPath(import.meta.url))),config_sha256:hash(await fs.readFile(cfgPath))},null,2)+'\n');
console.log(JSON.stringify({validated_file:final,slides:total,new_slides:1}));
