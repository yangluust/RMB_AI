import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { createRequire } from 'node:module';
import { createHash } from 'node:crypto';
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const args = process.argv.slice(2);
const cfgPath = path.resolve(root, args.includes('--config') ? args[args.indexOf('--config') + 1] : 'report/config/daily_fd_slide.json');
const cfg = JSON.parse(await fs.readFile(cfgPath, 'utf8'));
const skill = '/Users/ianwang/.codex/plugins/cache/openai-primary-runtime/presentations/26.1013.11914/skills/presentations';
const runtime = '/Users/ianwang/.cache/codex-runtimes/codex-primary-runtime/dependencies';
process.env.RUNTIME_NODE_MODULES = path.join(runtime, 'node/node_modules');
const build = path.join(root, 'tmp/daily_fd_slide_build');
const records = path.join(root, 'report/output/daily_fd_slide');
await fs.mkdir(build, {recursive:true});
await fs.mkdir(records, {recursive:true});
try { await fs.symlink(path.join(runtime, 'node/node_modules'), path.join(build, 'node_modules'), 'dir'); } catch(e) { if(e.code !== 'EEXIST') throw e; }
const require = createRequire(path.join(build, 'package.json'));
const {Presentation, PresentationFile, FileBlob} = await import(pathToFileURL(require.resolve('@oai/artifact-tool')).href);
const {finalizePresentation} = await import(pathToFileURL(path.join(skill, 'container_tools/artifact_tool_utils.mjs')).href);
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
function csvParse(s) {
  const out=[]; let row=[], cell='', quoted=false;
  for(let i=0;i<s.length;i++) {
    const c=s[i];
    if(c==='"') { if(quoted && s[i+1]==='"'){cell+='"';i++;} else quoted=!quoted; }
    else if(c===',' && !quoted){row.push(cell);cell='';}
    else if(c==='\n' && !quoted){row.push(cell.replace(/\r$/,''));out.push(row);row=[];cell='';}
    else cell+=c;
  }
  if(cell || row.length){row.push(cell);out.push(row);}
  const header=out.shift();
  return out.filter(r=>r.length===header.length).map(r=>Object.fromEntries(header.map((h,i)=>[h,r[i]])));
}
const registryPath=path.join(root,cfg.daily_registry);
const registry=JSON.parse(await fs.readFile(registryPath,'utf8'));
const dailyPath=path.join(root,registry.primary.path);
const bytes=await fs.readFile(dailyPath);
if(hash(bytes)!==registry.primary.sha256) throw Error('Daily input identity differs from selected registry');
const rows=csvParse(bytes.toString('utf8'));
const counts=Object.fromEntries([...new Set(rows.map(r=>r.fd_origin))].map(k=>[k,rows.filter(r=>r.fd_origin===k).length]));
const n0=counts.out_of_sample_rolling, n1=n0+counts.in_sample_warmup, n2=n1+counts.linear_cpr_level_interpolation, n3=n2+counts.in_sample_short_segment;
const missing=rows.filter(r=>r.fd_origin==='unavailable');
if(n3!==registry.available_dates || missing.length!==registry.remaining_missing_dates) throw Error('Coverage disagreement');
for(const r of rows.filter(r=>r.fd_origin!=='unavailable')) {
 const expected=10000*Math.log(Number(r.actual_fixing_usdcny)/Number(r.predicted_fixing_usdcny));
 if(Math.abs(expected-Number(r.daily_fd_bp))>1e-8) throw Error('Daily FD identity failed');
}
const fmt=n=>n.toLocaleString('en-US');
const p=Presentation.create({slideSize:{width:cfg.slide_size_px[0],height:cfg.slide_size_px[1]}});
const slide=p.slides.add(); slide.background.fill='#FFFFFF';
const ink='#182B43', accent='#245A79', gray='#495665';
function text(name, content, x,y,w,h,size=24,color=ink,bold=false){
 const s=slide.shapes.add({geometry:'textbox',name,position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}});
 s.text=content; s.text.insets=0;
 s.text.style={typeface:cfg.font_family,fontSize:size,color,bold};
 return s;
}
text('title','Daily Fixing Deviation 的构造',64,38,1152,62,43,ink,true);
text('definition','日度定盘偏离（FD）= 10,000 × ln(实际中间价 / 预测中间价)，单位：log bp',67,111,1150,38,24,gray);
text('starting-point',`起点：各连续制度段独立训练的滚动预测残差，共 ${fmt(n0)} 天`,67,157,1150,35,23,accent);
const steps=[
 {n:'1',y:218,title:'样本内残差填补各段最初训练期',body:`每个足够长的连续制度段，用最初 30 条有效观测拟合一次。\n以实际值减拟合值填补训练期，后续仍用此前 30 条滚动估计。`,count:n1,add:counts.in_sample_warmup},
 {n:'2',y:346,title:'核对真实定盘日，审计并插值补缺口',body:`按真实定盘日历识别缺口，在同一制度段内对预测中间价水平插值。\n按自然日间隔连接前后预测值，再用实际中间价计算 FD。`,count:n2,add:counts.linear_cpr_level_interpolation},
 {n:'3',y:474,title:`填补最初 R1 的 ${counts.in_sample_short_segment} 条观测`,body:`R1 是最初的制度方程，该段不足 30 条，单独用全部 ${counts.in_sample_short_segment} 条拟合原方程。\n逐日填入样本内残差，其余制度段保留 30 条训练规则。`,count:n3,add:counts.in_sample_short_segment}
];
for(const s of steps){
 text('step-'+s.n,s.n,65,s.y-2,55,65,47,accent,true);
 text('step-'+s.n+'-heading',s.title,140,s.y,850,40,28,ink,true);
 text('step-'+s.n+'-body',s.body,140,s.y+46,845,67,23,gray);
 text('step-'+s.n+'-count',fmt(s.count)+' 天',1030,s.y+3,190,48,34,accent,true);
 text('step-'+s.n+'-addition',`新增 ${s.add} 天`,1034,s.y+53,178,36,22,gray);
}
text('coverage',`${rows[0].fixing_date} 至 ${rows.at(-1).fixing_date}：${fmt(n3)} 天有效，剩 ${missing.length} 天缺失（${missing.map(r=>r.fixing_date).join('、')}）`,67,614,1150,34,22,ink,true);
text('timing-caveat','样本内填补与双侧插值使用事后信息，应按事后偏离指标解释。',67,661,1150,32,21,gray);
slide.speakerNotes.text=[
 'FD 表示 Fixing Deviation，日度定盘偏离。ln 是自然对数。USD/CNY 是人民币每美元，log bp 是对数变化乘 10,000。正值表示实际人民币中间价比模型预测更弱。',
 '本页按用户指定的三个整理步骤展示。起点是已完成真实定盘日对齐与连续制度段训练修复的 1,024 条滚动残差，第二步回顾日期审计并展示由审计名单决定的插值补值，不暗示最初估计没有日期核对。',
 `来源构成（直接读取唯一日度主文件）：${JSON.stringify(counts)}。`,
 '第一步：六个足够长的连续制度段，各以最初30条有效观测拟合含截距的原方程，填入样本内残差，共180条。第31条以后用本段此前30条有效观测滚动估计，不跨连续制度段借用同名R2/R3的数据。',
 '第二步：日期审计发现9个错位区间，影响18个定盘日。对同一连续制度段内的原有预测中间价水平作双侧线性插值，权重为自然日间隔。实际中间价保持观测值。插值未恢复上游缺失报价，不改变后续训练窗口。',
 '第三步：最初R1有28条有效观测，2017-01-04至2017-02-17。采用原R1方程（收盘偏离与合并篮子变化，并含截距）整体拟合，填入28条有符号残差。信息齐备日期均为2017-02-17。含截距使整段残差之和约为零，不能解释为没有偏离。',
 '唯一缺失日2021-01-04，缺少前一定盘日必要篮子成分，不以零替代。当前主版本不是实时政策意外，也不自动识别外生政策冲击。完整上游日内篮子报价仍未齐备。',
 '数据来源：'+registry.primary.path,
 ...cfg.sources.map(s=>'构造依据：'+s)
].join('\n\n');
await fs.mkdir(path.dirname(path.join(root,cfg.final_path)),{recursive:true});
const draft=path.join(build,'candidate.pptx');
await (await PresentationFile.exportPptx(p)).save(draft);
await finalizePresentation({workspaceDir:root,candidatePath:draft,finalPath:path.join(root,cfg.final_path),pythonExecutable:path.join(runtime,'python/bin/python3'),integrityValidatorPath:path.join(skill,'container_tools/inspect_presentation_package_integrity.py'),layoutValidatorPath:path.join(skill,'container_tools/inspect_presentation_layout_geometry.py'),layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry','--validate-heading-fit'],explicitTotalSlideCount:1,requiredNativeTableOwnerSlides:[],requiredNativeChartOwnerSlides:[],fontPolicy:{basis:'design',families:[cfg.font_family]},verifyArtifactToolImport:true,receiptPath:path.join(records,'validation.json')});
const final=await PresentationFile.importPptx(await FileBlob.load(path.join(root,cfg.final_path)));
const png=await final.export({slide:final.slides.items[0],format:'png',scale:1.5});
await fs.writeFile(path.join(root,cfg.preview_path),new Uint8Array(await png.arrayBuffer()));
const identities={};
for(const f of [cfg.daily_registry,registry.primary.path,...cfg.sources,path.relative(root,cfgPath),path.relative(root,fileURLToPath(import.meta.url))]) identities[f]=hash(await fs.readFile(path.join(root,f)));
await fs.writeFile(path.join(records,'provenance.json'),JSON.stringify({spec_id:cfg.spec_id,generated_at:new Date().toISOString(),effective_config:cfg,source_sha256:identities,counts,stages:[n0,n1,n2,n3],missing_dates:missing.map(r=>r.fixing_date),formula_checked:true,render_only:true,models_refitted:false,runtime:{node:process.version,artifact_tool:'2.8.94'},dependency_lock:null,visual_review:'pending',output_sha256:hash(await fs.readFile(path.join(root,cfg.final_path)))},null,2)+'\n');
console.log(JSON.stringify({pptx:cfg.final_path,preview:cfg.preview_path,counts,stages:[n0,n1,n2,n3]}));
