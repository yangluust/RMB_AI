import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {createRequire} from 'node:module';
import {createHash} from 'node:crypto';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
const args=process.argv.slice(2);if(!args.includes('--config'))throw Error('--config required');
const cfgPath=path.resolve(root,args[args.indexOf('--config')+1]);
const cfg=JSON.parse(await fs.readFile(cfgPath,'utf8'));
const record=path.join(root,cfg.record_dir),build=path.join(root,'tmp/cleaned_forecast_update');
await fs.mkdir(build,{recursive:true});
const d=JSON.parse(await fs.readFile(path.join(record,'presentation_data.json'),'utf8'));
const pins=JSON.parse(await fs.readFile(path.join(record,'source_check.json'),'utf8'));
const hash=b=>createHash('sha256').update(b).digest('hex');
for(const [rel,h] of Object.entries(pins.source_sha256))if(hash(await fs.readFile(path.join(root,rel)))!==h)throw Error('Source changed: '+rel);
const runtime='/Users/ianwang/.cache/codex-runtimes/codex-primary-runtime/dependencies';
const skill='/Users/ianwang/.codex/plugins/cache/openai-primary-runtime/presentations/26.1015.12040/skills/presentations';
process.env.RUNTIME_NODE_MODULES=path.join(runtime,'node/node_modules');
const req=createRequire(path.join(runtime,'node/package.json'));
const local=createRequire(path.join(root,'tmp/daily_fd_english_build/package.json'));
const {Presentation,PresentationFile,FileBlob}=await import(pathToFileURL(req.resolve('@oai/artifact-tool')).href);
const sharp=req('sharp');
const {mathjax}=local('mathjax-full/js/mathjax.js'),{TeX}=local('mathjax-full/js/input/tex.js'),{SVG}=local('mathjax-full/js/output/svg.js'),{liteAdaptor}=local('mathjax-full/js/adaptors/liteAdaptor.js'),{RegisterHTMLHandler}=local('mathjax-full/js/handlers/html.js'),{AllPackages}=local('mathjax-full/js/input/tex/AllPackages.js');
const adaptor=liteAdaptor();RegisterHTMLHandler(adaptor);
const mathDoc=mathjax.document('',{InputJax:new TeX({packages:AllPackages}),OutputJax:new SVG({fontCache:'none'})});
const {finalizePresentation,applyPresentationChartFont}=await import(pathToFileURL(path.join(skill,'container_tools/artifact_tool_utils.mjs')).href);
const C=cfg.colors,eqs=[],display=[],chartData=[];
const p=Presentation.create({slideSize:{width:1200,height:900}});p.theme.defaultFont=cfg.font_family;
const nf=n=>n.toLocaleString('en-US');
const fmt=(v,n=2)=>Number(v).toFixed(n).replace(/^-0\.00$/,'0.00');
const pf=v=>v<.0001?'< 0.0001':v.toFixed(4);
const stars=v=>v<.01?'***':v<.05?'**':v<.1?'*':'';
function txt(s,name,content,x,y,w,h,size=29,color=C.black,bold=false,align='left'){
 const sh=s.shapes.add({geometry:'textbox',name,position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}});sh.text=content;sh.text.insets=0;sh.text.style={typeface:cfg.font_family,fontSize:size,color,bold,alignment:align};return sh;
}
function band(s,name,x,y,w,h,color){s.shapes.add({geometry:'rect',name,position:{left:x,top:y,width:w,height:h},fill:color,line:{fill:'none',width:0}});}
function frame(title,section){
 const s=p.slides.add();const i=p.slides.items.length;s.background.fill='#FFFFFF';
 band(s,'header-gray',0,0,1200,36,C.header_gray);band(s,'header-red',0,0,600,36,C.red);
 txt(s,'section',section,60,5,520,27,23,'#FFFFFF',false,'right');
 band(s,'title-gray',0,36,1200,91,C.title_gray);txt(s,'title',title,27,62,1140,57,38,C.title_red);
 band(s,'footer-gray',0,871,1200,29,C.header_gray);band(s,'footer-red',0,871,390,29,C.red);
 txt(s,'footer-subject','Forecast cleansing',26,875,350,23,20,'#FFFFFF');txt(s,'footer-topic','Year-specific consensus coefficients',425,875,650,23,20,C.red);txt(s,'footer-page',`${i} / ${cfg.slide_count}`,1100,875,90,23,20,C.red);
 return s;
}
function note(s,text,sources=[]){s.speakerNotes.text=text+'\n\nSources:\n'+sources.map(x=>'- '+x).join('\n')+'\n\nPresentation-only build. No regression re-estimated. Inference conditions on fixed annual c unless stated otherwise. Values are loaded from saved result files. Colors/geometry follow reference/RMB_slides.pdf; native text uses Helvetica Neue, an approximation to the reference sans-serif. Formulas are rendered from saved LaTeX.';}
async function eq(s,name,tex,cx,y,maxW,height){
 const folder=path.join(record,'equations');await fs.writeFile(path.join(folder,name+'.tex'),tex+'\n');
 const outer=adaptor.outerHTML(mathDoc.convert(tex,{display:true}));if(outer.includes('data-mjx-error'))throw Error(name+' invalid TeX');
 let svg=outer.slice(outer.indexOf('<svg'),outer.lastIndexOf('</svg>')+6);const vb=svg.match(/viewBox="([^"]+)"/)[1].split(/\s+/).map(Number);
 const w=Math.min(maxW,height*vb[2]/vb[3]),h=w*vb[3]/vb[2];svg=svg.replace(/width="[^"]*"/,'width="'+Math.ceil(w*3)+'"').replace(/height="[^"]*"/,'height="'+Math.ceil(h*3)+'"').replaceAll('currentColor',C.black);
 await fs.writeFile(path.join(folder,name+'.svg'),svg);const png=await sharp(Buffer.from(svg)).png().toBuffer();await fs.writeFile(path.join(folder,name+'.png'),png);
 s.images.add({name,blob:png.buffer.slice(png.byteOffset,png.byteOffset+png.byteLength),contentType:'image/png',alt:'LaTeX: '+tex,fit:'contain',position:{left:cx-w/2,top:y,width:w,height:h}});
 eqs.push({slide:p.slides.items.indexOf(s)+1,name,latex:tex,position:{left:cx-w/2,top:y,width:w,height:h}});
}
function table(s,name,values,x,y,width,colWidths,rowHeights,size=25,alignNumbers=true){
 const t=s.tables.add({name,rows:values.length,columns:values[0].length,left:x,top:y,width,height:rowHeights.reduce((a,b)=>a+b,0),columnWidths:colWidths,values});
 t.styleOptions={headerRow:false,bandedRows:false,firstColumn:false};t.borders.assign({fill:'#FFFFFF',width:0});
 t.cells.block({row:0,column:0,rowCount:values.length,columnCount:values[0].length}).assign({fill:'#FFFFFF',textStyle:{typeface:cfg.font_family,fontSize:size,color:C.black},margins:{left:6,right:6,top:0,bottom:0}});
 for(let r=0;r<values.length;r++){t.rows[r].height=rowHeights[r];for(let c=0;c<values[0].length;c++)t.getCell(r,c).text.style={typeface:cfg.font_family,fontSize:size,color:r===0?C.red:C.black,bold:r===0,alignment:c===0||!alignNumbers?'left':'center'};}
 t.cells.block({row:0,column:0,rowCount:1,columnCount:values[0].length}).assign({borders:{bottom:{fill:C.red,width:1.4}}});return t;
}
function coef(model,term){const c=d.models[model].coefficients[term];if(!c)throw Error('Missing '+model+' '+term);return c;}
function cell(model,term,precision=2){const c=coef(model,term);display.push({model,term,estimate:c.estimate,se:c.clustered_standard_error,p:c.p_value,precision});return `${fmt(c.estimate,precision)}${stars(c.p_value)}\n(${fmt(c.clustered_standard_error,precision)})`;}
function axis(title,min,max,major,format='0.0'){return {visible:true,title:{text:title,textStyle:{fontSize:22,fill:C.black}},min,max,majorUnit:major,numberFormatCode:format,textStyle:{fontSize:21,fill:C.muted},line:{fill:'#999999',width:1},majorGridlines:{fill:'#E6E6E6',width:0.7}};}
function scatter(s,title,position,series,xAxis,yAxis){for(const a of series){a.xValues=a.xValues.map(v=>Number(v.toPrecision(12)));a.values=a.values.map(v=>Number(v.toPrecision(12)));}const ch=s.charts.add('scatter',{position,title,titlePlacement:'aboveChart',titleTextStyle:{fontSize:27,fill:C.black},series,scatterOptions:{style:'lineWithMarkers'},hasLegend:false,xAxis,yAxis,chartFill:'#FFFFFF',chartLine:{fill:'#FFFFFF',width:0},plotAreaFill:'#FFFFFF',plotAreaLine:{fill:'#FFFFFF',width:0}});applyPresentationChartFont(ch,{fontFamily:cfg.font_family});chartData.push({slide:p.slides.items.indexOf(s)+1,title,series});return ch;}
function line(name,x,y,color,width=2){return {name,xValues:x,values:y,line:{fill:color,width},marker:{symbol:'none',size:2,fill:color}};}
function points(name,x,y,color,size=10,symbol='circle'){return {name,xValues:x,values:y,line:{fill:color,width:0},marker:{symbol,size,fill:color}};}
const commonN=d.common.diagnostics.n_observations,pairedN=d.paired.observations;

