/** P02/E00: segment-bounded causal windows and one-sided PSD Parseval checks. */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const P01 = "p01-20260930T024625643Z";
const sensors = ["AI0_Vibration", "AI1_Vibration", "AI2_Current"];
const N = 20, HOP = 10, FS = 10, DF = FS / N;
const quote = (x) => `"${String(x ?? "").replaceAll('"', '""')}"`;
const writeCsv = (file, rows) => { const keys = Object.keys(rows[0]); fs.mkdirSync(path.dirname(file), { recursive: true }); fs.writeFileSync(file, [keys.join(","), ...rows.map(r => keys.map(k => quote(r[k])).join(","))].join("\n") + "\n"); };
const csv = (file) => { const [head, ...lines] = fs.readFileSync(file, "utf8").trim().split(/\r?\n/); const keys = head.split(",").map(x => x.replaceAll('"', '')); return lines.map(line => { const values = [...line.matchAll(/(?:^|,)("(?:[^"]|"")*"|[^,]*)/g)].map(m => m[1].replace(/^"|"$/g, "").replaceAll('""', '"')); return Object.fromEntries(keys.map((k, i) => [k, values[i] ?? ""])); }); };
const hann = Array.from({ length: N }, (_, n) => 0.5 - 0.5 * Math.cos(2 * Math.PI * n / N));
const U = hann.reduce((a, x) => a + x * x, 0) / N;
function psd(values) {
  const mean = values.reduce((a, x) => a + x, 0) / N;
  const xw = values.map((x, i) => (x - mean) * hann[i]);
  const one = [];
  for (let k = 0; k <= N / 2; k++) {
    let re = 0, im = 0;
    for (let n = 0; n < N; n++) { const angle = -2 * Math.PI * k * n / N; re += xw[n] * Math.cos(angle); im += xw[n] * Math.sin(angle); }
    let power = (re * re + im * im) / (FS * N * U);
    if (k > 0 && k < N / 2) power *= 2;
    one.push(power);
  }
  const spectral = one.reduce((a, p) => a + p * DF, 0);
  const target = xw.reduce((a, x) => a + x * x, 0) / (N * U);
  return { mean, one, spectral, target, error: Math.abs(spectral - target) };
}

const split = csv(path.join(ROOT, "artifacts", P01, "split_manifest.csv"));
const splitBySegment = new Map(split.map(row => [row.segment_id, row]));
const rawMap = new Map();
for (const rel of ["data/raw/press_data_normal.csv", "data/raw/outlier_data.csv"]) {
  const lines = fs.readFileSync(path.join(ROOT, rel), "utf8").trim().split(/\r?\n/); const header = lines[0].split(",");
  rawMap.set(rel, lines.slice(1).map((line, i) => ({ ...Object.fromEntries(header.map((key, j) => [key, line.split(",")[j] ?? ""])), source_line: i + 2 })));
}
const now = new Date(); const runId = `p02-${now.toISOString().replace(/[-:.]/g, "").replace("Z", "Z")}`; const outDir = path.join(ROOT, "artifacts", runId);
const manifest = [], psdRows = []; let maxError = 0; let normalWindows = 0, outlierWindows = 0;
for (const entry of split) {
  const rows = rawMap.get(entry.file).filter(row => Number(row.source_line) >= Number(entry.source_row_start) && Number(row.source_line) <= Number(entry.source_row_end));
  for (let end = N - 1; end < rows.length; end += HOP) {
    const window = rows.slice(end - N + 1, end + 1);
    const id = `${entry.segment_id}-e${end}`;
    const record = { run_id: runId, window_id: id, file: entry.file, segment_id: entry.segment_id, split: entry.split, source_row_start: window[0].source_line, source_row_end: window.at(-1).source_line, window_end: window.at(-1).TimeStamp, valid: true, exclusion_reason: "" };
    manifest.push(record); if (entry.file.endsWith("normal.csv")) normalWindows++; else outlierWindows++;
    for (const sensor of sensors) {
      const values = window.map(row => Number(Number(row[sensor]).toFixed(6))); const result = psd(values); maxError = Math.max(maxError, result.error);
      psdRows.push({ run_id: runId, window_id: id, sensor, mean_removed: result.mean, parseval_psd_integral: result.spectral, parseval_target: result.target, parseval_abs_error: result.error, psd_0_5hz: result.one[1], psd_1hz: result.one[2], psd_2hz: result.one[4], psd_3_5hz: result.one[7], psd_5hz: result.one[10] });
    }
  }
  if (rows.length < N) manifest.push({ run_id: runId, window_id: "", file: entry.file, segment_id: entry.segment_id, split: entry.split, source_row_start: entry.source_row_start, source_row_end: entry.source_row_end, window_end: "", valid: false, exclusion_reason: "segment_shorter_than_20" });
}
writeCsv(path.join(outDir, "window_manifest.csv"), manifest); writeCsv(path.join(outDir, "psd_parseval.csv"), psdRows);
const crossing = manifest.filter(row => row.valid && (row.source_row_end - row.source_row_start + 1 !== N)).length;
const gate = crossing === 0 && maxError < 1e-10 ? "PASS" : "FAIL";
const report = `# P02 E00 창·PSD 재현 검증\n\n- run ID: \`${runId}\`\n- 입력 P01 run ID: \`${P01}\`\n- 판정: **${gate}**\n- 재현 명령: \`node scripts/run_p02_e00.mjs\`\n\n| 항목 | 결과 |\n|---|---:|\n| 유효 정상 창 | ${normalWindows} |\n| 유효 이상 창 | ${outlierWindows} |\n| 구간 경계 교차 창 | ${crossing} |\n| 최대 Parseval 절대 오차 | ${maxError} |\n| 창 | ${N}점 trailing, hop ${HOP}점 |\n| PSD | 10Hz, periodic Hann, 평균 제거, nfft=20, zero padding 없음 |\n\n짧은 구간은 \`window_manifest.csv\`에 제외 사유를 남겼다. 모든 PSD는 각 창 안에서만 계산했고, 점수 시각은 창의 오른쪽 끝 시각이다.\n\n산출물: \`artifacts/${runId}/window_manifest.csv\`, \`artifacts/${runId}/psd_parseval.csv\`\n`;
fs.writeFileSync(path.join(ROOT, "reports", "e00_window_psd_validation.md"), report); console.log(JSON.stringify({ run_id: runId, gate, normal_windows: normalWindows, outlier_windows: outlierWindows, max_parseval_error: maxError })); if (gate !== "PASS") process.exit(1);
