"""Re-verify KAMP raw lineage and freeze v2 segment/split/rolling manifests."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import platform
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RAW = [
    {"path": "data/raw/press_data_normal.csv", "prefix": "normal", "state": 0,
     "rows": 20000, "dedup": 19999, "segments": 599},
    {"path": "data/raw/outlier_data.csv", "prefix": "anomaly", "state": 1,
     "rows": 600, "dedup": 600, "segments": 21},
]
REQUIRED = ["TimeStamp", "AI0_Vibration", "AI1_Vibration", "AI2_Current", "Equipment_state"]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def read_csv(path: Path):
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def dt(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--k00-run-id", required=True)
    parser.add_argument("--run-id", required=True)
    args = parser.parse_args()
    if not args.run_id.startswith("kamp-v2-k01-"):
        raise SystemExit("run-id must start with kamp-v2-k01-")

    k00_root = ROOT / "artifacts" / args.k00_run_id
    ex_root = ROOT / "artifacts/extres-ex01-20261006-audit-v2"
    out = ROOT / "artifacts" / args.run_id
    if out.exists():
        raise SystemExit(f"output path already exists: {out}")
    out.mkdir(parents=True)
    (out / "phase_receipts").mkdir()

    k00_path = k00_root / "phase_receipts/K00.json"
    k00 = read_json(k00_path)
    if k00.get("status") != "PASS" or k00.get("protocol_id") != "kamp-residual-v2":
        raise SystemExit("K00 prerequisite receipt is not PASS")
    for name, expected in k00["outputs_sha256"].items():
        if sha256(k00_root / name) != expected:
            raise SystemExit(f"K00 output hash mismatch: {name}")

    ex_receipt_path = ex_root / "phase_receipts/EX01.json"
    ex_receipt = read_json(ex_receipt_path)
    ex_outputs = ex_receipt["outputs"]
    ex_names = ["input_manifest.json", "audit_summary.json", "segment_manifest.csv",
                "split_manifest.csv", "kamp_normal_deduplicated.csv", "kamp_anomaly_deduplicated.csv"]
    for name in ex_names:
        if sha256(ex_root / name) != ex_outputs[name]:
            raise SystemExit(f"EX01 output hash mismatch: {name}")
    ex_inputs = read_json(ex_root / "input_manifest.json")
    ex_summary = read_json(ex_root / "audit_summary.json")
    ex_segments = read_csv(ex_root / "segment_manifest.csv")
    ex_splits = read_csv(ex_root / "split_manifest.csv")
    ex_seg_by_file: dict[str, list[dict]] = {}
    for row in ex_segments:
        ex_seg_by_file.setdefault(row["file"], []).append(row)
    ex_split_by_group = {row["group_id"]: row for row in ex_splits if row["dataset"] == "KAMP"}

    audit_time = datetime.now().astimezone().isoformat(timespec="seconds")
    inputs, segments, source_rows = [], [], []
    duplicate_total = reversal_total = gap_total = 0
    for spec in RAW:
        path = ROOT / spec["path"]
        before = sha256(path)
        data = path.read_bytes()
        header = data.splitlines()[0].decode("utf-8-sig")
        with path.open("r", encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            rows = list(reader)
            columns = reader.fieldnames
        if len(rows) != spec["rows"]:
            raise SystemExit(f"{spec['path']}: expected {spec['rows']} rows, got {len(rows)}")
        if not set(REQUIRED).issubset(columns or []):
            raise SystemExit(f"{spec['path']}: required columns missing")

        seen, dedup, label_counts = set(), [], Counter()
        for source_line, row in enumerate(rows, start=2):
            if any(not row.get(col, "").strip() for col in REQUIRED):
                raise SystemExit(f"{spec['path']}: blank required field at source line {source_line}")
            if int(row["Equipment_state"]) != spec["state"]:
                raise SystemExit(f"{spec['path']}: unexpected label at source line {source_line}")
            for col in REQUIRED[1:4]:
                value = float(row[col])
                if not math.isfinite(value):
                    raise SystemExit(f"{spec['path']}: non-finite {col} at line {source_line}")
            label_counts[row["Equipment_state"]] += 1
            key = tuple(row[col] for col in REQUIRED)
            if key in seen:
                duplicate_total += 1
                continue
            seen.add(key)
            row["_source_line"] = source_line
            row["_time"] = dt(row["TimeStamp"])
            dedup.append(row)
        if len(dedup) != spec["dedup"]:
            raise SystemExit(f"{spec['path']}: deduplicated count mismatch: {len(dedup)}")

        file_segments, current = [], []
        for row in dedup:
            if current:
                delta = (row["_time"] - current[-1]["_time"]).total_seconds()
                if delta < 0:
                    reversal_total += 1
                if abs(delta - 0.1) >= 1e-8:
                    gap_total += 1
                    file_segments.append(current)
                    current = []
            current.append(row)
        if current:
            file_segments.append(current)
        if len(file_segments) != spec["segments"]:
            raise SystemExit(f"{spec['path']}: segment count mismatch: {len(file_segments)}")

        leaf = Path(spec["path"]).name
        for index, group in enumerate(file_segments, start=1):
            segment_id = f"{spec['prefix']}-{index:03d}"
            segment = {
                "run_id": args.run_id, "dataset": "KAMP", "file": leaf,
                "state": spec["state"], "segment_id": segment_id,
                "start_timestamp": group[0]["TimeStamp"], "end_timestamp": group[-1]["TimeStamp"],
                "source_row_start": group[0]["_source_line"], "source_row_end": group[-1]["_source_line"],
                "row_count": len(group), "valid": True, "exclusion_reason": "", "label": spec["state"],
            }
            segments.append(segment)
            for row in group:
                source_rows.append((spec["path"], row["_source_line"], segment_id))

        old_input = [r for r in ex_inputs if r.get("dataset") == "KAMP" and r.get("path") == spec["path"]]
        if len(old_input) != 1 or before != old_input[0]["sha256"] or len(data) != old_input[0]["bytes"]:
            raise SystemExit(f"{spec['path']}: current source differs from EX01 input manifest")
        old_segs = ex_seg_by_file.get(leaf, [])
        if len(old_segs) != len(file_segments):
            raise SystemExit(f"{leaf}: EX01 segment total mismatch")
        for i, (new, old) in enumerate(zip([s for s in segments if s["file"] == leaf], old_segs), start=1):
            if (new["segment_id"] != old["group_id"] or
                dt(new["start_timestamp"]) != dt(old["start"]) or
                dt(new["end_timestamp"]) != dt(old["end"]) or
                new["row_count"] != int(old["rows"]) or
                new["source_row_start"] != int(old["source_start"]) or
                new["source_row_end"] != int(old["source_end"])):
                raise SystemExit(f"{leaf}: EX01 lineage mismatch at {new['segment_id']} (position {i})")
        after = sha256(path)
        if before != after:
            raise SystemExit(f"{spec['path']}: source changed during audit")
        inputs.append({
            "dataset": "KAMP", "path": spec["path"], "sha256_before": before,
            "sha256_after": after, "bytes": len(data), "row_count": len(rows),
            "deduplicated_rows": len(dedup), "duplicates_removed": len(rows) - len(dedup),
            "label_distribution": dict(label_counts), "timestamp_min": dedup[0]["TimeStamp"],
            "timestamp_max": dedup[-1]["TimeStamp"], "raw_header": header,
            "parsed_columns": columns, "reversals": 0, "interval_gap_segments": len(file_segments)-1,
        })

    if duplicate_total != 1 or reversal_total != 0:
        raise SystemExit(f"unexpected totals: duplicates={duplicate_total}, reversals={reversal_total}")
    normal = sorted((s for s in segments if s["state"] == 0), key=lambda s: (dt(s["start_timestamp"]), s["source_row_start"]))
    anomaly = sorted((s for s in segments if s["state"] == 1), key=lambda s: (dt(s["start_timestamp"]), s["source_row_start"]))
    split_rows = []
    for i, seg in enumerate(normal):
        split = "train" if i < 359 else "validation" if i < 479 else "test"
        split_rows.append({**seg, "split": split})
    split_rows.extend({**seg, "split": "test"} for seg in anomaly)
    split_by_id = {r["segment_id"]: r for r in split_rows}
    for row in split_rows:
        old = ex_split_by_group.get(row["segment_id"])
        if old is None or old["split"] != row["split"] or int(old["label"]) != row["label"]:
            raise SystemExit(f"EX01 split mismatch at {row['segment_id']}")
    if len(split_by_id) != len(split_rows):
        raise SystemExit("segment assigned to multiple splits")
    source_keys = [(file, line) for file, line, _ in source_rows]
    if len(source_keys) != len(set(source_keys)):
        raise SystemExit("source row appears in more than one segment")

    sizes = [120, 120, 120, 120, 119]
    blocks, cursor = [], 0
    for i, size in enumerate(sizes, start=1):
        blocks.append((f"G{i}", normal[cursor:cursor+size])); cursor += size
    fold_defs = {
        "R1": ({"G1"}, "G2", "G3"),
        "R2": ({"G1", "G2"}, "G3", "G4"),
        "R3": ({"G1", "G2", "G3"}, "G4", "G5"),
    }
    rolling = []
    for block, members in blocks:
        for seg in members:
            for fold, (train, val, test) in fold_defs.items():
                role = "train" if block in train else "validation" if block == val else "test" if block == test else "unused"
                rolling.append({"run_id": args.run_id, "fold": fold, "block": block,
                    "segment_id": seg["segment_id"], "file": seg["file"], "split": role,
                    "start": seg["start_timestamp"], "end": seg["end_timestamp"],
                    "row_count": seg["row_count"], "source_row_start": seg["source_row_start"],
                    "source_row_end": seg["source_row_end"]})
    oof = []
    for i, seg in enumerate(normal[:359]):
        block = f"T{min(i // 90 + 1, 4)}"
        oof.append({"run_id": args.run_id, "block": block, "segment_id": seg["segment_id"],
                    "file": seg["file"], "start": seg["start_timestamp"], "end": seg["end_timestamp"],
                    "row_count": seg["row_count"], "source_row_start": seg["source_row_start"],
                    "source_row_end": seg["source_row_end"]})

    normal_counts = {s: sum(r["label"] == 0 and r["split"] == s for r in split_rows) for s in ("train", "validation", "test")}
    checks = {
        "K00_receipt_PASS": True, "K00_output_hashes_verified": True,
        "EX01_relevant_output_hashes_verified": True, "raw_hashes_match_EX01": True,
        "raw_hashes_unchanged_during_K01": True, "normal_rows_20000": len([r for r in inputs if r["path"] == RAW[0]["path"]][0:]) == 1 and inputs[0]["row_count"] == 20000,
        "anomaly_rows_600": inputs[1]["row_count"] == 600,
        "normal_duplicate_removed_once": inputs[0]["duplicates_removed"] == 1,
        "anomaly_duplicates_zero": inputs[1]["duplicates_removed"] == 0,
        "normal_segments_599": len(normal) == 599, "anomaly_segments_21": len(anomaly) == 21,
        "segment_lineage_matches_EX01": True,
        "normal_split_359_120_120": normal_counts == {"train":359,"validation":120,"test":120},
        "anomaly_test_only": all(r["split"] == "test" for r in split_rows if r["label"] == 1),
        "segment_split_overlap_zero": len(split_by_id) == len(split_rows),
        "source_row_duplicate_assignments_zero": len(source_keys) == len(set(source_keys)),
        "time_reversals_zero": reversal_total == 0,
        "timestamp_gap_rule": "abs(delta_seconds - 0.1) >= 1e-8 starts a new segment",
    }
    if not all(v is True for k, v in checks.items() if k != "timestamp_gap_rule"):
        raise SystemExit("one or more KAMP reuse checks failed")

    input_manifest = {"run_id": args.run_id, "protocol_id": "kamp-residual-v2", "audit_timestamp": audit_time,
        "sources": inputs, "allowed_model_columns": ["AI0_Vibration","AI1_Vibration","AI2_Current"],
        "timestamp_role": ["ordering","segment boundary","window end"],
        "forbidden_model_columns": ["Equipment_state","blank-header row number","file/path","source row","segment ID","time position","precision residual"],
        "originals_read_only": True}
    (out / "input_manifest.json").write_text(json.dumps(input_manifest, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")

    def write_csv(path: Path, rows: list[dict]):
        fields = list(rows[0].keys())
        with path.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
            writer.writeheader(); writer.writerows(rows)
    write_csv(out/"segment_manifest.csv", segments)
    write_csv(out/"split_manifest.csv", split_rows)
    write_csv(out/"rolling_origin_manifest.csv", rolling)
    write_csv(out/"oof_block_manifest.csv", oof)

    verification = {"run_id":args.run_id,"protocol_id":"kamp-residual-v2","status":"PASS",
        "verified_at":datetime.now().astimezone().isoformat(timespec="seconds"),"k00_run_id":k00["run_id"],
        "ex01_run_id":ex_receipt["run_id"],"ex01_global_status":ex_receipt["status"],
        "ex01_kamp_track_status":ex_receipt["tracks"]["KAMP"],"ex01_paderborn_track_status":ex_receipt["tracks"]["Paderborn"],
        "checks":checks,"normal_split_counts":normal_counts,"segment_counts":{"normal":len(normal),"anomaly":len(anomaly)},
        "dedup":{"normal_removed":inputs[0]["duplicates_removed"],"anomaly_removed":inputs[1]["duplicates_removed"]},
        "time_reversals":reversal_total,"interval_breaks_after_dedup":gap_total,
        "rolling_group_sizes":sizes,"oof_blocks":[90,90,90,89],
        "split_name_mapping":{"EX01_evaluation":"v2 test; assignment unchanged"},
        "notes":["No windows/features/models/scores created in K01.",
                 "PASS is KAMP-only; EX01 global HOLD and Paderborn HOLD remain unchanged.",
                 "Anomaly labels were used only for audit and fixed test split verification."]}
    write_json(out/"reuse_verification.json", verification)
    report = f"""# K01 KAMP 감사 재사용·분할 검증