// 1 — Minimal cover and research purpose.
const s1=frame('Year-Specific Forecast Cleansing','Research update');
txt(s1,'cover-title','Consensus coefficients and\nRaw–Cleaned regression comparisons',72,242,1060,152,44,C.red,true);
txt(s1,'cover-purpose','How do fixing-deviation responses change\nafter removing the estimated consensus component?',72,457,1060,110,34);
txt(s1,'author','Ian Wang',72,654,1000,40,30);txt(s1,'date',cfg.date,72,712,1000,37,28,C.muted);
note(s1,'Scope: common-c estimation, annual heterogeneity, unrestricted annual-c conversion, four magnitude-model comparisons, and paired positive-FD response tests. USD/CNY is RMB per USD. A higher forecast implies weaker expected RMB. This is a new standalone10-slide deck; the34-slide master is preserved.',[cfg.common_results,cfg.annual_results,cfg.comparison_results,cfg.paired_results]);

// 2 — User-requested decomposition plus operational estimation.
const s2=frame('Estimating the Consensus Coefficient','Method');
txt(s2,'motivation','Reported forecasts may combine beliefs and consensus incentives.',62,160,1080,44,29);
await eq(s2,'reporting-decomposition',String.raw`f=(1-c)\widetilde f+cF`,600,223,1000,68);
txt(s2,'decomposition-definitions','f: reported forecast     f̃: underlying belief     F: prior same-target consensus',77,310,1060,36,25);
await eq(s2,'consensus-estimation',String.raw`f_{i,t,T}=a+bS_{t^-}+cF_{t^-,T}+\gamma'X_{t^-}+\mathrm{FE}+u_{i,t,T}`,600,379,1080,50);
txt(s2,'public-benchmark','Public benchmark: prior available spot close (S).',70,459,1080,38,28);
txt(s2,'macro-controls','X: China–US 2Y yield gap; dollar-index change; VIX level.',70,516,1080,38,28);
txt(s2,'c-fixed-effects','FE: institution, observation year and horizon bin.',70,573,1080,38,28);
txt(s2,'common-estimate',`${nf(commonN)} updates     Common c = ${fmt(d.common.c.estimate,3)}`,70,661,1080,49,36,C.red,true);
txt(s2,'common-interval',`95% CI: [${fmt(d.common.c.ci95_lower,3)}, ${fmt(d.common.c.ci95_upper,3)}]`,70,724,1080,34,27);
txt(s2,'timing-note','Outcome: updated forecast level. Use quotes with source dates before the report.',62,815,1100,35,22,C.muted);
note(s2,'The first equation is the static reporting decomposition motivating the cleansing approximation; it does not directly observe beliefs or include the full dynamic continuation-value term. The actual OLS regression uses updated forecast levels, an unrestricted c, an intercept, macro controls and institution/observation-year/21-fixing-day-horizon-bin effects. S uses PX_CLOSE_1D as a prior-close proxy. Prior consensus is the arithmetic mean of latest reports for the same target at the preceding global Chinese fixing date, includes the focal institution’s previous report and stale reports, and requires at least2contributors for c estimation. Regressor quotes have source dates strictly before report dates; precise intraday submission clocks and publication-vintage revisions are not observed. CR1 inference clusters by horizon bin × observation year (72clusters). Source sample2016-01-04 to2021-12-28. DXY change is single-step, not a20-day sum.',[cfg.common_results,'Cleaned forecast showing real belief/Consensus Coefficient c Estimation/docs/consensus_regression_specification.md',cfg.main_paper+' §5.1']);

