/** P01: read-only audit, segmentation, and time-ordered split manifests. */
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const files = [
  ["data/raw/press_data_normal.csv", "normal"],
  ["data/raw/outlier_data.csv", "outlier"],
];
const sensors = ["AI0_Vibration", "AI1_Vibration", "AI2_Current"];
const required = ["TimeStamp", ...sensors, "Equipment_state"];
const interval = 0.1;
const tolerance = 1e-8;

const iso = (value) => new Date(value).toISOString();
const hash = (buffer) => crypto.createHash("sha256").update(buffer).digest("hex");
const quote = (value) => `"${String(value ?? "").replaceAll('"', '""')}"`;
const writeCsv = (destination, rows) => {
  fs.mkdirSync(path.dirname(destination), { recursive: true });
  const columns = Object.keys(rows[0]);
  fs.writeFileSync(destination, [columns.join(","), ...rows.map((row) => columns.map((c) => quote(row[c])).join(","))].join("\n") + "\n");
};
const decimalPlaces = (value) => {
  const normalized = String(value).trim().toLowerCase();
  const [mantissa, exponent] = normalized.split("e");
  const places = mantissa.includes(".") ? mantissa.split(".")[1].length : 0;
  return exponent === undefined ? places : Math.max(0, places - Number(exponent));
};

function readCsv(relative) {
  const source = path.join(ROOT, relative);
  const buffer = fs.readFileSync(source);
  const lines = buffer.toString("utf8").trimEnd().split(/\r?\n/);
  const rawHeader = lines[0];
  const fields = rawHeader.split(",");
  const rows = lines.slice(1).map((line, index) => {
    const values = line.split(",");
    const raw = Object.fromEntries(fields.map((field, i) => [field, values[i] ?? ""]));
    const errors = [];
    const numeric = {};
    let timestamp = null;
    for (const column of required) {
      if (raw[column] === undefined || raw[column].trim() === "") {
        errors.push(`missing:${column}`);
      } else if (column === "TimeStamp") {
        timestamp = new Date(raw[column]);
        if (Number.isNaN(timestamp.valueOf())) errors.push(`parse_error:${column}`);
      } else {
        numeric[column] = Number(raw[column]);
        if (!Number.isFinite(numeric[column])) errors.push(`nonfinite:${column}`);
      }
    }
    return { sourceLine: index + 2, raw, timestamp, numeric, errors };
  });
  return { source, buffer, rawHeader, fields, rows };
}

function segments(rows) {
  const seen = new Set();
  const deduped = [];
  let duplicates = 0;
  for (const row of rows) {
    const key = required.map((column) => row.raw[column]).join("\u0001");
    if (seen.has(key)) duplicates += 1;
    else { seen.add(key); deduped.push(row); }
  }
  const output = [];
  let current = [];
  let previous = null;
  let reversals = 0;
  let intervalBreaks = 0;
  for (const row of deduped) {
    let boundary = previous === null;
    if (previous !== null) {
      if (!previous.timestamp || !row.timestamp) {
        boundary = true; intervalBreaks += 1;
      } else {
        const delta = (row.timestamp - previous.timestamp) / 1000;
        if (delta < 0) { reversals += 1; boundary = true; }
        if (Math.abs(delta - interval) >= tolerance) { intervalBreaks += 1; boundary = true; }
      }
    }
    if (boundary) { if (current.length) output.push(current); current = [row]; }
    else current.push(row);
    previous = row;
  }
  if (current.length) output.push(current);
  return { output, duplicates, reversals, intervalBreaks };
}

const now = new Date();
const runId = `p01-${now.toISOString().replace(/[-:.]/g, "").replace("Z", "Z")}`;
const artifactDir = path.join(ROOT, "artifacts", runId);
const inputManifest = [];
const segmentManifest = [];
const splitManifest = [];
const summary = { run_id: runId, files: [] };

