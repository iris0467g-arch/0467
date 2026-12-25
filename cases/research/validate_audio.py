#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""validate_audio.py — 音频实验数值与协议验收（零第三方依赖）

用法:
    python cases/research/validate_audio.py <run-dir>
    python cases/research/validate_audio.py experiments/v1/rawnet2_la/<run-id>

退出码: 0=全部 PASS; 2=有 WARN 无 FAIL; 3=有 FAIL; 4=用法/路径错误

检查项见 docs/RUNS.md 第 3 节:
  - 必填字段 / run_id 一致 / status 合法
  - metrics 键、类型、有限值；EER 类指标 0..100
  - 主指标存在（run_type=training）
  - threshold_source 不得为 test/eval
  - split_audit 泄漏检查（缺省 WARN）
  - seed 数 >= 3（否则 WARN）
  - per-class 指标（缺省 WARN）
  - capture.json 与 metrics.json 的 SHA-256 一致（防止捕获后被手改）
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

REQUIRED_FIELDS = [
    "run_id", "study", "task", "hypothesis", "parent_run",
    "dataset_name", "dataset_version", "split_protocol", "split_hash",
    "model", "pretrained_weights", "seed", "sample_rate", "duration",
    "augmentation", "batch_size", "epochs", "optimizer", "lr", "loss",
    "threshold", "hardware", "code_commit", "config_sha256",
    "checkpoint_sha256", "metrics", "status", "notes",
]