// 3 — Native, editable annual coefficient plot with asymmetric bootstrap intervals.
const s3=frame('Annual Differences in the Consensus Coefficient','Annual heterogeneity');
txt(s3,'annual-intro','Estimate each year separately; allow other slopes and effects to vary.',62,157,1080,40,28);
const ars=d.annual.annual_results,years=ars.map(a=>a.year);
const annualSeries=[line('Zero',[2015,2022],[0,0],'#999999',1.4)];
for(const a of ars)annualSeries.push(line(`${a.year} bootstrap95%CI`,[a.year,a.year],[a.wild_ci95_lower,a.wild_ci95_upper],'#777777',3));
annualSeries.push(points('Annual c',years,ars.map(a=>a.estimate),C.red,12));
scatter(s3,'Annual c and 95% wild-bootstrap confidence intervals',{left:72,top:216,width:1056,height:416},annualSeries,axis('',2015,2022,1,'0'),axis('Consensus coefficient',-.6,1,.2,'0.0'));
table(s3,'annual-estimate-row',[['Year',...years.map(String)],['c',...ars.map(a=>fmt(a.estimate,3))]],66,640,1068,[144,154,154,154,154,154,154],[38,40],24);
txt(s3,'annual-omnibus',`Equality across 2016–2021 rejected: bootstrap p = ${fmt(d.annual.joint_equality_test.wild_cluster_bootstrap_p,4)}`,62,741,1090,42,30,C.red,true);
txt(s3,'annual-interpretation','2021 CI includes zero. Annual differences also reflect changing institution composition.',62,798,1090,28,21,C.muted);
txt(s3,'annual-inference','12 clusters/year; 9,999 joint draws. Reported p is the simulation resolution floor.',62,834,1090,26,20,C.muted);
note(s3,'Each annual regression uses the same complete source sample and conventions, with institution/horizon effects and all nuisance slopes year-specific. Year FE is constant within a year. Primary confidence intervals invert null-imposed wild-cluster-bootstrap tests; conventional t intervals are not displayed. The joint five-restriction test uses9999draws, seed20261018,72horizon-year clusters; zero exceedances yields(0+1)/(9999+1)=0.0001. Rejecting equality does not prove every pair differs.2021primary interval contains zero, so anti-herding is not established. The estimate is retained, without sign/significance clipping.',[cfg.annual_results,'Cleaned forecast showing real belief/Annual Heterogeneity test on Consensus Coefficient c/docs/annual_consensus_handoff.md']);

