import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {createRequire} from 'node:module';
import {createHash} from 'node:crypto';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
const args=process.argv.slice(2);
const configPath=path.resolve(root,args.includes('--config')?args[args.indexOf('--config')+1]:'report/config/daily_fd_english_slides.json');
const cfg=JSON.parse(await fs.readFile(configPath,'utf8'));
const runtime='/Users/ianwang/.cache/codex-runtimes/codex-primary-runtime/dependencies';
const skill='/Users/ianwang/.codex/plugins/cache/openai-primary-runtime/presentations/26.1013.11914/skills/presentations';
process.env.RUNTIME_NODE_MODULES=path.join(runtime,'node/node_modules');
const build=path.join(root,'tmp/daily_fd_english_build');
const record=path.join(root,'report/output/daily_fd_english_slides');
const mathDir=path.join(record,'equations');
await fs.mkdir(mathDir,{recursive:true});
const runtimeRequire=createRequire(path.join(runtime,'node/package.json'));
const localRequire=createRequire(path.join(build,'package.json'));
const {Presentation,PresentationFile,FileBlob}=await import(pathToFileURL(runtimeRequire.resolve('@oai/artifact-tool')).href);
const sharp=runtimeRequire('sharp');
const {mathjax}=localRequire('mathjax-full/js/mathjax.js');
const {TeX}=localRequire('mathjax-full/js/input/tex.js');
const {SVG}=localRequire('mathjax-full/js/output/svg.js');
const {liteAdaptor}=localRequire('mathjax-full/js/adaptors/liteAdaptor.js');
const {RegisterHTMLHandler}=localRequire('mathjax-full/js/handlers/html.js');
const {AllPackages}=localRequire('mathjax-full/js/input/tex/AllPackages.js');
const adaptor=liteAdaptor();RegisterHTMLHandler(adaptor);
const mathDoc=mathjax.document('',{InputJax:new TeX({packages:AllPackages}),OutputJax:new SVG({fontCache:'none'})});
const {finalizePresentation}=await import(pathToFileURL(path.join(skill,'container_tools/artifact_tool_utils.mjs')).href);
const hash=x=>createHash('sha256').update(x).digest('hex');
function parseCSV(s){let out=[],row=[],cell='',q=false;for(let i=0;i<s.length;i++){let c=s[i];if(c==='"'){if(q&&s[i+1]==='"'){cell+='"';i++;}else q=!q;}else if(c===','&&!q){row.push(cell);cell='';}else if(c==='\n'&&!q){row.push(cell.replace(/\r$/,''));out.push(row);row=[];cell='';}else cell+=c;}if(cell||row.length){row.push(cell);out.push(row);}const h=out.shift();return out.filter(r=>r.length===h.length).map(r=>Object.fromEntries(h.map((k,i)=>[k,r[i]])));}
const registry=JSON.parse(await fs.readFile(path.join(root,cfg.daily_registry),'utf8'));
const bytes=await fs.readFile(path.join(root,registry.primary.path));
if(hash(bytes)!==registry.primary.sha256)throw Error('Selected daily hash mismatch');
const rows=parseCSV(bytes.toString());
const counts=Object.fromEntries([...new Set(rows.map(r=>r.fd_origin))].map(k=>[k,rows.filter(r=>r.fd_origin===k).length]));
const stages=[counts.out_of_sample_rolling];stages.push(stages[0]+counts.in_sample_warmup);stages.push(stages[1]+counts.linear_cpr_level_interpolation);stages.push(stages[2]+counts.in_sample_short_segment);
if(stages.at(-1)!==registry.available_dates)throw Error('Coverage mismatch');
for(const r of rows.filter(r=>r.fd_origin!=='unavailable'))if(Math.abs(10000*Math.log(+r.actual_fixing_usdcny/+r.predicted_fixing_usdcny)-Number(r.daily_fd_bp))>1e-8)throw Error('Residual identity');
const fmt=n=>n.toLocaleString('en-US');
const ppt=Presentation.create({slideSize:{width:cfg.slide_size_px[0],height:cfg.slide_size_px[1]}});
ppt.theme.defaultFont=cfg.font_family;
function txt(s,name,content,x,y,w,h,size=29,color=cfg.colors.black,bold=false){const sh=s.shapes.add({geometry:'textbox',name,position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}});sh.text=content;sh.text.insets=0;sh.text.style={typeface:cfg.font_family,fontSize:size,color,bold};return sh;}
function band(s,name,x,y,w,h,color){return s.shapes.add({geometry:'rect',name,position:{left:x,top:y,width:w,height:h},fill:color,line:{fill:'none',width:0}});}
function frame(title,index){const s=ppt.slides.add();s.background.fill='#FFFFFF';band(s,'reference-header-gray',0,0,1200,36,cfg.colors.header_gray);band(s,'reference-header-red',0,0,600,36,cfg.colors.red);txt(s,'section','Sample',491,6,105,26,24,'#FFFFFF');band(s,'reference-title-band',0,36,1200,91,cfg.colors.title_gray);txt(s,'title',title,27,64,1150,55,40,cfg.colors.title_red);band(s,'reference-footer-gray',0,871,1200,29,cfg.colors.header_gray);band(s,'reference-footer-red',0,871,388,29,cfg.colors.red);txt(s,'footer-subject','Daily fixing deviation',26,875,350,24,20,'#FFFFFF');txt(s,'footer-topic','Construction',426,875,390,24,20,cfg.colors.red);txt(s,'footer-page',`${index} / 2`,1105,875,85,24,20,cfg.colors.red);return s;}
const equations=[];
async function equation(s,name,tex,cx,y,maxW,height){
 await fs.writeFile(path.join(mathDir,name+'.tex'),tex+'\n');
 const node=mathDoc.convert(tex,{display:true});
 const outer=adaptor.outerHTML(node);let svg=outer.slice(outer.indexOf('<svg'),outer.lastIndexOf('</svg>')+6);
 if(outer.includes('data-mjx-error'))throw Error('LaTeX rendering error');
 const vb=svg.match(/viewBox="([^"]+)"/)[1].split(/\s+/).map(Number);
 const w=Math.min(maxW,height*vb[2]/vb[3]),h=w*vb[3]/vb[2];
 svg=svg.replace(/width="[^"]*"/,'width="'+Math.ceil(w*3)+'"').replace(/height="[^"]*"/,'height="'+Math.ceil(h*3)+'"').replaceAll('currentColor','#111111');
 await fs.writeFile(path.join(mathDir,name+'.svg'),svg);
 const png=await sharp(Buffer.from(svg)).png().toBuffer();await fs.writeFile(path.join(mathDir,name+'.png'),png);
 const blob=png.buffer.slice(png.byteOffset,png.byteOffset+png.byteLength);
 s.images.add({name,blob,contentType:'image/png',alt:'LaTeX: '+tex,fit:'contain',position:{left:cx-w/2,top:y,width:w,height:h}});
 equations.push({name,latex:tex,slide:ppt.slides.items.indexOf(s)+1,source: path.relative(root,path.join(mathDir,name+'.tex')),position:{x:cx-w/2,y,width:w,height:h}});
}
const s1=frame('Daily Fixing Deviation: Training Periods',1);
txt(s1,'definition-heading','Daily fixing deviation',62,180,1076,42,31,cfg.colors.black,true);
await equation(s1,'daily-fd-definition',String.raw`\mathrm{FD}_t=10^{4}\ln\!\left(\frac{S_t}{\widehat S_t}\right)`,600,250,950,74);
await equation(s1,'fixing-definitions',String.raw`S_t:\ \text{actual fixing},\qquad \widehat S_t:\ \text{model-implied fixing}`,600,347,1040,31);
txt(s1,'units','Fixings in RMB per USD. Deviation in log basis points.',110,400,1040,35,25);
txt(s1,'step1-heading','1. Fill each regime\u2019s initial training period',62,481,1090,45,31,cfg.colors.red,true);
txt(s1,'step1-method','Fit the first 30 usable observations in each regime segment.\nFill these observations with their in-sample residuals.',110,546,1040,88,28);
txt(s1,'step1-rolling','For later dates, estimate the model using the previous 30 observations.',110,650,1040,40,26);
txt(s1,'step1-count',`${fmt(stages[0])} to ${fmt(stages[1])} available days (+${counts.in_sample_warmup})`,110,727,1040,43,30,cfg.colors.title_red);
txt(s1,'information-caveat','Training-period fills use in-sample information.',62,822,1080,31,22,'#555555');
const s2=frame('Daily Fixing Deviation: Remaining Gaps',2);
txt(s2,'step2-heading',`2. Audit fixing dates and interpolate ${counts.linear_cpr_level_interpolation} gaps`,62,178,1090,44,31,cfg.colors.red,true);
txt(s2,'step2-method','Match workbook dates to the actual fixing calendar.\nInterpolate predicted fixing levels within the same regime segment.',110,239,1040,87,28);
await equation(s2,'level-interpolation',String.raw`\widehat S_t=(1-\lambda_t)\widehat S_L+\lambda_t\widehat S_R,\qquad \lambda_t=\frac{t-L}{R-L}`,600,345,1080,53);
txt(s2,'anchor-definition','L and R: nearest original prediction dates on either side.\nInterpolation weights use calendar days.',110,423,1040,77,25);
txt(s2,'step2-count',`${fmt(stages[1])} to ${fmt(stages[2])} available days (+${counts.linear_cpr_level_interpolation})`,110,514,1040,41,29,cfg.colors.title_red);
txt(s2,'step3-heading',`3. Fill the initial ${counts.in_sample_short_segment}-observation R1 segment`,62,608,1090,44,31,cfg.colors.red,true);
txt(s2,'step3-method',`R1 is the first regime. Fit its original equation to all ${counts.in_sample_short_segment} observations.\nInsert their in-sample residuals.`,110,666,1040,83,27);
txt(s2,'step3-count',`${fmt(stages[2])} to ${fmt(stages[3])} available days (+${counts.in_sample_short_segment})`,110,765,1040,42,29,cfg.colors.title_red);
txt(s2,'final-caveat','Retrospective series. One date remains missing: 4 Jan 2021.',62,826,1090,30,22,'#555555');
const notes=[
 'FD means Fixing Deviation. Natural logarithms are used. Positive FD means the actual RMB-per-USD fixing is higher (RMB weaker) than the model-implied fixing. The first slide defines the variables before their reuse on the second slide.',
 `Source composition read from the selected daily file: ${JSON.stringify(counts)}.`,
 'The displayed order is the user-requested three-step explanation. The starting rolling residuals already incorporate fixing-calendar alignment and independent continuous-regime training windows. Step 2 revisits the date audit underlying interpolation; it does not imply date alignment was absent in the initial fit.',
 'Step 1: Six continuous segments contribute their first30 usable observations, a total of180 in-sample fills. All estimates include an intercept. The first R1 segment has28 observations and is treated separately in Step3. Later rolling estimates use30 prior usable observations within the same continuous segment. Recurrent R2/R3 labels cannot pool observations across discontinuous segments.',
 'Step2: Nine quote-alignment intervals affect18 fixing dates. Left and right anchors are original model predictions within the same continuous regime segment. Differences between dates in the interpolation formula are elapsed calendar days. Actual published fixings remain unchanged. Recompute FD using actual versus interpolated predicted levels. No extrapolation, no filling across regime boundaries, no quote recovery and no changes to subsequent model training.',
 'Step3: Fit the original R1 equation with an intercept to all28 usable observations from2017-01-04 to2017-02-17. Information is complete on2017-02-17 for all28 residuals. Whole-segment residuals sum approximately to zero because of the intercept. This is not evidence of no policy deviation.',
 'Training-period fills and two-sided interpolation use retrospective information. These model residuals are not automatically identified policy shocks. Source gap2021-01-04 remains unavailable. Missing upstream intraday basket quotes prevent full raw-source reconstruction.',
 'Style reference: '+cfg.style_reference+'. Red/gray Beamer bands, white background,4:3 aspect ratio, simple text layout. The PDF is a visual reference only; no authorship or research results have been copied. Native body text uses Helvetica Neue, a sans-serif approximation to the reference Computer Modern Sans. Equations use actual MathJax TeX-to-SVG rendering, not typed approximations.',
 'Daily source: '+registry.primary.path,...cfg.sources.map(x=>'Source: '+x)
].join('\n\n');
for(let i=0;i<2;i++)ppt.slides.items[i].speakerNotes.text=notes+'\n\nLaTeX source on this slide:\n'+equations.filter(e=>e.slide===i+1).map(e=>e.latex).join('\n');
await fs.writeFile(path.join(record,'equations.json'),JSON.stringify(equations,null,2)+'\n');
for(const name of ['package.json','pnpm-lock.yaml'])await fs.copyFile(path.join(build,name),path.join(record,name));
await fs.mkdir(path.dirname(path.join(root,cfg.final_path)),{recursive:true});
const draft=path.join(build,'candidate.pptx');await(await PresentationFile.exportPptx(ppt)).save(draft);
await finalizePresentation({workspaceDir:root,candidatePath:draft,finalPath:path.join(root,cfg.final_path),pythonExecutable:path.join(runtime,'python/bin/python3'),integrityValidatorPath:path.join(skill,'container_tools/inspect_presentation_package_integrity.py'),layoutValidatorPath:path.join(skill,'container_tools/inspect_presentation_layout_geometry.py'),layoutArgs:['--expected-slide-size-emu','11430000,8572500','--validate-bullet-geometry','--validate-heading-fit'],explicitTotalSlideCount:2,requiredNativeTableOwnerSlides:[],requiredNativeChartOwnerSlides:[],fontPolicy:{basis:'design',families:[cfg.font_family]},verifyArtifactToolImport:true,receiptPath:path.join(record,path.basename(cfg.final_path)+'.validation.json')});
const final=await PresentationFile.importPptx(await FileBlob.load(path.join(root,cfg.final_path)));
for(let i=0;i<2;i++){const png=await final.export({slide:final.slides.items[i],format:'png',scale:1.4});await fs.writeFile(path.join(root,cfg.preview_paths[i]),new Uint8Array(await png.arrayBuffer()));}
const identities={};for(const f of [cfg.daily_registry,registry.primary.path,cfg.style_reference,...cfg.sources,path.relative(root,configPath),path.relative(root,fileURLToPath(import.meta.url))])identities[f]=hash(await fs.readFile(path.join(root,f)));
await fs.writeFile(path.join(record,'provenance.json'),JSON.stringify({spec_id:cfg.spec_id,generated_at:new Date().toISOString(),effective_config:cfg,source_sha256:identities,counts,stages,formula_checked:true,math_renderer:cfg.math_renderer,equation_count:equations.length,render_only:true,models_refitted:false,visual_review:'pending',runtime:{node:process.version,artifact_tool:'2.8.94',mathjax:'3.2.2'},font_match:'Helvetica Neue approximates reference Computer Modern Sans',output_sha256:hash(await fs.readFile(path.join(root,cfg.final_path)))},null,2)+'\n');
console.log(JSON.stringify({pptx:cfg.final_path,previews:cfg.preview_paths,stages,equations:equations.length}));
