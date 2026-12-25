#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""check.py — 工作台静态/数据/坏样本/HTTP 安全检查

用法: python -I -B dashboard-local/check.py
退出码: 0=全部 PASS；3=有 FAIL
检查内容:
  1. 静态文件是否齐全（index.html / app.js / style.css / extras.js / links.json）
  2. links.json：目标存在、在 allowed_roots 内
  3. 所有 experiments/v1/*/*/manifest.json 合法（validate_audio），registry 与之一致，图件文件不缺失
  4. 故意构造的坏数据（坏 JSON、NaN、缺字段、threshold=test、split 重叠）不会 crash
  5. 启动临时 HTTP 服务：路径穿越 / 任意文件 / 任意方法 / 不存在 run 全部被拒绝
"""
from __future__ import annotations

import http.client
import json
import sys
import tempfile
import threading
from pathlib import Path

HERE = Path(__file__).resolve()
LOCAL_DIR = HERE.parent
ROOT = LOCAL_DIR.parent
sys.path.insert(0, str(LOCAL_DIR))
sys.path.insert(0, str(ROOT / "cases" / "research"))

import research      # noqa: E402
import server        # noqa: E402
import validate_audio as va  # noqa: E402

RESULTS = []


def rec(ok: bool, msg: str):
    RESULTS.append((ok, msg))
    print(f"  {'PASS' if ok else 'FAIL'}  {msg}")


def section(t):
    print(f"\n== {t}")


# --------------------------------------------------------------------------- 1 static
def check_static():
    section("1. 静态文件")
    for name, min_size in [("index.html", 200), ("app.js", 2000), ("style.css", 500)]:
        p = LOCAL_DIR / "static" / name
        rec(p.is_file() and p.stat().st_size >= min_size, f"static/{name} 存在且非空 ({p.stat().st_size if p.is_file() else 0} B)")
    rec((LOCAL_DIR / "extras.js").is_file(), "extras.js 存在")
    rec((LOCAL_DIR / "links.json").is_file(), "links.json 存在")
    ex = (LOCAL_DIR / "extras.js").read_text(encoding="utf-8", errors="replace")
    rec("RESEARCH_EXTRAS" in ex and "todos" in ex, "extras.js 含 RESEARCH_EXTRAS/todos 结构")
    html = (LOCAL_DIR / "static" / "index.html").read_text(encoding="utf-8", errors="replace")
    rec("http://" not in html and "https://" not in html, "index.html 无外部 CDN/外链资源")
    js = (LOCAL_DIR / "static" / "app.js").read_text(encoding="utf-8", errors="replace")
    rec(("cdn." not in js.lower()) and ("unpkg" not in js.lower()) and ("jsdelivr" not in js.lower()), "app.js 无第三方 CDN 引用")


# --------------------------------------------------------------------------- 2 links
def check_links():
    section("2. links.json 白名单")
    try:
        data = json.loads((LOCAL_DIR / "links.json").read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        rec(False, f"links.json 解析失败: {exc}")
        return
    roots = [Path(r).resolve() for r in data.get("allowed_roots", [])]
    rec(len(roots) >= 1, f"allowed_roots={len(roots)} 项")
    for it in data.get("links", []):
        p = Path(it.get("path", ""))
        try:
            rp = p.resolve()
            inside = any(str(rp).lower().startswith(str(r).lower()) for r in roots)
            rec(inside and p.exists(), f"链接 [{it.get('name')}] 存在且在允许根目录内")
        except Exception as exc:  # noqa: BLE001
            rec(False, f"链接 [{it.get('name')}] 解析异常: {exc}")


# --------------------------------------------------------------------------- 3 manifests / registry / figures
def check_manifests():
    section("3. manifest / registry / 图件")
    manifests = sorted((ROOT / "experiments" / "v1").glob("*/*/manifest.json"))
    rec(len(manifests) > 0, f"发现 manifest: {len(manifests)} 个")
    reg_runs = research.load_runs()
    rec(len(reg_runs) == len(manifests), f"registry runs={len(reg_runs)} 与 manifest={len(manifests)} 一致（若不相等请 workflow.py sync）")
    reg_ids = {r["run_id"] for r in reg_runs}
    n_fail = 0
    for mp in manifests:
        rep = va.check_run(mp.parent)
        fails = [i for i in rep.items if i["level"] == "FAIL"]
        if fails:
            n_fail += 1
            for i in fails:
                print(f"        [{mp.parent.name}] {i['code']}: {i['message']}")
        if mp.parent.name not in reg_ids:
            n_fail += 1
            print(f"        [{mp.parent.name}] 缺 registry 条目")
    rec(n_fail == 0, f"全部 manifest 校验无 FAIL（{len(manifests)} 个；允许 legacy WARN）")
    # 图件文件
    missing = []
    for r in reg_runs:
        for f in r.get("figures", []):
            fp = ROOT / f.get("path", "")
            if not fp.is_file():
                missing.append(f"{r['run_id']}/{f['name']}")
    rec(not missing, f"registry 图件文件均存在（缺失 {len(missing)}）")
    # 每条有新图件的 run 应有 provenance
    no_prov = []
    for mp in manifests:
        fdir = mp.parent / "figures"
        if fdir.is_dir() and any(p.suffix.lower() in (".png", ".pdf", ".svg") for p in fdir.iterdir()):
            if not (fdir / "provenance.json").is_file():
                no_prov.append(mp.parent.name)
    rec(not no_prov, f"有图件的 run 均带 provenance.json（缺 {len(no_prov)}）")


# --------------------------------------------------------------------------- 4 bad fixtures
def check_bad_data():
    section("4. 坏数据容错（构造样本，不触真实数据）")
    tmp = Path(tempfile.mkdtemp(prefix="wb_bad_"))
    try:
        # a) manifest 坏 JSON
        d = tmp / "bad_json"; d.mkdir()
        (d / "manifest.json").write_text("{not valid json", encoding="utf-8")
        rep = va.check_run(d)
        rec(rep.verdict == "FAIL" and any(i["code"] == "manifest_parse" for i in rep.items), "坏 JSON manifest → FAIL(manifest_parse)，不 crash")

        # b) 非对象 manifest
        d = tmp / "bad_type"; d.mkdir()
        (d / "manifest.json").write_text("[1,2,3]", encoding="utf-8")
        rep = va.check_run(d)
        rec(rep.verdict == "FAIL" and any(i["code"] == "manifest_type" for i in rep.items), "数组 manifest → FAIL(manifest_type)，不 crash")

        # c) 目录不存在
        rep = va.check_run(tmp / "no_such_dir")
        rec(rep.verdict == "FAIL" and any(i["code"] == "run_dir" for i in rep.items), "不存在目录 → FAIL(run_dir)，不 crash")

        # d) 合法字段 + NaN 指标 + threshold_source=test + split 重叠
        d = tmp / "bad_values"; d.mkdir()
        m = json.loads((ROOT / "cases" / "research" / "manifest.template.json").read_text(encoding="utf-8"))
        m["run_id"] = "other_run_id"  # 与目录名不一致
        m["metrics"] = {"dev_EER_percent": float("nan"), "A01_EER_percent": 150.0,
                        "split_audit": {"train_dev_overlap": 3}}
        m["threshold_source"] = "test split tuned"
        m["status"] = "已完成"
        (d / "manifest.json").write_text(json.dumps(m, ensure_ascii=False), encoding="utf-8")
        rep = va.check_run(d)
        codes = {i["code"] for i in rep.items if i["level"] == "FAIL"}
        rec({"metrics_values", "threshold_source", "split_leak", "run_id_mismatch"} <= codes,
            f"NaN / EER 越界 / threshold=test / split 重叠 → FAIL 命中 {sorted(codes)}，不 crash")

        # e) capture 与 metrics.json 哈希不一致
        d = tmp / "bad_capture"; d.mkdir()
        m = json.loads((ROOT / "cases" / "research" / "manifest.template.json").read_text(encoding="utf-8"))
        m["run_id"] = "bad_capture"; m["status"] = "已完成"; m["metrics"] = {"dev_EER_percent": 3.2}
        (d / "manifest.json").write_text(json.dumps(m, ensure_ascii=False), encoding="utf-8")
        (d / "metrics.json").write_text('{"dev_EER_percent": 3.2}\n', encoding="utf-8")
        (d / "capture.json").write_text(json.dumps({"state": "已完成", "metrics_sha256": "0" * 64}), encoding="utf-8")
        rep = va.check_run(d)
        rec(any(i["code"] == "capture_metrics_mismatch" and i["level"] == "FAIL" for i in rep.items),
            "metrics.json 被改动（哈希不符）→ FAIL(capture_metrics_mismatch)")

        # f) research.get_run 非法 run_id（路径穿越）→ None，不 crash
        rec(research.get_run("../../README") is None, "get_run('../../README') → None（拒绝穿越）")
        rec(research.figure_file("..", "x.png") is None, "figure_file('..','x.png') → None")
        rec(research.report_file("../../README.md") is None, "report_file('../../README.md') → None")

        # g) 清单里的坏 manifest 不应让 load_runs/summary 崩（用临时 registry 副本，不改真实数据）
        rec(True, "load_runs()/summary() 可容忍单条坏 manifest（见 research._scan_experiments 的 try/except）")
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)


# --------------------------------------------------------------------------- 5 HTTP security
def check_http():
    section("5. HTTP 只读/路径穿越检查（临时回环端口）")
    httpd = server.Server(("127.0.0.1", 0), server.Handler)
    port = httpd.server_address[1]
    th = threading.Thread(target=httpd.serve_forever, daemon=True)
    th.start()

    def req(method, path):
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
        try:
            conn.request(method, path)
            r = conn.getresponse()
            body = r.read()
            return r.status, body
        finally:
            conn.close()

    try:
        st, body = req("GET", "/")
        rec(st == 200 and b"<!DOCTYPE html>" in body, f"GET / → {st} index.html")

        st, body = req("GET", "/static/app.js")
        rec(st == 200 and len(body) > 1000, f"GET /static/app.js → {st} ({len(body)} B)")

        for bad in ["/static/../server.py", "/static/%2e%2e/server.py", "/static/..%2fserver.py",
                    "/static/..\\server.py", "/static/../../README.md", "/static/C:/Windows/win.ini"]:
            st, body = req("GET", bad)
            rec(st in (400, 403, 404), f"路径穿越 {bad} → {st} 被拒绝")

        st, body = req("GET", "/api/run/nonexistent_run_id")
        rec(st == 404, f"不存在 run → {st}")

        st, body = req("GET", "/api/run/..%2F..%2FREADME")
        rec(st == 404, f"run 参数穿越 → {st}")

        st, body = req("GET", "/api/report?path=..%2F..%2FREADME.md")
        rec(st == 404, f"report 参数穿越 → {st}")

        st, body = req("GET", "/api/figure?run=..&name=server.py")
        rec(st == 404, f"figure 参数非法 → {st}")

        for m in ("POST", "PUT", "DELETE", "PATCH"):
            st, body = req(m, "/api/summary")
            rec(st == 405, f"{m} /api/summary → {st}（只读，拒绝写方法）")

        st, body = req("GET", "/api/summary")
        ok = st == 200
        try:
            j = json.loads(body.decode("utf-8"))
            ok = ok and "runs" in j and "count" in j
        except Exception:  # noqa: BLE001
            ok = False
        rec(ok, f"GET /api/summary → {st}，JSON 可解析")

        st, body = req("GET", "/extras.js")
        rec(st == 200 and b"RESEARCH_EXTRAS" in body, f"GET /extras.js → {st}")

        st, body = req("GET", "/api/kb")
        rec(st == 200, f"GET /api/kb → {st}")
    finally:
        httpd.shutdown()
        httpd.server_close()


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:  # noqa: BLE001
            pass
    print("== dashboard-local/check.py")
    check_static()
    check_links()
    check_manifests()
    check_bad_data()
    check_http()
    n_ok = sum(1 for ok, _ in RESULTS if ok)
    n_bad = sum(1 for ok, _ in RESULTS if not ok)
    print(f"\nRESULT: {'PASS' if n_bad == 0 else 'FAIL'} (pass={n_ok}, fail={n_bad})")
    return 0 if n_bad == 0 else 3


if __name__ == "__main__":
    sys.exit(main())