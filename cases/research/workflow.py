#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""workflow.py — 音频实验登记 / 校验 / 捕获 / 索引（零第三方依赖）

子命令:
    python cases/research/workflow.py init <study> <run-id> [--title "..."] [--notes "..."]
    python cases/research/workflow.py inspect <run-dir>
    python cases/research/workflow.py capture <run-dir> --state 已完成|已停止|失败
    python cases/research/workflow.py validate <run-dir>
    python cases/research/workflow.py sync
    python cases/research/workflow.py list [--study rawnet2_la]

<run-dir> 可以是相对/绝对路径，也可以只写 run-id（自动在 experiments/v1/*/ 下查找）。
规则见 AGENTS.md 第 5 节与 docs/RUNS.md。
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve()
if str(HERE.parent) not in sys.path:      # 兼容 python -I：同目录模块（validate_audio 等）仍可导入
    sys.path.insert(0, str(HERE.parent))
ROOT = HERE.parents[2]          # D:\Research
EXP_ROOT = ROOT / "experiments" / "v1"
REG_ROOT = ROOT / "registry"
TEMPLATE = HERE.parent / "manifest.template.json"

STUDY_TASK = {
    "rawnet2_la": "audio_deepfake_detection",
    "sasv_la": "speaker_verification",
    "atadd_cross": "audio_deepfake_detection",
}
STATES = ("已完成", "已停止", "失败")
CHECKPOINT_EXT = {".pth", ".pt", ".ckpt", ".onnx"}
CONFIG_NAMES = ("config.json", "run.json", "config.yaml", "config.yml")
LOG_NAMES = ("log.txt", "train.log", "train_stdout.log")


# --------------------------------------------------------------------------- utils
def now_local() -> str:
    return datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S%z")


def load_json(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write_json(path: Path, obj) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    path.write_text(text, encoding="utf-8", newline="\n")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _num(s: str):
    try:
        v = float(s)
    except (TypeError, ValueError):
        return s
    if math.isnan(v) or math.isinf(v):
        return s
    return int(v) if v.is_integer() and "." not in str(s) and "e" not in str(s).lower() else v


def _git_commit() -> str | None:
    git = shutil.which("git")
    if not git:
        return None
    try:
        out = subprocess.run([git, "rev-parse", "--short", "HEAD"], cwd=str(ROOT),
                             capture_output=True, text=True, timeout=15)
        if out.returncode == 0:
            return out.stdout.strip() or None
    except Exception:  # noqa: BLE001
        pass
    return None


def resolve_run_dir(arg: str) -> Path:
    p = Path(arg)
    if p.is_dir():
        return p.resolve()
    for cand in EXP_ROOT.glob(f"*/{arg}"):
        if cand.is_dir():
            return cand.resolve()
    return p


