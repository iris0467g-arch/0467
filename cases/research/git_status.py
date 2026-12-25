#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""git_status.py — 仓库状态核对与入库安全检查

用法: python cases/research/git_status.py
输出:
  - 当前分支、与 origin 的领先/落后、未提交文件、最近 3 条提交
  - 已入库文件中是否有禁止入库的扩展名（权重/数据/压缩包）或 >20 MB 的文件
退出码: 0=正常；2=有警告（大文件/未跟踪隐私目录）；4=git 不可用
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FORBIDDEN_EXT = {".pth", ".pt", ".ckpt", ".onnx", ".npz", ".npy", ".wav", ".flac", ".mp3", ".mp4",
                 ".rar", ".zip", ".7z", ".exe", ".dll", ".bin", ".h5"}
BIG = 20 * 1024 * 1024


def git(*args: str, timeout: int = 30):
    exe = shutil.which("git") or "git"
    p = subprocess.run([exe, "-C", str(ROOT), *args], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=timeout)
    return p.returncode, p.stdout.strip(), p.stderr.strip()


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:  # noqa: BLE001
            pass
    if not shutil.which("git"):
        print("[FAIL] 未找到 git（检查 PATH）")
        return 4
    rc, out, err = git("status", "--short", "--branch")
    if rc != 0:
        print(f"[FAIL] git status: {err}")
        return 4
    lines = out.splitlines()
    print(f"repo: {ROOT}")
    print(f"branch: {lines[0] if lines else '?'}")
    others = [l for l in lines[1:] if l.strip()]
    print(f"uncommitted: {len(others)}")
    for l in others[:30]:
        print("  " + l)
    if len(others) > 30:
        print(f"  ... (+{len(others)-30})")

    rc, out, _ = git("log", "--oneline", "-3")
    print("recent commits:")
    for l in out.splitlines():
        print("  " + l)

    rc, out, _ = git("ls-files")
    files = [f for f in out.splitlines() if f]
    bad_ext, bad_big = [], []
    for f in files:
        p = ROOT / f
        if p.suffix.lower() in FORBIDDEN_EXT:
            bad_ext.append(f)
        if p.is_file() and p.stat().st_size > BIG:
            bad_big.append((f, p.stat().st_size))
    print(f"tracked files: {len(files)}")
    verdict = 0
    if bad_ext:
        verdict = 2
        print(f"[WARN] 已入库文件含禁止扩展名 ({len(bad_ext)}):")
        for f in bad_ext[:15]:
            print("  " + f)
    if bad_big:
        verdict = 2
        print(f"[WARN] 已入库文件 >20MB ({len(bad_big)}):")
        for f, s in bad_big[:15]:
            print(f"  {f}  {s/1e6:.1f} MB")
    if verdict == 0:
        print("[PASS] 入库检查：无禁止扩展名、无 >20MB 文件")
    return verdict


if __name__ == "__main__":
    sys.exit(main())