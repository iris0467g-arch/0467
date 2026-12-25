#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""import_legacy.py — 把旧 baseline_runs/ 只读导入 experiments/v1/rawnet2_la/

只读扫描 D:\\Research\\伪造音频检测\\baseline_runs\\<run-id>\\，不修改、不移动、不删除旧目录。
对每个 run:
  - run.json（实际配置） -> manifest 超参字段 + config_sha256
  - metrics.csv 末行     -> manifest.metrics + metrics.json
  - 其余（权重/分数/日志）不复制，仅在 notes 指向原目录
已有 manifest 的 run 默认跳过（--force 才重写由本脚本生成的 legacy manifest）。

用法: python cases/research/import_legacy.py [--force]
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = HERE.parents[2]
SRC = ROOT / "伪造音频检测" / "baseline_runs"
OUT = ROOT / "experiments" / "v1" / "rawnet2_la"

HYPOTHESIS = {
    "full": "完整六类训练集下 RawNet2 的检测基线（逐轮 dev EER 与 A01–A06 分组 EER）",
    "holdout_A06": "训练不含 A06 时，A06 的检测表现（A06 EER 与已知五类合并 EER）",
    "control_6": "等量六类训练对照：与留出组同训练量下覆盖 A06 的检测表现",
    "weighted_BC": "交叉留出评分加权（B 已见 / C 未见）与原始留出 A 的对照",
    "aux_pair": "辅助检测器（交叉留出 A02/A05）的评分与难度诊断",
    "weighted_selection": "加权方案下的选轮敏感性分析（不使用 A06 选轮）",
    "feature_ac": "特征空间 A/C 对照分析",
    "layers_ac": "分层 A/C 对照分析",
    "probe_d0": "线性探针 D0 分析",
    "fusion_d01_d02": "联合判决（D01/D02）分析",
    "fusion_d03": "联合判决（D03）分析",
    "fusion_d04": "联合判决（D04）分析",
}


def _sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _num(s: str):
    try:
        return float(s)
    except (TypeError, ValueError):
        return s


def _read_json(path: Path):
    if not path.is_file():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:  # noqa: BLE001
        return {}


def _last_metrics(path: Path) -> dict:
    if not path.is_file():
        return {}
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        return {}
    out = {}
    for k, v in rows[-1].items():
        if k is None or v is None or str(v).strip() == "":
            continue
        val = _num(str(v).strip())
        out[k.strip()] = int(val) if isinstance(val, float) and val.is_integer() and "EER" not in k else val
    return out


def _mode_of(run_id: str) -> str:
    for key in sorted(HYPOTHESIS, key=len, reverse=True):
        if run_id.startswith(key):
            return key
    if run_id.startswith("check"):
        return "check"
    if run_id.startswith("holdout_A"):
        return "holdout_single"
    return "other"


def _main_metric(run_id: str, metrics: dict) -> str | None:
    if not metrics:
        return None
    if "EER" not in " ".join(metrics.keys()):
        return None
    if run_id.startswith("holdout_A"):
        grp = run_id.split("_")[1]  # A01..A06
        k = f"{grp}_EER_percent"
        if k in metrics:
            return k
        return "known_EER_percent" if "known_EER_percent" in metrics else None
    if run_id.startswith("control_6"):
        return "A06_EER_percent" if "A06_EER_percent" in metrics else ("dev_EER_percent" if "dev_EER_percent" in metrics else None)
    if "dev_EER_percent" in metrics:
        return "dev_EER_percent"
    return None


