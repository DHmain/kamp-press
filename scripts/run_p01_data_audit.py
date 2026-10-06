"""P01: read-only audit, segmentation, and time-ordered split manifests."""

from __future__ import annotations

import csv
import hashlib
import json
import math
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RAW_FILES = [
    (ROOT / "data/raw/press_data_normal.csv", "normal"),
    (ROOT / "data/raw/outlier_data.csv", "outlier"),
]
SENSOR_COLUMNS = ("AI0_Vibration", "AI1_Vibration", "AI2_Current")
REQUIRED_COLUMNS = ("TimeStamp", *SENSOR_COLUMNS, "Equipment_state")
INTERVAL_SECONDS = 0.1
INTERVAL_TOLERANCE = 1e-8


@dataclass
class ParsedRow:
    source_line: int
    raw: dict[str, str]
    timestamp: datetime | None
    numeric: dict[str, float]
    errors: list[str]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def parse_timestamp(value: str) -> datetime:
    return datetime.fromisoformat(value)


def decimal_places(value: str) -> int:
    value = value.strip().lower()
    if "e" in value:
        mantissa, exponent = value.split("e", 1)
        return max(0, decimal_places(mantissa) - int(exponent))
    return len(value.split(".", 1)[1]) if "." in value else 0


def read_rows(path: Path) -> tuple[str, list[str], list[ParsedRow], Counter[str]]:
    raw_header = path.read_text(encoding="utf-8").splitlines()[0]
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        fields = reader.fieldnames or []
        rows: list[ParsedRow] = []
        error_counts: Counter[str] = Counter()
        for source_line, raw in enumerate(reader, start=2):
            errors: list[str] = []
            timestamp: datetime | None = None
            numeric: dict[str, float] = {}
            for column in REQUIRED_COLUMNS:
                if raw.get(column) is None or raw.get(column, "").strip() == "":
                    errors.append(f"missing:{column}")
                    continue
                try:
                    if column == "TimeStamp":
                        timestamp = parse_timestamp(raw[column])
                    else:
                        numeric[column] = float(raw[column])
                        if not math.isfinite(numeric[column]):
                            errors.append(f"nonfinite:{column}")
                except (TypeError, ValueError):
                    errors.append(f"parse_error:{column}")
            error_counts.update(errors)
            rows.append(ParsedRow(source_line, raw, timestamp, numeric, errors))
    return raw_header, fields, rows, error_counts


def duplicate_key(row: ParsedRow) -> tuple[str, ...]:
    return tuple(row.raw.get(column, "") for column in REQUIRED_COLUMNS)


def segment_rows(rows: list[ParsedRow]) -> tuple[list[list[ParsedRow]], int, int, int]:
    seen: set[tuple[str, ...]] = set()
    deduplicated: list[ParsedRow] = []
    duplicate_count = 0
    for row in rows:
        key = duplicate_key(row)
        if key in seen:
            duplicate_count += 1
        else:
            seen.add(key)
            deduplicated.append(row)

    segments: list[list[ParsedRow]] = []
    current: list[ParsedRow] = []
    reversals = 0
    interval_breaks = 0
    previous: ParsedRow | None = None
    for row in deduplicated:
        boundary = previous is None
        if previous is not None:
            if row.timestamp is None or previous.timestamp is None:
                boundary = True
                interval_breaks += 1
            else:
                delta = (row.timestamp - previous.timestamp).total_seconds()
                if delta < 0:
                    reversals += 1
                    boundary = True
                if abs(delta - INTERVAL_SECONDS) >= INTERVAL_TOLERANCE:
                    interval_breaks += 1
                    boundary = True
        if boundary:
            if current:
                segments.append(current)
            current = [row]
        else:
            current.append(row)
        previous = row
    if current:
        segments.append(current)
    return segments, duplicate_count, reversals, interval_breaks


