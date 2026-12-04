import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {createRequire} from 'node:module';
import {createHash} from 'node:crypto';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
const hash=b=>createHash('sha256').update(b).digest('hex');
const registry=JSON.parse(await fs.readFile(path.join(root,'report/config/presentation_master.json'),'utf8'));
if(registry.prior_forecast_label)throw Error('Prior forecast label correction already applied');
const cfg=JSON.parse(await fs.readFile(path.join(root,'report/config/probability_size_findings_slides.json'),'utf8'));
const row=cfg.slide_one.rows.find(r=>r.term==='prior_forecast_log');
if(row.latex!=='P_{iT,t-1}')throw Error('Unexpected prior symbol');
const record=path.join(root,'report/output/presentation_master/prior_forecast_label'),build=path.join(root,'tmp/fd_prior_forecast_label');
await fs.mkdir(path.join(record,'equations'),{recursive:true});await fs.mkdir(build,{recursive:true});
const master=path.join(root,registry.current_path),bytes=await fs.readFile(master),before=hash(bytes);
const snapshot=path.join(root,registry.history_directory,`before_prior_forecast_label_${before.slice(0,12)}.pptx`);
try{await fs.writeFile(snapshot,bytes,{flag:'wx'});}catch(e){if(e.code!=='EEXIST'||hash(await fs.readFile(snapshot))!==before)throw e;}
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
function rect(s,name,x,y,w,h,fill){return s.shapes.add({geometry:'rect',name,position:{left:x,top:y,width:w,height:h},fill,line:{fill:'none',width:0}});}
function txt(s,name,value,x,y,w,h,size=28,color='#111111',bold=false,align='left'){const sh=s.shapes.add({geometry:'textbox',name,position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}});sh.text=value;sh.text.insets=0;sh.text.style={typeface:cfg.font_family,fontSize:size,color,bold,alignment:align};return sh;}
function frame(title){const s=p.slides.add();s.background.fill='#FFFFFF';rect(s,'header-gray',0,0,1200,36,'#D9D9D9');rect(s,'header-red',0,0,600,36,'#B00000');txt(s,'section','Findings',451,6,146,26,24,'#FFFFFF');rect(s,'title-band',0,36,1200,91,'#F2F2F2');txt(s,'title',title,27,64,1150,55,40,'#CC0000');rect(s,'footer-gray',0,871,1200,29,'#D9D9D9');rect(s,'footer-red',0,871,388,29,'#B00000');txt(s,'footer-subject','Forecast revision size',26,875,355,24,20,'#FFFFFF');txt(s,'footer-section','Net cumulative fixing deviation',425,875,550,24,20,'#B00000');txt(s,'page','',1105,875,85,24,20,'#B00000');return s;}
const equations=[];
async function eq(s,name,tex,cx,y,maxW,height,color='#111111'){
 const outer=adaptor.outerHTML(mathDoc.convert(tex,{display:true}));if(outer.includes('data-mjx-error'))throw Error('LaTeX error: '+name);let svg=outer.slice(outer.indexOf('<svg'),outer.lastIndexOf('</svg>')+6);const vb=svg.match(/viewBox="([^"]+)"/)[1].split(/\s+/).map(Number);const w=Math.min(maxW,height*vb[2]/vb[3]),h=w*vb[3]/vb[2];svg=svg.replace(/width="[^"]*"/,'width="'+Math.ceil(w*3)+'"').replace(/height="[^"]*"/,'height="'+Math.ceil(h*3)+'"').replaceAll('currentColor',color);const stem=path.join(record,'equations',name);await fs.writeFile(stem+'.tex',tex+'\n');await fs.writeFile(stem+'.svg',svg);const png=await sharp(Buffer.from(svg)).png().toBuffer();await fs.writeFile(stem+'.png',png);s.images.add({name,blob:png.buffer.slice(png.byteOffset,png.byteOffset+png.byteLength),contentType:'image/png',fit:'contain',alt:'LaTeX: '+tex,position:{left:cx-w/2,top:y,width:w,height:h}});equations.push({slide:p.slides.items.indexOf(s)+1,name,latex:tex,position:{left:cx-w/2,top:y,width:w,height:h}});
}

if(priorCount!==21)throw Error('Unexpected slide count');
const slide=p.slides.getItem(19);
if(!slide.shapes.items.some(sh=>String(sh.text??'')===cfg.titles[0]))throw Error('Target title differs');
const table=slide.tables.items[0];if(!table)throw Error('Expected native comparison table');
if(slide.images.items.some(im=>im.alt==='LaTeX: '+row.latex))throw Error('Label already embedded');
await eq(slide,'prior-forecast-label',row.latex,453,568,row.latex_width,29);
slide.speakerNotes.append('\nPrior forecast notation: P_{iT,t-1} is the natural logarithm of the institution own prior forecast for the same target, consistent with the baseline regression equations. LaTeX source: '+row.latex);
const candidate=path.join(build,'candidate.pptx'),final=path.join(build,'validated','with_prior_forecast_label.pptx');await fs.mkdir(path.dirname(final),{recursive:true});
await(await PresentationFile.exportPptx(p)).save(candidate);
const tables=[12,15,17,19,20];
await finalizePresentation({workspaceDir:root,candidatePath:candidate,finalPath:final,pythonExecutable:path.join(runtime,'python/bin/python3'),integrityValidatorPath:path.join(skill,'container_tools/inspect_presentation_package_integrity.py'),layoutValidatorPath:path.join(skill,'container_tools/inspect_presentation_layout_geometry.py'),layoutArgs:['--expected-slide-size-emu','11430000,8572500','--validate-bullet-geometry','--validate-heading-fit',...tables.flatMap(n=>['--require-native-table-slide',String(n)])],explicitTotalSlideCount:21,requiredNativeTableOwnerSlides:tables,requiredNativeChartOwnerSlides:[],fontPolicy:{basis:'design',families:[cfg.font_family]},verifyArtifactToolImport:true,receiptPath:path.join(record,'validation.json')});
const saved=await PresentationFile.importPptx(await FileBlob.load(final));for(let i=0;i<21;i++){const png=await saved.export({slide:saved.slides.items[i],format:'png',scale:1.25});await fs.writeFile(path.join(record,`slide-${i+1}.png`),new Uint8Array(await png.arrayBuffer()));}
await fs.writeFile(path.join(record,'equations.json'),JSON.stringify(equations,null,2)+'\n');
await fs.writeFile(path.join(record,'edit_record.json'),JSON.stringify({master:registry.current_path,before_sha256:before,source_matches_registry:before===registry.sha256,snapshot:path.relative(root,snapshot),candidate:path.relative(root,final),after_sha256:hash(await fs.readFile(final)),slide_count:21,changed_slide:20,annotation_id:'annotation-mvb4wvvu-1',added_latex:row.latex,position:equations[0].position,table_changed:false,upstream_models_run:false,visual_review:'pending',code_sha256:hash(await fs.readFile(fileURLToPath(import.meta.url)))},null,2)+'\n');
console.log(JSON.stringify({candidate:final,changed_slide:20,added_label:row.latex}));
