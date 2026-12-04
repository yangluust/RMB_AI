import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {createRequire} from 'node:module';
import {createHash} from 'node:crypto';

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
const cfgPath=path.join(root,'report/config/net_probability_slides.json');
const cfg=JSON.parse(await fs.readFile(cfgPath,'utf8'));
const record=path.join(root,cfg.record_directory),build=path.join(root,cfg.build_directory);
await fs.mkdir(path.join(record,'equations'),{recursive:true});await fs.mkdir(build,{recursive:true});
const hash=b=>createHash('sha256').update(b).digest('hex');
const json=async f=>JSON.parse(await fs.readFile(path.join(root,f),'utf8'));
const registry=await json(cfg.master_registry),results=await json(cfg.results),tests=await json(cfg.tests);
const common=await json(cfg.baseline+'/config/common.json');
const validation=await json(cfg.baseline+'/Revision Probability/output/independent_validation.json');
const metadata=await json(cfg.baseline+'/Revision Probability/output/run_metadata.json');
if(validation.status!=='passed'||!validation.coefficient_and_fitted_probability_additivity_verified)throw Error('Stored probability validation missing');
for(const k of ['sample','fixed_effects','cluster','terms','scales','normalization','interval_rule','volatility_column','inference'])
 if(JSON.stringify(common[k])!==JSON.stringify(metadata.effective_config[k]))throw Error('Current specification differs from selected saved run: '+k);