VALID_STATUS = {"待启动", "进行中", "已完成", "已停止", "失败"}
LEVEL_ORDER = {"PASS": 0, "WARN": 1, "FAIL": 2}


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _is_number(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _looks_like_eer(key: str) -> bool:
    k = key.lower()
    return "eer" in k


class Report:
    def __init__(self) -> None:
        self.items: list[dict] = []

    def add(self, level: str, code: str, message: str) -> None:
        self.items.append({"level": level, "code": code, "message": message})

    @property
    def verdict(self) -> str:
        if any(i["level"] == "FAIL" for i in self.items):
            return "FAIL"
        if any(i["level"] == "WARN" for i in self.items):
            return "WARN"
        return "PASS"

    def exit_code(self) -> int:
        v = self.verdict
        return {"PASS": 0, "WARN": 2, "FAIL": 3}[v]


def _split_audit_check(rep: Report, audit) -> None:
    """split_audit 支持两种写法:
    A) {"train_dev_overlap": 0, "train_test_overlap": 0, ...}  —— 含 overlap/shared/intersect 的数值
    B) {"train": {"recordings": [...], "speakers": [...], "scenes": [...]}, "dev": {...}, "test": {...}}
    """
    if not isinstance(audit, dict):
        rep.add("FAIL", "split_audit_shape", "split_audit 不是对象")
        return
    # A) 数值型交集计数
    numeric_hits = []
    for k, v in audit.items():
        kl = str(k).lower()
        if any(tok in kl for tok in ("overlap", "shared", "intersect", "leak")):
            if _is_number(v):
                numeric_hits.append((k, v))
            elif isinstance(v, (list, dict)):
                numeric_hits.append((k, len(v)))
    if numeric_hits:
        bad = [(k, v) for k, v in numeric_hits if v and v > 0]
        if bad:
            rep.add("FAIL", "split_leak", "split_audit 报告 split 间存在重叠: " + ", ".join(f"{k}={v}" for k, v in bad))
        else:
            rep.add("PASS", "split_leak", "split_audit 交集计数全部为 0（" + ", ".join(k for k, _ in numeric_hits) + "）")
        return
    # B) 名单交集
    splits = {k: v for k, v in audit.items() if isinstance(v, dict)}
    names = list(splits)
    if len(names) < 2:
        rep.add("WARN", "split_audit_format", "split_audit 无法识别（需要交集计数或 >=2 个 split 名单）")
        return
    dims = ("recordings", "speakers", "scenes", "recording_ids", "speaker_ids", "scene_ids")
    problems = []
    checked = 0
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            a, b = splits[names[i]], splits[names[j]]
            for d in dims:
                if isinstance(a.get(d), list) and isinstance(b.get(d), list):
                    inter = set(map(str, a[d])) & set(map(str, b[d]))
                    checked += 1
                    if inter:
                        problems.append(f"{names[i]}.{d} ∩ {names[j]}.{d} = {len(inter)}")
    if checked == 0:
        rep.add("WARN", "split_audit_format", "split_audit 中未找到 recordings/speakers/scenes 名单")
    elif problems:
        rep.add("FAIL", "split_leak", "split 名单存在交集: " + "; ".join(problems))
    else:
        rep.add("PASS", "split_leak", f"split 名单两两无交集（{checked} 对维度）")


def check_run(run_dir: Path) -> Report:
    rep = Report()
    run_dir = Path(run_dir)
    if not run_dir.is_dir():
        rep.add("FAIL", "run_dir", f"run 目录不存在: {run_dir}")
        return rep

    mpath = run_dir / "manifest.json"
    if not mpath.is_file():
        rep.add("FAIL", "manifest_missing", "缺少 manifest.json")
        return rep
    try:
        manifest = load_json(mpath)
    except Exception as exc:  # noqa: BLE001
        rep.add("FAIL", "manifest_parse", f"manifest.json 解析失败: {exc}")
        return rep
    if not isinstance(manifest, dict):
        rep.add("FAIL", "manifest_type", "manifest.json 顶层不是对象")
        return rep

    # 1. 必填字段
    missing = [f for f in REQUIRED_FIELDS if f not in manifest]
    if missing:
        rep.add("FAIL", "required_fields", "manifest 缺字段: " + ", ".join(missing))
    else:
        rep.add("PASS", "required_fields", f"manifest {len(REQUIRED_FIELDS)} 个必填字段齐全")

    # 2. run_id / status
    if manifest.get("run_id") != run_dir.name:
        rep.add("FAIL", "run_id_mismatch", f"manifest.run_id={manifest.get('run_id')!r} 与目录名 {run_dir.name!r} 不一致")
    else:
        rep.add("PASS", "run_id_mismatch", "run_id 与目录名一致")
    if manifest.get("status") not in VALID_STATUS:
        rep.add("FAIL", "status", f"status={manifest.get('status')!r} 不在允许集合 {sorted(VALID_STATUS)}")
    else:
        rep.add("PASS", "status", f"status={manifest.get('status')}")

    # 3. metrics 基本校验
    metrics = manifest.get("metrics")
    if not isinstance(metrics, dict):
        rep.add("FAIL", "metrics_type", "manifest.metrics 不是对象")
        metrics = {}
    elif not metrics and manifest.get("run_type", "training") == "training":
        rep.add("WARN", "metrics_empty", "manifest.metrics 为空（尚未 capture 或为分析型 run）")
    bad_num = []
    for k, v in metrics.items():
        if _is_number(v):
            if math.isnan(v) or math.isinf(v):
                bad_num.append(f"{k}=非有限值")
            elif _looks_like_eer(k) and not (0.0 <= float(v) <= 100.0):
                bad_num.append(f"{k}={v} 超出 0..100")
        else:
            rep.add("WARN", "metrics_non_numeric", f"metrics[{k!r}] 非数值（{type(v).__name__}），已忽略")
    if bad_num:
        rep.add("FAIL", "metrics_values", "指标非法: " + "; ".join(bad_num))
    elif metrics:
        rep.add("PASS", "metrics_values", f"metrics {len(metrics)} 个键均为有限数值，EER 在 0..100")

    # 4. 主指标
    main_metric = manifest.get("main_metric")
    run_type = manifest.get("run_type", "training")
    if run_type == "training":
        if not main_metric:
            if any(_looks_like_eer(k) and _is_number(v) for k, v in metrics.items()):
                rep.add("WARN", "main_metric", "未声明 main_metric，但存在 EER 类指标")
            else:
                rep.add("FAIL", "main_metric", "未声明 main_metric 且 metrics 中无 EER 类指标")
        elif main_metric not in metrics or not _is_number(metrics.get(main_metric)):
            rep.add("FAIL", "main_metric", f"main_metric={main_metric!r} 不在 metrics 或不 numeric")
        else:
            rep.add("PASS", "main_metric", f"main_metric={main_metric}={metrics[main_metric]}")
    else:
        rep.add("PASS", "main_metric", f"run_type={run_type}，不要求 EER 主指标")

    # 5. 阈值来源
    ts = manifest.get("threshold_source")
    if isinstance(ts, str) and ts.strip():
        tl = ts.lower()
        if "test" in tl or "eval" in tl:
            rep.add("FAIL", "threshold_source", f"threshold_source={ts!r} 含 test/eval：禁止用测试集选阈值")
        else:
            rep.add("PASS", "threshold_source", f"threshold_source={ts}")
    else:
        rep.add("WARN", "threshold_source", "未记录 threshold_source（新 run 必须写 validation/dev/校准侧）")

    # 6. 泄漏检查
    audit = metrics.get("split_audit") if isinstance(metrics, dict) else None
    if audit is None:
        rep.add("WARN", "split_audit", "未提供 metrics.split_audit：未验证 recording/speaker/scene 无交集（legacy run 属预期）")
    else:
        _split_audit_check(rep, audit)

    # 7. seed 数
    seed_count = metrics.get("seed_count") if _is_number(metrics.get("seed_count")) else None
    if seed_count is None and _is_number(manifest.get("seed_count")):
        seed_count = manifest.get("seed_count")
    if seed_count is None and isinstance(manifest.get("seeds"), list):
        seed_count = len(manifest["seeds"])
    if seed_count is None and manifest.get("seed") is not None:
        seed_count = 1
    if seed_count is None or seed_count < 3:
        rep.add("WARN", "seed_count", f"seed 数={seed_count}（<3）：只能写单种子预实验，不能报 mean±std 结论")
    else:
        rep.add("PASS", "seed_count", f"seed 数={seed_count}")

    # 8. per-class
    per_class = metrics.get("per_class")
    flat_groups = [k for k in metrics if k.startswith(("A01", "A02", "A03", "A04", "A05", "A06"))]
    if (isinstance(per_class, dict) and per_class) or flat_groups:
        n = len(per_class) if isinstance(per_class, dict) and per_class else len(flat_groups)
        rep.add("PASS", "per_class", f"存在 per-class 指标（{n} 项）")
    else:
        rep.add("WARN", "per_class", "缺 per-class 指标：需按 A01–A06 分组报告")

    # 9. capture 一致性
    cpath = run_dir / "capture.json"
    if not cpath.is_file():
        rep.add("WARN", "capture_missing", "缺少 capture.json：尚未冻结现场（运行 workflow.py capture）")
    else:
        try:
            cap = load_json(cpath)
        except Exception as exc:  # noqa: BLE001
            rep.add("FAIL", "capture_parse", f"capture.json 解析失败: {exc}")
            cap = None
        if isinstance(cap, dict):
            mfile = run_dir / "metrics.json"
            if mfile.is_file() and cap.get("metrics_sha256"):
                actual = sha256_file(mfile)
                if actual != cap.get("metrics_sha256"):
                    rep.add("FAIL", "capture_metrics_mismatch", "metrics.json 的 SHA-256 与 capture.json 不一致（捕获后被修改）")
                else:
                    rep.add("PASS", "capture_metrics_mismatch", "metrics.json 与 capture.json 哈希一致")
            if cap.get("config_sha256") and manifest.get("config_sha256") and cap["config_sha256"] != manifest["config_sha256"]:
                rep.add("FAIL", "capture_config_mismatch", "capture.config_sha256 与 manifest.config_sha256 不一致")
            if cap.get("state") and manifest.get("status") and cap["state"] != manifest["status"]:
                rep.add("WARN", "capture_state", f"capture.state={cap['state']!r} 与 manifest.status={manifest['status']!r} 不一致")

    # 10. commit
    if not manifest.get("code_commit"):
        rep.add("WARN", "code_commit", "code_commit 为空（legacy run 未纳入版本管理）")
    else:
        rep.add("PASS", "code_commit", f"code_commit={manifest['code_commit']}")

    return rep


def main(argv: list[str]) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
    if len(argv) != 2 or argv[1] in ("-h", "--help"):
        print(__doc__)
        return 0 if len(argv) == 2 else 4
    run_dir = Path(argv[1])
    rep = check_run(run_dir)
    print(f"[{rep.verdict}] {run_dir}")
    for it in rep.items:
        print(f"  {it['level']:<4} {it['code']:<26} {it['message']}")
    n_pass = sum(1 for i in rep.items if i["level"] == "PASS")
    n_warn = sum(1 for i in rep.items if i["level"] == "WARN")
    n_fail = sum(1 for i in rep.items if i["level"] == "FAIL")
    print(f"SUMMARY: PASS={n_pass} WARN={n_warn} FAIL={n_fail} -> {rep.verdict}")
    return rep.exit_code()


if __name__ == "__main__":
    sys.exit(main(sys.argv))