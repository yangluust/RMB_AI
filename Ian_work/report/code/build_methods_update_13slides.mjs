import {updateCenteredC} from './update_methods_centered_c.mjs';
import {updateBreaksSlide} from './update_methods_breaks_slide.mjs';
import {updateMatchedSlides} from './update_methods_matched_slides.mjs';
// Viewer-bound authoring module. Call build(presentation, slideData) inside artifactSession.run.
export function build(p,d){
 const red='#B00000',titleRed='#CC0000',ink='#111111',gray='#555555',pale='#F2F2F2',line='#D9D9D9',blue='#356A93',font='Helvetica Neue';
 p.slides.keep([]);p.theme.defaultFont=font;
 let seq=0;
 const rect=(s,x,y,w,h,fill)=>s.shapes.add({geometry:'rect',name:'frame_'+(++seq),position:{left:x,top:y,width:w,height:h},fill,line:{fill:'none',width:0}});
 const tx=(s,text,x,y,w,h,size=27,color=ink,bold=false,align='left')=>{let a=s.shapes.add({geometry:'textbox',name:'text_'+(++seq),position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}});a.text=text;a.text.insets=0;a.text.style={typeface:font,fontSize:size,color,bold,alignment:align};return a;};
 const table=(s,values,x,y,widths,heights,size=25)=>{const t=s.tables.add({rows:values.length,columns:values[0].length,left:x,top:y,width:widths.reduce((a,b)=>a+b),height:heights.reduce((a,b)=>a+b),columnWidths:widths,values});t.styleOptions={headerRow:false,bandedRows:false,firstColumn:false};t.borders.assign({fill:'#FFFFFF',width:0});t.cells.block({row:0,column:0,rowCount:values.length,columnCount:widths.length}).assign({fill:'#FFFFFF',textStyle:{typeface:font,fontSize:size,color:ink},margins:{left:10,right:10,top:5,bottom:5},anchor:'center'});for(let r=0;r<values.length;r++){t.rows[r].height=heights[r];for(let c=0;c<widths.length;c++){let cell=t.getCell(r,c);cell.text.style={typeface:font,fontSize:r===0?size-1:size,color:r===0?red:ink,bold:r===0,alignment:c===0?'left':'center'};if(r===0){cell.fill=pale;}else if(r%2===0)cell.fill='#FAFAFA';}}return t;};
 const slide=(title,section,notes,sources)=>{let s=p.slides.add({width:1200,height:900,layout:'Blank',background:{fill:'#FFFFFF'}});let n=p.slides.items.length;rect(s,0,0,1200,36,line);rect(s,0,0,600,36,red);tx(s,section,35,5,545,30,23,'#FFFFFF',false,'right');rect(s,0,36,1200,91,pale);tx(s,title,28,57,1144,62,38,titleRed);rect(s,0,871,1200,29,pale);rect(s,0,871,390,29,red);tx(s,'CNY/USD forecast revisions',26,874,355,25,18,'#FFFFFF');tx(s,'Methods and results update · 26 October 2026',420,874,650,25,18,red);tx(s,String(n).padStart(2,'0')+' / 13',1085,874,90,25,18,red,false,'right');s.speakerNotes.text=notes+'\n\nSources (existing saved results; no regression rerun):\n'+sources.map(a=>d.project+'/'+a).join('\n');return s;};
 const callout=(s,text,y=742,h=87)=>{rect(s,40,y,1120,h,pale);tx(s,text,58,y+12,1084,h-20,26,red);};
 const foot=(s,text,y=835)=>tx(s,text,40,y,1120,30,19,gray);
 const num=(x,dec=2)=>{const z=Math.abs(x)<.5*Math.pow(10,-dec)?0:x;return z.toFixed(dec).replace('-', '−');};
 const pv=x=>x<.001?'< 0.001':num(x,3);
 const ci=(x,dec=2)=>num(x.estimate,dec)+'\n['+num(x.ci95_lower,dec)+', '+num(x.ci95_upper,dec)+']';
 const coef=(v,m,sign)=>d.coefficients[v][m][sign];
 const base='Baseline Regression 20261015ver net Z',day='Baseline Regression previous-day (non-cunulative)',tm='Consensus Coefficient c - Time Variation and Structural Breaks',roll=tm+'/Plotting 12-month Rolling c ',clean=tm+'/Cleaned Forecast Regression using Rolling c';
 const cmpSources=(models)=>[...['cumulative','daily'].flatMap(v=>models.map(m=>(v==='cumulative'?base:day)+'/'+({probability_overall:'Revision Probability/Overall Probability',probability_upward:'Revision Probability/Upward Probability',probability_downward:'Revision Probability/Downward Probability',signed_size:'Signed Revision',absolute_size_overall:'Absolute Revision Size/Overall Revision Size',absolute_size_upward:'Absolute Revision Size/Upward Revision Size',absolute_size_downward:'Absolute Revision Size/Downward Revision Size'}[m])+'/output/coefficients.csv'))];
 const axis=(title,min,max,major,format='0.0')=>({visible:true,title:{text:title,textStyle:{fontSize:22,fill:ink}},min,max,majorUnit:major,numberFormatCode:format,textStyle:{fontSize:21,fill:gray},line:{fill:'#999999',width:.8},majorGridlines:{fill:'#E5E5E5',width:.6}});
 // Presentation view: 12 significant digits fit Excel snapshots; authoritative result files retain full precision.
 const excelNumber=z=>z===null?null:Number(z.toPrecision(12));
 const series=(name,x,y,color,width=1.5,marker='none')=>({name,xValues:x.map(excelNumber),values:y.map(excelNumber),line:{fill:color,width,style:'solid'},smooth:false,marker:{symbol:marker,size:6,fill:color}});
 const chart=(s,x,y,w,h,ser,xa,ya)=>s.charts.add('scatter',{position:{left:x,top:y,width:w,height:h},series:ser,scatterOptions:{style:'lineWithMarkers'},hasLegend:false,xAxis:{...xa,tickLabelPosition:'low'},yAxis:ya,chartFill:'#FFFFFF',chartLine:{fill:'#FFFFFF',width:0},plotAreaFill:'#FFFFFF',plotAreaLine:{fill:'#FFFFFF',width:0}});
 const year=d.rolling.date.map(z=>{let dt=new Date(z+'T00:00:00Z'),yy=dt.getUTCFullYear();return yy+(dt-Date.UTC(yy,0,1))/(Date.UTC(yy+1,0,1)-Date.UTC(yy,0,1));});

 // 1. Establish the exact current baseline and comparable estimands.
 let s=slide('Baseline specification and sample update','1  Baseline',
 '本次的 baseline 明确指净累计版本 Baseline Regression 20261015ver net Z，使用篮子缺失日贡献0后的扩样结果。FD 是中间价的实际对数水平减去模型预测对数水平；正值对应较弱人民币，负值对应较强人民币。这个符号不等于因果识别出的政策意图。净累计先把带符号日度 FD 在原重置区间内相加，再拆成非负的 Z+ 与 Z−。所有日历边界按 fixing day；不含重置日与观察当日。1 log bp = 0.0001个对数点，信号以100 log bp为一单位。概率使用所有风险集观测，幅度只用实际数字修改；有方向的绝对幅度按原始修改方向分组。控制包含波动率及交互、市场/篮子、上一份预测对数；概率和绝对幅度对市场/篮子取绝对净值，signed保留方向。OLS/LPM，机构、观察季度、期限组固定效应，观察日期聚类CR1及t临界值。',
 [base+'/config/common.json',base+'/output/sample_details.json']);
 tx(s,'Question: do depreciation-side fixing deviations predict\nrevisions toward RMB appreciation?',40,153,1120,84,30,ink,true);
 tx(s,'FD = fixing deviation: actual minus model-implied log fixing.',40,248,1120,40,26);
 tx(s,'Net accumulation first; then Z+ = max(Z, 0), Z− = max(−Z, 0).',40,298,1120,42,27);
 table(s,[['Model family','Observations used','Current support'],['Probability (linear model)','All institution–target–date rows',d.baseline_sample.rows.toLocaleString('en-US')+' rows'],['Signed / overall absolute size','Actual numerical updates',d.baseline_sample.outcome_counts.D.toLocaleString('en-US')+' updates'],['Directional absolute size','Updates in the original direction',d.baseline_sample.outcome_counts.Du.toLocaleString('en-US')+' up / '+d.baseline_sample.outcome_counts.Dd.toLocaleString('en-US')+' down']],40,365,[285,530,305],[60,74,74,74],25);
 tx(s,'Controls: volatility, FD × volatility, market, basket, prior forecast.\nFixed effects: institution, observation quarter, horizon group.\nInference: observation-date clusters.  Horizon: h ≤ 252 fixing days.',40,678,1120,123,25);
 foot(s,'USD/CNY up = RMB depreciation; USD/CNY down = RMB appreciation.  1 log bp = 0.0001 log points.');

 // 2. Specification before results.
 s=slide('Previous-day specification','2  Daily signal check',
 't 是机构预测所在的观察日；t−1与t−2是统一中间价交易日历的前两天。FD直接使用上一交易日的日度偏离水平FD(t−1)，不再差分。市场和篮子使用同一段 t−2→t−1 的对数变动。所需日期真实缺失就剔除，不用最近可得值代替；日度版也不要求更早累计区间完整。因此单日样本可能更大。其他回归设定沿用net baseline，包括机构、季度、期限组FE、日期聚类、波动率原有标准化及其既定滞后，不另加一天。两版样本与信号定义同时不同，后面结果尚不能识别纯窗口效应。',
 [day+'/config/design.json',day+'/output/sample_details.json',base+'/config/common.json']);
 tx(s,'Use the same previous fixing day for every institution.',40,157,1120,50,30,ink,true);
 table(s,[['Input','Net cumulative baseline','Previous-day version'],['FD signal','Net sum over the reset interval','FD(t−1); no extra difference'],['Market price','Net change over the same interval','log P(t−1) − log P(t−2)'],['Basket','Net change over the same interval','log B(t−1) − log B(t−2)'],['Missing observations','Basket missing-day contribution = 0;\nFD / market gaps remain strict','Drop genuine missing inputs;\nkeep one common date rule']],40,230,[220,450,450],[65,78,78,78,106],25);
 tx(s,'P = market price; B = basket index; t−1 and t−2 follow the fixing calendar.',40,654,1120,42,23,gray);
 callout(s,'Samples differ: '+d.baseline_sample.rows.toLocaleString('en-US')+' cumulative rows vs '+d.daily_sample.rows.toLocaleString('en-US')+' daily rows.\nAll other model settings are retained.',724,100);

 function comparisonTables(s,models,labels,dec){
   for(let j=0;j<2;j++){
     const sign=j?'minus':'plus',x=j?620:40;
     tx(s,j?'Negative FD magnitude (stronger RMB)':'Positive FD (weaker RMB)',x,244,540,40,26,red,true);
     const vals=[['Outcome','Cumulative','Previous day'],...models.map((m,i)=>[labels[i],ci(coef('cumulative',m,sign),dec),ci(coef('daily',m,sign),dec)])];
     table(s,vals,x,300,[145,195,200],[64,101,101,101],23);
   }
 }
 // 3. Daily probability results.
 s=slide('Previous-day results: revision probability','2  Daily signal check',
 '每格为系数与95%日期聚类置信区间。概率系数乘100后，以百分点呈现；FD信号仍以100 log bp为单位。V是原样本统一标准化的波动率，这里V=0即原标准化样本均值；因为包含FD与V的交互项，不能把该系数解释为所有波动率状态下的同一个效果。正FD与向下修改概率在累计版显著为正，但单日版相应区间跨0；单日版负FD幅度与向上修改概率正相关，p='+pv(coef('daily','probability_upward','minus').p_value)+'。这与教授之前的方向更接近，但没有正式跨侧系数差异检验，也没有固定共同样本，所以不宣称非对称关系已经翻转。日度单点估计的显著性不是多重检验调整后的结论。',cmpSources(['probability_overall','probability_upward','probability_downward']));
 tx(s,'The daily estimates are less precise on the depreciation side.',40,157,1120,48,29,ink,true);
 tx(s,'Change in probability (percentage points) per 100 log bp of FD, at V = 0.',40,207,1120,35,24,gray);
 comparisonTables(s,['probability_overall','probability_upward','probability_downward'],['Any update','Upward\nrevision','Downward\nrevision'],2);
 callout(s,'Daily negative-FD magnitude is associated with more upward revisions.\nThe positive-FD / downward-revision estimate includes zero.',718,106);
 foot(s,'Cells: estimate [95% confidence interval].  V = standardized volatility (0 = mean).  Different samples; no formal difference test.');

 // 4. Signed revision results.
 s=slide('Previous-day results: signed revision size','2  Daily signal check',
 '这里仅保留实际数字修改。因变量为10000乘新预测对旧预测比值的对数；负值表示预测朝人民币升值方向修改。两种信号的效应均在V=0比较。单日版正FD系数为'+num(coef('daily','signed_size','plus').estimate,2)+'，95%区间为['+num(coef('daily','signed_size','plus').ci95_lower,2)+','+num(coef('daily','signed_size','plus').ci95_upper,2)+']，p='+pv(coef('daily','signed_size','plus').p_value)+'；其符号与累计版一致，仍是较弱人民币的FD对应更偏升值的修改。单日FD的100bp变动可能远大于典型单日变动，不应将数值直接视为典型日的经济影响；比较数值还受样本与信号分布变化影响。波动率主效应在两侧FD均为0时定义，单日系数'+num(coef('daily','signed_size','volatility').estimate,2)+'、p='+pv(coef('daily','signed_size','volatility').p_value)+'，不代表所有FD水平下的总波动率效应。',cmpSources(['signed_size']));
 tx(s,'Outcome = 10,000 × log(new forecast / prior forecast).',40,157,1120,48,30,ink,true);
 tx(s,'Actual updates only.  Negative revision = a move toward RMB appreciation.',40,215,1120,38,25,gray);
 table(s,[['FD effect at V = 0','Cumulative','Previous day'],['Positive FD\n(weaker RMB)',ci(coef('cumulative','signed_size','plus')),ci(coef('daily','signed_size','plus'))],['Negative FD magnitude\n(stronger RMB)',ci(coef('cumulative','signed_size','minus')),ci(coef('daily','signed_size','minus'))]],65,295,[350,350,335],[70,130,130],28);
 tx(s,'Units: revision log bp per 100 log bp of FD; brackets show 95% intervals.',65,645,1080,38,23,gray);
 callout(s,'The positive-FD coefficient remains negative in the daily model (p = '+pv(coef('daily','signed_size','plus').p_value)+').\nIts confidence interval is wide; the larger point estimate needs care.',718,106);

 // 5. Absolute-size family.
 s=slide('Previous-day results: absolute revision size','2  Daily signal check',
 '绝对幅度为带符号修改的绝对值；overall只取实际数字更新，向上/向下模型只取各自原始方向的更新。各格为V=0的FD系数与95%聚类区间，单位为修改log bp/100 log bp FD。日度版六个展示的FD系数区间都跨0。累计版正FD对应向上幅度较小、向下幅度较大，但单日版本估计很不精确。因此概率、signed与absolute并不回答同一问题，不能合并说所有发现都消失或全部翻转。两版样本不同，差异尚非正式窗口检验。',cmpSources(['absolute_size_overall','absolute_size_upward','absolute_size_downward']));
 tx(s,'Absolute size asks how large a revision is, conditional on updating.',40,157,1120,48,29,ink,true);
 tx(s,'Revision log bp per 100 log bp of FD, at V = 0.  Directions use the original revision.',40,207,1120,35,23,gray);
 comparisonTables(s,['absolute_size_overall','absolute_size_upward','absolute_size_downward'],['All updates','Upward\nupdates','Downward\nupdates'],1);
 callout(s,'All six daily FD confidence intervals include zero.\nThe daily size estimates are too imprecise to settle the asymmetry.',718,106);
 foot(s,'Cells: estimate [95% confidence interval].  Different samples; absence of significance does not prove no effect.');

 // 6. Horizon graph with descending categories and baseline bands as native series.
 s=slide('Regressions by remaining forecast horizon','3  Horizon check',
 'h是到预测目标日剩余的fixing日数，H=ceil(h/21)，ceil表示向上取整，为原有12个期限组，h≤252。每组重跑原有7项模型，删除组内恒定的H固定效应；机构和观察季度FE、控制及日期聚类保留，各系数均重新估计。统一使用原波动率标准化，图在V=0。图选择正FD与向下修改概率面板，H从左到右12到1。红色点线为各组估计，浅红上下边界为95%逐点区间，灰色实线和两条灰色虚线为全样本净累计baseline及区间。单组显著性或区间重叠不能检验组间差异。H=1仅19–21日，有1165行、20个观察日及31次修改；四个幅度模型样本不足，不能据此直接验证声誉成本机制。',
 ['01 Probability by Horizon/output/marginal_effect_comparison.csv','01 Probability by Horizon/output/baseline_plot_references.csv','01 Probability by Horizon/output/sample_support.csv']);
 tx(s,'H = ceil(h / 21); keep institution + quarter fixed effects within each H.',40,151,1120,40,28);
 tx(s,'Positive FD → downward revision probability, at V = 0 (percentage points / 100 log bp).',40,200,1120,40,24,gray);
 const hs=d.horizon,xx=hs.map((_,i)=>i+1),hb=d.horizon_baseline;
 const hser=[series('Pooled baseline',xx,xx.map(()=>hb.reported_effect),'#777777',1.8),series('Pooled lower 95%',xx,xx.map(()=>hb.reported_ci95_lower),'#AAAAAA',1.2),series('Pooled upper 95%',xx,xx.map(()=>hb.reported_ci95_upper),'#AAAAAA',1.2),series('H-specific lower 95%',xx,hs.map(a=>a.reported_ci95_lower),'#D69898',1.5),series('H-specific upper 95%',xx,hs.map(a=>a.reported_ci95_upper),'#D69898',1.5),series('H-specific estimates',xx,hs.map(a=>a.reported_effect),red,2.1,'circle')];
 s.charts.add('line',{position:{left:40,top:256,width:1120,height:427},categories:hs.map(a=>String(a.horizon_bin)),series:hser.map(a=>({...a,xValues:undefined})),hasLegend:false,xAxis:{...axis('H: remaining-horizon group',undefined,undefined,undefined,'0'),tickLabelPosition:'low',majorGridlines:null},yAxis:axis('Percentage points',-5,5,1),chartFill:'#FFFFFF',chartLine:{fill:'#FFFFFF',width:0},plotAreaFill:'#FFFFFF',plotAreaLine:{fill:'#FFFFFF',width:0}});
 tx(s,'Red: group estimates + 95% bounds     Gray: pooled baseline + 95% bounds',90,691,1050,34,22,gray);
 callout(s,'Drop horizon fixed effects within groups; retain all other baseline settings.\nH = 1 has limited support.  No formal cross-horizon equality test yet.',745,82);

 // 7. c model: do not conflate its controls with the revision regression.
 s=slide('Estimating the consensus coefficient c','4  Time-varying consensus',
 'c在另一个预测水平回归中估计，不是修改回归的FD系数。用实际数字更新报告，因变量是原始USD/CNY预测水平，解释变量为上一完整fixing日同一目标日的原始算术平均共识，包含本机构上一份预测。c是给定控制及FE后的共识系数，不能直接解释为因果从众权重。控制是上一市场汇率水平、中美两年期国债利差、美元指数DXY的单步变动及股票隐含波动率指数VIX的水平；FE为机构、观察年和期限组，聚类为年×期限组。注意与baseline季度FE/日期聚类不同。有效数字更新5879次，72个聚类；共同c为'+num(d.breaks.source_pooled_c,4)+'。',
 ['Cleaned forecast showing real belief/Consensus Coefficient c Estimation/config/consensus_regression.json','Cleaned forecast showing real belief/Consensus Coefficient c Estimation/output/consensus_coefficient/results.json']);
 tx(s,'Estimate forecast levels on the prior same-target consensus.',40,157,1120,50,31,ink,true);
 rect(s,40,237,1120,86,pale);tx(s,'Forecast = c × prior raw consensus + controls + fixed effects + error',60,262,1080,45,29,red);
 table(s,[['Component','Definition'],['Prior raw consensus','Arithmetic mean for the same target on the previous fixing day;\nincludes the institution’s own prior forecast'],['Controls','Prior market level, China–US 2-year yield gap,\nDollar-index change; VIX (equity volatility index) level'],['Fixed effects / inference','Institution + observation year + horizon group;\nyear × horizon clusters']],40,365,[290,830],[60,94,94,94],26);
 callout(s,d.breaks.n_updates.toLocaleString('en-US')+' numerical updates; '+d.breaks.clusters+' clusters; pooled c = '+num(d.breaks.source_pooled_c,4)+'.\nThis is a conditional association with consensus.',739,87);

 // 8. Rolling c and support.
 s=slide('Rolling c: prior 12 calendar months','4  Time-varying consensus',
 '每个统一fixing日锚点t，使用[t−12个自然月,t)内的原始c回归有效预测更新，严格排除当日；不是252交易日。其余控制、FE及聚类沿用原始c模型。2017-01-04至2021-12-31有1216个有效c。每窗'+Math.min(...d.rolling.n)+'至'+Math.max(...d.rolling.n)+'次更新。红线为估计，浅红线为逐点95%wild cluster bootstrap hull边界，深灰为全样本c；这些是重叠窗口，不能当作独立观测，也不是整条曲线的同时区间。负的c保留、不截断、不按显著性筛选。窗口平滑会使突变时间变得模糊，因此正式断点检验回到原始预测水平回归。',
 [roll+'/config/rolling_c.json',roll+'/output/rolling_c.csv']);
 tx(s,'For each fixing day t, estimate the original equation on [t − 12 months, t).',40,151,1120,42,28);
 tx(s,'Calendar months; exclude today; require a full history.  Retain negative estimates.',40,204,1120,36,24,gray);
 chart(s,40,263,1120,365,[series('Lower pointwise 95%',year,d.rolling.lower,'#D7A3A3',1),series('Upper pointwise 95%',year,d.rolling.upper,'#D7A3A3',1),series('Pooled c',year,year.map(()=>d.breaks.source_pooled_c),'#777777',1.4),series('Rolling c',year,d.rolling.c,red,1.8)],axis('',2017,2022,1,'0'),axis('c',-1,1.25,.5));
 chart(s,40,649,1120,146,[series('Updates in each window',year,d.rolling.n,blue,1.3)],axis('',2017,2022,1,'0'),axis('Updates',500,1500,500,'0'));
 foot(s,'Red: c and pointwise 95% bootstrap bounds.  Gray: pooled c.  Blue: valid numerical updates in each window.',821);

 // 9. Exactly matched daily comparison.
 s=slide('Rolling c and FX volatility: matched dates','4  Time-varying consensus',
 '这里把原来每天都有的波动率匹配到所有有效c锚点，而非只保留机构有更新的日子。实际滚动c有1216个统一日历锚点，全部能匹配既有波动率；其中804天原始c估计源有更新、412天没有。波动率是原有20个fixing日市场汇率波动率，已经滞后一天，不另加滞后、不做12个月平均。两图共用精确的同一日期序列，只在绘图轴上转为小数年份。原始数据保留日期。相关性是描述性，重叠窗口和时间依赖下不报告简单相关p值，不推断因果。',
 [roll+'/Volatility Comparison/config/comparison.json',roll+'/Volatility Comparison/output/matched_daily_series.csv',roll+'/Volatility Comparison/output/results.json']);
 tx(s,'Match volatility to every valid c anchor; retain days with no forecast update.',40,151,1120,45,29,ink,true);
 tx(s,d.rolling.date.length.toLocaleString('en-US')+' exact date matches; no interpolation and no extra lag.',40,203,1120,40,25,gray);
 chart(s,40,265,1120,235,[series('Rolling c',year,d.rolling.c,red,1.8)],axis('',2017,2022,1,'0'),axis('c',-.5,1,.5));
 chart(s,40,516,1120,235,[series('FX volatility',year,d.volatility,blue,1.7)],axis('Same fixing-day anchors',2017,2022,1,'0'),axis('FX volatility (log bp)',0,60,20,'0'));
 foot(s,'Volatility: the original 20-fixing-day series, already lagged one fixing day.  Visual comparison is descriptive.',816);

 // 10. Search-adjusted interpretation.
 s=slide('Structural breaks: test the original equation','5  Structural breaks',
 '这项分析不是对平滑的滚动c折线直接找拐点，而是对原始5879个有效更新的预测水平回归做全局分段搜索，允许c、其他斜率和各段FE变化。方法为Bai–Perron式框架下的秩调整残差平方和搜索与cluster jackknife wild bootstrap校准，不是套用教科书sup-Wald临界值。最短12个自然月，同一更新日期不拆开，最大4个断点；1999次bootstrap每次重搜时间与数量。整体方程p=.0005，表明某些系数发生变化。最优数量4触及可行上限，日期是新段开始日2017-06-20、2018-06-22、2019-09-30、2020-11-27。c单独的主要搜索校正p=.9700；固定4断点数量的敏感性p=.0895，不替代主要检验。因此不能把四个日期说成已经证实的四个c结构断点。',
 [tm+'/Structural Break Tests for c/REGRESSION_SPECIFICATION.md',tm+'/Structural Break Tests for c/output/results.json']);
 tx(s,'Return to the original forecast-level equation; allow all coefficients to vary.',40,151,1120,45,29,ink,true);
 tx(s,'Global segmented search + cluster wild bootstrap; '+d.breaks.selection.global.draws.toLocaleString('en-US')+' draws with re-search.\nMinimum segment: 12 calendar months.  Maximum feasible breaks: 4.',40,216,1120,92,27);
 table(s,[['Question','Search-adjusted result'],['Does the full equation change?','p = '+num(d.breaks.selection.global.p_value,4)],['Does c itself differ across regimes?','p = '+num(d.breaks.c_equality.p_value,4)]],40,344,[780,340],[66,88,88],28);
 tx(s,'Selected new-regime start dates:',40,628,1120,40,27,red,true);
 tx(s,d.breaks.segments.slice(1).map(a=>a.start_inclusive).join('   ·   '),40,679,1120,42,27);
 callout(s,'Four breaks hit the search cap.  The full equation changes,\nbut four distinct c regimes are not established by the primary test.',746,82);

 // 11. Conversion at each original report's own information set.
 s=slide('Cleaning reports with time-varying c','6  Cleaned forecasts',
 'Fraw是该次原始报告预测水平，Cprior是其上一fixing日同目标的原始共识，c(t)只来自该报告日前12自然月。按公式把共识成分反推出来；这是依赖线性模型的调整，不称为已经识别的真实私人信念。上一份和新一份报告各用各自发表时的c和共识，不能用新报告当天的c同时重算两个端点。无修改日持有此前已清洗的报告，不能随着c每天变化制造假修改。第一年没有完整窗口直接不转换，不用全样本c、年度c或未来信息兜底；不截断负c。首份转换2017-01-04，首对双端有效修改2017-01-12。估计阶段共识至少2个贡献者，转换阶段按已批准规则至少1个并保存标记。',
 [tm+'/Cleaned forecasts by time-varing c/config/conversion.json',tm+'/Cleaned forecasts by time-varing c/output/cleaned_report_levels.csv.gz',tm+'/Cleaned forecasts by time-varing c/output/cleaned_update_pairs.csv.gz']);
 tx(s,'Apply each report’s own historical c and prior raw consensus.',40,151,1120,48,30,ink,true);
 rect(s,40,229,1120,90,pale);tx(s,'Cleaned forecast = (raw forecast − c × prior raw consensus) / (1 − c)',60,257,1080,45,29,red);
 table(s,[['Report / date','Conversion rule'],['Prior report','Use c and consensus available at the prior report’s own date'],['New report','Use c and consensus available at the new report’s own date'],['No numerical update','Carry the already-cleaned report forward; do not recalculate'],['First year / missing history','Do not convert; no pooled-c or future-data fallback']],40,365,[300,820],[60,72,72,82,82],25);
 callout(s,'Compute cleaned revisions from two separately converted report levels.\nA changing c alone must not create a forecast update.',744,85);

 // 12. Proper matched comparison.
 s=slide('Raw versus cleaned: compare the same reports','6  Cleaned forecasts',
 '从净累计baseline的232178条风险集出发，匹配双端清洗可用性，得到231857条，4393次修改；原始向上1680、向下2713。主表按原始方向，补充按cleaned重分组。7项主比较×Raw/Cleaned=14个拟合，另4个按cleaned方向重分类幅度拟合，总计18个。主概率模型的D/Du/Dd完全相同，变化主要来自上一份预测控制改用清洗值；不能说清洗改变了实际报告频率。幅度模型改变因变量及上一预测控制，其余FD、市场/篮子、FE、V标度与日期聚类保留。展示的signed正FD系数在同一匹配更新样本上比较。系数都为负，但差异未正式检验。标准误条件于估计c，未传递完整第一阶段不确定性。',
 [clean+'/config/regression.json',clean+'/output/results.json',clean+'/output/coefficient_comparison.csv']);
 tx(s,'Match availability first; preserve the original direction in the main tables.',40,151,1120,45,29,ink,true);
 table(s,[['Matched comparison','What changes?'],['Probability outcomes','Keep the original update indicators; replace the prior-forecast control'],['Revision size outcomes','Use cleaned revision size and the cleaned prior-forecast control'],['Direction groups','Original directions in the main analysis; cleaned directions as supplement']],40,224,[300,820],[60,81,81,81],25);
 tx(s,'Example: positive FD → signed revision size, at V = 0',40,567,1120,45,28,red,true);
 table(s,[['Same matched reports','Raw','Cleaned'],['Estimate [95% interval]',ci(d.cleaned_coefficients.raw,1),ci(d.cleaned_coefficients.cleaned_original,1)]],40,622,[420,350,350],[54,86],25);
 foot(s,d.cleaned_results.matched_parent_rows.toLocaleString('en-US')+' risk-set rows; '+d.cleaned_results.raw_update_rows.toLocaleString('en-US')+' updates.  Intervals condition on estimated c; the Raw–Cleaned difference is not tested.',804);

 // 13. Focus on what the completed work actually establishes.
 s=slide('What the checks establish — and the next step','7  Interpretation',
 '这些结果并不是没有进展：已经把单日、期限和共识调整三个可能解释拆开了。概率版并未在上一交易日FD下稳健保留同一个方向，signed负关系仍存在但区间很宽；期限图显示条件关联在一些组可见，但还没有正式跨组检验；滚动c揭示随时间变化，但原始方程的结构变化不能等同于c断点。当前优先下一步是固定累计与单日都可用的同一组观测和所有回归设定，重新比较信号定义，先区分样本选择与窗口变化。这是建议，尚未执行。不要在汇报中说这个比较已经完成。原始同日发布时点与FD源报价插值等已知限制仍保留在项目文档中；本次制作没有重新识别或修复这些问题。',
 ['docs/new_recording2_completion_audit.md',day+'/RESULTS.md','docs/horizon_regression_handoff.md',tm+'/Structural Break Tests for c/output/results.json',clean+'/output/results.json']);
 table(s,[['Completed check','What we can say'],['Previous-day signals','The probability pattern is less precise;\nthe negative signed-size association remains'],['Separate horizon groups','Describe where associations appear;\nformal cross-group differences remain untested'],['Rolling c and breaks','c can be plotted and used for model-based adjustment;\nfull-equation breaks do not establish c-only breaks']],40,175,[330,790],[65,112,112,112],28);
 tx(s,'Recommended next step',40,637,1120,45,30,red,true);
 callout(s,'Fix one common sample for cumulative and previous-day regressions.\nThen compare the signal window while holding sample selection fixed.',700,115);
 foot(s,'This common-sample comparison is proposed, not yet run.');
 for(const sl of p.slides.items)for(const ch of sl.charts.items){for(const ax of [ch.xAxis,ch.yAxis]){if(ax.textStyle)ax.textStyle.typeface=font;if(ax.title?.textStyle)ax.title.textStyle.typeface=font;}if(ch.legend?.textStyle)ch.legend.textStyle.typeface=font;}
 if(d.matched_sample)updateMatchedSlides(p,d);
 if(d.rolling_results?.includes_anchor_day)updateCenteredC(p,d);
 if(d.break_provenance)updateBreaksSlide(p,d);
 return {slides:p.slides.items.length,chartSlides:[6,8,9],tableSlides:[1,2,3,4,5,7,10,11,12,13],sourceRows:d.baseline_sample.rows};
}