const coeff={};let additivityMax=0;
for(const m of cfg.model_order){
 const v=results.models[m];coeff[m]=Object.fromEntries(v.coefficients.map(c=>[c.term,c]));
 if(v.coefficients.length!==common.terms.length||new Set(v.coefficients.map(c=>c.term)).size!==common.terms.length)throw Error('Nonunique/missing terms');
 if(v.diagnostics.observations!==results.sample.rows||v.diagnostics.date_clusters!==results.sample.dates)throw Error('Sample mismatch');
 if(v.diagnostics.sample_key_sha256!==results.models.overall.diagnostics.sample_key_sha256)throw Error('Different sample keys');
 for(const term of common.terms)for(const k of ['estimate','clustered_standard_error','p_value'])if(!Number.isFinite(coeff[m][term]?.[k]))throw Error('Invalid result cell');
}
for(const term of common.terms){const d=Math.abs(coeff.overall[term].estimate-coeff.upward[term].estimate-coeff.downward[term].estimate);additivityMax=Math.max(additivityMax,d);if(d>1e-9)throw Error('Coefficient additivity failed');}
for(const t of tests.tests){if(t.upward_coefficient!==coeff.upward[t.term].estimate||t.downward_coefficient!==coeff.downward[t.term].estimate)throw Error('Tests refer to different coefficients');}
const files=[cfg.results,cfg.tests,cfg.baseline+'/config/common.json',cfg.baseline+'/REGRESSION_SPECIFICATION.md',cfg.baseline+'/Revision Probability/REGRESSION_SPECIFICATION.md',cfg.baseline+'/Revision Probability/output/independent_validation.json',cfg.baseline+'/Revision Probability/output/run_metadata.json',cfg.source_reference];
const sourceHashes={};for(const f of files)sourceHashes[f]=hash(await fs.readFile(path.join(root,f)));
const selectedInputChecks={};for(const f of Object.values(common.inputs)){if(metadata.input_sha256[f]){const h=hash(await fs.readFile(path.join(root,f)));selectedInputChecks[f]={sha256:h,matches_execution:h===metadata.input_sha256[f]};if(h!==metadata.input_sha256[f])throw Error('Saved-run input changed: '+f);}}
const master=path.join(root,registry.current_path),bytes=await fs.readFile(master),before=hash(bytes);
const snapshot=path.join(root,registry.history_directory,`before_net_probability_${before.slice(0,12)}.pptx`);
try{await fs.writeFile(snapshot,bytes,{flag:'wx'});}catch(e){if(e.code!=='EEXIST'||hash(await fs.readFile(snapshot))!==before)throw e;}
for(const [name,f]of [['registry_before.json',cfg.master_registry],['AGENTS_before.md','AGENTS.md'],['handoff_before.md','docs/presentation_master_handoff.md']]){try{await fs.writeFile(path.join(record,name),await fs.readFile(path.join(root,f)),{flag:'wx'});}catch(e){if(e.code!=='EEXIST')throw e;}}
const runtime='/Users/ianwang/.cache/codex-runtimes/codex-primary-runtime/dependencies';
const skill='/Users/ianwang/.codex/plugins/cache/openai-primary-runtime/presentations/26.1013.11914/skills/presentations';
process.env.RUNTIME_NODE_MODULES=path.join(runtime,'node/node_modules');
const require=createRequire(path.join(runtime,'node/package.json'));
const {PresentationFile,FileBlob}=await import(pathToFileURL(require.resolve('@oai/artifact-tool')).href);
const sharp=require('sharp');const mathRequire=createRequire(path.join(root,'tmp/daily_fd_english_build/package.json'));
const {mathjax}=mathRequire('mathjax-full/js/mathjax.js');const {TeX}=mathRequire('mathjax-full/js/input/tex.js');const {SVG}=mathRequire('mathjax-full/js/output/svg.js');const {liteAdaptor}=mathRequire('mathjax-full/js/adaptors/liteAdaptor.js');const {RegisterHTMLHandler}=mathRequire('mathjax-full/js/handlers/html.js');const {AllPackages}=mathRequire('mathjax-full/js/input/tex/AllPackages.js');
const adaptor=liteAdaptor();RegisterHTMLHandler(adaptor);const mathDoc=mathjax.document('',{InputJax:new TeX({packages:AllPackages}),OutputJax:new SVG({fontCache:'none'})});
const {finalizePresentation}=await import(pathToFileURL(path.join(skill,'container_tools/artifact_tool_utils.mjs')).href);
const p=await PresentationFile.importPptx(await FileBlob.load(master)),priorCount=p.slides.items.length;
if(p.slides.items.some(s=>s.shapes.items.some(sh=>String(sh.text??'')===cfg.titles[0])))throw Error('Section already present. Edit the current deck instead of appending twice.');
function rect(s,name,x,y,w,h,fill){return s.shapes.add({geometry:'rect',name,position:{left:x,top:y,width:w,height:h},fill,line:{fill:'none',width:0}});}
function txt(s,name,value,x,y,w,h,size=28,color='#111111',bold=false,align='left'){const sh=s.shapes.add({geometry:'textbox',name,position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}});sh.text=value;sh.text.insets=0;sh.text.style={typeface:cfg.font_family,fontSize:size,color,bold,alignment:align};return sh;}
function frame(title){const s=p.slides.add();s.background.fill='#FFFFFF';rect(s,'header-gray',0,0,1200,36,'#D9D9D9');rect(s,'header-red',0,0,600,36,'#B00000');txt(s,'section','Regression',451,6,146,26,24,'#FFFFFF');rect(s,'title-band',0,36,1200,91,'#F2F2F2');txt(s,'title',title,27,64,1150,55,40,'#CC0000');rect(s,'footer-gray',0,871,1200,29,'#D9D9D9');rect(s,'footer-red',0,871,388,29,'#B00000');txt(s,'footer-subject','Forecast revision probability',26,875,355,24,20,'#FFFFFF');txt(s,'footer-section','Net cumulative fixing deviation',425,875,550,24,20,'#B00000');txt(s,'page','',1105,875,85,24,20,'#B00000');return s;}
const equations=[];
async function eq(s,name,tex,cx,y,maxW,height,color='#111111'){
 const outer=adaptor.outerHTML(mathDoc.convert(tex,{display:true}));if(outer.includes('data-mjx-error'))throw Error('LaTeX error: '+name);let svg=outer.slice(outer.indexOf('<svg'),outer.lastIndexOf('</svg>')+6);const vb=svg.match(/viewBox="([^"]+)"/)[1].split(/\s+/).map(Number);const w=Math.min(maxW,height*vb[2]/vb[3]),h=w*vb[3]/vb[2];svg=svg.replace(/width="[^"]*"/,'width="'+Math.ceil(w*3)+'"').replace(/height="[^"]*"/,'height="'+Math.ceil(h*3)+'"').replaceAll('currentColor',color);const stem=path.join(record,'equations',name);await fs.writeFile(stem+'.tex',tex+'\n');await fs.writeFile(stem+'.svg',svg);const png=await sharp(Buffer.from(svg)).png().toBuffer();await fs.writeFile(stem+'.png',png);s.images.add({name,blob:png.buffer.slice(png.byteOffset,png.byteOffset+png.byteLength),contentType:'image/png',fit:'contain',alt:'LaTeX: '+tex,position:{left:cx-w/2,top:y,width:w,height:h}});equations.push({slide:p.slides.items.indexOf(s)+1,name,latex:tex,position:{left:cx-w/2,top:y,width:w,height:h}});
}
const s1=frame(cfg.titles[0]);
txt(s1,'earlier-heading','Earlier specification',64,164,1080,40,30,'#B00000',true);
txt(s1,'earlier-scope','Revision probability, direction and size',64,213,1080,42,30);
txt(s1,'earlier-regressors','Volatility, two cumulative FD measures and their interactions',64,264,1080,40,28);
const changes=[['1. Positive and negative FD','Enter the two FD sides separately.'],['2. Prior forecast','Add the institution’s pre-revision forecast.'],['3. Basket movement','Add the basket control and retain the market control.']];
for(let i=0;i<changes.length;i++){const y=366+i*118;txt(s1,'change-heading-'+i,changes[i][0],64,y,1090,39,31,'#B00000',true);txt(s1,'change-text-'+i,changes[i][1],99,y+46,1040,39,29);}
txt(s1,'motivation','Motivation: Chen, Lu and Yao (2023), unpublished presentation slides',64,778,1090,31,23,'#555555');
txt(s1,'reference-title','Asymmetric Effects of Policy Deviations: A Case of RMB Exchange Rate',64,815,1100,30,22,'#555555');

