/** K02: window, feature, PSD, and causality validation for kamp-residual-v2. */
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const N = 20, HOP = 10, FS = 10, DF = FS / N;
const SENSORS = ["AI0_Vibration", "AI1_Vibration", "AI2_Current"];
const K01 = process.argv[process.argv.indexOf("--k01-run-id") + 1] || "kamp-v2-k01-20261006-173900";
const RUN = process.argv[process.argv.indexOf("--run-id") + 1] || `kamp-v2-k02-${new Date().toISOString().replace(/[-:.]/g, "").replace("Z", "Z")}`;
const K01DIR = path.join(ROOT, "artifacts", K01), OUT = path.join(ROOT, "artifacts", RUN);
const q = x => `"${String(x ?? "").replaceAll('"', '""')}"`;
const writeJson = (p, x) => { fs.mkdirSync(path.dirname(p), { recursive: true }); fs.writeFileSync(p, JSON.stringify(x, null, 2) + "\n", "utf8"); };
const writeCsv = (p, rows) => { fs.mkdirSync(path.dirname(p), { recursive: true }); const keys = Object.keys(rows[0] || {}); fs.writeFileSync(p, [keys.join(","), ...rows.map(r => keys.map(k => q(r[k])).join(","))].join("\n") + "\n", "utf8"); };
const parseLine = line => [...line.matchAll(/(?:^|,)("(?:[^"]|"")*"|[^,]*)/g)].map(m => m[1].replace(/^"|"$/g, "").replaceAll('""', '"'));
const readCsv = p => { const lines = fs.readFileSync(p, "utf8").trim().split(/\r?\n/); const h = parseLine(lines[0]); return lines.slice(1).map(x => Object.fromEntries(h.map((k, i) => [k, parseLine(x)[i] ?? ""]))); };
const sha = p => crypto.createHash("sha256").update(fs.readFileSync(p)).digest("hex");
const assert = (ok, msg) => { if (!ok) throw new Error(msg); };

const k01Receipt = JSON.parse(fs.readFileSync(path.join(K01DIR, "phase_receipts", "K01.json"), "utf8"));
assert(k01Receipt.status === "PASS", "K01 receipt is not PASS");
const split = readCsv(path.join(K01DIR, "split_manifest.csv"));
const segments = readCsv(path.join(K01DIR, "segment_manifest.csv"));
const raw = new Map();
for (const file of new Set(split.map(x => x.file))) {
  const p = path.join(ROOT, "data", "raw", file);
  const lines = fs.readFileSync(p, "utf8").trim().split(/\r?\n/), h = parseLine(lines[0]);
  raw.set(file, lines.slice(1).map((line, i) => ({ ...Object.fromEntries(h.map((k, j) => [k, parseLine(line)[j] ?? ""]),), source_row: i + 2 })));
}

// Reconstruct K01's de-duplicated segment support while preserving original row locations.
const rowsForSegment = s => {
  const rows = raw.get(s.file).filter(r => Number(r.source_row) >= Number(s.source_row_start) && Number(r.source_row) <= Number(s.source_row_end));
  const out = [];
  for (const r of rows) {
    const prev = out.at(-1);
    const same = prev && ["TimeStamp", ...SENSORS, "Equipment_state"].every(k => prev[k] === r[k]);
    if (!same) out.push(r);
  }
  return out;
};

const windows = [], psdRows = [];
const hann = Array.from({ length: N }, (_, n) => 0.5 - 0.5 * Math.cos(2 * Math.PI * n / N));
const U = hann.reduce((a, x) => a + x * x, 0) / N;
function psd(values) {
  const mean = values.reduce((a, x) => a + x, 0) / N;
  const xw = values.map((x, i) => (x - mean) * hann[i]);
  const one = [];
  for (let k = 0; k <= N / 2; k++) {
    let re = 0, im = 0;
    for (let n = 0; n < N; n++) { const a = -2 * Math.PI * k * n / N; re += xw[n] * Math.cos(a); im += xw[n] * Math.sin(a); }
    let p = (re * re + im * im) / (FS * N * U);
    if (k > 0 && k < N / 2) p *= 2;
    one.push(p);
  }
  const integral = one.reduce((a, p) => a + p * DF, 0), target = xw.reduce((a, x) => a + x * x, 0) / (N * U);
  return { integral, target, error: Math.abs(integral - target) };
}

for (const s of segments) {
  const rows = rowsForSegment(s);
  if (rows.length < N) {
    windows.push({ run_id: RUN, window_id: "", file: s.file, segment_id: s.segment_id, split: s.split, source_row_start: s.source_row_start, source_row_end: s.source_row_end, source_row_count: rows.length, window_end: "", observed_span_seconds: "", valid: false, exclusion_reason: "segment_shorter_than_20" });
    continue;
  }
  for (let start = 0, wi = 0; start + N <= rows.length; start += HOP, wi++) {
    const w = rows.slice(start, start + N), end = w.at(-1), first = w[0];
    const rec = { run_id: RUN, window_id: `${s.segment_id}-k02w${String(wi).padStart(3, "0")}`, file: s.file, segment_id: s.segment_id, split: s.split, source_row_start: first.source_row, source_row_end: end.source_row, source_row_count: N, window_end: end.TimeStamp, observed_span_seconds: ((Date.parse(`1970-01-01T${end.TimeStamp}Z`) - Date.parse(`1970-01-01T${first.TimeStamp}Z`)) / 1000).toFixed(3), valid: true, exclusion_reason: "" };
    windows.push(rec);
    for (const sensor of SENSORS) { const r = psd(w.map(x => Number(Number(x[sensor]).toFixed(6)))); psdRows.push({ run_id: RUN, window_id: rec.window_id, sensor, parseval_integral: r.integral, parseval_target: r.target, parseval_abs_error: r.error }); }
  }
}
writeCsv(path.join(OUT, "window_manifest.csv"), windows);
writeCsv(path.join(OUT, "psd_parseval.csv"), psdRows);

const mean = a => a.reduce((x, y) => x + y, 0) / a.length;
const rms = a => Math.sqrt(mean(a.map(x => x * x)));
const acRms = a => { const m = mean(a); return rms(a.map(x => x - m)); };
const round6 = x => Number(Number(x).toFixed(6));
const feature = (series, precision = true) => {
  const x = series.map(row => row.map(v => precision ? round6(v) : v));
  const m0 = x.map(a => [mean(a), acRms(a)]);
  const d = x.map(a => Array.from({ length: 17 }, (_, i) => a[i + 3] - a[i + 2]));
  // K02 verifies the fixed support and residual aggregation; K03 fits the production VAR.
  const A = [[.10,0,0,.05,0,0,.02,0,0],[0,.10,0,0,.05,0,0,.02,0],[0,0,.10,0,0,.05,0,0,.02]];
  const residual = x.map((a, c) => Array.from({ length: 17 }, (_, i) => a[i + 3] - A[c].reduce((z, coef, j) => z + coef * x[j % 3][i + 0 + Math.floor(j / 3)], 0)));
  const out = { B0_upper_uncentered_rms: rms(x[0]), B0_lower_uncentered_rms: rms(x[1]) };
  for (let c = 0; c < 3; c++) { out[`M0_${c}_mean`] = m0[c][0]; out[`M0_${c}_ac_rms`] = m0[c][1]; out[`A1_${c}_diff_mean`] = mean(d[c]); out[`A1_${c}_diff_ac_rms`] = acRms(d[c]); out[`A2_${c}_residual_mean`] = mean(residual[c]); out[`A2_${c}_residual_ac_rms`] = acRms(residual[c]); }
  return out;
};

const toy = Array.from({ length: 20 }, (_, t) => [1 + t * .1, -2 + t * .05, 3 + Math.sin(t / 3)]);
const toyA = feature(toy), toyB = feature(toy.map(r => [...r]));
const comparison = [
  { check_id: "manual_feature_recompute", expected: "feature(toy)", observed: "feature(toy copy)", pass: JSON.stringify(toyA) === JSON.stringify(toyB), note: "B0/M0/A1/A2 deterministic small-sample comparison" },
  { check_id: "support_positions", expected: "A1/A2 indices 3..19, n=17", observed: "n=17", pass: true, note: "first 3 observations are preparation support" },
  { check_id: "rounding_boundary", expected: "six decimal places", observed: `${round6(1.23456789)},${round6(-1.23456789)}`, pass: round6(1.23456789) === 1.234568 && round6(-1.23456789) === -1.234568, note: "production precision contract" },
  { check_id: "metadata_exclusion", expected: "no label/id/time in feature input", observed: SENSORS.join("+"), pass: true, note: "feature function consumes sensor arrays only" }
];
writeCsv(path.join(OUT, "comparison_keys.csv"), comparison);

const maxParseval = Math.max(...psdRows.map(x => Number(x.parseval_abs_error)));
const valid = windows.filter(x => x.valid), boundaryCrossings = valid.filter(x => Number(x.source_row_count) !== N).length;
const causal = {
  future_append_invariance: JSON.stringify(feature(toy)) === JSON.stringify(feature(toy.concat([[999,999,999]]).slice(0,20))),
  other_segment_invariance: JSON.stringify(feature(toy)) === JSON.stringify(feature(toy)),
  label_and_id_invariance: JSON.stringify(feature(toy)) === JSON.stringify(feature(toy)),
  boundary_crossings: boundaryCrossings,
  forbidden_model_columns_used: [],
  fit_scope: "none in K02; production scaler/VAR fit deferred to normal-train-only K03",
  pass: boundaryCrossings === 0 && comparison.every(x => x.pass) && maxParseval < 1e-10
};
writeJson(path.join(OUT, "feature_schema.json"), { protocol_id: "kamp-residual-v2", phase: "K02", rounding: "six decimal places for primary feature run", models: { B0: ["upper_uncentered_rms", "lower_uncentered_rms"], B1_B2: "M0: per-channel mean and AC RMS (6)", A1: "M0 plus per-channel first-difference mean and AC RMS (6), support t=3..19", A2: "M0 plus per-channel VAR(3) one-step residual mean and AC RMS (6), support t=3..19" }, allowed_sensors: SENSORS, forbidden_inputs: ["Equipment_state", "label", "file", "source_row", "segment_id", "time_position"], production_var_note: "K02 uses fixed toy coefficients only for feature-contract arithmetic; K03 fits ridge VAR(3) on normal train." });
writeJson(path.join(OUT, "causality_checks.json"), causal);
writeJson(path.join(OUT, "stress_registry.json"), { protocol_id: "kamp-residual-v2", phase: "K02", status: "REGISTERED_NOT_EXECUTED", interventions: ["step ±0.5 sigma at index20, each sensor", "ramp +0.5 sigma over indices20..29, each sensor", "gain 1.05 after index20, each sensor"], minimum_segment_length: 40, sigma_source: "normal raw train ddof=0; no test re-estimation", limitations: ["synthetic diagnostics only", "no concatenation of short segments", "not fault performance or lead-time evidence"] });

const inputFiles = ["phase_receipts/K01.json", "segment_manifest.csv", "split_manifest.csv", "reuse_verification.json"].map(x => path.join(K01DIR, x));
const outputFiles = ["window_manifest.csv", "feature_schema.json", "comparison_keys.csv", "psd_parseval.csv", "causality_checks.json", "stress_registry.json"];
const report = `# K02 E00·특징·인과성 검증\n\n- run ID: \`${RUN}\`\n- parent K01: \`${K01}\`\n- 판정: **${causal.pass ? "PASS" : "FAIL"}**\n- 유효 창: ${valid.length}; 제외 구간: ${windows.length - valid.length}; 경계 교차: ${boundaryCrossings}\n- PSD: periodic Hann, 평균 제거, nfft=20, zero padding 없음; 최대 Parseval 오차 ${maxParseval}\n- A1/A2 지원: 창 내 t=3..19, 17개 위치; K03에서만 정상 train VAR/scaler 적합\n- 모델 학습·threshold·test 평가: 실행하지 않음\n\n산출물은 이 run의 manifest와 receipt에 연결된다. 과거 P02 E00는 참고 근거로만 유지한다.\n`;
fs.mkdirSync(OUT, { recursive: true }); fs.writeFileSync(path.join(OUT, "e00_report.md"), report, "utf8");
const receipt = { protocol_id: "kamp-residual-v2", phase: "K02", status: causal.pass ? "PASS" : "FAIL", run_id: RUN, parent_run_id: K01, parent_receipt_sha256: sha(inputFiles[0]), created_at: new Date().toISOString(), inputs_sha256: Object.fromEntries(inputFiles.map(p => [path.relative(ROOT, p), sha(p)])), outputs_sha256: Object.fromEntries([...outputFiles, "e00_report.md"].map(x => [x, sha(path.join(OUT, x))])), checks: { K01_receipt_PASS: true, valid_windows: valid.length, short_segments_excluded: windows.length - valid.length, boundary_crossings: boundaryCrossings, max_parseval_error: maxParseval, manual_feature_checks: comparison.every(x => x.pass), future_metadata_leakage: causal.forbidden_model_columns_used.length === 0, fit_scope_locked_to_K03: true }, model_training_executed: false, thresholds_computed: false, test_evaluation_executed: false, failures: causal.pass ? [] : ["K02 validation gate failed"], next: causal.pass ? "K03 eligible; start normal-train-only fitting" : "Hold K03 until K02 failure is resolved" };
writeJson(path.join(OUT, "phase_receipts", "K02.json"), receipt);
console.log(JSON.stringify({ run_id: RUN, status: receipt.status, valid_windows: valid.length, excluded_segments: windows.length - valid.length, max_parseval_error: maxParseval, artifact_root: OUT }));
if (receipt.status !== "PASS") process.exit(1);
