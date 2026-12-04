import fs from 'node:fs/promises';
import path from 'node:path';
import { createHash } from 'node:crypto';
import { createRequire } from 'node:module';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { execFileSync } from 'node:child_process';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const cfgPath = path.join(root, 'report/config/size_findings_wording_revision_20261021.json');
const cfg = JSON.parse(await fs.readFile(cfgPath, 'utf8'));
const runtime = '/Users/ianwang/.cache/codex-runtimes/codex-primary-runtime/dependencies';
const skillDir = '/Users/ianwang/.codex/plugins/cache/openai-primary-runtime/presentations/26.1015.12040/skills/presentations';
process.env.RUNTIME_NODE_MODULES = path.join(runtime, 'node/node_modules');
const req = createRequire(path.join(runtime, 'node/package.json'));
const { PresentationFile, FileBlob } = await import(pathToFileURL(req.resolve('@oai/artifact-tool')).href);
const { finalizePresentation } = await import(pathToFileURL(path.join(skillDir, 'container_tools/artifact_tool_utils.mjs')).href);

const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const abs = rel => path.join(root, rel);
const masterPath = abs(cfg.master_path);
const recordDir = abs(cfg.record_directory);
const buildDir = abs(cfg.build_directory);
await fs.mkdir(recordDir, { recursive: true });
await fs.mkdir(buildDir, { recursive: true });

const beforeBytes = await fs.readFile(masterPath);
const beforeHash = hash(beforeBytes);
const registry = JSON.parse(await fs.readFile(abs('report/config/presentation_master.json'), 'utf8'));
if (beforeHash !== registry.sha256) throw new Error(`Current deck hash does not match registry: ${beforeHash}`);
const snapshotPath = abs(path.join(cfg.history_directory, `before_wording_revision_20261021_${beforeHash.slice(0, 12)}.pptx`));
try {
  await fs.writeFile(snapshotPath, beforeBytes, { flag: 'wx' });
} catch (err) {
  if (err.code !== 'EEXIST' || hash(await fs.readFile(snapshotPath)) !== beforeHash) throw err;
}
await fs.writeFile(path.join(recordDir, 'registry_before.json'), await fs.readFile(abs('report/config/presentation_master.json')));
await fs.writeFile(path.join(recordDir, 'handoff_before.md'), await fs.readFile(abs('docs/presentation_master_handoff.md')));

const presentation = await PresentationFile.importPptx(await FileBlob.load(masterPath));
const slides = presentation.slides.items;
if (slides.length !== 34) throw new Error(`Expected 34 slides, found ${slides.length}`);

for (const slideNo of [20, 21, 22]) {
  const slide = slides[slideNo - 1];
  const beforePng = await presentation.export({ slide, format: 'png', scale: 1.5 });
  await fs.writeFile(path.join(recordDir, `before-slide-${slideNo}.png`), new Uint8Array(await beforePng.arrayBuffer()));
  const beforeLayout = await slide.export({ format: 'layout' });
  await fs.writeFile(path.join(recordDir, `before-slide-${slideNo}.layout.json`), await beforeLayout.text());
}

const editLog = [];
for (const [slideNoString, edits] of Object.entries(cfg.slides)) {
  const slideNo = Number(slideNoString);
  const slide = slides[slideNo - 1];
  for (const [key, value] of Object.entries(edits.cells ?? {})) {
    const [row, col] = key.split(',').map(Number);
    const cell = slide.tables.items[0]?.getCell(row, col);
    if (!cell) throw new Error(`Missing table cell slide ${slideNo} ${key}`);
    const oldText = String(cell.text ?? '');
    slide.tables.items[0].cells.set(row, col, value);
    editLog.push({ slide: slideNo, target: `table[${row},${col}]`, before: oldText, after: value });
  }
  for (const [name, value] of Object.entries(edits.shapes ?? {})) {
    const shape = slide.shapes.items.find(s => s.name === name);
    if (!shape) throw new Error(`Missing shape slide ${slideNo}: ${name}`);
    const oldText = String(shape.text ?? '');
    shape.text = value;
    editLog.push({ slide: slideNo, target: `shape:${name}`, before: oldText, after: value });
  }
  if (edits.notes_append) {
    const existing = String(slide.speakerNotes?.text ?? '').trim();
    slide.speakerNotes.text = `${existing}\n\n${edits.notes_append}`;
    editLog.push({ slide: slideNo, target: 'speakerNotes', after: edits.notes_append });
  }
}

for (const slideNo of [19, 20, 21, 22]) {
  const slide = slides[slideNo - 1];
  const afterPng = await presentation.export({ slide, format: 'png', scale: 1.5 });
  await fs.writeFile(path.join(recordDir, `after-slide-${slideNo}.png`), new Uint8Array(await afterPng.arrayBuffer()));
  const afterLayout = await slide.export({ format: 'layout' });
  await fs.writeFile(path.join(recordDir, `after-slide-${slideNo}.layout.json`), await afterLayout.text());
}

const candidatePath = path.join(buildDir, 'candidate.pptx');
await (await PresentationFile.exportPptx(presentation)).save(candidatePath);
execFileSync(path.join(runtime, 'python/bin/python3'), [
  abs('report/code/preserve_embedded_presentation_charts.py'),
  '--source', masterPath,
  '--candidate', candidatePath,
  '--record', path.join(recordDir, 'chart_preservation.json')
], { stdio: 'inherit' });
const finalPath = path.join(buildDir, 'validated', 'fd_research_presentation_wording_revision_20261021.pptx');
await fs.mkdir(path.dirname(finalPath), { recursive: true });
const nativeTables = [13, 16, 18, 20, 21, 25, 27, 34];
const result = await finalizePresentation({
  workspaceDir: root,
  candidatePath,
  finalPath,
  pythonExecutable: path.join(runtime, 'python/bin/python3'),
  integrityValidatorPath: path.join(skillDir, 'container_tools/inspect_presentation_package_integrity.py'),
  layoutValidatorPath: path.join(skillDir, 'container_tools/inspect_presentation_layout_geometry.py'),
  layoutArgs: [
    '--expected-slide-size-emu', '11430000,8572500',
    '--validate-bullet-geometry',
    '--validate-heading-fit',
    ...nativeTables.flatMap(n => ['--require-native-table-slide', String(n)])
  ],
  explicitTotalSlideCount: 34,
  requiredNativeTableOwnerSlides: nativeTables,
  requiredNativeChartOwnerSlides: [28, 29],
  verifyArtifactToolImport: true,
  receiptPath: path.join(recordDir, 'validation.json')
});

const finalBytes = await fs.readFile(finalPath);
await fs.writeFile(path.join(recordDir, 'edit_record.json'), JSON.stringify({
  operation: 'wording_revision',
  source: cfg.master_path,
  before_sha256: beforeHash,
  snapshot: path.relative(root, snapshotPath),
  candidate: path.relative(root, finalPath),
  after_sha256: hash(finalBytes),
  slide_count: slides.length,
  changed_slides: [20, 21, 22],
  unchanged_finding_slide: 19,
  upstream_estimators_run: false,
  changes: editLog,
  validation: result
}, null, 2) + '\n');
console.log(JSON.stringify({ finalPath, beforeHash, afterHash: hash(finalBytes), changedSlides: [20,21,22] }));