const s2=frame(cfg.titles[1]);
await eq(s2,'net-fd-split',String.raw`Z_{iTt}=\frac{1}{100}\sum_{\tau\in\mathcal I_{iTt}}FD^{\mathrm{bp}}_\tau,\qquad Z^+_{iTt}=\max(Z_{iTt},0),\quad Z^-_{iTt}=\max(-Z_{iTt},0)`,600,154,1080,55);
await eq(s2,'baseline-lpm',String.raw`\begin{aligned}D^k_{iTt}={}&a_k+\beta^k_+ Z^+_{iTt}+\beta^k_- Z^-_{iTt}+\gamma^k V_{t-1}\\&+\delta^k_+ Z^+_{iTt}V_{t-1}+\delta^k_- Z^-_{iTt}V_{t-1}\\&+\rho^k p_{iT,t-1}+\theta^k|R_{iTt}|+\kappa^k|B_{iTt}|\\&+\mu^k_i+\lambda^k_{q(t)}+\eta^k_{h(i,T,t)}+\varepsilon^k_{iTt}\end{aligned}`,600,245,1060,215);
await eq(s2,'volatility-prior-definitions',String.raw`V_{t-1}:\ \text{standardized lagged 20-day volatility},\qquad p_{iT,t-1}=\ln F_{iT,t-1}`,600,498,1090,31);
await eq(s2,'controls-definition',String.raw`|R_{iTt}|,\ |B_{iTt}|:\ \text{absolute net market and basket changes (100 log bp)}`,600,548,1090,31);
txt(s2,'fe-definition','Fixed effects: institution, observation quarter and horizon',64,601,1090,37,26);
for(const [i,label]of ['Overall','Upward','Downward'].entries())txt(s2,'outcome-heading-'+i,label,64+i*380,670,332,35,29,'#B00000',true,'center');
for(const [i,tex]of [String.raw`D^O=\mathbf 1\{F_t\ne F_{t-1}\}`,String.raw`D^u=\mathbf 1\{F_t>F_{t-1}\}`,String.raw`D^d=\mathbf 1\{F_t<F_{t-1}\}`].entries())await eq(s2,'outcome-'+i,tex,230+i*380,723,332,43);
txt(s2,'same-sample','Same full sample, including inaction. Separate linear probability models.',64,808,1090,34,25);

