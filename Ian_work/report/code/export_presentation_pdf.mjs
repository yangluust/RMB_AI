// Faithful full-deck PDF view: render the authoritative PPTX at 3x, then package.
import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {createRequire} from 'node:module';
import {createHash} from 'node:crypto';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../..');
const registry=JSON.parse(await fs.readFile(path.join(root,'report/config/presentation_master.json'),'utf8'));
const hash=b=>createHash('sha256').update(b).digest('hex'),source=path.join(root,registry.current_path),before=hash(await fs.readFile(source));
const runtime='/Users/ianwang/.cache/codex-runtimes/codex-primary-runtime/dependencies';process.env.RUNTIME_NODE_MODULES=path.join(runtime,'node/node_modules');
const require=createRequire(path.join(runtime,'node/package.json'));const {PresentationFile,FileBlob}=await import(pathToFileURL(require.resolve('@oai/artifact-tool')).href);
const p=await PresentationFile.importPptx(await FileBlob.load(source));const record=path.join(root,'report/output/presentation_master/pdf_export',before.slice(0,12));await fs.mkdir(path.join(record,'slides'),{recursive:true});
for(let i=0;i<p.slides.items.length;i++){const png=await p.export({slide:p.slides.items[i],format:'png',scale:3});await fs.writeFile(path.join(record,'slides',`slide-${String(i+1).padStart(2,'0')}.png`),new Uint8Array(await png.arrayBuffer()));}
if(hash(await fs.readFile(source))!==before)throw Error('Presentation changed during render');
await fs.writeFile(path.join(record,'faithful_render_record.json'),JSON.stringify({source:registry.current_path,source_sha256:before,registered_sha256:registry.sha256,slide_count:p.slides.items.length,scale:3,method:'Artifact Tool high-resolution rendering; full-page image PDF',pptx_modified:false,status:'pending PDF packaging and visual verification'},null,2)+'\n');console.log(record);