// 4 — Conversion rules plus user-requested economic interpretation of negative c.
const s4=frame('Constructing Cleaned Forecasts','Forecast conversion');
await eq(s4,'annual-cleansing',String.raw`\widetilde f_{i,t,T}=\frac{f_{i,t,T}-\widehat c_{\mathrm{year}(t)}F_{t^-,T}}{1-\widehat c_{\mathrm{year}(t)}}`,600,176,1090,91);
txt(s4,'example-label','Illustration only (RMB per USD): f = 7.10, F = 7.00, c = 0.40',70,302,1060,38,27);
await eq(s4,'cleansing-example',String.raw`\widetilde f=\frac{7.10-0.40\times7.00}{1-0.40}=7.167`,600,357,1040,63);
txt(s4,'conversion-rule','Clean both endpoints using each report’s own year and prior consensus.',70,462,1060,73,29);
txt(s4,'negative-heading','Retain negative c: differentiation can have an economic motive',70,561,1060,42,30,C.red,true);
txt(s4,'negative-theory','Forecasting contests can reward differentiated reports\n(Ottaviani & Sørensen, 2006, cited in Baley & Turen, §7).',70,618,1060,87,28);
txt(s4,'negative-decision','Use every annual point estimate; no zero or significance cutoff.',70,730,1060,40,29);
txt(s4,'negative-caveat','This sign-unrestricted extension does not establish anti-herding in 2021.',62,819,1090,30,22,C.muted);
note(s4,'Reference chain: Baley and Turen(2026), §7(p35), explicitly cite Ottaviani and Sørensen(2006) for competitive incentives and forecast differentiation. Ottaviani and Sørensen, The Strategy of Professional Forecasting, Journal of Financial Economics81(2),441–466: winner-take-all forecasting contests can induce excessively differentiated forecasts. Author manuscript dated August2005: https://web.econ.ku.dk/sorensen/papers/spf.pdf ; publication confirmed at https://web.econ.ku.dk/sorensen/ and https://doi.org/10.1016/j.jfineco.2005.08.002 . This is a possible economic rationale for allowing a negative empirical consensus coefficient, not a theorem identifying our regression c with the contest-model parameter. Baley–Turen baseline strategic-complementarity specification is more restrictive; retaining negative c is our empirical extension.2021bootstrapCI includes zero. Current and previous forecasts are transformed separately at their own observation-year c and own prior same-target RAW consensus. Cleaned replaces the revision outcome and the lagged forecast-log control. Example is pedagogical only. Outside252-day and first-observed previous bases are allowed, minimum1prior contributor for conversion; c-estimation sample still requires2. No synthetic updates are created on unchanged-report days.',[cfg.main_paper+' §5.1 and §7','https://web.econ.ku.dk/sorensen/papers/spf.pdf','https://doi.org/10.1016/j.jfineco.2005.08.002','Cleaned forecast showing real belief/Cleaned Forecast Regression using Year-Specific c/docs/regression_handoff.md']);

