#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""server.py — 本地科研工作台（只读、回环、零第三方依赖）

启动:
    python -I -B dashboard-local/server.py            # http://127.0.0.1:18762
    python -I -B dashboard-local/server.py --port 18762
    python -I -B dashboard-local/server.py --check    # 只做完整性检查后退出，不启动服务

安全边界:
    - 只监听 127.0.0.1（回环）；不支持任何写操作 / 命令执行 / 上传 / 任意文件下载；
    - 静态文件只来自 dashboard-local/static，扩展名白名单，拒绝 .. 与符号链接；
    - 图件只服务 registry 中登记过的 png/svg；报告只服务 reports 白名单目录内的 png；
    - 所有 /api/* 只读内存/磁盘上的 JSON，不接受可执行参数。
"""
from __future__ import annotations

import argparse
import errno
import json
import mimetypes
import socket
import sys
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve()
LOCAL_DIR = HERE.parent
ROOT = LOCAL_DIR.parent
STATIC_DIR = LOCAL_DIR / "static"
sys.path.insert(0, str(LOCAL_DIR))
import research  # noqa: E402

DEFAULT_PORT = 18762
STATIC_EXT = {".html", ".js", ".css", ".svg", ".png", ".ico", ".json"}
STATIC_MAX = 6 * 1024 * 1024
CTYPE = {
    ".html": "text/html; charset=utf-8", ".js": "application/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8", ".svg": "image/svg+xml", ".png": "image/png",
    ".json": "application/json; charset=utf-8", ".ico": "image/x-icon",
    ".pdf": "application/pdf", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
}


# --------------------------------------------------------------------------- check
def run_check() -> int:
    problems = []
    ok = []

    def good(msg):
        ok.append(msg)
        print(f"  PASS  {msg}")

    def bad(msg):
        problems.append(msg)
        print(f"  FAIL  {msg}")

    print("== server --check")
    for name in ("index.html", "app.js", "style.css"):
        p = STATIC_DIR / name
        if p.is_file() and p.stat().st_size > 0:
            good(f"静态文件 {name} ({p.stat().st_size} B)")
        else:
            bad(f"缺少静态文件 {name}")
    if (LOCAL_DIR / "extras.js").is_file():
        good("extras.js 存在")
    else:
        bad("缺少 extras.js")
    for name in ("links.json",):
        if (LOCAL_DIR / name).is_file():
            good(f"{name} 存在")
        else:
            bad(f"缺少 {name}")

    # links.json 校验
    try:
        lk = json.loads((LOCAL_DIR / "links.json").read_text(encoding="utf-8"))
        roots = [Path(x).resolve() for x in lk.get("allowed_roots", [str(ROOT)])]
        for it in lk.get("links", []):
            p = Path(it.get("path", ""))
            try:
                rp = p.resolve()
            except Exception as exc:  # noqa: BLE001
                bad(f"links.json 路径无法解析: {it.get('path')} ({exc})")
                continue
            inside = any(str(rp).lower().startswith(str(r).lower()) for r in roots)
            if not inside:
                bad(f"links.json 目标不在允许根目录内: {it.get('path')}")
            elif not p.exists():
                bad(f"links.json 目标不存在: {it.get('path')}")
            else:
                good(f"链接可用: {it.get('name')}")
    except Exception as exc:  # noqa: BLE001
        bad(f"links.json 解析失败: {exc}")

    # registry + runs
    try:
        idx = research._load_json(research.REG_DIR / "index.json", None)
        if not isinstance(idx, dict) or "count" not in idx:
            bad("registry/index.json 缺失或损坏（运行 workflow.py sync）")
        else:
            good(f"registry/index.json count={idx.get('count')}")
    except Exception as exc:  # noqa: BLE001
        bad(f"registry 读取失败: {exc}")

    try:
        runs = research.load_runs()
        good(f"runs 可读取: {len(runs)} 条")
        for r in runs:
            run_dir = ROOT / str(r.get("path", ""))
            mp = run_dir / "manifest.json"
            if not run_dir.is_dir() or not mp.is_file():
                bad(f"run 目录/manifest 缺失: {r.get('run_id')}")
                continue
            try:
                json.loads(mp.read_text(encoding="utf-8-sig"))
            except Exception as exc:  # noqa: BLE001
                bad(f"manifest 解析失败: {r.get('run_id')} ({exc})")
        good("全部 run manifest 可解析")
    except Exception as exc:  # noqa: BLE001
        bad(f"runs 扫描失败: {exc}")

    # summary / compare / kb 试跑，不允许抛异常
    try:
        s = research.summary()
        good(f"summary(): runs={s['count']} trend={len(s['trend'])} figures={len(s['figures'])} reports={len(s['reports'])}")
    except Exception as exc:  # noqa: BLE001
        bad(f"summary() 异常: {exc}")
    try:
        kb = research.list_kb()
        good(f"list_kb(): literature={len(kb['literature'])} params={len(kb['params'])} notes={len(kb['notes'])}")
    except Exception as exc:  # noqa: BLE001
        bad(f"list_kb() 异常: {exc}")
    try:
        first = research.load_runs()[0]["run_id"]
        c = research.compare([first])
        good(f"compare(): 1 run, warnings={len(c['warnings'])}")
    except Exception as exc:  # noqa: BLE001
        bad(f"compare() 异常: {exc}")

    # 端口占用检查（仅提示）
    try:
        with socket.socket() as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.bind(("127.0.0.1", DEFAULT_PORT))
        good(f"端口 {DEFAULT_PORT} 可用")
    except OSError:
        print(f"  WARN  端口 {DEFAULT_PORT} 当前被占用（--check 不杀进程；启动时可用 --port 换端口）")

    print(f"RESULT: {'PASS' if not problems else 'FAIL'} (pass={len(ok)}, fail={len(problems)})")
    return 0 if not problems else 3


# --------------------------------------------------------------------------- handler
class Handler(BaseHTTPRequestHandler):
    server_version = "ResearchWorkbench/0.1"
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):  # 静默常规访问日志，避免刷屏
        return

    # ---------- helpers
    def _send(self, code: int, body: bytes = b"", ctype: str = "text/plain; charset=utf-8", extra=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        if extra:
            for k, v in extra.items():
                self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            try:
                self.wfile.write(body)
            except Exception:  # noqa: BLE001
                pass

    def _json(self, obj, code: int = 200):
        body = json.dumps(obj, ensure_ascii=False, allow_nan=False).encode("utf-8")
        self._send(code, body, "application/json; charset=utf-8")

    def _not_found(self, msg="not found"):
        self._json({"error": msg}, 404)

    def _safe_static(self, rel: str) -> Path | None:
        if not rel or ".." in rel or "\\" in rel or "\x00" in rel or rel.startswith("/"):
            return None
        p = (STATIC_DIR / rel).resolve()
        try:
            p.relative_to(STATIC_DIR.resolve())
        except Exception:  # noqa: BLE001
            return None
        if p.is_symlink() or not p.is_file():
            return None
        if p.suffix.lower() not in STATIC_EXT:
            return None
        if p.stat().st_size > STATIC_MAX:
            return None
        return p

    def _serve_file(self, p: Path):
        try:
            data = p.read_bytes()
        except Exception:  # noqa: BLE001
            self._not_found()
            return
        ctype = CTYPE.get(p.suffix.lower()) or mimetypes.guess_type(p.name)[0] or "application/octet-stream"
        self._send(200, data, ctype)

    # ---------- routes
    def do_GET(self):  # noqa: N802
        try:
            parsed = urllib.parse.urlsplit(self.path)
            path = urllib.parse.unquote(parsed.path)
            qs = urllib.parse.parse_qs(parsed.query, keep_blank_values=True)

            if path in ("/", "/index.html"):
                p = STATIC_DIR / "index.html"
                return self._serve_file(p) if p.is_file() else self._not_found()
            if path == "/favicon.ico":
                return self._send(204)
            if path == "/extras.js":
                p = LOCAL_DIR / "extras.js"
                if p.is_file():
                    return self._send(200, p.read_bytes(), CTYPE[".js"])
                return self._send(200, b"window.RESEARCH_EXTRAS = {};", CTYPE[".js"])
            if path.startswith("/static/"):
                rel = path[len("/static/"):]
                p = self._safe_static(rel)
                return self._serve_file(p) if p else self._not_found()

            if path == "/api/summary":
                return self._json(research.summary())
            if path == "/api/runs":
                return self._json({"runs": research.load_runs()})
            if path.startswith("/api/run/"):
                rid = path[len("/api/run/"):].strip("/")
                run = research.get_run(rid)
                return self._json(run) if run else self._not_found(f"run not found: {rid}")
            if path == "/api/compare":
                ids = [x for x in (qs.get("ids", [""])[0]).split(",") if x]
                if not ids:
                    return self._json({"error": "ids 参数为空"}, 400)
                return self._json(research.compare(ids))
            if path == "/api/figures":
                return self._json({"figures": research.summary()["figures"], "reports": research.list_reports()})
            if path == "/api/reports":
                return self._json({"reports": research.list_reports()})
            if path == "/api/kb":
                return self._json(research.list_kb())
            if path == "/api/links":
                return self._json(research.links())
            if path == "/api/docs":
                return self._json({"docs": research.list_docs()})
            if path == "/api/figure":
                run_id = (qs.get("run", [""])[0]).strip()
                name = (qs.get("name", [""])[0]).strip()
                fp = research.figure_file(run_id, name)
                return self._serve_file(fp) if fp else self._not_found("figure not found")
            if path == "/api/report":
                rel = (qs.get("path", [""])[0]).strip()
                rp = research.report_file(rel)
                if rp and rp.suffix.lower() in {".png", ".jpg", ".jpeg", ".svg"}:
                    return self._serve_file(rp)
                return self._not_found("report not previewable")
            return self._not_found()
        except BrokenPipeError:
            pass
        except Exception as exc:  # noqa: BLE001
            try:
                self._json({"error": f"internal error: {type(exc).__name__}"}, 500)
            except Exception:  # noqa: BLE001
                pass

    def do_HEAD(self):  # noqa: N802
        self.do_GET()

    def _reject(self):
        self._json({"error": "method not allowed; workbench is read-only"}, 405)

    do_POST = _reject  # noqa: N815
    do_PUT = _reject  # noqa: N815
    do_DELETE = _reject  # noqa: N815
    do_PATCH = _reject  # noqa: N815


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:  # noqa: BLE001
            pass
    ap = argparse.ArgumentParser(description="本地科研工作台（只读、回环）")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    ap.add_argument("--check", action="store_true", help="只做完整性检查后退出")
    ap.add_argument("--open", action="store_true", help="启动后自动用默认浏览器打开")
    a = ap.parse_args(argv)

    if a.check:
        return run_check()
    if a.host not in ("127.0.0.1", "localhost", "::1"):
        print("[FAIL] 只允许监听回环地址 127.0.0.1")
        return 4
    try:
        httpd = Server((a.host, a.port), Handler)
    except OSError as exc:
        if exc.errno in (errno.EADDRINUSE, 10048):
            print(f"[FAIL] 端口 {a.port} 已被占用。不会自动结束占用进程；请改用 --port <其它端口> 或释放该端口。")
            return 3
        print(f"[FAIL] 无法启动服务: {exc}")
        return 3
    print(f"[OK] 科研工作台已启动: http://{a.host}:{a.port}  （只读 / 仅本机）")
    print("     按 Ctrl+C 停止。")
    if a.open:
        try:
            import webbrowser
            webbrowser.open(f"http://{a.host}:{a.port}")
        except Exception:  # noqa: BLE001
            pass
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n[OK] 已停止")
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())