// Nonogram amplified stress runner (compute-lab, measurement only).
// Usage: node nono_run.mjs <setId,setId,...>
// Runs the submitted main.ts (copied to .mjs; it is pure JS) once per set,
// times the whole set, and verifies every solution against the puzzle clues
// with a standalone run-length checker (scoring rule: a puzzle scores 1000
// iff every row/column block sequence matches its clues exactly).
import { spawnSync } from 'node:child_process';
import { cpSync, existsSync, mkdirSync, readFileSync, rmSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const MAIN = join(HERE, 'nono', 'main.mjs');
const DATA = join(HERE, 'nono', 'data');
cpSync(join(HERE, 'nono', 'main.ts'), MAIN);

function parsePuzzle(text) {
  const lines = text.trim().split('\n');
  const [W, H] = lines[0].trim().split(/\s+/).map(Number);
  const clue = (l) => (l.trim() === '0' ? [] : l.trim().split(/\s+/).map(Number));
  return { W, H, rows: lines.slice(1, 1 + H).map(clue), cols: lines.slice(1 + H, 1 + H + W).map(clue) };
}
function runsOf(s) {
  const out = [];
  let r = 0;
  for (const ch of s) { if (ch === '#') r++; else if (r) { out.push(r); r = 0; } }
  if (r) out.push(r);
  return out;
}
const eq = (a, b) => a.length === b.length && a.every((v, i) => v === b[i]);

console.log('node', process.version);
let grandScore = 0, grandSets = 0, slowest = null;
for (const setId of process.argv[2].split(',')) {
  const inDir = join(DATA, setId);
  const outDir = join('/tmp', 'nono-out-' + setId + '-' + process.pid);
  rmSync(outDir, { recursive: true, force: true });
  mkdirSync(outDir, { recursive: true });
  const t0 = performance.now();
  const r = spawnSync('node', [MAIN], { env: { ...process.env, MAKEFUN_INPUT_DIR: inDir, MAKEFUN_OUTPUT_DIR: outDir }, timeout: 900000, encoding: 'utf8' });
  const wall = performance.now() - t0;
  if (r.status !== 0) console.log(`SET ${setId} RUNNER-ERROR status=${r.status} err=${(r.stderr || '').slice(0, 300)}`);
  let pts = 0, solved = 0;
  const ids = [];
  for (let k = 1; k <= 10; k++) ids.push('i' + String(k).padStart(3, '0'));
  for (const pid of ids) {
    const p = parsePuzzle(readFileSync(join(inDir, pid, 'puzzle.txt'), 'utf8'));
    const dens = p.rows.flat().reduce((a, v) => a + v, 0) / (p.W * p.H);
    const solPath = join(outDir, pid, 'solution.txt');
    let kind = null, badR = 0, badC = 0;
    if (!existsSync(solPath)) kind = 'format-missing';
    else {
      const lines = readFileSync(solPath, 'utf8').trim().split('\n');
      if (lines.length !== p.H || lines.some((l) => l.length !== p.W || /[^#.]/.test(l))) kind = 'format-shape';
      else {
        for (let y = 0; y < p.H; y++) if (!eq(runsOf(lines[y]), p.rows[y])) badR++;
        for (let x = 0; x < p.W; x++) { let col = ''; for (let y = 0; y < p.H; y++) col += lines[y][x]; if (!eq(runsOf(col), p.cols[x])) badC++; }
        if (badR || badC) kind = 'wrong';
      }
    }
    if (!kind) { pts += 1000; solved++; }
    else console.log(`FAIL ${setId} ${pid} ${p.W}x${p.H} dens=${dens.toFixed(2)} kind=${kind} badRows=${badR} badCols=${badC}`);
  }
  grandScore += pts * 100; grandSets++;
  if (!slowest || wall > slowest.wall) slowest = { setId, wall };
  console.log(`SET ${setId} score=${pts * 100} solved=${solved}/10 wallMs=${wall.toFixed(0)}`);
  rmSync(outDir, { recursive: true, force: true });
}
console.log(`TOTAL sets=${grandSets} scoreSum=${grandScore} slowestSet=${slowest.setId} slowestWallMs=${slowest.wall.toFixed(0)}`);