def write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    now = datetime.now().astimezone()
    run_id = f"p01-{now.strftime('%Y%m%dT%H%M%S%z')}"
    artifact_dir = ROOT / "artifacts" / run_id
    input_manifest: list[dict[str, object]] = []
    segment_manifest: list[dict[str, object]] = []
    split_manifest: list[dict[str, object]] = []
    summary: dict[str, object] = {"run_id": run_id, "files": []}

    for path, file_kind in RAW_FILES:
        raw_header, fields, rows, error_counts = read_rows(path)
        segments, duplicates, reversals, interval_breaks = segment_rows(rows)
        state_values = sorted({row.raw.get("Equipment_state", "") for row in rows})
        timestamps = [row.timestamp for row in rows if row.timestamp is not None]
        decimal_summary = {
            column: {
                "min": min(decimal_places(row.raw[column]) for row in rows if row.raw.get(column, "") != ""),
                "max": max(decimal_places(row.raw[column]) for row in rows if row.raw.get(column, "") != ""),
            }
            for column in SENSOR_COLUMNS
        }
        input_manifest.append(
            {
                "run_id": run_id,
                "file": path.relative_to(ROOT).as_posix(),
                "sha256": sha256(path),
                "bytes": path.stat().st_size,
                "raw_header": raw_header,
                "parsed_columns": "|".join(fields),
                "row_count": len(rows),
                "state_values": "|".join(state_values),
                "timestamp_min": min(timestamps).isoformat(sep=" ") if timestamps else "",
                "timestamp_max": max(timestamps).isoformat(sep=" ") if timestamps else "",
                "audit_timestamp": now.isoformat(),
            }
        )

        for index, segment in enumerate(segments, start=1):
            start = segment[0]
            end = segment[-1]
            segment_id = f"{file_kind}-{index:03d}"
            entry = {
                "run_id": run_id,
                "file": path.relative_to(ROOT).as_posix(),
                "state": start.raw.get("Equipment_state", ""),
                "segment_id": segment_id,
                "start_timestamp": start.timestamp.isoformat(sep=" ") if start.timestamp else "",
                "end_timestamp": end.timestamp.isoformat(sep=" ") if end.timestamp else "",
                "source_row_start": start.source_line,
                "source_row_end": end.source_line,
                "row_count": len(segment),
                "valid": str(not any(row.errors for row in segment)).lower(),
                "exclusion_reason": "",
            }
            segment_manifest.append(entry)
            if file_kind == "normal":
                split = "train" if index <= 359 else "validation" if index <= 479 else "evaluation"
            else:
                split = "evaluation"
            split_manifest.append(
                {
                    "run_id": run_id,
                    "file": entry["file"],
                    "segment_id": segment_id,
                    "start": entry["start_timestamp"],
                    "end": entry["end_timestamp"],
                    "row_count": entry["row_count"],
                    "split": split,
                    "source_row_start": entry["source_row_start"],
                    "source_row_end": entry["source_row_end"],
                }
            )
        summary["files"].append(
            {
                "file": path.relative_to(ROOT).as_posix(),
                "kind": file_kind,
                "rows": len(rows),
                "duplicate_rows": duplicates,
                "time_reversals": reversals,
                "interval_breaks_after_dedup": interval_breaks,
                "segments": len(segments),
                "error_counts": dict(error_counts),
                "decimal_places": decimal_summary,
            }
        )

    write_csv(artifact_dir / "input_manifest.csv", list(input_manifest[0]), input_manifest)
    write_csv(artifact_dir / "segment_manifest.csv", list(segment_manifest[0]), segment_manifest)
    write_csv(artifact_dir / "split_manifest.csv", list(split_manifest[0]), split_manifest)
    (artifact_dir / "audit_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    normal_segments = sum(1 for row in segment_manifest if row["state"] == "0")
    outlier_segments = sum(1 for row in segment_manifest if row["state"] == "1")
    normal_splits = Counter(row["split"] for row in split_manifest if row["file"].endswith("press_data_normal.csv"))
    gate = "PASS" if (normal_segments, outlier_segments) == (599, 21) and normal_splits == Counter({"train": 359, "validation": 120, "evaluation": 120}) else "FAIL"
    report = f"""# P01 데이터 검증 보고서

- run ID: `{run_id}`
- 판정: **{gate}**
- 원본 불변: 두 `data/raw/` CSV는 읽기만 했으며 파생 결과는 `artifacts/{run_id}/`에 저장했다.
- 재현 명령: `.venv\\Scripts\\python.exe scripts\\run_p01_data_audit.py`

## 입력과 구간

| 항목 | 관측값 |
|---|---:|
| 정상 구간 | {normal_segments} |
| 이상 구간 | {outlier_segments} |
| 정상 train/validation/evaluation | {normal_splits['train']}/{normal_splits['validation']}/{normal_splits['evaluation']} |
| split 혼입 | 0 (구간 단위 배정) |

## 파일별 감사 결과

| 파일 | 행 | 완전 중복 | 시간 역전 | 중복 제거 후 0.1초 이탈 | 구간 |
|---|---:|---:|---:|---:|---:|
"""
    for item in summary["files"]:
        report += f"| `{item['file']}` | {item['rows']} | {item['duplicate_rows']} | {item['time_reversals']} | {item['interval_breaks_after_dedup']} | {item['segments']} |\n"
    report += f"""
## 정밀도와 검증 필요 항목

센서 원시 문자열의 소수 자릿수 범위는 `audit_summary.json`에 기록했다. 파일별 저장
정밀도 차이는 출처 혼입 위험으로만 다루며, 잔차는 모델 입력으로 사용하지 않는다.
단위·센서 축·실제 고장 시각은 원본 CSV만으로 확정할 수 없어 검증 필요로 남긴다.

## 산출물

- `artifacts/{run_id}/input_manifest.csv`
- `artifacts/{run_id}/segment_manifest.csv`
- `artifacts/{run_id}/split_manifest.csv`
- `artifacts/{run_id}/audit_summary.json`

## 다음 Phase

P02는 `{gate}`일 때만 진행한다. P02에서는 이 split과 구간만 사용하고, 공백·구간
경계를 넘는 창 또는 zero padding을 만들지 않는다.
"""
    (ROOT / "reports" / "data_validation.md").write_text(report, encoding="utf-8")
    print(json.dumps({"run_id": run_id, "gate": gate, "artifact_dir": str(artifact_dir)}, ensure_ascii=False))
    if gate != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