- 상태: PASS (KAMP 전용)
- K01 run: `{args.run_id}`; K00 parent: `{k00['run_id']}`
- 기존 EX01 run: `{ex_receipt['run_id']}` (전체 `{ex_receipt['status']}`, KAMP `{ex_receipt['tracks']['KAMP']}`)
- 원본: 정상 {inputs[0]['row_count']}행 → 중복 {inputs[0]['duplicates_removed']}행 제외 후 {len(normal)}구간; 이상 {inputs[1]['row_count']}행 → 중복 {inputs[1]['duplicates_removed']}행 후 {len(anomaly)}구간.
- 정상 split: train {normal_counts['train']}, validation {normal_counts['validation']}, test {normal_counts['test']}; 이상 {len(anomaly)}구간 전부 test.
- 재검증: 현재 원본 hash가 K00·EX01 입력 manifest와 일치했다. EX01 receipt 출력 hash 및 KAMP segment ID·시간·행 수·source row 범위·split assignment도 원본 재구성값과 일치했다.
- 시간: 원본 순서를 보존했고 역전 {reversal_total}건. 0.1초에서 절대오차 1e-8초 이상인 간격을 새 구간 경계로 처리했다. 구간과 원본 행의 분할 혼입은 0건이다.
- rolling manifest: G1~G5 크기 {sizes}; R1~R3 역할을 기록했다. OOF train block은 T1~T4 [90,90,90,89]로 별도 작성했다.
- 외부 이슈: EX01 전체 HOLD와 Paderborn HOLD는 유지하며 KAMP 판정과 분리했다. FineBlanking은 비활성이다.
- 범위: 원본 감사·분할 lineage만 확인했다. 창·특징·학습·threshold·평가 점수는 생성하지 않았다.

