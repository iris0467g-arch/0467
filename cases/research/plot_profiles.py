#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""plot_profiles.py — 从 run 的真实 metrics 生成图件 + provenance.json

用法:
    python cases/research/plot_profiles.py <run-dir>

输入（只读，按优先级）:
    <run-dir>/metrics.csv  逐轮指标（需含 epoch 列）
    <run-dir>/metrics.json 指标对象（per_class 或 A0x_EER_percent 扁平键）
输出:
    <run-dir>/figures/epoch_eer.png|.pdf   逐轮 EER 曲线（有 metrics.csv 时）
    <run-dir>/figures/per_class_eer.png|.pdf 分组 EER 柱状图（有分组指标时）
    <run-dir>/figures/provenance.json      数据来源、脚本 SHA-256、输出清单

零第三方依赖：PNG/PDF 用 Pillow（可选依赖，缺失时退回 SVG）。纯标准库可跑、不联网。
"""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont  # type: ignore
    HAS_PIL = True
except Exception:  # noqa: BLE001
    HAS_PIL = False

W, H = 960, 560
MARGIN = dict(left=80, right=40, top=56, bottom=64)
# 色盲友好（Okabe-Ito）
PALETTE = ["#0072B2", "#D55E00", "#009E73", "#CC79A7", "#E69F00", "#56B4E9", "#F0E442", "#000000"]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_csv_rows(path: Path):
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def _font(size: int):
    for name in ("arial.ttf", "DejaVuSans.ttf", "segoeui.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except Exception:  # noqa: BLE001
            continue
    return ImageFont.load_default()


def _text(draw, xy, s, font, fill="#222222", anchor="la"):
    draw.text(xy, str(s), font=font, fill=fill, anchor=anchor)


def _new_canvas(title: str, subtitle: str):
    img = Image.new("RGB", (W, H), "#ffffff")
    d = ImageDraw.Draw(img)
    f_title, f_sub, f_small = _font(20), _font(12), _font(11)
    _text(d, (MARGIN["left"], 14), title, f_title, "#111111")
    _text(d, (MARGIN["left"], 38), subtitle, f_sub, "#555555")
    return img, d, f_small


def _axes(d, f_small, xmin, xmax, ymin, ymax, xticks, yticks, xlabel, ylabel, title=""):
    L, R, T, B = MARGIN["left"], W - MARGIN["right"], MARGIN["top"], H - MARGIN["bottom"]
    d.rectangle([L, T, R, B], outline="#333333", width=1)

    def sx(x):
        return L + (x - xmin) / (xmax - xmin or 1) * (R - L)

    def sy(y):
        return B - (y - ymin) / (ymax - ymin or 1) * (B - T)

    for yt in yticks:
        y = sy(yt)
        d.line([L, y, R, y], fill="#e6e6e6", width=1)
        _text(d, (L - 8, y), f"{yt:.2f}".rstrip("0").rstrip(".") if isinstance(yt, float) else str(yt), f_small, "#444444", anchor="rm")
    for xt in xticks:
        x = sx(xt)
        d.line([x, T, x, B], fill="#f2f2f2", width=1)
        _text(d, (x, B + 6), str(xt), f_small, "#444444", anchor="ma")
    _text(d, ((L + R) / 2, B + 30), xlabel, f_small, "#333333", anchor="ma")
    # 纵向 y 轴标题（画在左侧）
    _text(d, (14, (T + B) / 2), ylabel, f_small, "#333333", anchor="lm")
    return sx, sy


def _nice_range(vals, pad_ratio=0.08):
    lo, hi = min(vals), max(vals)
    if hi == lo:
        hi = lo + 1.0
    span = hi - lo
    return max(0.0, lo - span * pad_ratio) if lo >= 0 else lo - span * pad_ratio, hi + span * pad_ratio


def _ticks(lo, hi, n=5):
    return [lo + (hi - lo) * i / n for i in range(n + 1)]


def line_chart(path_png: Path, title: str, subtitle: str, series: list[dict], xlabel: str, ylabel: str):
    """series: [{"name": str, "x": [float], "y": [float]}]"""
    img, d, f_small = _new_canvas(title, subtitle)
    xs = [v for s in series for v in s["x"]]
    ys = [v for s in series for v in s["y"]]
    xmin, xmax = min(xs), max(xs)
    if xmax == xmin:
        xmax = xmin + 1
    ymin, ymax = _nice_range(ys)
    xticks = sorted(set(xs))
    yticks = _ticks(ymin, ymax)
    sx, sy = _axes(d, f_small, xmin, xmax, ymin, ymax, xticks, yticks, xlabel, ylabel)
    for i, s in enumerate(series):
        color = PALETTE[i % len(PALETTE)]
        pts = [(sx(x), sy(y)) for x, y in zip(s["x"], s["y"])]
        if len(pts) > 1:
            d.line(pts, fill=color, width=2)
        for (px, py), (xv, yv) in zip(pts, zip(s["x"], s["y"])):
            d.ellipse([px - 4, py - 4, px + 4, py + 4], fill=color)
            if len(pts) <= 6:
                _text(d, (px + 6, py - 16), f"{yv:.2f}", f_small, color)
        # 图例
        lx = MARGIN["left"] + 12 + (i % 3) * 230
        ly = 62 + (i // 3) * 18
        d.line([lx, ly, lx + 22, ly], fill=color, width=3)
        _text(d, (lx + 28, ly), s["name"], f_small, "#333333", anchor="lm")
    img.save(path_png, format="PNG")
    img.save(path_png.with_suffix(".pdf"), format="PDF", resolution=100.0)


def bar_chart(path_png: Path, title: str, subtitle: str, items: list[tuple], ylabel: str):
    """items: [(label, value)]"""
    img, d, f_small = _new_canvas(title, subtitle)
    labels = [str(k) for k, _ in items]
    vals = [float(v) for _, v in items]
    ymax, ymin = _nice_range(vals + [0.0])
    ymin = min(0.0, ymin)
    yticks = _ticks(ymin, ymax)
    n = len(vals)
    L, R, T, B = MARGIN["left"], W - MARGIN["right"], MARGIN["top"], H - MARGIN["bottom"]

    def sy(y):
        return B - (y - ymin) / (ymax - ymin or 1) * (B - T)

    _axes(d, f_small, 0, n, ymin, ymax, [], yticks, "", ylabel)
    slot = (R - L) / n
    bw = slot * 0.56
    for i, (lab, v) in enumerate(zip(labels, vals)):
        cx = L + slot * (i + 0.5)
        color = PALETTE[i % len(PALETTE)]
        d.rectangle([cx - bw / 2, sy(v), cx + bw / 2, sy(0)], fill=color)
        _text(d, (cx, B + 8), lab, f_small, "#333333", anchor="ma")
        _text(d, (cx, sy(v) - 6), f"{v:.2f}", f_small, color, anchor="mb")
    _text(d, ((L + R) / 2, B + 34), "class / group", f_small, "#333333", anchor="ma")
    img.save(path_png, format="PNG")
    img.save(path_png.with_suffix(".pdf"), format="PDF", resolution=100.0)


def _numeric_columns(rows: list[dict], skip=("epoch", "train_loss", "threshold", "steps", "train_n")):
    cols = []
    for k in rows[0].keys():
        if not k or k in skip:
            continue
        ok = True
        for r in rows:
            v = r.get(k, "")
            if v in ("", None):
                continue
            try:
                float(v)
            except (TypeError, ValueError):
                ok = False
                break
        if ok and any(r.get(k, "") not in ("", None) for r in rows):
            cols.append(k)
    return cols


def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:  # noqa: BLE001
            pass
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1 or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if len(argv) == 1 else 4
    run_dir = Path(argv[0]).resolve()
    if not run_dir.is_dir():
        print(f"[ERROR] run 目录不存在: {run_dir}")
        return 4
    fig_dir = run_dir / "figures"
    fig_dir.mkdir(exist_ok=True)
    inputs, outputs, specs = [], [], []
    run_id = run_dir.name

    if not HAS_PIL:
        print("[WARN] 未安装 Pillow，无法输出 PNG/PDF（仅标准库环境跳过绘图）")
        return 2

    mpath = run_dir / "metrics.json"

    # ---------- 1) 逐轮曲线（metrics.csv）
    cpath = run_dir / "metrics.csv"
    made = 0
    if cpath.is_file():
        rows = load_csv_rows(cpath)
        if rows and "epoch" in rows[0]:
            cols = _numeric_columns(rows)
            # 只画 EER 列（及阈值列单独处理）；避免把 loss 与 EER 混在同一 y 轴
            eer_cols = [c for c in cols if "EER" in c or "eer" in c]
            if eer_cols:
                series = []
                for c in eer_cols:
                    xs, ys = [], []
                    for r in rows:
                        if r.get(c, "") in ("", None):
                            continue
                        xs.append(float(r["epoch"]))
                        ys.append(float(r[c]))
                    if ys:
                        series.append({"name": c, "x": xs, "y": ys})
                out_png = fig_dir / "epoch_eer.png"
                subtitle = f"run={run_id} | source=metrics.csv | epochs={len(rows)} | raw EER(%) per column"
                line_chart(out_png, "Per-epoch EER by group", subtitle, series, "epoch", "EER (%)")
                outputs += [out_png.name, out_png.with_suffix(".pdf").name]
                specs.append({"chart": "epoch_eer", "type": "line", "x": "epoch", "series": eer_cols})
                inputs.append({"path": cpath.name, "sha256": sha256_file(cpath)})
                made += 1
                print(f"[OK] {out_png}")

    # ---------- 2) 分组柱状图（metrics.json）
    if mpath.is_file():
        try:
            metrics = json.loads(mpath.read_text(encoding="utf-8-sig"))
        except Exception as exc:  # noqa: BLE001
            print(f"[WARN] metrics.json 解析失败: {exc}")
            metrics = {}
        items = []
        per_class = metrics.get("per_class") if isinstance(metrics.get("per_class"), dict) else None
        if per_class:
            items = [(k, v) for k, v in per_class.items() if isinstance(v, (int, float))]
        else:
            flat = [(k, v) for k, v in metrics.items()
                    if k.startswith(("A01", "A02", "A03", "A04", "A05", "A06")) and k.endswith("EER_percent")
                    and isinstance(v, (int, float))]
            items = flat
        if items:
            out_png = fig_dir / "per_class_eer.png"
            subtitle = f"run={run_id} | source=metrics.json | per-class EER(%), lower is better"
            bar_chart(out_png, "Per-class EER", subtitle, items, "EER (%)")
            outputs += [out_png.name, out_png.with_suffix(".pdf").name]
            specs.append({"chart": "per_class_eer", "type": "bar", "items": [k for k, _ in items]})
            inputs.append({"path": mpath.name, "sha256": sha256_file(mpath)})
            made += 1
            print(f"[OK] {out_png}")

    if made == 0:
        print(f"[SKIP] {run_dir.name}: 未找到可绘制的逐轮 EER / 分组 EER 数据（不生成占位图）")
        return 2

    prov = {
        "generated_at": datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S%z"),
        "run_id": run_id,
        "script": "cases/research/plot_profiles.py",
        "script_sha256": sha256_file(Path(__file__)),
        "inputs": inputs,
        "outputs": outputs,
        "specs": specs,
        "palette": "Okabe-Ito (colorblind-friendly)",
    }
    (fig_dir / "provenance.json").write_text(json.dumps(prov, ensure_ascii=False, indent=2) + "\n",
                                            encoding="utf-8", newline="\n")
    print(f"[OK] {fig_dir / 'provenance.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())