def read_metrics_csv(path: Path) -> dict:
    with Path(path).open("r", encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        return {}
    last = rows[-1]
    out = {}
    for k, v in last.items():
        if k is None:
            continue
        k = k.strip()
        if v is None or str(v).strip() == "":
            continue
        out[k] = _num(str(v).strip())
    return out


def tail_lines(path: Path, n: int = 8) -> list[str]:
    try:
        lines = Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
    except Exception:  # noqa: BLE001
        return []
    return lines[-n:]


def find_first(run_dir: Path, names) -> Path | None:
    for n in names:
        p = run_dir / n
        if p.is_file():
            return p
    return None


# --------------------------------------------------------------------------- init
def cmd_init(args) -> int:
    study, run_id = args.study, args.run_id
    if study not in STUDY_TASK:
        print(f"[ERROR] 未知 study={study!r}，允许: {', '.join(STUDY_TASK)}")
        return 4
    if any(ch in run_id for ch in '/\\:*?"<>|') or run_id in (".", ".."):
        print(f"[ERROR] run-id 含非法字符: {run_id!r}")
        return 4
    run_dir = EXP_ROOT / study / run_id
    if run_dir.exists():
        print(f"[FAIL] run 目录已存在，拒绝复用: {run_dir}")
        print("       新实验请换一个 run-id（旧 run 永不覆盖）。")
        return 3
    run_dir.mkdir(parents=True, exist_ok=False)
    manifest = load_json(TEMPLATE)
    manifest["run_id"] = run_id
    manifest["study"] = study
    manifest["task"] = STUDY_TASK[study]
    manifest["hypothesis"] = args.title or ""
    manifest["status"] = "待启动"
    manifest["notes"] = args.notes or ""
    manifest["created_at"] = now_local()
    write_json(run_dir / "manifest.json", manifest)
    print(f"[OK] 已创建 run: {run_dir}")
    print("下一步:")
    print(f"  1) 编辑 {run_dir / 'manifest.json'} 补全 hypothesis / 数据版本 / split_protocol 等")
    print("  2) 训练，产物写进该目录（建议 config.json / metrics.csv / log.txt / *.pth）")
    print(f"  3) python cases/research/workflow.py capture {run_dir} --state 已完成")
    print(f"  4) python cases/research/workflow.py validate {run_dir}")
    return 0


# --------------------------------------------------------------------------- inspect
def cmd_inspect(args) -> int:
    run_dir = resolve_run_dir(args.run_dir)
    if not run_dir.is_dir():
        print(f"[ERROR] run 目录不存在: {args.run_dir}")
        return 4
    print(f"== inspect {run_dir}")
    mpath = run_dir / "manifest.json"
    if mpath.is_file():
        try:
            m = load_json(mpath)
            print(f"manifest: run_id={m.get('run_id')} study={m.get('study')} status={m.get('status')} "
                  f"model={m.get('model')} seed={m.get('seed')} main_metric={m.get('main_metric')}")
            print(f"hypothesis: {m.get('hypothesis')}")
            print(f"metrics keys: {sorted((m.get('metrics') or {}).keys())[:12]}")
        except Exception as exc:  # noqa: BLE001
            print(f"manifest: 解析失败 {exc}")
    else:
        print("manifest: 缺失")

    cfg = find_first(run_dir, CONFIG_NAMES)
    if cfg:
        print(f"config: {cfg.name} ({cfg.stat().st_size} B)")
        if cfg.suffix == ".json":
            try:
                c = load_json(cfg)
                keys = ["seed", "epochs", "batch_size", "optimizer", "lr", "samples", "mode", "device", "torch"]
                print("  " + ", ".join(f"{k}={c.get(k)}" for k in keys if k in c))
            except Exception as exc:  # noqa: BLE001
                print(f"  解析失败: {exc}")
    else:
        print("config: 未发现 (config.json / run.json)")

    mjson = run_dir / "metrics.json"
    mcsv = run_dir / "metrics.csv"
    if mjson.is_file():
        try:
            mm = load_json(mjson)
            print(f"metrics.json: {len(mm)} 键 -> " + ", ".join(f"{k}={v}" for k, v in list(mm.items())[:8]))
        except Exception as exc:  # noqa: BLE001
            print(f"metrics.json: 解析失败 {exc}")
    elif mcsv.is_file():
        mm = read_metrics_csv(mcsv)
        print(f"metrics.csv 末行: " + ", ".join(f"{k}={v}" for k, v in list(mm.items())[:10]))
    else:
        print("metrics: 未发现 (metrics.json / metrics.csv)")

    ck = sorted([p for p in run_dir.iterdir() if p.is_file() and p.suffix.lower() in CHECKPOINT_EXT],
                key=lambda p: p.name)
    if ck:
        print(f"checkpoints: {len(ck)} 个 -> " + ", ".join(f"{p.name} ({p.stat().st_size/1e6:.1f} MB)" for p in ck[-4:]))
    else:
        print("checkpoints: 无")

    log = find_first(run_dir, LOG_NAMES)
    if log:
        lines = log.read_text(encoding="utf-8", errors="replace").splitlines()
        print(f"log: {log.name} 共 {len(lines)} 行，末尾 {min(6, len(lines))} 行:")
        for ln in lines[-6:]:
            print("  | " + ln[:160])
    else:
        print("log: 未发现")

    others = sorted(p.name for p in run_dir.iterdir() if p.is_file())
    print(f"files ({len(others)}): " + ", ".join(others[:20]) + (" ..." if len(others) > 20 else ""))
    return 0


# --------------------------------------------------------------------------- capture
def cmd_capture(args) -> int:
    run_dir = resolve_run_dir(args.run_dir)
    if not run_dir.is_dir():
        print(f"[ERROR] run 目录不存在: {args.run_dir}")
        return 4
    mpath = run_dir / "manifest.json"
    if not mpath.is_file():
        print("[FAIL] 缺少 manifest.json，先 init 并填写")
        return 3
    manifest = load_json(mpath)
    state = args.state
    if state not in STATES:
        print(f"[ERROR] --state 只能是 {STATES}")
        return 4

    # 产物所在目录：默认 run 目录；legacy run 用 --source 指向只读的原始 run 目录
    src_dir = Path(args.source).resolve() if args.source else run_dir
    if not src_dir.is_dir():
        print(f"[FAIL] --source 目录不存在: {src_dir}")
        return 3
    src_rel = None
    try:
        src_rel = src_dir.relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        src_rel = str(src_dir)

    # 1) config 回读
    config_obj, config_path, config_sha = None, None, None
    cfg = find_first(src_dir, CONFIG_NAMES)
    if cfg is not None:
        config_path = cfg.name
        config_sha = sha256_file(cfg)
        try:
            if cfg.suffix == ".json":
                config_obj = load_json(cfg)
            else:
                config_obj = {"_raw_text": cfg.read_text(encoding="utf-8", errors="replace")[:4000]}
        except Exception as exc:  # noqa: BLE001
            config_obj = {"_parse_error": str(exc)}

    # 2) 指标冻结：metrics.json 优先，其次 metrics.csv 末行，其次 manifest.metrics
    mjson = run_dir / "metrics.json"
    mcsv = src_dir / "metrics.csv"
    if mjson.is_file():
        metrics = load_json(mjson)
        metrics_source = "metrics.json(已有)"
    elif mcsv.is_file():
        metrics = read_metrics_csv(mcsv)
        metrics_source = "metrics.csv末行"
    else:
        metrics = manifest.get("metrics") or {}
        metrics_source = "manifest.metrics"
    if not isinstance(metrics, dict):
        metrics = {}
    write_json(mjson, metrics)
    metrics_sha = sha256_file(mjson)

    # 3) 产物 SHA-256
    artifacts = []
    config_and_metrics = [p for p in [cfg, mjson, mcsv] if p is not None and p.is_file()]
    for p in config_and_metrics:
        artifacts.append({"path": p.name, "size": p.stat().st_size, "sha256": sha256_file(p)})
    ckpts = sorted([p for p in src_dir.iterdir() if p.is_file() and p.suffix.lower() in CHECKPOINT_EXT],
                   key=lambda p: p.name)
    for p in ckpts:
        artifacts.append({"path": p.name, "size": p.stat().st_size, "sha256": sha256_file(p)})
    checkpoint_sha = artifacts[-1]["sha256"] if ckpts else None
    checkpoint_name = ckpts[-1].name if ckpts else None

    # 4) 日志行数
    log = find_first(src_dir, LOG_NAMES)
    log_lines = None
    if log is not None:
        log_lines = len(log.read_text(encoding="utf-8", errors="replace").splitlines())

    commit = _git_commit()
    seed = manifest.get("seed")
    if seed is None and isinstance(config_obj, dict):
        seed = config_obj.get("seed")

    capture = {
        "run_id": manifest.get("run_id"),
        "state": state,
        "captured_at": now_local(),
        "source_dir": src_rel,
        "config_file": config_path,
        "config": config_obj,
        "config_sha256": config_sha,
        "code_commit": commit,
        "seed": seed,
        "metrics_source": metrics_source,
        "metrics": metrics,
        "metrics_sha256": metrics_sha,
        "checkpoint": checkpoint_name,
        "checkpoint_sha256": checkpoint_sha,
        "log_lines": log_lines,
        "artifacts": artifacts,
        "notes": args.notes or "",
    }
    write_json(run_dir / "capture.json", capture)

    manifest["status"] = state
    if commit:
        manifest["code_commit"] = commit
    if config_sha:
        manifest["config_sha256"] = config_sha
    if checkpoint_sha:
        manifest["checkpoint_sha256"] = checkpoint_sha
    manifest["metrics"] = metrics
    manifest["updated_at"] = now_local()
    if args.notes:
        manifest["notes"] = (manifest.get("notes") or "") + ("\n" if manifest.get("notes") else "") + args.notes
    write_json(mpath, manifest)

    print(f"[OK] capture 完成: {run_dir.name}  state={state}")
    print(f"  config: {config_path} sha256={config_sha}")
    print(f"  metrics: {metrics_source} -> {len(metrics)} 键; metrics.json sha256={metrics_sha[:16]}...")
    print(f"  checkpoint: {checkpoint_name} sha256={(checkpoint_sha or 'null')[:16]}...  artifacts={len(artifacts)}")
    print(f"  code_commit={commit} seed={seed} log_lines={log_lines}")
    print("下一步: python cases/research/workflow.py validate " + str(run_dir))
    return 0


# --------------------------------------------------------------------------- validate
def cmd_validate(args) -> int:
    from validate_audio import check_run  # 同目录模块

    run_dir = resolve_run_dir(args.run_dir)
    rep = check_run(run_dir)
    print(f"[{rep.verdict}] {run_dir}")
    for it in rep.items:
        print(f"  {it['level']:<4} {it['code']:<26} {it['message']}")
    n_pass = sum(1 for i in rep.items if i["level"] == "PASS")
    n_warn = sum(1 for i in rep.items if i["level"] == "WARN")
    n_fail = sum(1 for i in rep.items if i["level"] == "FAIL")
    print(f"SUMMARY: PASS={n_pass} WARN={n_warn} FAIL={n_fail} -> {rep.verdict}")
    return rep.exit_code()


# --------------------------------------------------------------------------- sync
def _figures_of(run_dir: Path) -> list[dict]:
    figs = []
    fig_dir = run_dir / "figures"
    if not fig_dir.is_dir():
        return figs
    for p in sorted(fig_dir.iterdir()):
        if p.is_file() and p.suffix.lower() in {".png", ".pdf", ".svg"}:
            figs.append({"name": p.name, "path": f"experiments/v1/{run_dir.parent.name}/{run_dir.name}/figures/{p.name}",
                         "kind": p.suffix.lower().lstrip(".")})
    return figs


def cmd_sync(args) -> int:
    runs = []
    figs_all = []
    for mpath in sorted(EXP_ROOT.glob("*/*/manifest.json")):
        run_dir = mpath.parent
        study = run_dir.parent.name
        try:
            m = load_json(mpath)
        except Exception as exc:  # noqa: BLE001
            print(f"[WARN] 跳过坏 manifest: {mpath} ({exc})")
            continue
        metrics = m.get("metrics") if isinstance(m.get("metrics"), dict) else {}
        main_metric = m.get("main_metric")
        main_val = metrics.get(main_metric) if isinstance(main_metric, str) else None
        if not isinstance(main_val, (int, float)) or isinstance(main_val, bool):
            main_val = None
        seed_count = metrics.get("seed_count") if isinstance(metrics.get("seed_count"), int) else None
        if seed_count is None and isinstance(m.get("seeds"), list):
            seed_count = len(m["seeds"])
        if seed_count is None and m.get("seed") is not None:
            seed_count = 1
        cap_path = run_dir / "capture.json"
        cap = {}
        if cap_path.is_file():
            try:
                cap = load_json(cap_path)
            except Exception:  # noqa: BLE001
                cap = {}
        per_class = metrics.get("per_class") if isinstance(metrics.get("per_class"), dict) else None
        if per_class is None:
            per_class = {k: v for k, v in metrics.items()
                         if k.startswith(("A01", "A02", "A03", "A04", "A05", "A06")) and isinstance(v, (int, float))}
        rec = {
            "run_id": m.get("run_id", run_dir.name),
            "study": m.get("study", study),
            "task": m.get("task"),
            "run_type": m.get("run_type", "training"),
            "hypothesis": m.get("hypothesis"),
            "status": m.get("status"),
            "parent_run": m.get("parent_run"),
            "dataset_name": m.get("dataset_name"),
            "dataset_version": m.get("dataset_version"),
            "split_protocol": m.get("split_protocol"),
            "split_hash": m.get("split_hash"),
            "model": m.get("model"),
            "seed": m.get("seed"),
            "seed_count": seed_count,
            "main_metric": main_metric,
            "main_metric_value": main_val,
            "metrics": metrics,
            "per_class": per_class,
            "threshold": m.get("threshold"),
            "threshold_source": m.get("threshold_source"),
            "config_summary": {
                "epochs": m.get("epochs"), "batch_size": m.get("batch_size"), "optimizer": m.get("optimizer"),
                "lr": m.get("lr"), "sample_rate": m.get("sample_rate"), "duration": m.get("duration"),
                "augmentation": m.get("augmentation"), "hardware": m.get("hardware"),
                "pretrained_weights": m.get("pretrained_weights"),
            },
            "code_commit": m.get("code_commit"),
            "config_sha256": m.get("config_sha256"),
            "checkpoint_sha256": m.get("checkpoint_sha256"),
            "notes": m.get("notes"),
            "updated_at": m.get("updated_at") or datetime.fromtimestamp(mpath.stat().st_mtime).astimezone().strftime("%Y-%m-%d %H:%M:%S%z"),
            "path": f"experiments/v1/{study}/{run_dir.name}",
            "has_capture": cap_path.is_file(),
            "figures": _figures_of(run_dir),
        }
        runs.append(rec)
        for f in rec["figures"]:
            figs_all.append({"run_id": rec["run_id"], **f})

    (REG_ROOT / "runs").mkdir(parents=True, exist_ok=True)
    keep = set()
    for rec in runs:
        fn = REG_ROOT / "runs" / f"{rec['run_id']}.json"
        write_json(fn, rec)
        keep.add(fn.name)
    # 清理已不存在的索引（只清 registry/runs 下由本脚本生成的 .json）
    for old in (REG_ROOT / "runs").glob("*.json"):
        if old.name not in keep:
            old.unlink()

    studies: dict[str, int] = {}
    for r in runs:
        studies[r["study"]] = studies.get(r["study"], 0) + 1
    index = {
        "generated_at": now_local(),
        "count": len(runs),
        "studies": studies,
        "runs": [r["run_id"] for r in runs],
        "figures_count": len(figs_all),
    }
    write_json(REG_ROOT / "index.json", index)
    write_json(REG_ROOT / "figures.json", {"generated_at": index["generated_at"], "figures": figs_all})
    print(f"[OK] sync 完成: {len(runs)} runs -> {REG_ROOT / 'runs'}")
    print(f"     studies: {studies}; figures: {len(figs_all)}")
    status_count: dict[str, int] = {}
    for r in runs:
        status_count[str(r["status"])] = status_count.get(str(r["status"]), 0) + 1
    print(f"     status: {status_count}")
    return 0


# --------------------------------------------------------------------------- list
def cmd_list(args) -> int:
    rows = []
    for mpath in sorted(EXP_ROOT.glob("*/*/manifest.json")):
        try:
            m = load_json(mpath)
        except Exception:  # noqa: BLE001
            continue
        if args.study and m.get("study") != args.study:
            continue
        metrics = m.get("metrics") or {}
        mm = m.get("main_metric")
        val = metrics.get(mm) if mm else None
        rows.append((mpath.parent.parent.name, mpath.parent.name, str(m.get("status")), str(mm),
                     "" if val is None else f"{val:g}", str(m.get("model"))))
    if not rows:
        print("(无 run)")
        return 0
    w = max(len(r[1]) for r in rows)
    print(f"{'study':<12} {'run_id':<{w}} {'status':<6} {'main_metric':<18} {'value':>10}  model")
    for study, rid, st, mm, val, model in rows:
        print(f"{study:<12} {rid:<{w}} {st:<6} {str(mm):<18} {val:>10}  {model}")
    print(f"共 {len(rows)} 个 run")
    return 0


# --------------------------------------------------------------------------- main
def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="workflow.py", description="音频实验登记/校验/捕获/索引 CLI")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("init", help="新建 run 目录并写入 manifest 模板")
    p.add_argument("study")
    p.add_argument("run_id")
    p.add_argument("--title", default="")
    p.add_argument("--notes", default="")
    p.set_defaults(func=cmd_init)

    p = sub.add_parser("inspect", help="只读扫描 run 目录")
    p.add_argument("run_dir")
    p.set_defaults(func=cmd_inspect)

    p = sub.add_parser("capture", help="冻结现场并写 capture.json")
    p.add_argument("run_dir")
    p.add_argument("--state", required=True, choices=STATES)
    p.add_argument("--notes", default="")
    p.add_argument("--source", default=None, help="产物所在目录（legacy run 指向只读的原始 run 目录）")
    p.set_defaults(func=cmd_capture)

    p = sub.add_parser("validate", help="校验 run（PASS/WARN/FAIL）")
    p.add_argument("run_dir")
    p.set_defaults(func=cmd_validate)

    p = sub.add_parser("sync", help="刷新 registry/ 索引")
    p.set_defaults(func=cmd_sync)

    p = sub.add_parser("list", help="列出所有 run")
    p.add_argument("--study", default=None)
    p.set_defaults(func=cmd_list)
    return ap


def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:  # noqa: BLE001
            pass
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())