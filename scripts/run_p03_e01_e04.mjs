/** P03: E01--E04 causal, segment-bounded baseline and ablation evaluation. */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const P01 = "p01-20260930T024625643Z";
const P02 = "p02-20260930T024739036Z";
const N = 20, FS = 10, HOP = 10, TARGET_FPR = 0.05;
const RAW_NORMAL = "data/raw/press_data_normal.csv";
const RAW_OUTLIER = "data/raw/outlier_data.csv";
const SENSOR = { upper: "AI0_Vibration", lower: "AI1_Vibration", current: "AI2_Current" };
const quote = (x) => `"${String(x ?? "").replaceAll('"', '""')}"`;
const median = xs => { const a = [...xs].sort((x, y) => x - y), n = a.length; return n % 2 ? a[(n - 1) / 2] : (a[n / 2 - 1] + a[n / 2]) / 2; };
const quantile = (xs, q) => { const a = [...xs].sort((x, y) => x - y); return a[Math.max(0, Math.min(a.length - 1, Math.ceil(q * a.length) - 1))]; };
const mean = xs => xs.reduce((a, x) => a + x, 0) / xs.length;
const std = xs => Math.sqrt(mean(xs.map(x => (x - mean(xs)) ** 2)));
const rms = xs => Math.sqrt(mean(xs.map(x => x * x)));
const corr = (a, b) => { const ma = mean(a), mb = mean(b), da = Math.sqrt(a.reduce((s, x) => s + (x - ma) ** 2, 0)), db = Math.sqrt(b.reduce((s, x) => s + (x - mb) ** 2, 0)); return da === 0 || db === 0 ? 0 : a.reduce((s, x, i) => s + (x - ma) * (b[i] - mb), 0) / (da * db); };
const acf1 = xs => corr(xs.slice(0, -1), xs.slice(1));
const pctl = (xs, q) => { const a = [...xs].sort((x, y) => x - y), p = (a.length - 1) * q, lo = Math.floor(p), hi = Math.ceil(p); return a[lo] + (a[hi] - a[lo]) * (p - lo); };
const csv = file => { const [head, ...lines] = fs.readFileSync(file, "utf8").trim().split(/\r?\n/); const keys = head.split(",").map(x => x.replaceAll('"', '')); return lines.map(line => { const values = [...line.matchAll(/(?:^|,)("(?:[^"]|"")*"|[^,]*)/g)].map(m => m[1].replace(/^"|"$/g, "").replaceAll('""', '"')); return Object.fromEntries(keys.map((key, i) => [key, values[i] ?? ""])); }); };
const writeCsv = (file, rows) => { const keys = Object.keys(rows[0]); fs.mkdirSync(path.dirname(file), { recursive: true }); fs.writeFileSync(file, [keys.join(","), ...rows.map(row => keys.map(key => quote(row[key])).join(","))].join("\n") + "\n"); };
const hann = Array.from({ length: N }, (_, i) => 0.5 - 0.5 * Math.cos(2 * Math.PI * i / N));
const U = mean(hann.map(x => x * x));

function oneSidedPsd(values) {
  const m = mean(values), x = values.map((v, i) => (v - m) * hann[i]), psd = [];
  for (let k = 0; k <= N / 2; k++) {
    let re = 0, im = 0;
    for (let n = 0; n < N; n++) { const angle = -2 * Math.PI * k * n / N; re += x[n] * Math.cos(angle); im += x[n] * Math.sin(angle); }
    let power = (re * re + im * im) / (FS * N * U);
    if (k > 0 && k < N / 2) power *= 2;
    psd.push(power);
  }
  return psd;
}

function baseFeatures(window) {
  const f = {};
  const values = {};
  for (const [short, column] of Object.entries(SENSOR)) {
    const x = window.map(row => Number(Number(row[column]).toFixed(6))); values[short] = x;
    const mu = mean(x), sigma = std(x), absolute = x.map(Math.abs), maxAbs = Math.max(...absolute);
    f[`${short}_mean`] = mu;
    f[`${short}_std`] = sigma;
    f[`${short}_rms`] = rms(x);
    f[`${short}_p95`] = pctl(x, 0.95);
    f[`${short}_p2p`] = Math.max(...x) - Math.min(...x);
    f[`${short}_crest`] = rms(x) === 0 ? 0 : maxAbs / rms(x);
    f[`${short}_kurtosis`] = sigma === 0 ? 0 : mean(x.map(v => ((v - mu) / sigma) ** 4));
    const psd = oneSidedPsd(x), band = psd.slice(1); // 0.5--5 Hz; DC excluded after detrending.
    const total = band.reduce((a, v) => a + v, 0);
    f[`${short}_s_abs`] = total * (FS / N);
    for (let i = 0; i < band.length; i++) f[`${short}_shape_${i + 1}`] = total > 1e-18 ? band[i] / total : NaN;
  }
  f.upper_lower_corr = corr(values.upper, values.lower);
  f.upper_lower_lag1_corr = corr(values.upper.slice(0, -1), values.lower.slice(1));
  f.upper_lag1_acf = acf1(values.upper);
  f.lower_lag1_acf = acf1(values.lower);
  return f;
}

function featureNames(kind, sensors) {
  const time = ["mean", "std", "rms", "p95", "p2p", "crest", "kurtosis"];
  const names = [];
  if (kind.includes("T")) for (const sensor of sensors) for (const suffix of time) names.push(`${sensor}_${suffix}`);
  if (kind.includes("S_abs")) for (const sensor of sensors) names.push(`${sensor}_s_abs`);
  if (kind.includes("S_shape")) for (const sensor of sensors) for (let i = 1; i <= 10; i++) names.push(`${sensor}_shape_${i}`);
  if (kind.includes("T") && sensors.includes("upper") && sensors.includes("lower")) names.push("upper_lower_corr", "upper_lower_lag1_corr", "upper_lag1_acf", "lower_lag1_acf");
  return names;
}

function fitRobust(train, names) {
  const usable = train.filter(row => names.every(name => Number.isFinite(row.features[name])));
  if (usable.length === 0) throw new Error(`No finite train values for ${names.join(",")}`);
  const center = {}, scale = {};
  for (const name of names) { center[name] = median(usable.map(row => row.features[name])); scale[name] = Math.max(median(usable.map(row => Math.abs(row.features[name] - center[name]))) * 1.4826, 1e-9); }
  return { names, center, scale, train_rows: usable.length };
}
function score(model, row, direction = "two_sided") {
  if (!model.names.every(name => Number.isFinite(row.features[name]))) return NaN;
  const z = model.names.map(name => (row.features[name] - model.center[name]) / model.scale[name]);
  if (direction === "rise") return Math.max(...z);
  if (direction === "fall") return Math.max(...z.map(x => -x));
  return Math.sqrt(mean(z.map(x => x * x)));
}
function runModel(definition, data) {
  const model = fitRobust(data.train, definition.names);
  const validation = data.validation.map(row => score(model, row, definition.direction));
  const finiteValidation = validation.filter(Number.isFinite);
  const threshold = quantile(finiteValidation, 1 - TARGET_FPR);
  const scoreRows = [...data.evaluationNormal, ...data.evaluationOutlier].map(row => ({ ...row, score: score(model, row, definition.direction) }));
  const predicted = scoreRows.map(row => Number.isFinite(row.score) && row.score > threshold);
  const normal = scoreRows.filter(row => row.class_name === "normal"), anomaly = scoreRows.filter(row => row.class_name === "outlier");
  const normalAlerts = normal.filter(row => row.score > threshold), anomalyAlerts = anomaly.filter(row => row.score > threshold);
  const segmentRate = rows => { const grouped = new Map(); for (const row of rows) { const v = grouped.get(row.segment_id) ?? []; v.push(row.score > threshold ? 1 : 0); grouped.set(row.segment_id, v); } return [...grouped.values()].map(v => mean(v)); };
  const normalSegmentRates = segmentRate(normal), anomalySegmentRates = segmentRate(anomaly);
  const caught = new Set(anomalyAlerts.map(row => row.segment_id)).size;
  return {
    definition, model, threshold, validation_count: finiteValidation.length,
    validation_fpr: finiteValidation.filter(v => v > threshold).length / finiteValidation.length,
    scoreRows, predicted,
    normal_windows: normal.length, normal_alerts: normalAlerts.length, normal_window_fpr: normalAlerts.length / normal.length,
    anomaly_windows: anomaly.length, anomaly_alerts: anomalyAlerts.length, anomaly_window_alert_rate: anomalyAlerts.length / anomaly.length,
    normal_segment_error_rate: mean(normalSegmentRates), anomaly_segment_miss_rate: mean(anomalySegmentRates.map(x => 1 - x)),
    anomaly_segments: anomalySegmentRates.length, anomaly_segments_caught: caught, anomaly_segment_coverage: caught / anomalySegmentRates.length,
  };
}

const split = csv(path.join(ROOT, "artifacts", P01, "split_manifest.csv"));
const splitBySegment = new Map(split.map(row => [row.segment_id, row]));
const manifests = csv(path.join(ROOT, "artifacts", P02, "window_manifest.csv")).filter(row => row.valid === "true");
const raw = new Map();
for (const rel of [RAW_NORMAL, RAW_OUTLIER]) {
  const rows = csv(path.join(ROOT, rel));
  raw.set(rel, new Map(rows.map((row, index) => [index + 2, row])));
}
const rows = manifests.map(manifest => {
  const segment = splitBySegment.get(manifest.segment_id);
  if (!segment || segment.split !== manifest.split) throw new Error(`Split manifest mismatch: ${manifest.window_id}`);
  const start = Number(manifest.source_row_start), end = Number(manifest.source_row_end);
  if (end - start + 1 !== N || start < Number(segment.source_row_start) || end > Number(segment.source_row_end)) throw new Error(`Boundary violation: ${manifest.window_id}`);
  const window = Array.from({ length: N }, (_, i) => raw.get(manifest.file).get(start + i));
  if (window.some(x => !x)) throw new Error(`Missing raw source row: ${manifest.window_id}`);
  return { ...manifest, class_name: manifest.file === RAW_NORMAL ? "normal" : "outlier", features: baseFeatures(window) };
});
const data = {
  train: rows.filter(row => row.class_name === "normal" && row.split === "train"),
  validation: rows.filter(row => row.class_name === "normal" && row.split === "validation"),
  evaluationNormal: rows.filter(row => row.class_name === "normal" && row.split === "evaluation"),
  evaluationOutlier: rows.filter(row => row.class_name === "outlier" && row.split === "evaluation"),
};
if (!data.train.length || !data.validation.length || !data.evaluationNormal.length || !data.evaluationOutlier.length) throw new Error("Required P03 window split is empty");

const all = ["upper", "lower", "current"];
const definitions = [
  { experiment: "E01", model: "rms_bidirectional", feature_group: "RMS", sensors: ["upper", "lower"], names: featureNames("T", ["upper", "lower"]).filter(x => x.endsWith("_rms")), direction: "two_sided" },
  { experiment: "E01", model: "rms_rise", feature_group: "RMS", sensors: ["upper", "lower"], names: featureNames("T", ["upper", "lower"]).filter(x => x.endsWith("_rms")), direction: "rise" },
  { experiment: "E01", model: "rms_fall", feature_group: "RMS", sensors: ["upper", "lower"], names: featureNames("T", ["upper", "lower"]).filter(x => x.endsWith("_rms")), direction: "fall" },
  { experiment: "E02", model: "time_robust", feature_group: "T", sensors: all, names: featureNames("T", all), direction: "two_sided" },
  { experiment: "E03", model: "absolute_spectral_robust", feature_group: "S_abs", sensors: all, names: featureNames("S_abs", all), direction: "two_sided" },
  { experiment: "E03", model: "shape_spectral_robust", feature_group: "S_shape", sensors: all, names: featureNames("S_shape", all), direction: "two_sided" },
  { experiment: "E03", model: "combined_robust", feature_group: "T+S_abs+S_shape", sensors: all, names: featureNames("T+S_abs+S_shape", all), direction: "two_sided" },
];
for (const [name, selected] of [["upper", ["upper"]], ["lower", ["lower"]], ["current", ["current"]], ["upper_lower", ["upper", "lower"]], ["upper_current", ["upper", "current"]], ["lower_current", ["lower", "current"]], ["all", all]]) definitions.push({ experiment: "E04", model: `sensor_${name}`, feature_group: "T+S_abs+S_shape", sensors: selected, names: featureNames("T+S_abs+S_shape", selected), direction: "two_sided" });

const now = new Date();
const runId = `p03-${now.toISOString().replace(/[-:.]/g, "").replace("Z", "Z")}`;
const runs = definitions.map(definition => runModel(definition, data));
const inputManifest = csv(path.join(ROOT, "artifacts", P01, "input_manifest.csv"));
const inputHash = inputManifest.map(row => `${row.file}:${row.sha256 ?? row.hash ?? "not_recorded"}`).join(";");
const resultRows = runs.map(run => ({
  run_id: runId, p01_run_id: P01, p02_run_id: P02, input_manifest: inputHash, split_id: P01, post_hoc: false,
  experiment: run.definition.experiment, model: run.definition.model, feature_group: run.definition.feature_group, sensors: run.definition.sensors.join("+"), feature_count: run.model.names.length, model_family: "median_mad_diagonal_robust_distance", direction: run.definition.direction,
  window_length: N, hop: HOP, sampling_hz: FS, fit_split: "normal_train", threshold_split: "normal_validation", target_validation_fpr: TARGET_FPR, threshold: run.threshold, validation_windows: run.validation_count, validation_fpr: run.validation_fpr,
  normal_evaluation_windows: run.normal_windows, normal_evaluation_alerts: run.normal_alerts, normal_window_fpr: run.normal_window_fpr, normal_segment_equal_error_rate: run.normal_segment_error_rate,
  outlier_evaluation_windows: run.anomaly_windows, outlier_evaluation_alerts: run.anomaly_alerts, outlier_window_alert_rate: run.anomaly_window_alert_rate, outlier_segments: run.anomaly_segments, outlier_segments_caught: run.anomaly_segments_caught, outlier_segment_coverage: run.anomaly_segment_coverage, outlier_segment_equal_miss_rate: run.anomaly_segment_miss_rate,
  evaluation_label_use: "reporting_only", alarm_policy: "P0_single_window_threshold_exceedance; reset_at_segment_boundary", seed: "not_applicable_deterministic", code: "scripts/run_p03_e01_e04.mjs",
}));
const predictionRows = runs.flatMap(run => run.scoreRows.map(row => ({ run_id: runId, experiment: run.definition.experiment, model: run.definition.model, window_id: row.window_id, class_name: row.class_name, split: row.split, source_row_start: row.source_row_start, source_row_end: row.source_row_end, window_end: row.window_end, segment_id: row.segment_id, score: row.score, threshold: run.threshold, alert_p0: Number.isFinite(row.score) && row.score > run.threshold, exclusion_reason: Number.isFinite(row.score) ? "" : "non_finite_feature" })));
const ablationRows = resultRows.filter(row => row.experiment === "E04").map(row => ({ run_id: row.run_id, model: row.model, sensors: row.sensors, feature_count: row.feature_count, threshold: row.threshold, validation_fpr: row.validation_fpr, normal_window_fpr: row.normal_window_fpr, normal_segment_equal_error_rate: row.normal_segment_equal_error_rate, outlier_window_alert_rate: row.outlier_window_alert_rate, outlier_segment_coverage: row.outlier_segment_coverage, outlier_segment_equal_miss_rate: row.outlier_segment_equal_miss_rate }));
const episodes = [];
for (const run of runs) {
  const grouped = new Map();
  for (const row of run.scoreRows) { const key = `${row.class_name}:${row.segment_id}`; const list = grouped.get(key) ?? []; list.push(row); grouped.set(key, list); }
  for (const rowsInSegment of grouped.values()) {
    let episode = null;
    for (const row of rowsInSegment) {
      const active = Number.isFinite(row.score) && row.score > run.threshold;
      if (active && !episode) episode = { start: row, end: row, count: 1 };
      else if (active) { episode.end = row; episode.count++; }
      else if (episode) { episodes.push({ run_id: runId, experiment: run.definition.experiment, model: run.definition.model, class_name: episode.start.class_name, segment_id: episode.start.segment_id, start_window_id: episode.start.window_id, end_window_id: episode.end.window_id, start_time: episode.start.window_end, end_time: episode.end.window_end, alerted_windows: episode.count, policy: "P0_single_window_threshold_exceedance", reset_reason: "segment_boundary_or_non_alert" }); episode = null; }
    }
    if (episode) episodes.push({ run_id: runId, experiment: run.definition.experiment, model: run.definition.model, class_name: episode.start.class_name, segment_id: episode.start.segment_id, start_window_id: episode.start.window_id, end_window_id: episode.end.window_id, start_time: episode.start.window_end, end_time: episode.end.window_end, alerted_windows: episode.count, policy: "P0_single_window_threshold_exceedance", reset_reason: "segment_end" });
  }
}
const outDir = path.join(ROOT, "artifacts", runId);
writeCsv(path.join(outDir, "experiment_results.csv"), resultRows);
writeCsv(path.join(outDir, "window_predictions.csv"), predictionRows);
writeCsv(path.join(outDir, "sensor_feature_ablation.csv"), ablationRows);
writeCsv(path.join(outDir, "alarm_episodes.csv"), episodes.length ? episodes : [{ run_id: runId, experiment: "", model: "", class_name: "", segment_id: "", start_window_id: "", end_window_id: "", start_time: "", end_time: "", alerted_windows: 0, policy: "", reset_reason: "no_alert_episodes" }]);
const gate = resultRows.every(row => row.validation_fpr <= TARGET_FPR && row.fit_split === "normal_train" && row.threshold_split === "normal_validation") ? "PASS" : "FAIL";
const report = `# P03 E01--E04 실행 결과\n\n- run ID: \`${runId}\`\n- P01/P02 입력 run: \`${P01}\`, \`${P02}\`\n- 판정: **${gate}**\n- 공통 조건: 20점 causal trailing window, hop 10, 10 Hz, 6자리 반올림, 정상 train 적합, 정상 validation 5% FPR 임계값, evaluation 전용 보고\n\n| 실험 | 모델 | 정상 평가 FPR | 이상 창 경보율 | 이상 구간 coverage |\n|---|---|---:|---:|---:|\n${resultRows.map(r => `| ${r.experiment} | ${r.model} | ${r.normal_window_fpr.toFixed(4)} | ${r.outlier_window_alert_rate.toFixed(4)} | ${r.outlier_segment_coverage.toFixed(4)} |`).join("\n")}\n\n## 통제와 해석 경계\n\n- 모델 feature에는 세 센서 파생량만 사용했다. label, Equipment_state, 파일명, 행 번호, 구간 ID, 시간 위치는 feature 또는 임계값 결정에 사용하지 않았다.\n- source row·segment ID는 window 경계 검증과 평가 집계·추적에만 사용했다.\n- 임계값은 각 후보별 정상 validation score의 95% empirical quantile로 고정했다. 이상 창은 최종 evaluation 보고에만 사용했다.\n- coverage는 21개 구간을 독립 고장 사건으로 해석하지 않는다. 실제 고장 시각·원인·선행시간·현장 일반화는 이 자료만으로 평가하지 않는다.\n\n산출물: \`artifacts/${runId}/experiment_results.csv\`, \`window_predictions.csv\`, \`sensor_feature_ablation.csv\`, \`alarm_episodes.csv\`.\n`;
fs.writeFileSync(path.join(ROOT, "reports", "p03_e01_e04_results.md"), report);
console.log(JSON.stringify({ run_id: runId, gate, train_windows: data.train.length, validation_windows: data.validation.length, normal_evaluation_windows: data.evaluationNormal.length, outlier_evaluation_windows: data.evaluationOutlier.length, models: resultRows.length }));
if (gate !== "PASS") process.exit(1);
