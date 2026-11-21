import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {createRequire} from 'node:module';
import {createHash} from 'node:crypto';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
const args=process.argv.slice(2), configPath=path.resolve(root,args.includes('--config')?args[args.indexOf('--config')+1]:'report/config/cumulative_fd_slides.json');
const cfg=JSON.parse(await fs.readFile(configPath,'utf8'));
const runtime='/Users/ianwang/.cache/codex-runtimes/codex-primary-runtime/dependencies';
const skill='/Users/ianwang/.codex/plugins/cache/openai-primary-runtime/presentations/26.1013.11914/skills/presentations';
process.env.RUNTIME_NODE_MODULES=path.join(runtime,'node/node_modules');
const build=path.join(root,'tmp/cumulative_fd_slides_build');
const record=path.join(root,'report/output/cumulative_fd_slides'),mathDir=path.join(record,'equations');
await fs.mkdir(mathDir,{recursive:true});await fs.mkdir(build,{recursive:true});
const rRequire=createRequire(path.join(runtime,'node/package.json'));
const mathRequire=createRequire(path.join(root,'tmp/daily_fd_english_build/package.json'));
const {Presentation,PresentationFile,FileBlob}=await import(pathToFileURL(rRequire.resolve('@oai/artifact-tool')).href);
const sharp=rRequire('sharp');
const {mathjax}=mathRequire('mathjax-full/js/mathjax.js');const {TeX}=mathRequire('mathjax-full/js/input/tex.js');const {SVG}=mathRequire('mathjax-full/js/output/svg.js');const {liteAdaptor}=mathRequire('mathjax-full/js/adaptors/liteAdaptor.js');const {RegisterHTMLHandler}=mathRequire('mathjax-full/js/handlers/html.js');const {AllPackages}=mathRequire('mathjax-full/js/input/tex/AllPackages.js');
const adaptor=liteAdaptor();RegisterHTMLHandler(adaptor);const mathDoc=mathjax.document('',{InputJax:new TeX({packages:AllPackages}),OutputJax:new SVG({fontCache:'none'})});
const {finalizePresentation}=await import(pathToFileURL(path.join(skill,'container_tools/artifact_tool_utils.mjs')).href);
const hash=x=>createHash('sha256').update(x).digest('hex');
const registry=JSON.parse(await fs.readFile(path.join(root,cfg.cumulative_registry),'utf8'));
const dailyRegistry=JSON.parse(await fs.readFile(path.join(root,cfg.daily_registry),'utf8'));
if(registry.daily_primary.sha256!==dailyRegistry.primary.sha256)throw Error('Daily source mismatch');
const pinned=[dailyRegistry.primary,...['net','daily_absolute'].map(k=>registry.cumulative[k])];
for(const p of pinned)if(hash(await fs.readFile(path.join(root,p.path)))!==p.sha256)throw Error('Source changed: '+p.path);
const sourceCheck=JSON.parse(await fs.readFile(path.join(record,'source_check.json'),'utf8'));
if(!sourceCheck.net_matches_saved||!sourceCheck.absolute_matches_saved)throw Error('Stored source check failed');
const ppt=Presentation.create({slideSize:{width:1200,height:900}});ppt.theme.defaultFont=cfg.font_family;
function txt(s,name,content,x,y,w,h,size=28,color=cfg.colors.black,bold=false){const sh=s.shapes.add({geometry:'textbox',name,position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}});sh.text=content;sh.text.insets=0;sh.text.style={typeface:cfg.font_family,fontSize:size,color,bold};return sh;}
function rect(s,name,x,y,w,h,color){return s.shapes.add({geometry:'rect',name,position:{left:x,top:y,width:w,height:h},fill:color,line:{fill:'none',width:0}});}
function line(s,name,x1,y1,x2,y2,color='#111111',width=2){return s.shapes.add({geometry:'custom',name,position:{left:Math.min(x1,x2),top:Math.min(y1,y2),width:Math.max(Math.abs(x2-x1),1),height:Math.max(Math.abs(y2-y1),1)},fill:'none',line:{style:'solid',fill:color,width},customPaths:[{width:Math.max(Math.abs(x2-x1),1),height:Math.max(Math.abs(y2-y1),1),commands:[{moveTo:{x:x1-Math.min(x1,x2),y:y1-Math.min(y1,y2)}},{lineTo:{x:x2-Math.min(x1,x2),y:y2-Math.min(y1,y2)}}]}]});}
function circle(s,name,x,y,r,fill,stroke='#B00000'){return s.shapes.add({geometry:'ellipse',name,position:{left:x-r,top:y-r,width:2*r,height:2*r},fill,line:{style:'solid',fill:stroke,width:2}});}
function custom(s,name,points,x,y,w,h,fill,stroke,width=0,close=false){return s.shapes.add({geometry:'custom',name,position:{left:x,top:y,width:w,height:h},fill,line:{style:'solid',fill:stroke,width},customPaths:[{width:w,height:h,commands:[{moveTo:{x:points[0][0],y:points[0][1]}},...points.slice(1).map(([x,y])=>({lineTo:{x,y}})),...(close?[{close:{}}]:[])]}]});}
function frame(title,index){const s=ppt.slides.add();s.background.fill='#FFFFFF';rect(s,'header-gray',0,0,1200,36,cfg.colors.gray);rect(s,'header-red',0,0,600,36,cfg.colors.red);txt(s,'section','Construction',432,6,165,26,24,'#FFFFFF');rect(s,'title-band',0,36,1200,91,cfg.colors.title_gray);txt(s,'title',title,27,64,1150,55,40,cfg.colors.title_red);rect(s,'footer-gray',0,871,1200,29,cfg.colors.gray);rect(s,'footer-red',0,871,388,29,cfg.colors.red);txt(s,'footer-topic','Cumulative fixing deviation',26,875,355,24,20,'#FFFFFF');txt(s,'footer-section','Net and Daily Absolute',425,875,550,24,20,cfg.colors.red);txt(s,'page',`${index} / 2`,1105,875,85,24,20,cfg.colors.red);return s;}
const equations=[];
async function equation(s,name,tex,cx,y,maxW,height,color='#111111'){
 const node=mathDoc.convert(tex,{display:true});const outer=adaptor.outerHTML(node);if(outer.includes('data-mjx-error'))throw Error('LaTeX rendering failed');let svg=outer.slice(outer.indexOf('<svg'),outer.lastIndexOf('</svg>')+6);const vb=svg.match(/viewBox="([^"]+)"/)[1].split(/\s+/).map(Number);const w=Math.min(maxW,height*vb[2]/vb[3]),h=w*vb[3]/vb[2];svg=svg.replace(/width="[^"]*"/,'width="'+Math.ceil(w*3)+'"').replace(/height="[^"]*"/,'height="'+Math.ceil(h*3)+'"').replaceAll('currentColor',color);await fs.writeFile(path.join(mathDir,name+'.tex'),tex+'\n');await fs.writeFile(path.join(mathDir,name+'.svg'),svg);const png=await sharp(Buffer.from(svg)).png().toBuffer();await fs.writeFile(path.join(mathDir,name+'.png'),png);s.images.add({name,blob:png.buffer.slice(png.byteOffset,png.byteOffset+png.byteLength),contentType:'image/png',alt:'LaTeX: '+tex,fit:'contain',position:{left:cx-w/2,top:y,width:w,height:h}});equations.push({name,slide:ppt.slides.items.indexOf(s)+1,latex:tex,position:{left:cx-w/2,top:y,width:w,height:h}});
}
const s1=frame('From Daily to Cumulative FD',1);
txt(s1,'pair','Define an interval for each institution and forecast target.',64,180,1080,48,31);
txt(s1,'reset-label','Last forecast reset',70,276,360,41,29,cfg.colors.red);
txt(s1,'observation-label','Current observation',858,276,315,41,29,cfg.colors.red);
line(s1,'timeline',142,360,1072,360,'#555555',2);
line(s1,'included-timeline',292,360,912,360,cfg.colors.red,5);
for(const [idx,x]of [292,447,602,757,912].entries())circle(s1,'included-day-'+idx,x,360,8,cfg.colors.red);
circle(s1,'excluded-reset',142,360,10,'#FFFFFF','#555555');circle(s1,'excluded-observation',1072,360,10,'#FFFFFF','#555555');
await equation(s1,'reset-r',String.raw`r`,142,399,70,34);
await equation(s1,'observation-t',String.raw`t`,1072,399,70,34);
await equation(s1,'included-daily-deviations',String.raw`d_{r+1},\quad \ldots,\quad d_{t-1}`,602,400,660,38,cfg.colors.red);
txt(s1,'interval-prose','Include fixing days after the reset and before the observation.',110,490,1060,44,28);
await equation(s1,'interval-and-daily-definition',String.raw`\mathcal I_t=\{\tau:r<\tau<t\},\qquad d_\tau:\ \text{daily FD in log bp}`,600,570,1050,44);
txt(s1,'same-interval','Both cumulative measures use this same interval.',110,673,1060,42,29);
txt(s1,'missing-rule','Any missing daily FD makes the whole interval unavailable.',64,761,1100,40,27,cfg.colors.red);
txt(s1,'fixing-index-note','Indices follow the fixing calendar. Both endpoint dates are excluded.',64,822,1100,32,22,'#555555');
const s2=frame('Two Ways to Accumulate the Same Daily FD',2);
txt(s2,'logscale','Log fixing',68,172,250,34,25,'#555555');
line(s2,'actual-legend',548,188,597,188,'#111111',3);txt(s2,'actual-legend-text','Actual',611,170,155,36,26);
line(s2,'predicted-legend',797,188,847,188,'#7F7F7F',3);txt(s2,'predicted-legend-text','Predicted',861,170,220,36,26,'#666666');
const p=cfg.schematic,n=p.samples,w=900,h=290,x0=150,y0=210,mid=(n-1)/2;
if(n%2!==1)throw Error('Schematic must have a central crossing');
const xs=Array.from({length:n},(_,i)=>i/(n-1));
const base=xs.map(u=>[u*w,p.predicted_offset-p.predicted_hump*Math.sin(Math.PI*u)+p.predicted_trend*u]);
const actual=xs.map((u,i)=>[u*w,base[i][1]-p.gap_amplitude*Math.sin(2*Math.PI*u)]);
custom(s2,'positive-shaded-gap',[...actual.slice(0,mid+1),...base.slice(0,mid+1).reverse()],x0,y0,w,h,cfg.colors.positive_area,'none',0,true);
custom(s2,'negative-shaded-gap',[...actual.slice(mid),...base.slice(mid).reverse()],x0,y0,w,h,cfg.colors.negative_area,'none',0,true);
line(s2,'log-axis',x0,y0+15,x0,y0+h,'#555555',2);line(s2,'fixing-day-axis',x0,y0+h,x0+w+30,y0+h,'#555555',2);
custom(s2,'predicted-log-fixing-curve',base,x0,y0,w,h,'none','#7F7F7F',3);
custom(s2,'actual-log-fixing-curve',actual,x0,y0,w,h,'none','#111111',3.3);
await equation(s2,'positive-area',String.raw`A_+`,365,278,110,37,cfg.colors.red);
await equation(s2,'negative-area-magnitude',String.raw`A_-`,828,356,110,37,'#333333');
txt(s2,'fixing-day-label','Fixing day',978,511,170,32,23,'#555555');
txt(s2,'positive-area-definition','Positive gaps',228,516,340,35,25,cfg.colors.red);
txt(s2,'negative-area-definition','Negative gap magnitudes',643,516,440,35,25,'#444444');
txt(s2,'net-heading','Net cumulative FD',68,595,520,41,30,cfg.colors.red,true);
txt(s2,'absolute-heading','Daily Absolute cumulative FD',640,595,540,41,30,cfg.colors.red,true);
await equation(s2,'net-cumulative-rule',String.raw`\begin{aligned}Z_t^{\mathrm{Net}}&=\sum_{\tau\in\mathcal I_t}d_\tau\\&=A_+-A_-\end{aligned}`,323,651,490,87);
await equation(s2,'absolute-cumulative-rule',String.raw`\begin{aligned}Z_t^{\mathrm{Abs}}&=\sum_{\tau\in\mathcal I_t}|d_\tau|\\&=A_++A_-\end{aligned}`,909,651,490,87);
txt(s2,'net-intuition','Positive and negative gaps offset.',68,759,530,39,25);
txt(s2,'absolute-intuition','Add every daily gap\u2019s magnitude.',640,759,540,39,25);
txt(s2,'schematic-disclosure','Schematic. Shading illustrates daily sums on the log scale.',64,824,1100,31,22,'#555555');
const notes=[
 'FD means Fixing Deviation. This deck explains the two unnormalized cumulative measures: Net and Daily Absolute. The separate Daily Absolute Intensity (Daily Absolute divided by expected fixing days) is not the second measure here.',
 'The interval is specific to institution i, forecast target T and observation date t. The previous reset r is inherited from the canonical packaged panel. Slide indices are fixing-day positions, not natural dates. Required dates are strictly after r through the previous fixing day t-1. Both r and t are excluded. Cumulative views include eligible revision and nonrevision observations, retaining the configured maximum horizon. This is not a global running sum from the beginning of the dataset and does not pool institutions or forecast targets.',
 'Daily d is the selected daily FD in log basis points:10000 times log(actual fixing / model-implied fixing). All formulas use the same complete interval. Net sums d. Daily Absolute sums abs(d) separately each day. Absolute values are applied before summation. In general sum(abs(d)) differs from abs(sum(d)).',
 'A_plus is sum(max(d,0)) over the required interval. A_minus is sum(max(-d,0)), a NONNEGATIVE magnitude. Hence Net=A_plus-A_minus and Daily Absolute=A_plus+A_minus. Net can be positive,zero or negative. Daily Absolute is nonnegative and is at least abs(Net). Positive and negative log-fixing gaps in the drawing are schematic and are NOT empirical estimates or real sample values. The shaded areas motivate the daily discrete sums; they are not a change from the discrete source algorithm to a continuous-time integral. Both measures use identical daily inputs and intervals.',
 'The right-hand drawing in the user image motivates actual and model-implied fixing curves that cross. To match the FD definition, this deck uses LOG fixing levels, not raw exchange-rate distances. The native curve paths and shaded polygons are an editable explanatory diagram. The samples and curve parameters in config are graphic coordinates only, not research observations. No numbers are inferred from the photograph, and its handwriting is treated as reference content rather than operational instructions.',
 'If any required daily FD is missing, the full interval is unavailable. Missing values are not replaced by zeros and partial sums are not accepted. Undefined previous reset also leaves cumulative FD undefined. Inherited empty-interval and first-residual rules remain unchanged. Cumulation does not remove retrospective information in warm-up fills or interpolation, and does not identify exogenous policy shocks.',
 'A read-only arithmetic check used one existing complete interval: '+JSON.stringify(sourceCheck.selected_row)+'. Direct Net='+sourceCheck.net_direct_sum_bp+' logbp and Daily Absolute='+sourceCheck.daily_absolute_direct_sum_bp+' logbp match the stored panels. This empirical check is not the diagram data and is not shown on the slides.',
 'Research specification: '+cfg.specification,
 'Shared source constructor: '+cfg.constructor,
 'Selected daily registry: '+cfg.daily_registry,
 'Selected cumulative registry: '+cfg.cumulative_registry,
 'Visual style reference: '+cfg.style_reference,
 'User visual reference (right-hand sketch): '+cfg.user_sketch
].join('\n\n');
for(let i=0;i<2;i++)ppt.slides.items[i].speakerNotes.text=notes+'\n\nLaTeX source on this slide:\n'+equations.filter(e=>e.slide===i+1).map(e=>e.latex).join('\n');
await fs.writeFile(path.join(record,'equations.json'),JSON.stringify(equations,null,2)+'\n');
await fs.writeFile(path.join(record,'schematic_geometry.json'),JSON.stringify({schematic_only:true,coordinate_units:'slide pixels, not research data',actual_points:actual,predicted_points:base,positive_gap_coordinates_are_above_predicted:true,negative_gap_coordinates_are_below_predicted:true},null,2)+'\n');
await fs.mkdir(path.dirname(path.join(root,cfg.final_path)),{recursive:true});const draft=path.join(build,'candidate.pptx');await(await PresentationFile.exportPptx(ppt)).save(draft);
await finalizePresentation({workspaceDir:root,candidatePath:draft,finalPath:path.join(root,cfg.final_path),pythonExecutable:path.join(runtime,'python/bin/python3'),integrityValidatorPath:path.join(skill,'container_tools/inspect_presentation_package_integrity.py'),layoutValidatorPath:path.join(skill,'container_tools/inspect_presentation_layout_geometry.py'),layoutArgs:['--expected-slide-size-emu','11430000,8572500','--validate-bullet-geometry','--validate-heading-fit'],explicitTotalSlideCount:2,requiredNativeTableOwnerSlides:[],requiredNativeChartOwnerSlides:[],fontPolicy:{basis:'design',families:[cfg.font_family]},verifyArtifactToolImport:true,receiptPath:path.join(record,path.basename(cfg.final_path)+'.validation.json')});
const final=await PresentationFile.importPptx(await FileBlob.load(path.join(root,cfg.final_path)));
for(let i=0;i<2;i++){const png=await final.export({slide:final.slides.items[i],format:'png',scale:1.4});await fs.writeFile(path.join(root,cfg.preview_paths[i]),new Uint8Array(await png.arrayBuffer()));}
const identities={};for(const f of [cfg.daily_registry,cfg.cumulative_registry,cfg.specification,cfg.constructor,cfg.style_reference,cfg.user_sketch,path.relative(root,configPath),path.relative(root,fileURLToPath(import.meta.url)),...pinned.map(p=>p.path)])identities[f]=hash(await fs.readFile(path.resolve(root,f)));
await fs.writeFile(path.join(record,'provenance.json'),JSON.stringify({spec_id:cfg.spec_id,generated_at:new Date().toISOString(),effective_config:cfg,source_sha256:identities,source_interval_arithmetic_checked:true,schematic_is_empirical:false,native_editable_diagram:true,equation_count:equations.length,render_only:true,models_refitted:false,visual_review:'pending',runtime:{node:process.version,artifact_tool:'2.8.94',mathjax:'3.2.2'},output_sha256:hash(await fs.readFile(path.join(root,cfg.final_path)))},null,2)+'\n');
console.log(JSON.stringify({pptx:cfg.final_path,previews:cfg.preview_paths,equations:equations.length}));
