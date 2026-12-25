#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""research.py — 工作台数据层（只读、零第三方依赖）

只扫描本仓库内已登记的轻量数据:
  registry/runs/*.json        运行索引（workflow.py sync 生成）
  experiments/v1/*/*/manifest.json | metrics.json | capture.json | metrics.csv | figures/*
  agent-kb/literature/*/README.md
  伪造音频检测/reports/**      轻量报告
  dashboard-local/links.json  本机链接白名单
不访问网络、不写任何文件、不执行外部命令。
"""
from __future__ import annotations

import csv
import json
import re
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve()
LOCAL_DIR = HERE.parent                 # dashboard-local
ROOT = LOCAL_DIR.parent                 # D:\Research
REG_DIR = ROOT / "registry"
EXP_DIR = ROOT / "experiments" / "v1"
KB_DIR = ROOT / "agent-kb"
DOCS_DIR = ROOT / "docs"
LINKS_FILE = LOCAL_DIR / "links.json"
REPORT_DIRS = [ROOT / "伪造音频检测" / "reports"]
REPORT_EXT = {".png", ".jpg", ".jpeg", ".pdf", ".docx", ".svg"}


# --------------------------------------------------------------------------- basics
def _load_json(path: Path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except Exception:  # noqa: BLE001
        return default


def _rel(path: Path) -> str:
    try:
        return Path(path).resolve().relative_to(ROOT.resolve()).as_posix()
    except Exception:  # noqa: BLE001
        return str(path)


def _read_csv(path: Path, limit: int = 500) -> list[dict]:
    try:
        with Path(path).open("r", encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.DictReader(fh))
        return rows[:limit]
    except Exception:  # noqa: BLE001
        return []


# --------------------------------------------------------------------------- runs
def _scan_experiments() -> list[dict]:
    """registry 缺失时的兜底：直接扫描 experiments/v1 生成最小记录。"""
    out = []
    for mpath in sorted(EXP_DIR.glob("*/*/manifest.json")):
        m = _load_json(mpath, {})
        if not isinstance(m, dict):
            continue
        run_dir = mpath.parent
        metrics = m.get("metrics") if isinstance(m.get("metrics"), dict) else {}
        mm = m.get("main_metric")
        val = metrics.get(mm) if isinstance(mm, str) else None
        out.append({
            "run_id": m.get("run_id", run_dir.name),
            "study": m.get("study", run_dir.parent.name),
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
            "seed_count": 1 if m.get("seed") is not None else None,
            "main_metric": mm,
            "main_metric_value": val if isinstance(val, (int, float)) and not isinstance(val, bool) else None,
            "metrics": metrics,
            "per_class": {},
            "threshold": m.get("threshold"),
            "threshold_source": m.get("threshold_source"),
            "config_summary": {},
            "code_commit": m.get("code_commit"),
            "notes": m.get("notes"),
            "updated_at": m.get("updated_at") or "",
            "path": _rel(run_dir),
            "has_capture": (run_dir / "capture.json").is_file(),
            "figures": [],
        })
    return out


def load_runs() -> list[dict]:
    runs_dir = REG_DIR / "runs"
    runs = []
    if runs_dir.is_dir():
        for p in sorted(runs_dir.glob("*.json")):
            r = _load_json(p)
            if isinstance(r, dict) and r.get("run_id"):
                runs.append(r)
    if not runs:
        runs = _scan_experiments()
    runs.sort(key=lambda r: (str(r.get("study") or ""), str(r.get("run_id") or "")), reverse=False)
    return runs


def get_run(run_id: str) -> dict | None:
    # 防路径穿越：run_id 只允许字母数字下划线连字符
    if not re.fullmatch(r"[A-Za-z0-9_.\-]{1,120}", run_id or ""):
        return None
    rec = None
    for r in load_runs():
        if r.get("run_id") == run_id:
            rec = dict(r)
            break
    if rec is None:
        return None
    run_dir = ROOT / rec.get("path", "")
    if not run_dir.is_dir():
        return None
    manifest = _load_json(run_dir / "manifest.json", {})
    capture = _load_json(run_dir / "capture.json", None)
    metrics = _load_json(run_dir / "metrics.json", None)
    provenance = None
    pv = run_dir / "figures" / "provenance.json"
    if pv.is_file():
        provenance = _load_json(pv)
    rec.update({
        "manifest": manifest if isinstance(manifest, dict) else {},
        "capture": capture if isinstance(capture, dict) else None,
        "metrics_json": metrics if isinstance(metrics, dict) else None,
        "metrics_csv": _read_csv(run_dir / "metrics.csv"),
        "provenance": provenance if isinstance(provenance, dict) else None,
        "figures": _figures_for_run(run_id, run_dir),
    })
    return rec