// 5 — Matched sample and grouping.
const s5=frame('Matched Samples and Revision Directions','Comparison design');
txt(s5,'sample-size',`${nf(commonN)} c-estimation updates  →  ${nf(pairedN)} FD-regression pairs`,70,180,1060,65,35,C.red,true);
txt(s5,'sample-reason','FD regressions also require complete interval variables.\nThe smaller sample is not an additional loss caused by cleansing.',70,272,1060,95,29);
table(s5,'direction-flips',[['Original direction','Cleaned direction','Reports'],['Upward','Downward',nf(d.comparison.raw_up_to_cleaned_down)],['Downward','Upward',nf(d.comparison.raw_down_to_cleaned_up)]],70,403,1060,[410,410,240],[49,59,59],29);
const flips=d.comparison.raw_up_to_cleaned_down+d.comparison.raw_down_to_cleaned_up;
txt(s5,'flip-total',`${nf(flips)} direction changes; retain the same original reports.`,70,612,1060,43,31,C.red,true);
txt(s5,'main-direction','Main tables: fixed ORIGINAL upward/downward groups.\nSupplement: regroup separately by each forecast version’s direction.',70,685,1060,90,28);
txt(s5,'pairing-footnote',`${nf(pairedN)} paired updates; ${nf(d.paired.date_clusters)} common dates. Supplementary regrouping changes composition.`,62,818,1090,31,22,C.muted);
note(s5,'C sample does not require downstream FD and basket support. FD models retain the original3172update keys,619dateclusters,2017-01-12 to2021-12-28. Original upward1225,downward1947; cleaned own-sign upward1332,downward1840.30raw-up→clean-down and137raw-down→clean-up. Main directional outcomes are absolute cleaned changes within ORIGINAL groups; retaining sign flips is intentional. Supplement uses each version’s own sign and mixes transformation/composition differences. Conversion stores6422report keys:5879current c-sample updates plus543additional prior bases;498first observed and45other out-of-horizon prior bases. Single-contributor base accepted by user, no arbitrary clipping.',[cfg.comparison_results,cfg.paired_results,'Cleaned forecast showing real belief/Cleaned Forecast Regression using Year-Specific c/docs/four_model_comparison_handoff.md']);

// 6 — Full native regression table (eight coefficients).
const s6=frame('Signed Revisions: Raw versus Cleaned','Regression results');
const signedRows=[['Regressor','Raw','Cleaned']];
const labels=[['Positive net FD','z_plus_100bp'],['Negative net FD magnitude','z_minus_100bp'],['Volatility','volatility_z'],['Positive FD × volatility','z_plus_x_volatility'],['Negative FD × volatility','z_minus_x_volatility'],['Signed net market return','market_return_100bp'],['Signed net basket movement','basket_return_100bp'],['Log prior forecast','prior']];
for(const [lab,t] of labels)signedRows.push([lab,cell('signed_raw',t==='prior'?'prior_forecast_log':t),cell('signed_cleaned',t==='prior'?'cleaned_prior_forecast_log':t)]);
signedRows.push(['Observations',nf(pairedN),nf(pairedN)],['Date clusters',nf(d.paired.date_clusters),nf(d.paired.date_clusters)],['Within R-squared',fmt(d.models.signed_raw.diagnostics.within_r_squared,3),fmt(d.models.signed_cleaned.diagnostics.within_r_squared,3)]);
const st=table(s6,'signed-regression-table',signedRows,70,149,1060,[560,250,250],[39,...Array(8).fill(60),32,32,32],25);
for(let r=1;r<=8;r++)for(let c=1;c<=2;c++){const model=c===1?'signed_raw':'signed_cleaned';const term=labels[r-1][1];const t=term==='prior'?(c===1?'prior_forecast_log':'cleaned_prior_forecast_log'):term;st.getCell(r,c).text.style={typeface:cfg.font_family,fontSize:25,color:C.black,bold:coef(model,t).p_value<.05,alignment:'center'};}
txt(s6,'signed-reading','Positive-FD response stays negative; the prior-level coefficient changes little.',62,782,1090,30,25,C.red,true);
txt(s6,'signed-design','Institution, observation-quarter and horizon FE; date-clustered SE. FD main terms: V = 0.',62,821,1090,25,20,C.muted);
txt(s6,'signed-inference','Outcome: log bp. FD / market / basket: per 100 log bp. * p<.10, ** p<.05, *** p<.01.',62,845,1090,23,19,C.muted);
note(s6,'Outcome is signed revision in log basis points. Positive net FD is cumulative weaker-RMB fixing relative to model-implied benchmark; negative FD regressor is magnitude(max(-Z,0)). Scaled FD and signed market/basket controls are per100logbp. V is original standardized lagged volatility; main FD effects evaluated at V=0. Raw and Cleaned share the3172keys, but Cleaned also replaces prior_forecast_log with cleaned_prior_forecast_log. Date-clustered CR1 with legacy parameter count114, t618 inference. Institution, observation-quarter and21-fixing-day horizon effects; no target FE. Negative-FD main terms insignificant in both saved fits. Larger absolute coefficient does not imply stronger statistical significance: cleaned standard errors also rise. This slide does not estimate revision probabilities, test within-Cleaned directional symmetry or recover causal policy responses.',[cfg.comparison_results,cfg.paired_results]);

