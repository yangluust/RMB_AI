// Page 10: original-equation break search, displayed on current centered c.
// Call inside the existing Artifact Session; estimates are never recomputed here.
export function updateBreaksSlide(p,d){
 const s=p.slides.items[9],r=d.breaks,pr=d.break_provenance;
 if(!pr?.current_recipe_and_source_unchanged||pr.uses_rolling_c_as_input)throw new Error('Verified original-equation break provenance required');
 const red='#B00000',gray='#555555',font='Helvetica Neue',round=x=>Number(x.toPrecision(12));
 const year=date=>{const t=new Date(date+'T00:00:00Z'),y=t.getUTCFullYear();return round(y+(t-Date.UTC(y,0,1))/(Date.UTC(y+1,0,1)-Date.UTC(y,0,1)));};
 const dates=r.segments.slice(1).map(x=>x.start_inclusive);
 function text(name,value,pos,size=23,color='#111111',bold=false){const x=s.shapes.items.find(x=>x.name===name);if(!x)throw new Error(name);x.text=value;x.position=pos;x.text.insets=0;x.text.style={fontSize:size,typeface:font,color,bold,alignment:'left'};}
 text('text_139','Structural breaks: search and interpretation',{left:28,top:57,width:1144,height:62},38,'#CC0000');
 text('text_145','Four steps on the original forecast-level equation',{left:40,top:146,width:1120,height:32},27,'#111111',true);
 const steps=[
 ['1  Fit all years together','Use one regression relationship for all years; measure the errors against actual reports.'],
 ['2  Try separate periods','Try a split date; refit all coefficients and fixed effects within each period.'],
 ['3  Search dates and counts','Compare admissible partitions; each period must cover at least 12 calendar months.'],
 ['4  Compare with random noise','Simulate a stable relationship and repeat the whole search; check whether the real gain is unusually large.']
 ];
 const t=s.tables.items[0];if(t.rows.length===3)t.insertRows({index:3,count:1});if(t.rows.length!==4)throw new Error('Unexpected method table');
 t.position={left:40,top:187,width:1120,height:216};t.columns.get(0).width=285;t.columns.get(1).width=835;
 t.styleOptions={headerRow:false,bandedRows:false,firstColumn:false};t.borders.assign({fill:'#FFFFFF',width:0});
 t.cells.block({row:0,column:0,rowCount:4,columnCount:2}).assign({margins:{left:10,right:10,top:3,bottom:3},anchor:'center'});
 for(let i=0;i<4;i++){t.rows[i].height=54;for(let j=0;j<2;j++){const c=t.getCell(i,j);c.value=steps[i][j];c.fill=i%2?'#FFFFFF':'#F7F7F7';c.text.style={typeface:font,fontSize:22,color:j?'#111111':red,bold:!j,alignment:'left'};}}
 text('text_146','Whole-equation change: p = '+r.selection.global.p_value.toFixed(4)+'     |     c equality: p = '+r.c_equality.p_value.toFixed(4),{left:40,top:414,width:1120,height:32},25,red,true);
 text('text_147',r.selected_breaks+' selected breaks reach the feasible maximum; changes in c itself are not established.',{left:40,top:452,width:1120,height:28},21,gray);
 text('text_148','Centered c(t), with dates selected from the original full equation',{left:40,top:488,width:1120,height:32},23,red,true);
 if(s.charts.items.length)throw new Error('Page 10 chart already exists; use its current source rather than duplicate it');
 const series=[{name:'Centered c',xValues:d.rolling.date.map(year),values:d.rolling.c.map(round),line:{fill:red,width:1.8,style:'solid'},smooth:false,marker:{symbol:'none'}}];
 for(const date of dates){const x=year(date);series.push({name:'Full-equation break '+date,xValues:[x,x],values:[-1,1],line:{fill:'#777777',width:1,style:'dashed'},marker:{symbol:'none'},dataLabels:{showValue:false}});}
 const axis=(title,min,max,major,fmt)=>({visible:true,title:{text:title,textStyle:{fontSize:20,typeface:font,fill:'#111111'}},min,max,majorUnit:major,numberFormatCode:fmt,textStyle:{fontSize:19,typeface:font,fill:gray},line:{fill:'#999999',width:.8},majorGridlines:{fill:'#E5E5E5',width:.6}});
 const ch=s.charts.add('scatter',{position:{left:40,top:529,width:1120,height:254},series,scatterOptions:{style:'lineWithMarkers'},hasLegend:false,xAxis:{...axis('',2016,2022,1,'0'),tickLabelPosition:'low'},yAxis:axis('c',-1,1.25,.5,'0.0'),chartFill:'#FFFFFF',chartLine:{fill:'#FFFFFF',width:0},plotAreaFill:'#FFFFFF',plotAreaLine:{fill:'#FFFFFF',width:0}});
 addBreakDateAnnotations(s,dates);
 const frame=s.shapes.items.find(x=>x.name==='frame_149');frame.position={left:40,top:800,width:1120,height:54};
 text('text_150','Dates were not re-estimated: the original break-search inputs are unchanged.\nMarkers show full-equation boundaries; the centered c curve is for visual comparison.',{left:52,top:805,width:1096,height:47},20,red);
 const tm='Consensus Coefficient c - Time Variation and Structural Breaks',br=tm+'/Structural Break Tests for c',roll=tm+'/Plotting 12-month Rolling c ';
 s.speakerNotes.text='这一页先解释四步，而不是把c折线上的拐弯直接叫断点。第一步，全时期共用一套原始预测水平回归，看与实际报告的误差。第二步，尝试按某个日期分段，控制变量和固定效应全部保留，各段的系数可以重新估计。第三步，比较不同日期和断点数量，每段至少12个自然月，同一天所有机构的观测不能被拆开。第四步，模拟关系没有变化、只有随机扰动的数据；每次都重新搜索日期与数量，判断实际改善是否明显超过偶然切分得到的改善。实施中还按新增参数数量调整拟合改善，保留原年×期限组的聚类结构。\n\n结果：整体回归变化的p值为'+r.selection.global.p_value.toFixed(4)+'，选出'+r.selected_breaks+'个断点，已达到当前可行上限'+r.max_breaks+'；所以不能说真实断点恰好就是四个。c本身跨段相等的主要搜索调整后p值为'+r.c_equality.p_value.toFixed(4)+'，尚不能确认c本身存在显著断点，也不能反过来证明c恒定。\n\n下图红线是最新居中c：前后各6个自然月，包含当日，只用完整窗口。灰色竖线的日期分别为'+dates.join('、')+'。它们是原始整体回归选择的新时期首个更新日，不是从红线转折处读出来的，也不是已确认的四个c断点。日期按时间坐标直接标注，没有回溯一年或半年。\n\n已核对原始断点运行记录、样本和代码哈希：最近完成记录为'+pr.last_completed_at_utc+'，原始'+pr.source_rows.toLocaleString('en-US')+'次修改与设定未变。之前改成居中窗口时没有重跑断点检验，因为断点搜索不以滚动c为输入；改变曲线窗口不会改变该检验的原始样本、控制、固定效应和日期搜索规则。本次只补充解释并在新曲线上标注既有日期，不进行断点重估。图中日期也有条件于所选断点数量的不确定性，不能视为精确事件发生日。\n\nSources:\n'+[br+'/config/breaks.json',br+'/REGRESSION_SPECIFICATION.md',br+'/output/results.json',br+'/output/run_metadata.json',br+'/output/independent_validation.json',roll+'/output/rolling_c.csv'].map(x=>d.project+'/'+x).join('\n');
 return {changedPages:[10],chartId:ch.id,breakDates:dates,breaksReestimated:false,originalUpdateCount:pr.source_rows,originalRunCompletedAt:pr.last_completed_at_utc,rollingWindow:'centered ±6 natural months, including t',cPoints:d.rolling.date.length};
}

export function addBreakDateAnnotations(s,dates){
 // The renderer omits scatter point-label overrides. Use editable annotation
 // text at the same numeric x coordinates; inspected chart plot bounds follow.
 const plot={left:134,right:1137,minYear:2016,maxYear:2022};
 for(const date of dates){const t=new Date(date+'T00:00:00Z'),y=t.getUTCFullYear(),x=y+(t-Date.UTC(y,0,1))/(Date.UTC(y+1,0,1)-Date.UTC(y,0,1));const center=plot.left+(x-plot.minYear)/(plot.maxYear-plot.minYear)*(plot.right-plot.left);const name='break_date_'+date;if(s.shapes.items.some(z=>z.name===name))continue;const label=s.shapes.add({name,geometry:'textbox',position:{left:center-61,top:533,width:122,height:25},fill:'none',line:{fill:'none',width:0}});label.text=date;label.text.insets=0;label.text.style={typeface:'Helvetica Neue',fontSize:18,color:'#333333',alignment:'center'};}
}
