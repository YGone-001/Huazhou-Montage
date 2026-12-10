#!/usr/bin/env python3
"""Verify dual-layer CulturalCaptionEngine (Layer A top-right + Layer B above-arc) at 1080p across Style A & Style B."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import typography_safety_qa as tsq

FILM = Path(__file__).resolve().parent.parent
ROOT = FILM.parent
OUT_DIR = ROOT / "reports" / "living-culture"


def _font(size: int = 16) -> ImageFont.ImageFont:
    for p in ("C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/simhei.ttf", str(FILM / "public/fonts/Newsreader.ttf")):
        if Path(p).is_file():
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                pass
    return ImageFont.load_default()


def check_dual_layers(clean_path: Path, titled_path: Path, zoom: float, label: str, frame: int) -> dict[str, Any]:
    clean = np.asarray(Image.open(clean_path).convert("RGB"))
    titled = np.asarray(Image.open(titled_path).convert("RGB"))
    diff = np.abs(titled.astype(np.float32) - clean.astype(np.float32)).max(axis=2)

    # Use diff_thresh=11.0 / min_component_px=12 to ignore ~7/255 Chromium <Img> JPEG raster jitter while catching all glyphs & halos.
    overall = tsq.measure_text_bounds_vs_clean(clean, titled, zoom=zoom, diff_thresh=11.0, min_component_px=12)

    # Split Layer A (upper-right x >= 1150, y <= 260) vs Layer B (central above-arc)
    h, w, _ = clean.shape
    mask_a = np.zeros((h, w), dtype=bool)
    mask_a[:260, 1100:] = True
    clean_b = clean.copy()
    titled_b = titled.copy()
    # Mask Layer A region out when checking Layer B separately, and vice versa
    titled_b[mask_a] = clean_b[mask_a]
    clean_a = clean.copy()
    titled_a = titled.copy()
    titled_a[~mask_a] = clean_a[~mask_a]

    layer_a = tsq.measure_text_bounds_vs_clean(clean_a, titled_a, zoom=zoom, diff_thresh=11.0, min_component_px=12)
    layer_b = tsq.measure_text_bounds_vs_clean(clean_b, titled_b, zoom=zoom, diff_thresh=11.0, min_component_px=12)

    a_bbox = layer_a.get("bbox")
    b_bbox = layer_b.get("bbox")
    top_right_margin_ok = bool(
        a_bbox
        and (w - a_bbox[2]) >= round(0.04 * w)
        and a_bbox[1] >= round(0.05 * h)
        and (layer_a.get("pixelsBelowArc", 0) == 0)
    )
    # Check non-overlap between Layer A and Layer B if both present
    no_overlap = True
    if a_bbox and b_bbox:
        no_overlap = (a_bbox[2] < b_bbox[0] or b_bbox[2] < a_bbox[0] or a_bbox[3] < b_bbox[1] or b_bbox[3] < a_bbox[1])

    return {
        "label": label,
        "frame": frame,
        "pixelsBelowArc": overall["pixelsBelowArc"],
        "minClearancePx": overall["minClearancePx"],
        "clearancePass32px": overall.get("clearancePass32px", False),
        "topRightSafeZonePass": top_right_margin_ok,
        "layerSeparationPass": no_overlap,
        "layerA": layer_a,
        "layerB": layer_b,
        "allPass": bool(overall.get("clearancePass32px", False) and top_right_margin_ok and no_overlap),
    }


def main() -> None:
    tl = json.loads((FILM / "data" / "timeline.json").read_text(encoding="utf-8"))
    by_id = {s["id"]: s for s in tl["allShots"]}
    sample_ids = ["S10", "S15", "S17", "S25", "S18", "S21"]
    targets = []
    for sid in sample_ids:
        s = by_id[sid]
        mid = (s["from"] + s["to"]) // 2
        targets.append({"id": sid, "label": f"{sid} {s.get('culturalName', '')}", "frame": mid})

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    pairs_dir = OUT_DIR / "caption_pairs"
    pairs_dir.mkdir(parents=True, exist_ok=True)
    npx = "npx.cmd" if os.name == "nt" else "npx"

    mon = tl["montage"]
    mon_span = max(mon["to"] - mon["from"] - 1, 1)

    report: dict[str, Any] = {"styles": {}}
    font_bar = _font(16)

    for variant in ("styleA", "styleB"):
        variant_results = []
        tiles = []
        for t in targets:
            f = t["frame"]
            clean_p = pairs_dir / f"f{f:03d}_clean.png"
            titled_p = pairs_dir / f"f{f:03d}_{variant}.png"
            if not clean_p.is_file():
                subprocess.check_call(
                    [npx, "remotion", "still", "src/director-animatic.tsx", "CleanFilmPreview1080", str(clean_p), f"--frame={f}", "--timeout=120000"],
                    cwd=str(FILM),
                )
            subprocess.check_call(
                [
                    npx,
                    "remotion",
                    "still",
                    "src/director-animatic.tsx",
                    "TitledFilmPreview1080",
                    str(titled_p),
                    f"--frame={f}",
                    f"--props={json.dumps({'styleVariant': variant})}",
                    "--timeout=120000",
                ],
                cwd=str(FILM),
            )
            zoom = 1.0 + 0.028 * max(0, min(mon_span, f - mon["from"])) / float(mon_span)
            res = check_dual_layers(clean_p, titled_p, zoom, t["label"], f)
            variant_results.append(res)

            # Visual tile (960x540) + external metadata bar (34px)
            im = Image.open(titled_p).convert("RGB").resize((960, 540), Image.Resampling.LANCZOS)
            ov = ImageDraw.Draw(im)
            xx = np.arange(960)
            yy_arc = tsq.target_arc_y(xx * 2.0, zoom=zoom) / 2.0
            yy_safe = yy_arc - 16.0
            ov.line(list(zip(xx.tolist(), yy_arc.tolist())), fill=(74, 222, 128), width=2)
            ov.line(list(zip(xx.tolist(), yy_safe.tolist())), fill=(250, 204, 21), width=1)
            for key, col in (("layerA", (56, 189, 248)), ("layerB", (192, 132, 252))):
                bb = res[key].get("bbox")
                if bb:
                    ov.rectangle([v // 2 for v in bb], outline=col, width=2)

            tile = Image.new("RGB", (960, 574), (16, 20, 28))
            td = ImageDraw.Draw(tile)
            status = "PASS" if res["allPass"] else "FAIL"
            td.text(
                (12, 7),
                f"{variant} | {t['label']} f{f:03d} | below={res['pixelsBelowArc']} | clear={res['minClearancePx']}px | trSafe={res['topRightSafeZonePass']} | sep={res['layerSeparationPass']} | {status}",
                fill=(134, 239, 172) if status == "PASS" else (252, 165, 165),
                font=font_bar,
            )
            tile.paste(im, (0, 34))
            tiles.append(tile)

        sheet = Image.new("RGB", (960 * 2, 574 * 3), (12, 15, 20))
        for idx, tile in enumerate(tiles):
            r, c = divmod(idx, 2)
            sheet.paste(tile, (c * 960, r * 574))
        sheet_path = OUT_DIR / f"caption_{variant}_sheet.jpg"
        sheet.save(sheet_path, quality=92)
        report["styles"][variant] = {
            "allPass": all(r["allPass"] for r in variant_results),
            "sheetPath": str(sheet_path.relative_to(ROOT)).replace("\\", "/"),
            "checks": variant_results,
        }

    (OUT_DIR / "dual-caption-safety-qa.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: {"allPass": v["allPass"], "sheetPath": v["sheetPath"]} for k, v in report["styles"].items()}, indent=2))
    if not all(v["allPass"] for v in report["styles"].values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