const s3=frame(cfg.titles[2]);
const f=x=>x.toFixed(cfg.decimals),stars=p=>p<.01?'***':p<.05?'**':p<.1?'*':'';
const values=[['Regressor','Overall','Upward','Downward']];
const displayCells=[];
for(const [term,label]of cfg.table_rows){const row=[label];for(const m of cfg.model_order){const c=coeff[m][term];row.push(`${f(c.estimate)}${stars(c.p_value)}\n(${f(c.clustered_standard_error)})`);displayCells.push({model:m,term,estimate:c.estimate,se:c.clustered_standard_error,p:c.p_value,display:row.at(-1),bold:c.p_value<cfg.bold_p_less_than});}values.push(row);}
values.push(['Observations',...cfg.model_order.map(m=>results.models[m].diagnostics.observations.toLocaleString('en-US'))]);
values.push(['Within R-squared',...cfg.model_order.map(m=>results.models[m].diagnostics.within_r_squared.toFixed(4))]);
const table=s3.tables.add({rows:values.length,columns:4,left:48,top:150,width:1104,height:635,columnWidths:[420,228,228,228],values});
table.styleOptions={headerRow:false,bandedRows:false,firstColumn:false};table.borders.assign({fill:'#FFFFFF',width:0});
table.cells.block({row:0,column:0,rowCount:values.length,columnCount:4}).assign({fill:'#FFFFFF',textStyle:{typeface:cfg.font_family,fontSize:25,color:'#111111'},margins:{left:8,right:8,top:3,bottom:3}});
for(let r=0;r<values.length;r++){
 table.rows[r].height=r===0?45:r<=8?65:35;
 for(let c=0;c<4;c++){
  const cell=table.getCell(r,c);const isSignificant=r>=1&&r<=8&&c>=1&&coeff[cfg.model_order[c-1]][cfg.table_rows[r-1][0]].p_value<cfg.bold_p_less_than;
  cell.text.style={typeface:cfg.font_family,fontSize:r===0?27:r<=8?25:23,color:r===0?'#B00000':'#111111',bold:r===0||isSignificant,alignment:c===0?'left':'center'};
 }
}
table.cells.block({row:0,column:0,rowCount:1,columnCount:4}).assign({borders:{bottom:{fill:'#B00000',width:1.4}}});
txt(s3,'table-fe-note','All models: institution, observation-quarter and horizon fixed effects.',56,798,1090,28,23,'#555555');
await eq(s3,'table-inference-key',String.raw`\text{Date-clustered SE in parentheses. Bold: ** or ***.}\quad {}^*p<0.10,\ {}^{**}p<0.05,\ {}^{***}p<0.01`,601,832,1090,26,'#555555');

const s4=frame(cfg.titles[3]);
txt(s4,'fd-heading','1. Net fixing deviation',64,168,1090,40,31,'#B00000',true);
txt(s4,'fd-conclusion','At mean volatility, both FD signs predict more updates.\nPositive FD mainly predicts downward revisions, negative FD upward.',99,219,1040,83,29);
txt(s4,'prior-heading','2. Prior forecast',64,355,1090,40,31,'#B00000',true);
txt(s4,'prior-conclusion','A higher prior forecast predicts more updates. The downward\nincrease outweighs the upward decrease.',99,406,1040,83,29);
await eq(s4,'prior-coefficient-balance',String.raw`\underbrace{${f(coeff.downward.prior_forecast_log.estimate)}}_{\text{downward}}+\underbrace{(${f(coeff.upward.prior_forecast_log.estimate)})}_{\text{upward}}=\underbrace{${f(coeff.overall.prior_forecast_log.estimate)}}_{\text{overall}}`,615,510,850,61);
txt(s4,'control-heading','3. Market and basket movement',64,624,1090,40,31,'#B00000',true);
txt(s4,'control-conclusion','Larger absolute net changes predict more updates.',99,675,1040,39,29);
txt(s4,'test-conclusion','Cannot reject equal upward/downward coefficients at the 5% level.',99,725,1040,36,26);
const market=tests.tests.find(t=>t.id==='market'),basket=tests.tests.find(t=>t.id==='basket');
await eq(s4,'control-equality-tests',String.raw`\text{Market: }\theta^u=\theta^d,\ p=${market.p_value.toFixed(3)}\qquad\text{Basket: }\kappa^u=\kappa^d,\ p=${basket.p_value.toFixed(3)}`,615,785,1005,37);

