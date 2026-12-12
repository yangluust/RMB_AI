import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {createRequire} from 'node:module';
import {createHash} from 'node:crypto';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
const args=process.argv.slice(2);const configPath=path.resolve(root,args.includes('--config')?args[args.indexOf('--config')+1]:'report/config/merge_fd_presentations.json');
const cfg=JSON.parse(await fs.readFile(configPath,'utf8'));
const runtime='/Users/ianwang/.cache/codex-runtimes/codex-primary-runtime/dependencies';
const skill='/Users/ianwang/.codex/plugins/cache/openai-primary-runtime/presentations/26.1013.11914/skills/presentations';
process.env.RUNTIME_NODE_MODULES=path.join(runtime,'node/node_modules');
const require=createRequire(path.join(runtime,'node/package.json'));
const {Presentation,PresentationFile,FileBlob}=await import(pathToFileURL(require.resolve('@oai/artifact-tool')).href);
const {finalizePresentation}=await import(pathToFileURL(path.join(skill,'container_tools/artifact_tool_utils.mjs')).href);
const build=path.join(root,'tmp/fd_presentation_merge'),record=path.join(root,'report/output/presentation_master');
await fs.mkdir(build,{recursive:true});await fs.mkdir(record,{recursive:true});
const hash=b=>createHash('sha256').update(b).digest('hex');
const sourceIdentities={};let merged;const expectedText=[];const expectedNotes=[];
for(let i=0;i<cfg.inputs.length;i++){
 const filename=path.join(root,cfg.inputs[i]);sourceIdentities[cfg.inputs[i]]=hash(await fs.readFile(filename));
 const input=await PresentationFile.importPptx(await FileBlob.load(filename));const proto=input.toProto();
 for(const s of input.slides.items){expectedText.push(s.shapes.items.filter(x=>!['footer-page','page'].includes(x.name)).map(x=>String(x.text??'')));expectedNotes.push(JSON.stringify(s.speakerNotes.text));}
 if(!merged){merged=proto;continue;}
 if(JSON.stringify(proto.theme)!==JSON.stringify(merged.theme))throw Error('Source themes differ; preserve separately before merging');
 for(const k of ['people','threads'])if(proto[k]?.length)throw Error('Nonempty collaboration metadata requires explicit merge');
 const map=new Map();for(const k of ['layouts','images','charts','contentReferences','fonts'])for(const item of proto[k]??[])if(item.id)map.set(item.id,`merged_${i}_${item.id}`);
 function remap(v){if(typeof v==='string')return map.get(v)??v;if(!v||typeof v!=='object'||ArrayBuffer.isView(v)||v instanceof ArrayBuffer)return v;if(Array.isArray(v))return v.map(remap);return Object.fromEntries(Object.entries(v).map(([k,x])=>[k,remap(x)]));}
 for(const k of ['tableStyles','textStyles'])if(JSON.stringify(proto[k])!==JSON.stringify(merged[k]))throw Error('Different shared style registries require explicit merging');
 const p=remap(proto);merged.slides.push(...p.slides);
 for(const k of ['layouts','images','charts','contentReferences','fonts'])merged[k]=[...(merged[k]??[]),...(p[k]??[])];
}
merged.slides.forEach((s,i)=>s.index=i);
if(merged.slides.length!==cfg.expected_slide_count)throw Error('Unexpected slide count');
const presentation=Presentation.load(merged);
for(let i=0;i<presentation.slides.items.length;i++){
 const s=presentation.slides.items[i];const pages=s.shapes.items.filter(x=>['footer-page','page'].includes(x.name));if(pages.length!==1)throw Error('Expected exactly one page-number object');pages[0].text=`${i+1} / ${presentation.slides.items.length}`;
}
const draft=path.join(build,'candidate.pptx');await(await PresentationFile.exportPptx(presentation)).save(draft);
await finalizePresentation({workspaceDir:root,candidatePath:draft,finalPath:path.join(root,cfg.final_path),pythonExecutable:path.join(runtime,'python/bin/python3'),integrityValidatorPath:path.join(skill,'container_tools/inspect_presentation_package_integrity.py'),layoutValidatorPath:path.join(skill,'container_tools/inspect_presentation_layout_geometry.py'),layoutArgs:['--expected-slide-size-emu','11430000,8572500','--validate-bullet-geometry','--validate-heading-fit'],explicitTotalSlideCount:cfg.expected_slide_count,requiredNativeTableOwnerSlides:[],requiredNativeChartOwnerSlides:[],fontPolicy:{basis:'design',families:[cfg.font_family]},verifyArtifactToolImport:true,receiptPath:path.join(record,path.basename(cfg.final_path)+'.validation.json')});
const final=await PresentationFile.importPptx(await FileBlob.load(path.join(root,cfg.final_path)));
for(let i=0;i<final.slides.items.length;i++){
 const s=final.slides.items[i];const text=s.shapes.items.filter(x=>!['footer-page','page'].includes(x.name)).map(x=>String(x.text??''));if(JSON.stringify(text)!==JSON.stringify(expectedText[i]))throw Error('Slide text changed outside page numbering');if(JSON.stringify(s.speakerNotes.text)!==expectedNotes[i])throw Error('Speaker notes changed');
 const png=await final.export({slide:s,format:'png',scale:1});await fs.writeFile(path.join(record,`slide-${i+1}.png`),new Uint8Array(await png.arrayBuffer()));
}
for(const [f,h]of Object.entries(sourceIdentities))if(hash(await fs.readFile(path.join(root,f)))!==h)throw Error('Source deck changed');
const currentHash=hash(await fs.readFile(path.join(root,cfg.final_path)));
const registry={spec_id:'current_research_presentation',current_path:cfg.final_path,sha256:currentHash,slide_count:final.slides.items.length,language:'English',aspect_ratio:'4:3',style_reference:'reference/RMB_slides.pdf',equations:'LaTeX rendered, original source retained in notes',future_updates:'Append new slides to this current presentation. Preserve existing slides and snapshot the current file before each update. Do not restart from the component decks.',history_directory:'report/output/presentation_master/history',slide_order:['Daily FD: Training Periods','Daily FD: Remaining Gaps','From Daily to Cumulative FD','Net versus Daily Absolute cumulative FD']};
await fs.writeFile(path.join(root,'report/config/presentation_master.json'),JSON.stringify(registry,null,2)+'\n');
await fs.writeFile(path.join(record,'assembly_record.json'),JSON.stringify({generated_at:new Date().toISOString(),effective_config:cfg,source_sha256:sourceIdentities,output_sha256:currentHash,slide_count:4,body_text_preserved:true,speaker_notes_preserved:true,page_numbers:'1/4 through4/4',source_files_preserved:true,render_only:true,research_models_rerun:false,visual_review:'pending',runtime:{node:process.version,artifact_tool:'2.8.94'}},null,2)+'\n');
console.log(JSON.stringify({final:cfg.final_path,slides:4,master_registry:'report/config/presentation_master.json'}));
