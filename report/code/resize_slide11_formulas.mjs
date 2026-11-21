import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {createRequire} from 'node:module';
import {createHash} from 'node:crypto';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
const hash=b=>createHash('sha256').update(b).digest('hex');
const registry=JSON.parse(await fs.readFile(path.join(root,'report/config/presentation_master.json'),'utf8'));
if(registry.slide11_formula_sizes)throw Error('This annotation edit already exists. Inspect current master before applying a further resize.');
const master=path.join(root,registry.current_path),bytes=await fs.readFile(master),before=hash(bytes);
const record=path.join(root,'report/output/presentation_master/slide11_formula_sizes');
const build=path.join(root,'tmp/fd_slide11_formula_sizes');await fs.mkdir(record,{recursive:true});await fs.mkdir(build,{recursive:true});
const snapshot=path.join(root,registry.history_directory,`before_slide11_formula_sizes_${before.slice(0,12)}.pptx`);
try{await fs.writeFile(snapshot,bytes,{flag:'wx'});}catch(e){if(e.code!=='EEXIST'||hash(await fs.readFile(snapshot))!==before)throw e;}
await fs.writeFile(path.join(record,'registry_before.json'),JSON.stringify(registry,null,2)+'\n');
const runtime='/Users/ianwang/.cache/codex-runtimes/codex-primary-runtime/dependencies';
const skill='/Users/ianwang/.codex/plugins/cache/openai-primary-runtime/presentations/26.1013.11914/skills/presentations';
process.env.RUNTIME_NODE_MODULES=path.join(runtime,'node/node_modules');
const require=createRequire(path.join(runtime,'node/package.json'));
const {PresentationFile,FileBlob}=await import(pathToFileURL(require.resolve('@oai/artifact-tool')).href);
const {finalizePresentation}=await import(pathToFileURL(path.join(skill,'container_tools/artifact_tool_utils.mjs')).href);
const p=await PresentationFile.importPptx(await FileBlob.load(master));
const slide=p.slides.getItem(10);
if(!slide.shapes.items.some(sh=>String(sh.text??'')==='Net FD: Baseline Probability Model'))throw Error('Slide11 title differs');
const changes=[];
for(const [name,top,scale]of [['net-fd-split',154,1.15],['baseline-lpm',245,0.88]]){
 const candidates=slide.images.items.filter(im=>Math.abs(im.position.top-top)<1);
 if(candidates.length!==1)throw Error('Formula target ambiguous: '+name);
 const im=candidates[0],old={left:im.position.left,top:im.position.top,width:im.position.width,height:im.position.height};
 const position={left:old.left+old.width*(1-scale)/2,top:old.top+old.height*(1-scale)/2,width:old.width*scale,height:old.height*scale};
 im.position=position;changes.push({name,scale,before:old,after:position});
}
const candidate=path.join(build,'candidate.pptx'),final=path.join(build,'validated_v2','resized.pptx');await fs.mkdir(path.dirname(final),{recursive:true});
await(await PresentationFile.exportPptx(p)).save(candidate);
await finalizePresentation({workspaceDir:root,candidatePath:candidate,finalPath:final,pythonExecutable:path.join(runtime,'python/bin/python3'),integrityValidatorPath:path.join(skill,'container_tools/inspect_presentation_package_integrity.py'),layoutValidatorPath:path.join(skill,'container_tools/inspect_presentation_layout_geometry.py'),layoutArgs:['--expected-slide-size-emu','11430000,8572500','--validate-bullet-geometry','--validate-heading-fit','--require-native-table-slide','12'],explicitTotalSlideCount:13,requiredNativeTableOwnerSlides:[12],requiredNativeChartOwnerSlides:[],fontPolicy:{basis:'design',families:['Helvetica Neue']},verifyArtifactToolImport:true,receiptPath:path.join(record,'validation_v2.json')});
const saved=await PresentationFile.importPptx(await FileBlob.load(final));const png=await saved.export({slide:saved.slides.getItem(10),format:'png',scale:1.25});await fs.writeFile(path.join(record,'slide-11.png'),new Uint8Array(await png.arrayBuffer()));
await fs.writeFile(path.join(record,'edit_record.json'),JSON.stringify({master:registry.current_path,before_sha256:before,source_matches_registry:before===registry.sha256,snapshot:path.relative(root,snapshot),candidate:path.relative(root,final),after_sha256:hash(await fs.readFile(final)),changes,slide_count:13,changed_slide:11,latex_images_retained:true,upstream_models_run:false,visual_review:'pending',code_sha256:hash(await fs.readFile(fileURLToPath(import.meta.url)))},null,2)+'\n');
console.log(JSON.stringify({candidate:final,changes}));
