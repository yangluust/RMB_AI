// Apply inside Artifact Session; edit the existing native objects in place.
export function updateMatchedSlides(p,d){
 const c=d.matched_coefficients,n=d.matched_sample;
 if(!c||!n||n.common_rows<=0)throw new Error('Verified matched-sample data are required');
 const fmt=(x,dec=2)=>(Math.abs(x)<.5*10**(-dec)?0:x).toFixed(dec).replace('-','−');
 const pv=x=>x<.001?'< 0.001':fmt(x,3);
 const comma=x=>x.toLocaleString('en-US');
 const ci=(z,dec=2)=>fmt(z.estimate,dec)+'\n['+fmt(z.ci95_lower,dec)+', '+fmt(z.ci95_upper,dec)+']';
 const cf=(v,m,side)=>c[v][m][side];
 const touched=[];
 function text(page,name,value){
   const sh=p.slides.items[page-1].shapes.items.find(a=>a.name===name);
   if(!sh)throw new Error(`Missing existing text shape: page ${page}, ${name}`);
   const specs={text_20:[38,'#CC0000'],text_26:[30,'#111111',true],text_27:[23,'#555555'],text_29:[26,'#B00000'],text_34:[38,'#CC0000'],text_40:[29,'#111111',true],text_45:[26,'#B00000'],text_46:[19,'#555555'],text_51:[38,'#CC0000'],text_58:[25,'#555555'],text_61:[26,'#B00000'],text_66:[38,'#CC0000'],text_72:[29,'#111111',true],text_73:[23,'#555555'],text_77:[26,'#B00000'],text_78:[19,'#555555'],text_189:[30,'#B00000',true],text_191:[26,'#B00000'],text_192:[19,'#555555']};
   const spec=specs[name];if(!spec)throw new Error('Unspecified original text style: '+name);
   sh.text=value;sh.text.insets=0;sh.text.style={typeface:'Helvetica Neue',fontSize:spec[0],color:spec[1],bold:!!spec[2],alignment:'left'};touched.push({page,name,text:value});
 }
 const set=(page,ti,r,col,value)=>p.slides.items[page-1].tables.items[ti].getCell(r,col).value=value;
 function notes(page,body,models=[]){
   const prefix='Cumulative vs Previous-day — Common Sample';
   const paths=[prefix+'/config/design.json',prefix+'/output/sample_details.json',prefix+'/output/independent_validation.json'];
   for(const folder of ['Cumulative','Previous-day'])for(const m of models)paths.push(prefix+'/'+folder+'/'+m+'/output/coefficients.csv');
   p.slides.items[page-1].speakerNotes.text=body+'\n\nSources:\n'+paths.map(a=>d.project+'/'+a).join('\n');
 }
 function comparison(page,models,dec){
   for(const [ti,side]of ['plus','minus'].entries())for(const [i,m]of models.entries())for(const [col,v]of [[1,'cumulative'],[2,'daily']])set(page,ti,i+1,col,ci(cf(v,m,side),dec));
 }
 // Page 2: keep the original timing table, add the exact common cohort.
 text(2,'text_20','Previous-day specification: common sample');
 text(2,'text_26','Compare identical reports under the two signal windows.');
 set(2,0,3,1,'Net synthetic-basket movement\nover the reset interval');
 set(2,0,3,2,'Synthetic-basket daily movement\nending on fixing day t−1');
 set(2,0,4,1,'Original basket-zero rule retained;\nFD / market intervals stay complete');
 set(2,0,4,2,'Require available previous-day inputs;\nno stale carry-forward or zero filling');
 text(2,'text_27','t−1/t−2 are fixing days; P = market price. Basket is the inherited synthetic movement.');
 text(2,'text_29','Same '+comma(n.common_rows)+' rows; '+comma(n.counts.D)+' updates ('+comma(n.counts.Du)+' up / '+comma(n.counts.Dd)+' down).\nFD, market and basket jointly retain each version’s window.');
 notes(2,'这一轮把累计版和上一交易日版固定在同一批'+comma(n.common_rows)+'条机构—目标—观察日记录上，实际修改为'+comma(n.counts.D)+'次，其中向上'+comma(n.counts.Du)+'次、向下'+comma(n.counts.Dd)+'次。这样，后面的差异不再来自两版观测组成不同。\n\nt是观察日；t−1和t−2按同一中间价交易日历确定。日度FD直接使用FD(t−1)，不再差分。市场价格变动为log P(t−1)−log P(t−2)。Basket使用同一区间的既有合成篮子日度变动，不是原始CFETS指数的简单差分，也不再对已构造的日变动多差分一次。累计版保留原重置区间的净累计定义。\n\n共同样本取两版原有效样本的精确交集，不新增补值或最近值替代。机构、观察季度、期限组固定效应，日期聚类，h≤252以及原波动率标准化和既定滞后都保留。这里FD、market和basket仍一起沿用各自的窗口，因此它是整套累计／单日设定的比较，还不能把差异单独归因于FD窗口。');
 // Page 3: distinguish reversed point-estimate ordering from a proved asymmetry reversal.
 text(3,'text_34','Matched-sample results: revision probability');
 text(3,'text_40','Daily probability evidence is clearer for appreciation-side FD.');
 comparison(3,['probability_overall','probability_upward','probability_downward'],2);
 text(3,'text_45','Daily appreciation-side FD → more depreciation revisions (p = '+pv(cf('daily','probability_upward','minus').p_value)+').\nDepreciation-side FD → appreciation revisions is imprecise (p = '+pv(cf('daily','probability_downward','plus').p_value)+').');
 text(3,'text_46','Same '+comma(n.common_rows)+' rows; V = 0 is mean volatility. Estimates [95% CI]; no formal asymmetry-reversal test.');
 notes(3,'这一页比较的是“更容易往哪边修改”，两版都使用相同的'+comma(n.common_rows)+'条观测。表中数字是FD变动100个log bp对应的概率变化，单位为百分点，括号为95%日期聚类置信区间。V是原标准化的波动率；V=0代表原标准化样本的平均波动率，不是零波动。\n\n在累计版中，贬值FD对应升值方向修改的概率系数为'+fmt(cf('cumulative','probability_downward','plus').estimate)+'个百分点，p='+pv(cf('cumulative','probability_downward','plus').p_value)+'；升值FD对应贬值方向修改的系数为'+fmt(cf('cumulative','probability_upward','minus').estimate)+'个百分点，p='+pv(cf('cumulative','probability_upward','minus').p_value)+'。因此不能说累计版反方向完全没有关联，而是第一条的点估计更大。\n\n单日版中，贬值FD对应升值方向修改的系数仍为正，为'+fmt(cf('daily','probability_downward','plus').estimate)+'个百分点，但区间包含0，p='+pv(cf('daily','probability_downward','plus').p_value)+'。它不是变成相反方向，而是估计更不精确。升值FD对应贬值方向修改的系数为'+fmt(cf('daily','probability_upward','minus').estimate)+'个百分点，p='+pv(cf('daily','probability_upward','minus').p_value)+'，这条关联比较清楚。\n\n直观地说，概率结果中更有把握看到的那一侧发生了变化，两侧点估计的大小排序也反了；但尚未正式检验两侧大小差异或跨版本差异，因此不能说已经统计证明“不对称关系反转”。这些是平均波动率处的逐点条件关联，也没有多重检验调整。',['probability_overall','probability_upward','probability_downward']);
 // Page 4: the signed conditional association survives on exactly the same updates.
 text(4,'text_51','Matched-sample results: signed revision size');
 text(4,'text_58','Same '+comma(n.counts.D)+' updates; negative revision = a move toward RMB appreciation.');
 for(const [r,side]of [[1,'plus'],[2,'minus']])for(const [col,v]of [[1,'cumulative'],[2,'daily']])set(4,0,r,col,ci(cf(v,'signed_size',side),2));
 text(4,'text_61','Depreciation-side FD still points toward appreciation revisions (p = '+pv(cf('daily','signed_size','plus').p_value)+').\nThe appreciation-side FD estimate is uncertain (p = '+pv(cf('daily','signed_size','minus').p_value)+').');
 notes(4,'这一页只看同一批'+comma(n.counts.D)+'次实际修改，回答的是“已经修改时，整体往哪边改”。带符号幅度为10000×log(新预测／上一份预测)；负值表示朝人民币升值方向修改。两版都在平均波动率V=0处比较。\n\n贬值FD的累计版系数为'+fmt(cf('cumulative','signed_size','plus').estimate)+'，p='+pv(cf('cumulative','signed_size','plus').p_value)+'。单日版系数为'+fmt(cf('daily','signed_size','plus').estimate)+'，95%区间为['+fmt(cf('daily','signed_size','plus').ci95_lower)+'，'+fmt(cf('daily','signed_size','plus').ci95_upper)+']，p='+pv(cf('daily','signed_size','plus').p_value)+'。因此，贬值FD越强、修改整体越偏向人民币升值的反向关联，在固定共同样本之后仍然保留。\n\n升值FD的单日版系数为'+fmt(cf('daily','signed_size','minus').estimate)+'，方向上对应更偏贬值的修改，但区间包含0，p='+pv(cf('daily','signed_size','minus').p_value)+'。所以带符号幅度并没有随着概率结果一起整体翻转。两侧谁显著、谁不显著，也不是两侧大小差异的正式检验。\n\n单日FD变化100个log bp可能远大于典型单日变动。虽然单日版系数的绝对值较大，不能据此宣称通常一天的经济影响更强；日度和累计信号的分布不同。这里的相同观测已排除了样本组成差异，但FD与市场／篮子窗口仍同时切换。',['signed_size']);
 // Page 5: magnitude estimates remain imprecise; no proof of equality or zero effect.
 text(5,'text_66','Matched-sample results: absolute revision size');
 text(5,'text_72','Daily absolute-size estimates do not establish the asymmetry.');
 text(5,'text_73','Same updates and directions; effects at V = 0 (revision log bp / 100 log bp FD).');
 comparison(5,['absolute_size_overall','absolute_size_upward','absolute_size_downward'],1);
 text(5,'text_77','Daily intervals include zero for all six FD effects.\nThe cumulative directional-size pattern is not clearly established with daily signals.');
 text(5,'text_78','Matched updates: '+comma(n.counts.D)+' all; '+comma(n.counts.Du)+' upward; '+comma(n.counts.Dd)+' downward. Cells: estimate [95% CI].');
 notes(5,'这一页把修改幅度取绝对值，并按原始方向拆开。两版整体模型使用相同的'+comma(n.counts.D)+'次修改；向上模型使用相同的'+comma(n.counts.Du)+'次修改；向下模型使用相同的'+comma(n.counts.Dd)+'次修改。向上是USD/CNY预测上升、即人民币贬值方向；向下是人民币升值方向。表中仍为平均波动率V=0处的FD系数和95%区间。\n\n累计版中，贬值FD对应向上修改幅度较小，系数'+fmt(cf('cumulative','absolute_size_upward','plus').estimate,1)+'，p='+pv(cf('cumulative','absolute_size_upward','plus').p_value)+'；对应向下修改幅度较大，系数'+fmt(cf('cumulative','absolute_size_downward','plus').estimate,1)+'，p='+pv(cf('cumulative','absolute_size_downward','plus').p_value)+'。这与原来“更偏向升值方向调整”的描述一致。\n\n单日版的六个FD系数区间全部包含0。负FD与向上修改幅度的系数为'+fmt(cf('daily','absolute_size_upward','minus').estimate,1)+'，p='+pv(cf('daily','absolute_size_upward','minus').p_value)+'，仍未达到5%的显著水平。贬值FD与向下修改幅度的点估计并没有明显变小，但区间很宽，说明不显著不能直接理解为关联消失。\n\n因此，单日版绝对幅度暂时不足以确认哪一侧更强。结合前两页：概率上的证据重心变了，带符号幅度的原有反向关联仍在，按方向拆开的绝对幅度则不够精确。不能概括成结果全部翻转，也不能把不显著当作没有效应。',['absolute_size_overall','absolute_size_upward','absolute_size_downward']);
 // Minimal consistency edit: page 13 must no longer propose work now completed on pages 2–5.
 set(13,0,1,1,'On identical reports, probability evidence changes;\nthe negative signed-size association remains');
 text(13,'text_189','Remaining follow-up');
 text(13,'text_191','Separate the FD-window change from changes to market and basket controls.\nThe common-sample comparison is now complete.');
 text(13,'text_192','An FD-only window comparison is proposed, not yet estimated; cross-version differences remain untested.');
 notes(13,'共同样本比较已经完成：累计版和单日版在同一批'+comma(n.common_rows)+'条观测上分别重跑。概率上更有把握看到的那一侧发生了变化，但同一批实际修改中的带符号负向关联仍然存在。绝对幅度的单日估计仍不够精确，因此不能说发现已经整体翻转。\n\n期限分组仍没有正式跨组差异检验；整体方程的结构变化也不能等同于c本身的显著断点。下一步可以进一步区分FD窗口变化与市场、篮子控制变量窗口变化：当前这三项仍一起切换，而只改变FD窗口的比较尚未估计。这个后续建议不等于已完成分析，也没有新增跨版本系数差异检验。');
 return {changedPages:[2,3,4,5,13],matchedRows:n.common_rows,matchedUpdates:n.counts.D,touchedText:touched};
}
