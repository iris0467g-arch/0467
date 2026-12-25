#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check_kb.py — 校验 agent-kb 文献卡 / 参数卡 / 笔记

用法: python agent-kb/check_kb.py
退出码: 0 = 无 FAIL；3 = 有 FAIL

检查:
  1. 文献目录名符合 LIT-<姓><年份>-<主题>，不含空目录，无重复编号
  2. 每张文献卡 README.md 必填键：Title/Authors/Year/Venue/Status/URL，以及 DOI/arXiv 至少一项非空
  3. 链接格式合法（http/https），本地 Source 文件存在（若给出）
  4. Related runs 中的 run_id 必须存在于 registry/index.json（或 experiments 目录名）
  5. params.md 存在且非空；params/*.md 非空且首行是 # 标题；notes 非空
  6. 不允许占位符 <...> 或 TODO 留在成品卡里
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
KB_DIR = HERE.parent
ROOT = KB_DIR.parent

REQUIRED = ["title", "authors", "year", "venue", "status", "url"]
PLACEHOLDER = re.compile(r"<[^>\n]{1,30}>|TODO|TBD|待填")
URL_RE = re.compile(r"^https?://[^\s)\]>]+$")
LIT_NAME = re.compile(r"^LIT-[A-Za-z][A-Za-z\-]*?(19|20)\d{2}[a-z]?-[A-Za-z0-9\-]+$")

results: list[tuple[bool, str]] = []


def rec(ok: bool, msg: str):
    results.append((ok, msg))
    print(f"  {'PASS' if ok else 'FAIL'}  {msg}")


def warn(msg: str):
    print(f"  WARN  {msg}")


def parse_kv(readme: Path) -> dict[str, str]:
    out = {}
    for line in readme.read_text(encoding="utf-8", errors="replace").splitlines():
        m = re.match(r"^\s*[-*]\s*\*\*([^*]+)\*\*\s*[:：]\s*(.*)$", line)
        if m:
            out[m.group(1).strip().lower()] = m.group(2).strip()
    return out


def known_run_ids() -> set[str]:
    ids = set()
    idx = ROOT / "registry" / "index.json"
    if idx.is_file():
        try:
            data = json.loads(idx.read_text(encoding="utf-8-sig"))
            if isinstance(data, dict):
                for k in ("run_ids", "runs"):
                    v = data.get(k)
                    if isinstance(v, list):
                        for it in v:
                            if isinstance(it, str):
                                ids.add(it)
                            elif isinstance(it, dict) and it.get("run_id"):
                                ids.add(it["run_id"])
        except Exception:  # noqa: BLE001
            pass
    for mp in (ROOT / "experiments").glob("v1/*/*/manifest.json"):
        ids.add(mp.parent.name)
    return ids


