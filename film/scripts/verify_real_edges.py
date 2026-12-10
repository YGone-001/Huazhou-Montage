#!/usr/bin/env python3
"""Independent pixel-level verification of registered 1080p horizon edges (fixes self-fit MAE=0.00px)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FILM = Path(__file__).resolve().parent.parent
ROOT = FILM.parent
CFG = json.loads((FILM / "data" / "film.config.json").read_text(encoding="utf-8"))
REG_DIR = FILM / "public" / "shots_registered"
OUT_DIR = ROOT / "reports" / "living-culture"

FW, FH = int(CFG["width"]), int(CFG["height"])
APEX_X = float(CFG["apex"]["x"]) * FW
APEX_Y = float(CFG["apex"]["yStart"]) * FH
SAGITTA_PX = float(CFG["apex"]["sagitta"]) * FH
TARGET_A = SAGITTA_PX / (FW / 2.0) ** 2


def _font(size: int = 16) -> ImageFont.ImageFont:
    for p in ("C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/simhei.ttf", str(FILM / "public/fonts/Newsreader.ttf")):
        if Path(p).is_file():
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                pass
    return ImageFont.load_default()


def render_registered_1080p(src_path: Path, reg: dict[str, Any]) -> np.ndarray:
    """Apply exact registered transform (same math as Shot.tsx) to produce 1920x1080 canvas."""
    with Image.open(src_path) as im:
        rgb = np.asarray(im.convert("RGB"), dtype=np.uint8)
    scale = float(reg["scale"])
    ax_src, ay_src = float(reg["apex"][0]), float(reg["apex"][1])
    left = float(reg["apexX"]) - ax_src * scale
    top = APEX_Y - ay_src * scale
    mat = np.array([[scale, 0.0, left], [0.0, scale, top]], dtype=np.float64)
    return cv2.warpAffine(rgb, mat, (FW, FH), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)


def measure_real_pixel_horizon(frame_rgb: np.ndarray, band_half_px: int = 36) -> dict[str, Any]:
    """Measure real physical Lab/RGB step peaks around target 47%/14% arc across 37 columns."""
    blur = cv2.GaussianBlur(frame_rgb, (0, 0), 1.6).astype(np.float32) / 255.0
    lab = cv2.cvtColor(blur, cv2.COLOR_RGB2Lab)
    grad = np.linalg.norm(lab[8:] - lab[:-8], axis=2)  # vertical step magnitude
    grad = np.pad(grad, ((4, 4), (0, 0)))

    cols = np.rint(np.linspace(0.05 * FW, 0.95 * FW, 37)).astype(int)
    target_y = APEX_Y + TARGET_A * (cols - APEX_X) ** 2

    measured_y = []
    errors = []
    occluded = 0
    for c, yt in zip(cols.tolist(), target_y.tolist()):
        lo = max(12, int(round(yt - band_half_px)))
        hi = min(FH - 12, int(round(yt + band_half_px)))
        patch = grad[lo : hi + 1, max(0, c - 3) : min(FW, c + 4)].mean(axis=1)
        col_ref = max(float(np.percentile(grad[:, max(0, c - 3) : min(FW, c + 4)].mean(axis=1), 96.0)), 6.0)
        peak_val = float(patch.max())
        if peak_val < max(3.8, 0.22 * col_ref):
            occluded += 1
            measured_y.append(None)
            continue
        ym = float(lo + int(np.argmax(patch)))
        measured_y.append(ym)
        errors.append(abs(ym - yt))

    cov = round((37 - occluded) / 37.0, 3)
    mae = round(float(np.mean(errors)), 2) if errors else 999.0
    max_err = round(float(np.max(errors)), 2) if errors else 999.0
    return {
        "columns": cols.tolist(),
        "targetY": [round(v, 2) for v in target_y.tolist()],
        "measuredY": measured_y,
        "validColumns": 37 - occluded,
        "occludedColumns": occluded,
        "visibleEdgeCoverage": cov,
        "realEdgeMaePx": mae,
        "realEdgeMaxPx": max_err,
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    registry = json.loads((FILM / "data" / "asset-registry.json").read_text(encoding="utf-8"))
    target_ids = ["S02", "S03", "S09", "S18", "S21", "S34", "P01_V2_ENV", "P02_V2_ENV", "P07_V2_ENV"]
    by_id = {a["shotId"]: a for a in registry["assets"]}

    results = []
    tiles = []
    font = _font(16)
    tw, th, bar_h = 640, 360, 48

    for aid in target_ids:
        entry = by_id.get(aid)
        if not entry or not entry.get("registration"):
            continue
        reg = entry["registration"]
        src_rel = entry["sourcePath"]
        if src_rel and (ROOT / src_rel).is_file() and entry["mediaType"] == "still":
            arr = render_registered_1080p(ROOT / src_rel, reg)
        elif (FILM / "public" / reg["src"]).is_file():
            arr = render_registered_1080p(FILM / "public" / reg["src"], reg)
        else:
            continue

        m = measure_real_pixel_horizon(arr)
        row = {
            "assetId": aid,
            "sourcePath": entry.get("sourcePath"),
            "validColumns": m["validColumns"],
            "occludedColumns": m["occludedColumns"],
            "visibleEdgeCoverage": m["visibleEdgeCoverage"],
            "realEdgeMaePx": m["realEdgeMaePx"],
            "realEdgeMaxPx": m["realEdgeMaxPx"],
            "passMae10": bool(m["realEdgeMaePx"] <= 10.0 and m["visibleEdgeCoverage"] >= 0.65),
        }
        results.append(row)

        tile = Image.fromarray(arr).resize((tw, th), Image.Resampling.LANCZOS)
        td = ImageDraw.Draw(tile)
        xx = np.arange(0, tw, 4)
        arc_pts = [(int(x), int(round((APEX_Y + TARGET_A * (x * 3.0 - APEX_X) ** 2) / 3.0))) for x in xx]
        td.line(arc_pts, fill=(100, 235, 130), width=2)
        for col_x, my, ty in zip(m["columns"], m["measuredY"], m["targetY"]):
            if my is None:
                px = col_x / 3.0
                py = ty / 3.0
                td.line((px - 4, py - 4, px + 4, py + 4), fill=(250, 204, 21), width=2)
            else:
                px, py = col_x / 3.0, my / 3.0
                col = (248, 113, 113) if abs(my - ty) > 24.0 else (56, 189, 248)
                td.ellipse((px - 3, py - 3, px + 3, py + 3), fill=col)

        box = Image.new("RGB", (tw, th + bar_h), (16, 20, 28))
        bd = ImageDraw.Draw(box)
        col_stat = (74, 222, 128) if row["passMae10"] else (251, 191, 36)
        bd.text((10, 6), f"{aid} | realMAE={row['realEdgeMaePx']:.2f}px max={row['realEdgeMaxPx']:.2f}px cov={row['visibleEdgeCoverage']:.2f} occ={row['occludedColumns']}/37", fill=col_stat, font=font)
        bd.text((10, 26), "Cyan=real pixel step peak  Green=47%/14% target  Yellow X=occluded  Red=>24px", fill=(180, 190, 205), font=_font(12))
        box.paste(tile, (0, bar_h))
        tiles.append(box)

    cols = 3
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw, rows * (th + bar_h)), (12, 15, 20))
    for i, t in enumerate(tiles):
        r, c = divmod(i, cols)
        sheet.paste(t, (c * tw, r * (th + bar_h)))
    sheet.save(OUT_DIR / "batch01_real_edge_audit.jpg", quality=92)

    out_json = OUT_DIR / "batch01_real_edge_audit.json"
    out_json.write_text(json.dumps({"results": results}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(results, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
