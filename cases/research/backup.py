#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""backup.py — 只读备份校验 / SHA-256 清单 / git bundle

用法:
    python cases/research/backup.py --check        # 只读核对关键目录是否在位
    python cases/research/backup.py --manifest     # 生成 SHA-256 清单（exports/ 下，不进 Git）
    python cases/research/backup.py --bundle       # git bundle 全历史备份（D:\\Research_Backups）

说明:
  - 不移动、不删除、不修改原始资料；
  - --manifest 默认只扫「轻量关键目录 + 主对照 run 小文件」，权重/数据集只记路径与大小，不算哈希；
  - --bundle 只读仓库历史，输出到仓库外目录。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BACKUP_DIR = ROOT.parent / "Research_Backups"
EXPORT_DIR = ROOT / "exports"

KEY_PATHS = [
    ("docs", "文档体系"),
    ("cases/research/workflow.py", "工作流 CLI"),
    ("dashboard-local/server.py", "工作台后端"),
    ("agent-kb/notes/00_研究首页.md", "知识库首页"),
    ("experiments/v1/rawnet2_la", "实验登记"),
    ("registry/index.json", "registry 索引"),
    ("伪造音频检测/baseline_runs", "原始实验现场（本机只读）"),
    ("伪造音频检测", "音频检测主目录"),
    ("speaker_verification/asv05", "说话人核验"),
    ("audio_deepfake_docs", "研究笔记（本机）"),
    ("rawnet2-antispoofing-main", "RawNet2 官方代码"),
]

DATA_PATHS = [
    r"D:\RawNetData\LA",
    r"E:\ResearchData\AT-ADD",
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def cmd_check() -> int:
    print(f"repo: {ROOT}")
    ok = True
    for rel, desc in KEY_PATHS:
        p = ROOT / rel
        if p.exists():
            print(f"  [OK]   {rel:<42} {desc}")
        else:
            ok = False
            print(f"  [MISS] {rel:<42} {desc}")
    print("外部数据（只读，不在仓库内）:")
    for p in DATA_PATHS:
        ex = Path(p).exists()
        print(f"  [{'OK' if ex else 'MISS'}]   {p}" + ("" if ex else "（换机器/未挂载时属正常）"))
    # 主对照 run 的 capture 是否齐全
    for r in ["full_20261218_192605_171039", "holdout_A06_20261218_213743_969255",
              "control_6_20261219_142706_542896", "full_20261218_190432_494285"]:
        c = ROOT / "experiments" / "v1" / "rawnet2_la" / r / "capture.json"
        print(f"  [{'OK' if c.is_file() else 'MISS'}]   capture: {r}")
        ok = ok and c.is_file()
    print("RESULT:", "PASS" if ok else "FAIL")
    return 0 if ok else 2


def _iter_files(base: Path):
    for p in sorted(base.rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts and ".git" not in p.parts:
            yield p


def cmd_manifest() -> int:
    EXPORT_DIR.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out = EXPORT_DIR / f"backup_manifest_{stamp}.txt"
    lines = [f"# backup manifest  {datetime.now().astimezone().isoformat(timespec='seconds')}",
             f"# repo: {ROOT}", "# sha256  size  path"]
    # 1) 仓库内轻量关键文件（完整哈希）
    for rel in ["docs", "cases/research", "dashboard-local", "agent-kb", "experiments", "registry",
                "README.md", "AGENTS.md", ".gitignore"]:
        base = ROOT / rel
        if base.is_file():
            lines.append(f"{sha256_file(base)}  {base.stat().st_size}  {rel}")
        elif base.is_dir():
            for p in _iter_files(base) or []:
                if p.stat().st_size > 5 * 1024 * 1024:
                    continue
                lines.append(f"{sha256_file(p)}  {p.stat().st_size}  {p.relative_to(ROOT).as_posix()}")
    # 2) 本机关键原始目录：只记路径+大小（不算哈希，避免读几十 GB）
    for rel in ["伪造音频检测/baseline_runs", "speaker_verification/asv05", "audio_deepfake_docs"]:
        base = ROOT / rel
        if base.is_dir():
            n = 0
            total = 0
            for p in base.rglob("*"):
                if p.is_file():
                    n += 1
                    total += p.stat().st_size
            lines.append(f"# LOCAL-ONLY  {rel}  files={n}  bytes={total}")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"[OK] manifest -> {out}  ({len(lines)} 行)")
    return 0


def cmd_bundle() -> int:
    git = shutil.which("git")
    if not git:
        print("[FAIL] 未找到 git")
        return 4
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out = BACKUP_DIR / f"research_repo_{stamp}.bundle"
    p = subprocess.run([git, "-C", str(ROOT), "bundle", "create", str(out), "--all"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        print(f"[FAIL] git bundle: {p.stderr.strip()}")
        return 3
    print(f"[OK] bundle -> {out}  ({out.stat().st_size/1e6:.2f} MB)")
    return 0


def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:  # noqa: BLE001
            pass
    ap = argparse.ArgumentParser(description="备份校验与清单")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--check", action="store_true")
    g.add_argument("--manifest", action="store_true")
    g.add_argument("--bundle", action="store_true")
    a = ap.parse_args(argv)
    if a.check:
        return cmd_check()
    if a.manifest:
        return cmd_manifest()
    return cmd_bundle()


if __name__ == "__main__":
    sys.exit(main())