// 7 — Compact six-column comparison, with full remaining controls in model.
const s7=frame('Absolute Revisions and Directional Asymmetry','Regression results');
txt(s7,'absolute-subtitle','Main specification: the same reports and fixed original directions',62,150,1090,36,28);
txt(s7,'group-overall','Overall',400,207,250,34,28,C.red,true,'center');txt(s7,'group-up','Original\nupward',650,190,250,67,26,C.red,true,'center');txt(s7,'group-down','Original\ndownward',900,190,250,67,26,C.red,true,'center');
const mods=['absolute_raw','absolute_cleaned','upward_raw','upward_cleaned_fixed','downward_raw','downward_cleaned_fixed'];
const ar=[['Regressor','Raw','Cleaned','Raw','Cleaned','Raw','Cleaned']];
const terms=[['Positive net FD','z_plus_100bp'],['Negative FD magnitude','z_minus_100bp'],['Positive FD × volatility','z_plus_x_volatility'],['Log prior forecast','prior']];
for(const [lab,t]of terms)ar.push([lab,...mods.map(m=>cell(m,t==='prior'?(m.includes('cleaned')?'cleaned_prior_forecast_log':'prior_forecast_log'):t,t==='prior'?0:2))]);
ar.push(['Observations',...mods.map(m=>nf(d.models[m].diagnostics.observations))]);
const at=table(s7,'absolute-regression-table',ar,50,275,1100,[350,125,125,125,125,125,125],[43,74,74,74,74,40],23);
for(let r=1;r<=4;r++)for(let c=1;c<=6;c++){const m=mods[c-1],term=terms[r-1][1],t=term==='prior'?(m.includes('cleaned')?'cleaned_prior_forecast_log':'prior_forecast_log'):term;at.getCell(r,c).text.style={typeface:cfg.font_family,fontSize:23,color:C.black,bold:coef(m,t).p_value<.05,alignment:'center'};}
txt(s7,'absolute-takeaway','Positive FD: smaller magnitudes in original-up groups,\nlarger magnitudes in original-down groups; overall terms are insignificant.',62,701,1090,78,27,C.red,true);
txt(s7,'absolute-design','All fits retain volatility, negative-FD interaction, absolute market/basket controls and three FE.',62,795,1090,25,20,C.muted);
txt(s7,'absolute-inference','Outcome: absolute log bp. Main FD effects: V=0. Date-clustered SE; fixed annual c.',62,820,1090,24,20,C.muted);
txt(s7,'absolute-test-scope','* p<.10, ** p<.05, *** p<.01. This table does not test cross-direction coefficient equality.',62,844,1090,21,19,C.muted);
note(s7,'Selected regression rows, not a reduced regression. All8regressors and institution/quarter/horizon effects remain in every fit. Both negative-FD ×volatility and volatility main effect are retained but omitted from this slide. Absolute market and basket controls are used, unlike signed controls in slide6. Group definitions use ORIGINAL report direction; cleaned sign-flipping reports remain with absolute magnitude, so these are not purely cleaned-up/cleaned-down populations. Within each pair, sample keys are identical. AtV=0positive FD associations are negative in original upward groups and positive in original downward groups; overallpositive FD is insignificant. No formal across-direction or absolute-size cross-column coefficient equality test is inferred. Coefficients/stars use full-precision p-values; bold denotes p<.05.',[cfg.comparison_results,'Cleaned forecast showing real belief/Cleaned Forecast Regression using Year-Specific c/Main — Same Reports, Original Directions/RESULTS.html']);

// 8 — Joint response-function equality and interaction follow-up.
const s8=frame('Paired Tests of Positive-FD Responses','Formal comparison');
txt(s8,'paired-response-definition','Positive-FD response at standardized volatility V:',70,165,1060,39,29);
await eq(s8,'response-functions',String.raw`r_R(V)=\beta_R+\theta_RV,\qquad r_C(V)=\beta_C+\theta_CV`,600,226,1070,49);
await eq(s8,'joint-null',String.raw`H_0:\quad\beta_C=\beta_R\quad\mathrm{and}\quad\theta_C=\theta_R`,600,315,1060,53);
const testRows=[['Paired test','p-value','Conclusion'],['Entire positive-FD response',fmt(d.paired.primary_test.p_value,4),'Reject equality'],['Volatility interaction only',fmt(d.paired.interaction_difference_test.p_value,4),'Do not reject']];
table(s8,'paired-test-table',testRows,70,431,1060,[570,180,310],[52,81,81],29);
txt(s8,'paired-main-conclusion','Response functions differ; volatility dependence is not established.',70,699,1060,75,30,C.red,true);
txt(s8,'paired-statistical-note',`Same ${nf(pairedN)} reports; ${nf(d.paired.date_clusters)} common date clusters. Joint F(2, 618) = ${fmt(d.paired.primary_test.F_statistic,3)}.`,62,810,1090,29,22,C.muted);
txt(s8,'paired-conditioning','Cross-equation covariance is included. Annual c is held fixed; follow-up tests are unadjusted.',62,842,1090,25,20,C.muted);
note(s8,'R=Raw,C=Cleaned. Each response refers to signed revision per100logbp positive FD, conditional on original controls. The primary null has exactly2restrictions: equality of positive-FD main and interaction coefficients. Negative-FD main/interaction remain in both equations, untested. Equation-specific nuisance slopes and fixed effects are allowed; Cleaned uses its own lag control. Common-date cluster influence scores include cross-equation covariance and preserve each equation’s original CR1diagonal blocks. WaldW8.0518889; F(2,618)4.0259445, p0.01831668. Interactiondifference t618=-1.59686985,p0.11080584. Large-cluster approximation, not exact finite-sample inference. Follow-up comparison chosen after inspecting prior results; not preregistered confirmatory research. First-stage c uncertainty and arbitrary cross-date dependence are excluded.',[cfg.paired_results,'Cleaned forecast showing real belief/Comparing raw:cleaned version of regression/docs/positive_fd_comparison_specification.md']);

