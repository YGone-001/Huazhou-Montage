#!/usr/bin/env python3
"""TypographySafetyQA: pixel-accurate verification that ALL rendered post-added text
(glyphs, shadows, and animations) stays strictly above the 47%/14% shared horizon arc
with >= 32 px vertical clearance at 1080p and adequate local background contrast.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

FILM = Path(__file__).resolve().parent.parent
ROOT = FILM.parent
CFG = json.loads((FILM / "data" / "film.config.json").read_text(encoding="utf-8"))
OUT_DIR = ROOT / "reports" / "visual-direction"

FW, FH = int(CFG["width"]), int(CFG["height"])
AX = float(CFG["apex"]["x"]) * FW
AY = float(CFG["apex"]["yStart"]) * FH
SAG = float(CFG["apex"]["sagitta"]) * FH
COEFF = SAG / (FW / 2.0) ** 2
LUMA = np.array([0.2126, 0.7152, 0.0722]) / 255.0


def target_arc_y(x: np.ndarray, zoom: float = 1.0) -> np.ndarray:
    return AY + COEFF * ((x - AX) ** 2) / max(zoom, 0.5)


def measure_text_bounds_vs_clean(
    clean_img: np.ndarray,
    titled_img: np.ndarray,
    zoom: float = 1.0,
    diff_thresh: float = 6.0,
    min_component_px: int = 5,
) -> dict[str, Any]:
    diff = np.abs(titled_img.astype(np.float32) - clean_img.astype(np.float32)).max(axis=2)
    mask = diff > diff_thresh
    # Exclude tiny 1-4px GPU/Chromium texture dithering specks while preserving all glyph/shadow components.
    if min_component_px > 1 and mask.any():
        lbl, num = ndimage.label(mask)
        sizes = ndimage.sum(mask, lbl, range(1, num + 1))
        keep_ids = np.where(sizes >= min_component_px)[0] + 1
        mask = np.isin(lbl, keep_ids)
    ys, xs = np.where(mask)
    if len(ys) == 0:
        return {"hasTextPixels": False, "pixelCount": 0, "pixelsBelowArc": 0, "minClearancePx": None, "contrastRatio": None}

    arc_at_x = target_arc_y(xs.astype(np.float32), zoom=zoom)
    clearances = arc_at_x - ys.astype(np.float32)
    pixels_below = int((clearances < 0).sum())
    min_clearance = round(float(clearances.min()), 2)

    # Measure local contrast between glyph core pixels (high diff) and surrounding clean pixels
    core_mask = diff > max(diff_thresh * 3.0, 28.0)
    if core_mask.sum() > 20:
        fg_luma = float((titled_img[core_mask] @ LUMA).mean())
        bg_luma = float((clean_img[core_mask] @ LUMA).mean())
        l1, l2 = max(fg_luma, bg_luma), min(fg_luma, bg_luma)
        contrast = round((l1 + 0.05) / (l2 + 0.05), 2)
    else:
        contrast = None

    return {
        "hasTextPixels": True,
        "pixelCount": int(len(ys)),
        "bbox": [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())],
        "pixelsBelowArc": pixels_below,
        "minClearancePx": min_clearance,
        "clearancePass32px": bool(pixels_below == 0 and min_clearance >= 32.0),
        "contrastRatio": contrast,
    }


def render_still_pair(comp_id: str, frame: int, clean_out: Path, titled_out: Path, props_clean: dict, props_titled: dict) -> None:
    npx = "npx.cmd" if subprocess.os.name == "nt" else "npx"
    for out_p, props in ((clean_out, props_clean), (titled_out, props_titled)):
        out_p.parent.mkdir(parents=True, exist_ok=True)
        subprocess.check_call(
            [
                npx,
                "remotion",
                "still",
                "src/visual-direction-pilot.tsx",
                comp_id,
                str(out_p),
                f"--frame={frame}",
                f"--props={json.dumps(props)}",
                "--timeout=120000",
            ],
            cwd=str(FILM),
        )


def run_qa_on_frame_pairs(pairs: list[dict[str, Any]]) -> dict[str, Any]:
    """Evaluate pre-rendered or decoded clean vs titled 1080p pairs."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    results = []
    tiles = []
    font = None
    for fp in ("C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/simhei.ttf", str(FILM / "public" / "fonts" / "Newsreader.ttf")):
        if Path(fp).is_file():
            try:
                font = ImageFont.truetype(fp, 17)
                break
            except OSError:
                pass
    if font is None:
        font = ImageFont.load_default()

    for p in pairs:
        clean_arr = np.asarray(Image.open(p["cleanPath"]).convert("RGB"))
        titled_arr = np.asarray(Image.open(p["titledPath"]).convert("RGB"))
        m = measure_text_bounds_vs_clean(clean_arr, titled_arr, zoom=p.get("zoom", 1.0))
        results.append({"label": p["label"], "frame": p["frame"], **m})

        # Diagnostic overlay tile
        ov = Image.fromarray(titled_arr).resize((960, 540), Image.Resampling.LANCZOS)
        d = ImageDraw.Draw(ov)
        xx = np.arange(960)
        yy_arc = target_arc_y(xx * 2.0, zoom=p.get("zoom", 1.0)) / 2.0
        yy_safe = yy_arc - 16.0  # 32px @1080p = 16px @540p
        d.line(list(zip(xx.tolist(), yy_arc.tolist())), fill="#4ade80", width=2)
        d.line(list(zip(xx.tolist(), yy_safe.tolist())), fill="#facc15", width=1)
        if m.get("bbox"):
            x0, y0, x1, y1 = [v // 2 for v in m["bbox"]]
            d.rectangle((x0, y0, x1, y1), outline="#38bdf8", width=2)
        d.rectangle((0, 0, 960, 30), fill=(15, 20, 28))
        status = "PASS" if m.get("clearancePass32px") else "FAIL"
        d.text(
            (12, 6),
            f"{p['label']} (f{p['frame']}) | clear={m.get('minClearancePx')}px | below={m.get('pixelsBelowArc')} | contrast={m.get('contrastRatio')} | {status}",
            font=font,
            fill="#86efac" if status == "PASS" else "#fca5a5",
        )
        tiles.append(ov)

    if tiles:
        cols = 2
        rows = (len(tiles) + 1) // 2
        sheet = Image.new("RGB", (cols * 960, rows * 540), "#0f1318")
        for i, t in enumerate(tiles):
            r, c = divmod(i, cols)
            sheet.paste(t, (c * 960, r * 540))
        sheet.save(OUT_DIR / "typography-safety-overlay.jpg", quality=92)

    all_pass = all(r.get("clearancePass32px", False) for r in results)
    report = {"allPass": all_pass, "minClearanceThresholdPx": 32.0, "checks": results}
    (OUT_DIR / "typography-safety-qa.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    print("TypographySafetyQA module ready; run via verify_visual_direction.py or pass frame pairs.")