def _figures_for_run(run_id: str, run_dir: Path) -> list[dict]:
    figs = []
    fdir = run_dir / "figures"
    if not fdir.is_dir():
        return figs
    for p in sorted(fdir.iterdir()):
        if p.is_file() and p.suffix.lower() in {".png", ".pdf", ".svg"}:
            figs.append({
                "name": p.name,
                "kind": p.suffix.lower().lstrip("."),
                "path": f"experiments/v1/{run_dir.parent.name}/{run_dir.name}/figures/{p.name}",
                "size": p.stat().st_size,
                "preview": p.suffix.lower() in {".png", ".svg"},
            })
    return figs


def figure_file(run_id: str, name: str) -> Path | None:
    """只允许 registry 中登记过的图件名。"""
    if not re.fullmatch(r"[A-Za-z0-9_.\-]{1,120}", name or ""):
        return None
    run = get_run(run_id)
    if run is None:
        return None
    for f in run.get("figures", []):
        if f["name"] == name and f.get("preview"):
            p = ROOT / f["path"]
            try:
                p.resolve().relative_to(ROOT.resolve())
            except Exception:  # noqa: BLE001
                return None
            if p.is_file():
                return p
    return None


# --------------------------------------------------------------------------- summary
def summary() -> dict:
    runs = load_runs()
    status_count: dict[str, int] = {}
    studies: dict[str, dict] = {}
    for r in runs:
        st = str(r.get("status") or "未知")
        status_count[st] = status_count.get(st, 0) + 1
        s = str(r.get("study") or "unknown")
        d = studies.setdefault(s, {"total": 0, "done": 0, "by_status": {}})
        d["total"] += 1
        d["by_status"][st] = d["by_status"].get(st, 0) + 1
        if st == "已完成":
            d["done"] += 1
    # 主指标趋势：只取 training 且有主指标值的 run，按 run_id 中的日期排序
    trend = []
    for r in runs:
        v = r.get("main_metric_value")
        if isinstance(v, (int, float)) and not isinstance(v, bool) and r.get("run_type", "training") == "training":
            rid = str(r.get("run_id") or "")
            m = re.search(r"(20\d{6})", rid)
            date = m.group(1) if m else ""
            trend.append({"run_id": rid, "study": r.get("study"), "metric": r.get("main_metric"),
                          "value": v, "date": date, "status": r.get("status"),
                          "label": rid.split("_")[0]})
    trend.sort(key=lambda x: (x["date"], x["run_id"]))
    idx = _load_json(REG_DIR / "index.json", {}) or {}
    all_figs = []
    for r in runs:
        for f in r.get("figures", []):
            all_figs.append({"run_id": r["run_id"], **f})
    return {
        "generated_at": idx.get("generated_at") or datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S%z"),
        "count": len(runs),
        "status_count": status_count,
        "studies": studies,
        "runs": runs,
        "trend": trend,
        "figures": all_figs,
        "docs": list_docs(),
        "reports": list_reports(),
    }


def compare(ids: list[str]) -> dict:
    runs = []
    missing = []
    for rid in ids[:8]:
        r = get_run(rid)
        if r is None:
            missing.append(rid)
        else:
            runs.append(r)
    # split 对齐检查：split_hash 任一不同、或 split_protocol 文本不同 → 警告
    warnings = []
    if len(runs) > 1:
        protocols = {str(r.get("split_protocol") or "") for r in runs}
        hashes = {str(r.get("split_hash") or "") for r in runs}
        if len(protocols) > 1:
            warnings.append("所选 run 的 split_protocol 不完全相同：不同数据划分/口径之间不可直接比较。")
        if len(hashes) > 1:
            warnings.append("所选 run 的 split_hash 不一致（含 null）：无法确认 test/validation 为同一划分，禁止据此排名。")
    keys = []
    for r in runs:
        for k in (r.get("metrics") or {}).keys():
            if k not in keys and k != "split_audit":
                keys.append(k)
    rows = []
    for k in keys:
        row = {"metric": k, "values": []}
        for r in runs:
            v = (r.get("metrics") or {}).get(k)
            row["values"].append(v if isinstance(v, (int, float)) and not isinstance(v, bool) else None)
        rows.append(row)
    return {
        "ids": [r["run_id"] for r in runs],
        "missing": missing,
        "warnings": warnings,
        "same_split": len(warnings) == 0,
        "columns": [{
            "run_id": r["run_id"], "study": r.get("study"), "model": r.get("model"),
            "dataset": r.get("dataset_name"), "split_protocol": r.get("split_protocol"),
            "split_hash": r.get("split_hash"), "seed": r.get("seed"), "seed_count": r.get("seed_count"),
            "status": r.get("status"), "main_metric": r.get("main_metric"),
            "main_metric_value": r.get("main_metric_value"), "path": r.get("path"),
        } for r in runs],
        "rows": rows,
    }