// 9 — Two native editable quantitative charts; pointwise paired intervals.
const s9=frame('Differences across Volatility Levels','Effect sizes');
txt(s9,'references-definition','Low / median / high = original 25th / 50th / 75th volatility percentiles',62,156,1090,40,27);
const refs=d.paired.reference_effects,x=[1,2,3];
const respSeries=[];
for(const [version,col,offset]of [['raw',C.raw,-.055],['cleaned',C.red,.055]]){
 for(let i=0;i<3;i++)respSeries.push(line(`${version}95%CI ${i+1}`,[x[i]+offset,x[i]+offset],[refs[i][version+'_ci95_lower'],refs[i][version+'_ci95_upper']],col,3));
 respSeries.push(points(version==='raw'?'Raw':'Cleaned',x.map(z=>z+offset),refs.map(r=>r[version+'_estimate']),col,11,version==='raw'?'square':'circle'));
}
scatter(s9,'Raw and Cleaned responses',{left:40,top:231,width:550,height:405},respSeries,axis('',0,4,1,'0'),axis('Response (log bp)',-500,50,100,'0'));
const difSeries=[line('Zero',[0,4],[0,0],'#999999',1.3)];
for(let i=0;i<3;i++)difSeries.push(line(`Paired95%CI ${i+1}`,[x[i],x[i]],[refs[i].difference_ci95_lower,refs[i].difference_ci95_upper],C.red,3));
difSeries.push(points('Cleaned minus Raw',x,refs.map(r=>r.difference_estimate),C.red,11));
scatter(s9,'Paired difference: Cleaned − Raw',{left:610,top:231,width:550,height:405},difSeries,axis('',0,4,1,'0'),axis('Difference (log bp)',-250,50,50,'0'));
txt(s9,'left-x-label','1: Low       2: Median       3: High',103,643,450,31,23,C.muted,false,'center');txt(s9,'right-x-label','1: Low       2: Median       3: High',671,643,450,31,23,C.muted,false,'center');
txt(s9,'legend-raw','■ Raw',180,198,180,30,24,C.raw,true);txt(s9,'legend-cleaned','● Cleaned',370,198,210,30,24,C.red,true);
txt(s9,'volatility-takeaway','More negative point differences at higher volatility;\ninteraction-difference p = '+fmt(d.paired.interaction_difference_test.p_value,4)+'.',70,706,1060,77,29,C.red,true);
txt(s9,'reference-units','Responses per 100 log bp positive FD. 95% pointwise intervals; not simultaneous bands.',62,810,1090,27,21,C.muted);
txt(s9,'reference-interpretation','Reference points, not split-sample fits. Different significance levels do not prove heterogeneity.',62,841,1090,25,20,C.muted);
note(s9,'Reference volatility values come from ORIGINAL full common-parent unique-date distribution, not subgroup standardization. They are p25=-0.64110945997,p50=-0.07714467403,p75=0.72320273186 on originalV scale. No additional filter or sample split. Leftchart uses equation-specific pointwise intervals; rightchart uses paired cross-equation covariance, so its interval is not obtained by subtracting two intervals. Exact scalar references are in canonicalresults.95%pointwise t618intervals, no simultaneous band or multiplicity adjustment. Neither rising point differences nor low nonsignificant/high significant contrasts establish volatility heterogeneity; use separate interaction-difference testp0.1108. Gray=Raw;red=Cleaned and paired difference. All numerical chart series are native editable chart data, including interval endpoints.',[cfg.paired_results]);

// 10 — Findings, one decision, concise limits.
const s10=frame('Findings and Decisions for Discussion','Conclusion');
txt(s10,'finding-one','Annual c differs: use year-specific estimates for this exercise.',70,184,1060,76,32,C.red,true);
txt(s10,'finding-two','The negative positive-FD response remains after cleansing.\nRaw and Cleaned response functions differ in the paired test.',70,297,1060,94,31);
txt(s10,'finding-three','The prior-level relationship remains; evidence for\nvolatility-dependent differences is insufficient.',70,426,1060,94,31);
txt(s10,'discussion-heading','Decision for discussion',70,579,1060,42,32,C.red,true);
txt(s10,'discussion-choice','Keep annual c as the main specification,\nor develop a one-year rolling-window estimate?',70,639,1060,95,31);
txt(s10,'limits','Limits: fixed-c inference; no new probability model; no direct private-belief validation.',62,804,1090,30,22,C.muted);
txt(s10,'deferred','FX recovery simulations are deferred. Results are conditional associations, not causal effects.',62,841,1090,24,20,C.muted);
note(s10,'Completed: macro acquisition/prior timing, common-c estimation, annual heterogeneity bootstrap, unrestricted annual-c conversion, original-key signed/absolute Raw/Cleaned comparisons, fixed/reclassified grouping presentations, paired positive-FD equality and volatilityreference tests. Not completed: rolling c, fullfirst-stage uncertainty, cleaned probabilitymodels, FX structuralrecovery simulation and overreaction tests. Negativec has a plausible interpretation in strategicforecastdifferentiation literature but2021doesnotestablishantiherding. Currentannualfull-year c is an ex-post empiricalconstruction, not a claim to realtime forecastavailability. EstimatedFD contains retrospective components and doesnotidentify a policy shock or centralbankintent. Proposed nextdecision forsupervisor is timevariationestimation, without committing tonewwork beforediscussion.',[cfg.annual_results,cfg.comparison_results,cfg.paired_results]);