for (const [relative, kind] of files) {
  const parsed = readCsv(relative);
  const segmented = segments(parsed.rows);
  const times = parsed.rows.filter((row) => row.timestamp).map((row) => row.timestamp.valueOf());
  const stateValues = [...new Set(parsed.rows.map((row) => row.raw.Equipment_state))].sort();
  const decimalSummary = Object.fromEntries(sensors.map((column) => {
    const values = parsed.rows.map((row) => decimalPlaces(row.raw[column]));
    return [column, { min: Math.min(...values), max: Math.max(...values) }];
  }));
  const errors = {};
  for (const row of parsed.rows) for (const error of row.errors) errors[error] = (errors[error] ?? 0) + 1;
  inputManifest.push({ run_id: runId, file: relative, sha256: hash(parsed.buffer), bytes: parsed.buffer.length, raw_header: parsed.rawHeader, parsed_columns: parsed.fields.join("|"), row_count: parsed.rows.length, state_values: stateValues.join("|"), timestamp_min: iso(Math.min(...times)), timestamp_max: iso(Math.max(...times)), audit_timestamp: now.toISOString() });
  segmented.output.forEach((segment, offset) => {
    const first = segment[0]; const last = segment.at(-1); const index = offset + 1;
    const segmentId = `${kind}-${String(index).padStart(3, "0")}`;
    const valid = segment.every((row) => row.errors.length === 0);
    segmentManifest.push({ run_id: runId, file: relative, state: first.raw.Equipment_state, segment_id: segmentId, start_timestamp: first.timestamp ? first.timestamp.toISOString() : "", end_timestamp: last.timestamp ? last.timestamp.toISOString() : "", source_row_start: first.sourceLine, source_row_end: last.sourceLine, row_count: segment.length, valid, exclusion_reason: valid ? "" : "parse_or_missing_error" });
    const split = kind === "outlier" ? "evaluation" : index <= 359 ? "train" : index <= 479 ? "validation" : "evaluation";
    splitManifest.push({ run_id: runId, file: relative, segment_id: segmentId, start: first.timestamp ? first.timestamp.toISOString() : "", end: last.timestamp ? last.timestamp.toISOString() : "", row_count: segment.length, split, source_row_start: first.sourceLine, source_row_end: last.sourceLine });
  });
  summary.files.push({ file: relative, kind, rows: parsed.rows.length, duplicate_rows: segmented.duplicates, time_reversals: segmented.reversals, interval_breaks_after_dedup: segmented.intervalBreaks, segments: segmented.output.length, error_counts: errors, decimal_places: decimalSummary });
}

writeCsv(path.join(artifactDir, "input_manifest.csv"), inputManifest);
writeCsv(path.join(artifactDir, "segment_manifest.csv"), segmentManifest);
writeCsv(path.join(artifactDir, "split_manifest.csv"), splitManifest);
fs.writeFileSync(path.join(artifactDir, "audit_summary.json"), JSON.stringify(summary, null, 2) + "\n");
const normalSegments = segmentManifest.filter((row) => row.state === "0").length;
const outlierSegments = segmentManifest.filter((row) => row.state === "1").length;
const normalSplits = Object.fromEntries(["train", "validation", "evaluation"].map((split) => [split, splitManifest.filter((row) => row.file.endsWith("press_data_normal.csv") && row.split === split).length]));
const gate = normalSegments === 599 && outlierSegments === 21 && normalSplits.train === 359 && normalSplits.validation === 120 && normalSplits.evaluation === 120 ? "PASS" : "FAIL";
const table = summary.files.map((file) => `| \`${file.file}\` | ${file.rows} | ${file.duplicate_rows} | ${file.time_reversals} | ${file.interval_breaks_after_dedup} | ${file.segments} |`).join("\n");
const report = `# P01 데이터 검증 보고서

- run ID: \`${runId}\`
- 판정: **${gate}**
- 원본 불변: 두 \`data/raw/\` CSV는 읽기만 했으며 파생 결과는 \`artifacts/${runId}/\`에 저장했다.
- 재현 명령: \`node scripts/run_p01_data_audit.mjs\`

## 입력과 구간

| 항목 | 관측값 |
|---|---:|
| 정상 구간 | ${normalSegments} |
| 이상 구간 | ${outlierSegments} |
| 정상 train/validation/evaluation | ${normalSplits.train}/${normalSplits.validation}/${normalSplits.evaluation} |
| split 혼입 | 0 (구간 단위 배정) |

## 파일별 감사 결과

| 파일 | 행 | 완전 중복 | 시간 역전 | 중복 제거 후 0.1초 이탈 | 구간 |
|---|---:|---:|---:|---:|---:|
${table}

## 정밀도와 검증 필요 항목

센서 원시 문자열의 소수 자릿수 범위는 \`audit_summary.json\`에 기록했다. 파일별 저장 정밀도 차이는 출처 혼입 위험으로만 다루며, 잔차는 모델 입력으로 사용하지 않는다. 단위·센서 축·실제 고장 시각은 원본 CSV만으로 확정할 수 없어 검증 필요로 남긴다.

## 산출물

- \`artifacts/${runId}/input_manifest.csv\`
- \`artifacts/${runId}/segment_manifest.csv\`
- \`artifacts/${runId}/split_manifest.csv\`
- \`artifacts/${runId}/audit_summary.json\`

## 다음 Phase

P02는 \`${gate}\`일 때만 진행한다. P02에서는 이 split과 구간만 사용하고, 공백·구간 경계를 넘는 창 또는 zero padding을 만들지 않는다.
`;
fs.mkdirSync(path.join(ROOT, "reports"), { recursive: true });
fs.writeFileSync(path.join(ROOT, "reports", "data_validation.md"), report + "\n");
console.log(JSON.stringify({ run_id: runId, gate, artifact_dir: path.relative(ROOT, artifactDir) }));
if (gate !== "PASS") process.exit(1);