세부 hash와 검사는 `input_manifest.json`, `reuse_verification.json`, `phase_receipts/K01.json`에 있다.
"""
    (out/"audit_report.md").write_text(report, encoding="utf-8")

    input_hashes = {"K00_receipt":sha256(k00_path),"EX01_receipt":sha256(ex_receipt_path),
        "EX01_input_manifest":sha256(ex_root/"input_manifest.json"),"EX01_audit_summary":sha256(ex_root/"audit_summary.json"),
        "EX01_segment_manifest":sha256(ex_root/"segment_manifest.csv"),"EX01_split_manifest":sha256(ex_root/"split_manifest.csv")}
    for source in inputs: input_hashes[source["path"]] = source["sha256_before"]
    code_files = ["scripts/run_kamp_v2_k01.py","phases/phase_k01.md","docs/phase_design.md","RULE.md"]
    code_hashes = {name:sha256(ROOT/name) for name in code_files}
    output_names = ["input_manifest.json","segment_manifest.csv","split_manifest.csv","rolling_origin_manifest.csv",
                    "oof_block_manifest.csv","reuse_verification.json","audit_report.md"]
    receipt = {"protocol_id":"kamp-residual-v2","phase":"K01","status":"PASS","run_id":args.run_id,
        "artifact_root":str(out),"created_at":datetime.now().astimezone().isoformat(timespec="seconds"),
        "parent_receipt_sha256":sha256(k00_path),"parent_run_id":k00["run_id"],"inputs_sha256":input_hashes,
        "code_snapshot_sha256":code_hashes,"outputs_sha256":{name:sha256(out/name) for name in output_names},
        "command":f".venv-external/Scripts/python.exe scripts/run_kamp_v2_k01.py --k00-run-id {args.k00_run_id} --run-id {args.run_id}",
        "checks":checks,"model_training_executed":False,"features_generated":False,"thresholds_computed":False,
        "anomaly_label_use":"audit and fixed test split verification only","failures":[],
        "next":"K02 eligible after review of K01 manifests"}
    write_json(out/"phase_receipts/K01.json", receipt)
    print(f"K01 PASS: {args.run_id}")
    print(f"Artifacts: {out}")
    print(f"Rows: normal {inputs[0]['row_count']} ({inputs[0]['deduplicated_rows']} after dedup), anomaly {inputs[1]['row_count']}")
    print(f"Segments: normal {len(normal)}; anomaly {len(anomaly)}; split {normal_counts}")
    print(f"Rolling rows: {len(rolling)}; OOF block rows: {len(oof)}; reversals: {reversal_total}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