if(p.slides.items.length!==10)throw Error('Exactly10slides required');
for(const e of eqs)p.slides.items[e.slide-1].speakerNotes.append('\n\nLaTeX source:\n'+e.latex);
await fs.writeFile(path.join(record,'equations.json'),JSON.stringify(eqs,null,2)+'\n');
await fs.writeFile(path.join(record,'display_cells.json'),JSON.stringify(display,null,2)+'\n');
await fs.writeFile(path.join(record,'native_chart_data.json'),JSON.stringify(chartData,null,2)+'\n');
const candidate=path.join(build,'candidate.pptx');await(await PresentationFile.exportPptx(p)).save(candidate);
await finalizePresentation({workspaceDir:root,candidatePath:candidate,finalPath:path.join(root,cfg.final_path),pythonExecutable:path.join(runtime,'python/bin/python3'),integrityValidatorPath:path.join(skill,'container_tools/inspect_presentation_package_integrity.py'),layoutValidatorPath:path.join(skill,'container_tools/inspect_presentation_layout_geometry.py'),layoutArgs:['--expected-slide-size-emu','11430000,8572500','--validate-bullet-geometry','--validate-heading-fit','--require-native-table-slide','3','--require-native-table-slide','5','--require-native-table-slide','6','--require-native-table-slide','7','--require-native-table-slide','8'],explicitTotalSlideCount:10,requiredNativeTableOwnerSlides:[3,5,6,7,8],requiredNativeChartOwnerSlides:[3,9],nativeChartTargetApplication:'portable',materializeLiteralChartWorkbooks:true,fontPolicy:{basis:'design',families:[cfg.font_family]},verifyArtifactToolImport:true,receiptPath:path.join(record,'validation.json')});
const saved=await PresentationFile.importPptx(await FileBlob.load(path.join(root,cfg.final_path)));
for(let i=0;i<10;i++){const png=await saved.export({slide:saved.slides.items[i],format:'png',scale:1.2});await fs.writeFile(path.join(record,`previews/slide-${String(i+1).padStart(2,'0')}.png`),new Uint8Array(await png.arrayBuffer()));console.log('Rendered slide '+(i+1));}
await fs.mkdir(path.dirname(path.join(root,cfg.pdf_path)),{recursive:true});
const {execFileSync}=await import('node:child_process');execFileSync(path.join(runtime,'python/bin/python3'),[path.join(root,'report/code/build_cleaned_forecast_preview_pdf.py'),'--preview-dir',path.join(record,'previews'),'--output',path.join(root,cfg.pdf_path)]); // Raster PDF preview; original PPTX tables/charts remain native and editable.
for(const [rel,h]of Object.entries(pins.source_sha256))if(hash(await fs.readFile(path.join(root,rel)))!==h)throw Error('Protected source changed: '+rel);
await fs.writeFile(path.join(record,'build_receipt.json'),JSON.stringify({generated_at_utc:new Date().toISOString(),effective_config:cfg,slides:10,standalone:true,master_unchanged:true,models_refitted:false,sources_unchanged:true,equation_count:eqs.length,native_table_slides:[3,5,6,7,8],native_chart_slides:[3,9],chart_data_presentation_precision_significant_digits:12,pdf_type:'Raster preview from inspected slide renders',rendered_slides:10,pptx_sha256:hash(await fs.readFile(path.join(root,cfg.final_path))),pdf_sha256:hash(await fs.readFile(path.join(root,cfg.pdf_path))),code_sha256:hash(await fs.readFile(fileURLToPath(import.meta.url))),config_sha256:hash(await fs.readFile(cfgPath)),runtime:{node:process.version,artifact_tool:JSON.parse(await fs.readFile(path.join(path.dirname(req.resolve('@oai/artifact-tool')),'../package.json'),'utf8')).version,mathjax:'3.2.2'},visual_review:'pending'},null,2)+'\n');
console.log(JSON.stringify({pptx:cfg.final_path,pdf:cfg.pdf_path,slides:10}));
