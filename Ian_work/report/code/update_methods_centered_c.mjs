// Update existing c-related objects inside the live Artifact Session.
export function updateCenteredC(p,d){
 const rr=d.rolling_results,cv=d.conversion_results,cr=d.cleaned_results;
 if(!rr?.includes_anchor_day||!rr?.uses_future_observations)throw new Error('Verified centered-c results required');
 const comma=x=>x.toLocaleString('en-US'),f=(x,k=1)=>(Math.abs(x)<.5*10**(-k)?0:x).toFixed(k).replace('-','−');
 const ci=z=>f(z.estimate)+'\n['+f(z.ci95_lower)+', '+f(z.ci95_upper)+']';
 const round=x=>Number(x.toPrecision(12));
 const years=d.rolling.date.map(z=>{const t=new Date(z+'T00:00:00Z'),y=t.getUTCFullYear();return round(y+(t-Date.UTC(y,0,1))/(Date.UTC(y+1,0,1)-Date.UTC(y,0,1)));});
 function text(page,name,value,size,color='#111111',bold=false){const sh=p.slides.items[page-1].shapes.items.find(s=>s.name===name);if(!sh)throw new Error(name);sh.text=value;sh.text.insets=0;sh.text.style={fontSize:size,typeface:'Helvetica Neue',color,bold,alignment:'left'};}
 function notes(page,body,paths){p.slides.items[page-1].speakerNotes.text=body+'\n\nSources:\n'+paths.map(x=>d.project+'/'+x).join('\n');}
 const tm='Consensus Coefficient c - Time Variation and Structural Breaks',roll=tm+'/Plotting 12-month Rolling c ',clean=tm+'/Cleaned Forecast Regression using Rolling c',conv=tm+'/Cleaned forecasts by time-varing c';
 const sources=[roll+'/config/rolling_c.json',roll+'/output/results.json',roll+'/output/rolling_c.csv',roll+'/output/independent_validation.json'];
 const set=(page,ti,r,c,v)=>p.slides.items[page-1].tables.items[ti].getCell(r,c).value=v;
 // Series remain editable native charts; preserve pooled-c and all units.
 const c8=p.slides.items[7].charts.items;
 for(const [i,v]of [d.rolling.lower,d.rolling.upper,years.map(()=>d.breaks.source_pooled_c),d.rolling.c].entries()){const s=c8[0].series.getItemAt(i);s.xValues=years;s.values=v.map(round);}
 c8[1].series.getItemAt(0).xValues=years;c8[1].series.getItemAt(0).values=d.rolling.n;
 for(const ch of [...c8,...p.slides.items[8].charts.items]){ch.xAxis.min=2016;ch.xAxis.max=2022;ch.xAxis.majorUnit=1;}
 const c9=p.slides.items[8].charts.items;
 c9[0].series.getItemAt(0).xValues=years;c9[0].series.getItemAt(0).values=d.rolling.c.map(round);
 c9[1].series.getItemAt(0).xValues=years;c9[1].series.getItemAt(0).values=d.volatility.map(round);
 text(8,'text_113','Rolling c: six months before and after',38,'#CC0000');
 text(8,'text_119','Window at t: [t − 6 calendar months, t + 6 calendar months).',28);
 text(8,'text_120','Include today; require full coverage. No shorter edge windows or coefficient fallback.',24,'#555555');
 text(8,'text_121','Centered c uses current and future observations. Bounds are pointwise 95%; blue shows updates per window.',19,'#555555');
 notes(8,'新设定以每个中间价交易日t为中心，使用前6个自然月和后6个自然月，窗口为[t−6个月,t+6个月)，包含t当日。起点包含、终点不包含；不是252个交易日。首尾不足完整窗口就不估计，不缩窗、不补共同c。\n\n原始c回归的控制、机构／年份／期限固定效应和年份×期限聚类都保留。每窗重新估计全部系数，c不截断，也不按显著性筛选。有效日期为'+rr.first_estimated_anchor+'至'+rr.last_estimated_anchor+'，共'+comma(rr.estimated_windows)+'个窗口；每窗有效更新数为'+comma(rr.window_updates_min)+'至'+comma(rr.window_updates_max)+'。\n\n红线为c，浅红上下边界是逐点95%wild-cluster置信区间，灰线是全样本c，下图蓝线为窗口有效更新数。居中窗口仍会平滑变化；相邻窗口重叠，不是独立估计，也不是全曲线同时区间。\n\n这个版本明确使用未来半年的观测，当日更新也进入样本。因此它是事后估计，不是机构在t日就能获得的系数，不能解释为实时预测规则。',sources);
 text(9,'text_126','Centered c and FX volatility: matched dates',38,'#CC0000');
 text(9,'text_132','Match every valid centered-c date to the original daily volatility.',29,'#111111',true);
 text(9,'text_133',comma(d.rolling.date.length)+' matched dates: '+rr.first_estimated_anchor+' to '+rr.last_estimated_anchor+'.',25,'#555555');
 text(9,'text_134','c is an ex-post estimate; volatility retains its original 20-fixing-day window and one-day lag.',19,'#555555');
 notes(9,'将新的居中c及其有效日期，与baseline既有波动率按同一个中间价交易日对齐。共有'+comma(d.volatility_results.paired_dates)+'个共同日期，其中'+comma(d.volatility_results.paired_dates_without_c_sample_updates)+'天当日没有原始c样本内的机构更新，也保留。\n\n波动率仍是原来的20个中间价交易日窗口，已经滞后一个交易日；不增加滞后，也不改成12个月平均。两幅图使用完全相同的日期。这里的“同日”只是对齐锚点，不代表c在当日可得，因为c已经使用未来半年的观测。\n\n描述性相关系数为'+f(d.volatility_results.pearson_descriptive_r,3)+'。不报告把每日c当独立观测的相关显著性，也不做因果解释。',[...sources,roll+'/Volatility Comparison/output/results.json',roll+'/Volatility Comparison/output/matched_daily_series.csv']);
 text(11,'text_161','Use each report’s own centered c and prior raw consensus.',30,'#111111',true);
 set(11,0,1,1,'Use its own centered c and preceding-day raw consensus');
 set(11,0,2,1,'Use its own centered c and preceding-day raw consensus');
 set(11,0,4,0,'Incomplete edge windows');set(11,0,4,1,'Do not convert; no shorter window or other-coefficient fallback');
 text(11,'text_165','Centered c uses current and future observations: this is ex-post adjustment.\nHeld reports stay fixed; a changing c alone does not create an update.',26,'#B00000');
 notes(11,'清洗公式仍为(raw−c×prior raw consensus)/(1−c)。改变的是c的估计窗口：每份报告使用以自己的报告日期为中心、前后各6个自然月且包含当日的c。此前原始共识仍取该报告上一中间价交易日，并没有改用未来共识。\n\n由于c使用当日和未来更新，而且待清洗报告本身可能参与c估计，这个版本是事后模型调整，不能称为已识别的私人信念或当时可用的交易／预测规则。\n\n新旧报告的两个端点分别用各自日期的c和此前共识清洗。没有修改时持有原来已清洗的报告，不能每天随c变化重算。首尾窗口不足就不转换，不缩窗、不补其他c。最后一个可估计c的日期之后，早前已清洗的旧报告在未修改时仍可继续持有；这不等于把旧c移给新报告。\n\n本次转换'+comma(cv.converted_report_states)+'份报告状态，双端有效的原始c样本修改为'+comma(cv.paired_cleaned_updates)+'次。首份可转换报告为'+cv.first_cleaned_report_date+'，最后一份为'+cv.last_cleaned_report_date+'；日度持有样本可以晚于最后的报告日期。',[...sources,conv+'/config/conversion.json',conv+'/output/results.json',conv+'/output/independent_validation.json']);
 for(const [col,v]of [[1,'raw'],[2,'cleaned_original']])set(12,1,1,col,ci(d.cleaned_coefficients[v]));
 text(12,'text_178',comma(cr.matched_parent_rows)+' risk-set rows; '+comma(cr.raw_update_rows)+' updates. Intervals condition on centered c; Raw–Cleaned differences are untested.',19,'#555555');
 notes(12,'以新的居中c重新构建cleaned forecasts后，需要重新确定Raw和Cleaned都可用的共同样本，并在两边同时重估，不能沿用旧样本数。当前共同样本为'+comma(cr.matched_parent_rows)+'条，实际修改'+comma(cr.raw_update_rows)+'次；原始向上'+comma(cr.raw_up_rows)+'、向下'+comma(cr.raw_down_rows)+'。\n\n仍按原始方向做主表，按cleaned方向重分组作补充。七组主比较各做Raw与Cleaned，共14个拟合，加4个改变方向分组的补充拟合，总计'+cr.unique_fits+'个。共有'+comma(cr.direction_reversals)+'次修改改变方向，全部保留。主表概率因变量仍是原始报告事件和方向，清洗并没有改变实际报告频率；概率模型的变化来自上一预测控制的替换。幅度模型同时改变因变量与上一预测控制。\n\n页面示例为同一批修改中、平均波动率下的正FD与带符号幅度：Raw系数'+f(d.cleaned_coefficients.raw.estimate)+'，Cleaned系数'+f(d.cleaned_coefficients.cleaned_original.estimate)+'，区间见表。两者差异未正式检验。标准误条件于已估计的居中c，没有完整传递第一阶段估计误差。由于c使用当前和未来观测，这也是事后调整后的条件关联。',[clean+'/config/regression.json',clean+'/output/results.json',clean+'/output/coefficient_comparison.csv',clean+'/output/independent_validation.json']);
 set(13,0,3,1,'Centered c uses current and future observations;\nfull-equation breaks do not establish c-only breaks');
 notes(13,'累计与单日的固定共同样本比较仍保留原结果：概率上更有把握看到的那一侧变化，带符号幅度的反向关联仍在。期限分组也仍未做正式跨组系数差异检验。\n\nc现在采用包含当日的前后各6个自然月完整窗口，已经完成重估、清洗和下游比较；它是使用未来观测的事后调整。原始方程的断点检验仍基于未变的原始c回归样本，整体结构变化不能等同于c本身的显著断点。后续可将FD窗口变化与market／basket窗口变化分别检验，目前这项FD-only比较尚未估计。',[...sources,clean+'/output/results.json','Cumulative vs Previous-day — Common Sample/output/results.json',tm+'/Structural Break Tests for c/output/results.json']);
 alignCChartScales(p);
 return {changedPages:[8,9,11,12,13],centeredDates:rr.estimated_windows,matchedRawCleanedRows:cr.matched_parent_rows};
}

// Same c data must have the same display scale and chart-box aspect ratio.
export function alignCChartScales(p){
 const a=p.slides.items[7].charts.items[0],b=p.slides.items[8].charts.items[0];
 b.position={left:a.position.left,top:a.position.top,width:a.position.width,height:a.position.height};
 for(const key of ['min','max','majorUnit','numberFormatCode'])b.yAxis[key]=a.yAxis[key];
 const lowerReference=p.slides.items[7].charts.items[1],vol=p.slides.items[8].charts.items[1];
 vol.position={left:lowerReference.position.left,top:lowerReference.position.top,width:lowerReference.position.width,height:lowerReference.position.height};
 return {changedPages:[9],cYAxis:{min:b.yAxis.min,max:b.yAxis.max,majorUnit:b.yAxis.majorUnit},cChartBox:{left:b.position.left,top:b.position.top,width:b.position.width,height:b.position.height}};
}