const reference='Chen, S., Lu, Y. K., & Yao, J. (2023). Asymmetric effects of policy deviations: A case of RMB exchange rate [Unpublished presentation slides]. Local source: reference/RMB_slides.pdf. The forecast-revision model on printed slide18 includes the forecaster prior and pillar changes. This is conceptual motivation, not a claim of exact replication or identical fixed effects.';
const commonNotes='Primary source: '+cfg.results+'\nCommon economic definitions: '+cfg.baseline+'/REGRESSION_SPECIFICATION.md\nSample: institution i × target T × observation t. USD/CNY is RMB per USD. Higher forecasts imply weaker expected RMB. All interpretations are conditional associations. FD fills can use subsequent information, so these regressors are not asserted to be real-time shocks or causally identified.\nNet FD: signed daily sum first, then positive/negative split. Both split values are nonnegative magnitudes, in100log-bp units. No duration division. The inherited interval excludes the prior reset and current observation, and includes the previous fixing day. R and B use the same interval and absolute value AFTER signed summation.\nVolatility is a20-fixing-day measure lagged one fixing day, not volatility shifted20days. It is standardized using unique available dates before final complete-case filtering. Main FD coefficients apply at V=0. p on slide11 means log prior forecast, not a p-value. Lowercase p in the test caption is the usual test p-value.\nFixed effects are institution, current observation quarter and ceil(remaining fixing days/21) horizon bin. No target FE. Date-clustered CR1 inference uses t(G-1). All three probability fits retain inaction on exactly the same sample/design and equal row weights. D=Du+Dd implies coefficient additivity.\n';
s1.speakerNotes.text=commonNotes+'\n'+reference+'\nThe earlier-model summary follows the user’s supplied description. The extensions describe the selected current net specification. The Daily Absolute alternative and revision-size results will be separate sections if requested.';
s2.speakerNotes.text=commonNotes+'\nD^O corresponds to D in stored results. Institution and target subscripts are suppressed only in the three bottom outcome definitions. F_t and F_(t-1) compare forecasts for the SAME institution and target. k ranges over O,u,d and each equation has separate coefficients. The equation is the fitted linear probability specification, not a nonlinear logit/probit. No conditioning on revisions for upward/downward probabilities. Z^bp/100 is measurement scaling only.\n';
s3.speakerNotes.text=commonNotes+'\nEach cell is read by semantic model/term key from the canonical results JSON. Parentheses are clustered STANDARD ERRORS, not standard deviations or t-statistics. Both estimate and SE are bold exactly when unrounded p<0.05. Stars:***p<0.01,**p<0.05,*p<0.10. Coefficients and SE are in probability units and rounded to4decimals. FD,market,basket regressors are100log-bp units. 163,419 rows,84institutions,20quarters,12horizon bins,1,199date clusters. Actual support is2017-01-04to2021-12-31. No raw data, samples, estimators or protected results were changed.';
s4.speakerNotes.text=commonNotes+'\nAt V=0, overall positive FD coefficient='+coeff.overall.z_plus_100bp.estimate+' and negative FD coefficient='+coeff.overall.z_minus_100bp.estimate+', both p<0.01. Positive FD has a significant downward coefficient; its upward coefficient is not significant at5%. Negative magnitude FD has a significant upward coefficient; its downward coefficient is only significant at10%. These directional patterns are descriptive; no formal between-direction FD coefficient comparison is asserted. FD marginal effects are beta+delta*V, so these statements are conditional on mean standardized volatility. The negative-FD/downward interaction is negative at5%, while the other FD-volatility interactions are not significant at5%.\nThe prior-forecast display decomposes coefficients per one log-unit of prior forecast. The full precision coefficients add exactly up to floating-point tolerance; the displayed4-decimal values also add at that precision. This is the D=Du+Dd accounting decomposition, not evidence that prior forecasts causally induce revision.\nEquality tests source: '+cfg.tests+'. Each test compares the SAME control across upward versus downward probability, retaining cross-equation covariance. Market p='+market.p_value+'; basket p='+basket.p_value+'. Both fail to reject at5% (and10%). This does not establish equality. It is not a comparison between market and basket coefficients within an equation.';
for(const s of [s2,s3,s4])s.speakerNotes.append('\nLaTeX sources:\n'+equations.filter(e=>e.slide===p.slides.items.indexOf(s)+1).map(e=>e.latex).join('\n'));
const total=p.slides.items.length;if(total!==priorCount+4)throw Error('Exactly4new slides required');
for(let i=0;i<total;i++){const fields=p.slides.items[i].shapes.items.filter(sh=>['page','footer-page'].includes(sh.name));if(fields.length!==1)throw Error('Page field mismatch');fields[0].text=`${i+1} / ${total}`;}
await fs.writeFile(path.join(record,'equations.json'),JSON.stringify(equations,null,2)+'\n');
await fs.writeFile(path.join(record,'display_cells.json'),JSON.stringify(displayCells,null,2)+'\n');
const draft=path.join(build,'candidate.pptx');await(await PresentationFile.exportPptx(p)).save(draft);
const final=path.join(build,'validated_v2','with_net_probability.pptx');await fs.mkdir(path.dirname(final),{recursive:true});
await finalizePresentation({workspaceDir:root,candidatePath:draft,finalPath:final,pythonExecutable:path.join(runtime,'python/bin/python3'),integrityValidatorPath:path.join(skill,'container_tools/inspect_presentation_package_integrity.py'),layoutValidatorPath:path.join(skill,'container_tools/inspect_presentation_layout_geometry.py'),layoutArgs:['--expected-slide-size-emu','11430000,8572500','--validate-bullet-geometry','--validate-heading-fit','--require-native-table-slide',String(priorCount+3)],explicitTotalSlideCount:total,requiredNativeTableOwnerSlides:[priorCount+3],requiredNativeChartOwnerSlides:[],fontPolicy:{basis:'design',families:[cfg.font_family]},verifyArtifactToolImport:true,receiptPath:path.join(record,'validation_v2.json')});
const saved=await PresentationFile.importPptx(await FileBlob.load(final));
for(let i=0;i<total;i++){const png=await saved.export({slide:saved.slides.items[i],format:'png',scale:1.25});await fs.writeFile(path.join(record,`slide-${i+1}.png`),new Uint8Array(await png.arrayBuffer()));}
for(const [f,h]of Object.entries(sourceHashes))if(hash(await fs.readFile(path.join(root,f)))!==h)throw Error('Protected source changed during build');
await fs.writeFile(path.join(record,'source_check.json'),JSON.stringify({read_only:true,stored_validation_status:validation.status,models_refitted:false,common_config_matches_saved_execution:true,identical_model_sample_keys:true,coefficient_additivity_max_error:additivityMax,tests_match_current_coefficients:true,source_sha256:sourceHashes,selected_input_checks:selectedInputChecks,source_sample:results.sample,stored_validation_timestamp:validation.checked_at_utc},null,2)+'\n');
await fs.writeFile(path.join(record,'edit_record.json'),JSON.stringify({master_path:registry.current_path,before_sha256:before,source_matches_registered_hash:before===registry.sha256,snapshot:path.relative(root,snapshot),candidate:path.relative(root,final),after_sha256:hash(await fs.readFile(final)),prior_slide_count:priorCount,slide_count:total,added_slides:4,added_slide_titles:cfg.titles,equations:equations.length,required_native_table_slide:priorCount+3,upstream_estimators_run:false,visual_review:'pending',code_sha256:hash(await fs.readFile(fileURLToPath(import.meta.url))),config_sha256:hash(await fs.readFile(cfgPath)),runtime:{node:process.version,artifact_tool:'2.8.94',mathjax:'3.2.2'}},null,2)+'\n');
console.log(JSON.stringify({validated_file:final,slides:total,new_slides:4}));