# --------------------------------------------------------------------------- docs / reports / kb
def list_docs() -> list[dict]:
    out = []
    if DOCS_DIR.is_dir():
        for p in sorted(DOCS_DIR.glob("*.md")):
            out.append({"name": p.name, "title": _md_title(p), "size": p.stat().st_size, "path": _rel(p)})
    return out


def _md_title(path: Path) -> str:
    try:
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            s = line.strip()
            if s.startswith("#"):
                return s.lstrip("#").strip()
            if s:
                return s[:80]
    except Exception:  # noqa: BLE001
        pass
    return path.stem


def list_reports() -> list[dict]:
    out = []
    for base in REPORT_DIRS:
        if not base.is_dir():
            continue
        for p in sorted(base.rglob("*")):
            if p.is_file() and p.suffix.lower() in REPORT_EXT and p.stat().st_size <= 8 * 1024 * 1024:
                out.append({
                    "name": p.name,
                    "kind": p.suffix.lower().lstrip("."),
                    "size": p.stat().st_size,
                    "path": _rel(p),
                    "preview": p.suffix.lower() == ".png",
                    "dir": _rel(p.parent),
                })
    return out


def report_file(rel_path: str) -> Path | None:
    """只允许 REPORT_DIRS 下、且扩展名在白名单内的已存在文件。"""
    if not rel_path or ".." in rel_path or rel_path.startswith(("/", "\\")):
        return None
    try:
        p = (ROOT / rel_path).resolve()
    except Exception:  # noqa: BLE001
        return None
    for base in REPORT_DIRS:
        try:
            p.relative_to(base.resolve())
        except Exception:  # noqa: BLE001
            continue
        if p.is_file() and p.suffix.lower() in REPORT_EXT and not p.is_symlink():
            return p
    return None


def list_kb() -> dict:
    lit = []
    ldir = KB_DIR / "literature"
    if ldir.is_dir():
        for d in sorted(ldir.iterdir()):
            if not d.is_dir() or d.name.startswith("_"):
                continue
            meta = {"id": d.name, "title": d.name, "doi": "", "arxiv": "", "authors": "", "venue": "",
                    "year": "", "status": "", "related_runs": "", "file": False, "params": False}
            readme = d / "README.md"
            if readme.is_file():
                meta["file"] = True
                for line in readme.read_text(encoding="utf-8", errors="replace").splitlines():
                    m = re.match(r"^\s*[-*]?\s*\*\*?([A-Za-z_\u4e00-\u9fff ]+?)\*\*?\s*[:：]\s*(.+)$", line)
                    if not m:
                        continue
                    k = m.group(1).strip().lower()
                    v = m.group(2).strip()
                    if k in ("title", "标题"):
                        meta["title"] = v
                    elif k == "doi":
                        meta["doi"] = v
                    elif k in ("arxiv", "arxiv id"):
                        meta["arxiv"] = v
                    elif k in ("authors", "作者"):
                        meta["authors"] = v
                    elif k in ("venue", "会议/期刊"):
                        meta["venue"] = v
                    elif k in ("year", "年份"):
                        meta["year"] = v
                    elif k in ("status", "状态"):
                        meta["status"] = v
                    elif k in ("related_runs", "关联 run"):
                        meta["related_runs"] = v
            meta["params"] = (d / "params.md").is_file()
            lit.append(meta)
    params = []
    pdir = KB_DIR / "params"
    if pdir.is_dir():
        for p in sorted(pdir.glob("*.md")):
            params.append({"name": p.name, "title": _md_title(p), "size": p.stat().st_size})
    notes = []
    ndir = KB_DIR / "notes"
    if ndir.is_dir():
        for p in sorted(ndir.glob("*.md")):
            notes.append({"name": p.name, "title": _md_title(p)})
    return {"literature": lit, "params": params, "notes": notes}


def links() -> dict:
    data = _load_json(LINKS_FILE, {"allowed_roots": [str(ROOT)], "links": []}) or {}
    out = []
    for item in data.get("links", []):
        p = Path(item.get("path", ""))
        out.append({**item, "exists": p.exists()})
    return {"allowed_roots": data.get("allowed_roots", [str(ROOT)]), "links": out, "note": data.get("note", "")}


if __name__ == "__main__":
    s = summary()
    print(f"runs={s['count']} status={s['status_count']} figures={len(s['figures'])} reports={len(s['reports'])}")
    for r in s["runs"][:5]:
        print(r["run_id"], r["status"], r["main_metric"], r["main_metric_value"])