def build(run_dir: Path, force: bool = False):
    run_id = run_dir.name
    mode = _mode_of(run_id)
    out_dir = OUT / run_id
    manifest_path = out_dir / "manifest.json"
    if manifest_path.exists() and not force:
        return "skip"
    run = _read_json(run_dir / "run.json")
    metrics = _last_metrics(run_dir / "metrics.csv")
    mm = _main_metric(run_id, metrics)
    run_type = "training" if mm else "analysis"

    config_sha = _sha(run_dir / "run.json") if (run_dir / "run.json").is_file() else None
    ckpts = sorted([p.name for p in run_dir.iterdir() if p.is_file() and p.suffix.lower() in {".pth", ".pt", ".ckpt"}])
    samples = run.get("samples")
    duration = f"{samples} samples (~{samples/16000:.2f} s)" if isinstance(samples, (int, float)) else None

    hypothesis = HYPOTHESIS.get(mode)
    if hypothesis is None and mode == "holdout_single":
        grp = run_id.split("_")[1]
        hypothesis = f"留出 {grp} 的单组训练与检测表现（A01–A06 分组 EER）"
    if hypothesis is None and mode == "check":
        hypothesis = "短程检查 / 试跑（仅 1 轮，用于验证训练与评估链路）"
    if hypothesis is None:
        hypothesis = f"legacy run（{run_id}）"

    notes = (
        f"legacy import 2026-12-25；来源 伪造音频检测/baseline_runs/{run_id}（只读保留，未复制权重与逐条分数）；"
        f"mode={run.get('mode') or mode}；code_commit/split_hash 在 2026-12-25 前未记录，保持 null；"
        f"checkpoint 文件 {len(ckpts)} 个（未入库）。"
    )
    if mode == "check":
        notes += "本 run 为短程 check，不作结论。"
    if run_type == "analysis":
        notes += "本 run 为非 EER 分析型（无统一 metrics.csv 主指标），manifest.metrics 为空。"

    manifest = {
        "run_id": run_id,
        "study": "rawnet2_la",
        "task": "audio_deepfake_detection",
        "run_type": run_type,
        "hypothesis": hypothesis,
        "parent_run": run.get("baseline"),
        "dataset_name": "ASVspoof2019_LA",
        "dataset_version": "v1",
        "split_protocol": (
            f"ASVspoof2019 LA cm_protocols；mode={run.get('mode') or mode}；"
            f"train_size={run.get('train_size')}；dev_size={run.get('dev_size')}；eval 71237 保留不调参"
            if run else "ASVspoof2019 LA cm_protocols（run.json 缺失，详见原目录）"
        ),
        "split_hash": None,
        "model": "RawNet2",
        "pretrained_weights": "none (random init)",
        "seed": run.get("seed"),
        "sample_rate": 16000,
        "duration": duration,
        "augmentation": None,
        "batch_size": run.get("batch_size"),
        "epochs": run.get("epochs"),
        "optimizer": run.get("optimizer"),
        "lr": run.get("lr"),
        "loss": ("class-weighted BCE（class_weights=" + json.dumps(run.get("class_weights")) + "）")
                if run.get("class_weights") else None,
        "threshold": metrics.get("threshold"),
        "threshold_source": run.get("threshold_source"),
        "hardware": (f"{run.get('device')}, torch {run.get('torch')}" if run.get("torch") else None),
        "code_commit": None,
        "config_sha256": config_sha,
        "checkpoint_sha256": None,
        "metrics": metrics if run_type == "training" else {},
        "main_metric": mm,
        "status": "已完成",
        "notes": notes,
        "legacy_source": f"伪造音频检测/baseline_runs/{run_id}",
        "imported_at": "2026-12-25",
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                             encoding="utf-8", newline="\n")
    if run_type == "training":
        (out_dir / "metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2) + "\n",
                                             encoding="utf-8", newline="\n")
        if (run_dir / "metrics.csv").is_file():
            import shutil
            shutil.copyfile(run_dir / "metrics.csv", out_dir / "metrics.csv")
    return f"import ({run_type}, main={mm}, metrics={len(metrics)})"


def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:  # noqa: BLE001
            pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="重写已有 legacy manifest")
    ap.add_argument("--src", default=str(SRC))
    args = ap.parse_args(argv)
    src = Path(args.src)
    if not src.is_dir():
        print(f"[ERROR] 源目录不存在: {src}")
        return 4
    n_new = n_skip = 0
    for d in sorted(src.iterdir()):
        if not d.is_dir():
            continue
        res = build(d, force=args.force)
        if res == "skip":
            n_skip += 1
            print(f"  skip   {d.name}")
        else:
            n_new += 1
            print(f"  {res:<48} {d.name}")
    print(f"done: imported={n_new} skipped={n_skip} -> {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())