def check_literature():
    print("\n== literature/")
    ldir = KB_DIR / "literature"
    if not ldir.is_dir():
        rec(False, "literature/ 目录缺失")
        return 0
    cards = [d for d in sorted(ldir.iterdir()) if d.is_dir() and not d.name.startswith("_")]
    rec(len(cards) > 0, f"文献卡数量 {len(cards)}")
    known = known_run_ids()
    seen_norm = {}
    for d in cards:
        name = d.name
        ok_name = bool(LIT_NAME.match(name))
        rec(ok_name, f"{name}: 目录名符合 LIT-<姓><年份>-<主题>")
        norm = re.sub(r"a$", "", name.lower())
        if norm in seen_norm:
            rec(False, f"{name}: 与 {seen_norm[norm]} 编号重复（同年同姓需显式 a/b 后缀）")
        else:
            seen_norm[norm] = name
        readme = d / "README.md"
        if not readme.is_file():
            rec(False, f"{name}: 缺 README.md")
            continue
        rec(readme.stat().st_size > 120, f"{name}: README.md 非空（{readme.stat().st_size} B）")
        text = readme.read_text(encoding="utf-8", errors="replace")
        kv = parse_kv(readme)
        missing = [k for k in REQUIRED if not kv.get(k)]
        rec(not missing, f"{name}: 必填键齐全（缺 {missing or '无'}）")
        doi, arxiv = kv.get("doi", ""), kv.get("arxiv", "")
        rec(bool(doi or arxiv), f"{name}: DOI/arXiv 至少一项有值")
        url = kv.get("url", "")
        rec(bool(URL_RE.match(url)), f"{name}: URL 格式合法（{url[:60]}）")
        if PLACEHOLDER.search(text) or any(PLACEHOLDER.search(v) for v in kv.values()):
            rec(False, f"{name}: 存在占位符 <...>/TODO/待填")
        else:
            rec(True, f"{name}: 无占位符")
        # Related runs 存在性
        rr = kv.get("related runs", "")
        if rr and rr not in ("无", "none", "None"):
            bad = [r.strip() for r in re.split(r"[,，;；\s]+", rr) if r.strip() and r.strip() not in known]
            rec(not bad, f"{name}: Related runs 均存在（{len(rr.split(','))} 个；不存在 {bad or '无'}）")
        else:
            rec(True, f"{name}: Related runs 为无")
        # Source
        src = kv.get("source", "")
        if src:
            sp = ROOT / src.strip().split(" 文献")[0].strip()
            if sp.suffix == ".md":
                rec(sp.is_file(), f"{name}: Source 文件存在（{src[:48]}）")
            else:
                warn(f"{name}: Source 非 .md 路径，跳过存在性检查: {src[:48]}")
        # params.md
        pm = d / "params.md"
        rec(pm.is_file() and pm.stat().st_size > 80, f"{name}: params.md 存在且非空")
        # 链接格式（全卡）
        bad_links = []
        for u in re.findall(r"https?://[^\s)\]>\"'`]+", text):
            u2 = u.rstrip(".,;，。；")
            if not URL_RE.match(u2):
                bad_links.append(u2)
        rec(not bad_links, f"{name}: 文本内链接格式合法（坏链接 {bad_links or '无'}）")
    return len(cards)


def check_md_dir(sub: str, label: str, min_count: int = 1):
    print(f"\n== {sub}/")
    d = KB_DIR / sub
    if not d.is_dir():
        rec(False, f"{sub}/ 目录缺失")
        return 0
    empty = [p.name for p in d.iterdir() if p.is_dir() and not any(p.iterdir())]
    rec(not empty, f"{sub}/ 无空目录（{empty or '无'}）")
    files = sorted(d.glob("*.md"))
    rec(len(files) >= min_count, f"{label}数量 {len(files)}（要求 ≥ {min_count}）")
    for p in files:
        t = p.read_text(encoding="utf-8", errors="replace")
        first = next((ln.strip() for ln in t.splitlines() if ln.strip()), "")
        rec(first.startswith("# "), f"{sub}/{p.name}: 首行是 # 标题（{first[:36]}）")
        rec(len(t) > 120, f"{sub}/{p.name}: 内容非空（{len(t)} 字符）")
        if PLACEHOLDER.search(t):
            rec(False, f"{sub}/{p.name}: 含占位符 <...>/TODO/待填")
        for u in re.findall(r"https?://[^\s)\]>\"'`]+", t):
            if not URL_RE.match(u.rstrip(".,;，。；")):
                rec(False, f"{sub}/{p.name}: 坏链接 {u[:60]}")
    return len(files)


def check_empty_dirs():
    print("\n== 空目录")
    empties = []
    for p in KB_DIR.rglob("*"):
        if p.is_dir() and not p.name.startswith("_") and not any(p.iterdir()):
            empties.append(str(p.relative_to(KB_DIR)))
    rec(not empties, f"agent-kb 内无空目录（{empties or '无'}）")


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:  # noqa: BLE001
            pass
    print("== agent-kb/check_kb.py")
    n_lit = check_literature()
    n_params = check_md_dir("params", "参数卡", 1)
    n_notes = check_md_dir("notes", "笔记", 1)
    check_empty_dirs()
    ok = sum(1 for r in results if r[0])
    bad = sum(1 for r in results if not r[0])
    print(f"\n摘要: 文献卡 {n_lit} 张（来源文件 38 条，余 {38 - n_lit} 条待补）；参数卡 {n_params}；笔记 {n_notes}")
    print(f"RESULT: {'PASS' if bad == 0 else 'FAIL'} (pass={ok}, fail={bad})")
    if n_lit < 38:
        print(f"WARN: 文献卡未覆盖来源文件全部 38 条（已建 {n_lit}，余 {38 - n_lit}）。")
    return 0 if bad == 0 else 3


if __name__ == "__main__":
    sys.exit(main())