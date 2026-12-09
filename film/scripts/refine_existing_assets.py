#!/usr/bin/env python3
"""Evaluate P01/P02/P07 environment-refinement candidates against immutable originals."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import complex_horizon_detector as chd

FILM = Path(__file__).resolve().parent.parent
ROOT = FILM.parent
PILOT_REG_PATH = FILM / "out" / "pilot-registration.json"
CAND_DIR = FILM / "public" / "shots_candidates"
OUT_REG_DIR = FILM / "public" / "shots_registered"
REPORT_DIR = ROOT / "reports" / "visual-direction"


def _font(size: int = 16) -> ImageFont.ImageFont:
    for p in (
        "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/simhei.ttf",
        "C:/Windows/Fonts/arial.ttf",
    ):
        if Path(p).is_file():
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                pass
    return ImageFont.load_default()


def render_registered_old(pid: str, pilot_reg: dict[str, Any]) -> Image.Image:
    reg = pilot_reg[pid]
    src = FILM / "public" / reg["src"]
    if not src.is_file():
        src = FILM / "public" / "shots_raw" / f"{pid}.png"
    with Image.open(src) as im:
        rgb = im.convert("RGB")
    w, h = rgb.size
    x0, y0 = reg["apex"]
    s = float(reg["scale"])
    ax = float(reg["apexX"])
    canvas = Image.new("RGB", (chd.FW, chd.FH))
    scaled = rgb.resize((int(round(w * s)), int(round(h * s))), Image.Resampling.LANCZOS)
    canvas.paste(scaled, (int(round(ax - x0 * s)), int(round(chd.APEX_Y - y0 * s))))
    return canvas


def main() -> None:
    pilot_reg = json.loads(PILOT_REG_PATH.read_text(encoding="utf-8"))
    overrides_path = FILM / "data" / "registration-overrides-refinements.json"
    overrides = json.loads(overrides_path.read_text(encoding="utf-8")) if overrides_path.is_file() else {}

    rows = []
    for pid in ("P01", "P02", "P07"):
        cand = CAND_DIR / f"{pid}_v2_env.jpg"
        if not cand.is_file():
            print(f"Missing candidate: {cand}")
            continue
        ovr = overrides.get(f"{pid}_V2_ENV") or {}
        res = chd.register_candidate(
            src_path=cand,
            shot_id=f"{pid}_v2_env",
            out_dir=OUT_REG_DIR,
            edge_samples=ovr.get("edgeSamples"),
            expected_sha256=ovr.get("expectedSha256"),
        )
        old_canvas = render_registered_old(pid, pilot_reg)
        old_raw = FILM / "public" / "shots_raw" / f"{pid}.png"
        old_sha = hashlib.sha256(old_raw.read_bytes()).hexdigest()
        rows.append((pid, old_sha, old_canvas, res))

    if not rows:
        return

    tw, th = 640, 360
    bar_h = 54
    pad = 16
    sheet = Image.new("RGB", (2 * tw + 3 * pad, len(rows) * (th + bar_h) + (len(rows) + 1) * pad), (14, 17, 22))
    dr = ImageDraw.Draw(sheet)
    f_title = _font(17)
    f_sub = _font(13)
    target_pts = [
        (x / 3.0, (chd.APEX_Y + chd.TARGET_A * (x - chd.APEX_X) ** 2) / 3.0)
        for x in range(0, chd.FW + 1, 24)
    ]

    summary = []
    for idx, (pid, old_sha, old_c, res) in enumerate(rows):
        y0 = pad + idx * (th + bar_h + pad)
        # Left: original registered
        xL = pad
        old_thumb = old_c.resize((tw, th), Image.Resampling.LANCZOS)
        sheet.paste(old_thumb, (xL, y0 + bar_h))
        dr.line([(xL + px, y0 + bar_h + py) for px, py in target_pts], fill=(95, 225, 145), width=2)
        dr.rectangle([xL, y0, xL + tw, y0 + bar_h], fill=(24, 28, 36))
        dr.text((xL + 10, y0 + 6), f"{pid} ORIGINAL (Pilot Qualified)", fill=(240, 244, 250), font=f_title)
        old_r = pilot_reg[pid]
        dr.text(
            (xL + 10, y0 + 30),
            f"scale={old_r['scale']:.3f}  ink={old_r['ink']}  sha={old_sha[:12]}",
            fill=(185, 194, 210),
            font=f_sub,
        )

        # Right: new refinement candidate
        xR = 2 * pad + tw
        new_thumb = res["_registeredCanvas"].resize((tw, th), Image.Resampling.LANCZOS)
        sheet.paste(new_thumb, (xR, y0 + bar_h))
        dr.line([(xR + px, y0 + bar_h + py) for px, py in target_pts], fill=(95, 225, 145), width=2)
        ax = float(res["apexX"])
        a_scaled = float(res["a"]) / float(res["scale"])
        fit_pts = [
            (xR + x / 3.0, y0 + bar_h + (chd.APEX_Y + a_scaled * (x - ax) ** 2) / 3.0)
            for x in range(0, chd.FW + 1, 24)
        ]
        dr.line(fit_pts, fill=(85, 210, 255), width=2)
        dr.rectangle([xR, y0, xR + tw, y0 + bar_h], fill=(24, 28, 36))
        st = res["geometryStatus"]
        bcol = (46, 155, 92) if st == "PASS" else ((212, 145, 36) if "MANUAL" in st else (200, 62, 62))
        dr.rectangle([xR + tw - 170, y0 + 6, xR + tw - 8, y0 + 28], fill=bcol)
        dr.text((xR + 10, y0 + 6), f"{pid}_v2_env ({'OVR' if res['overrideUsed'] else 'LAB'})", fill=(240, 244, 250), font=f_title)
        dr.text((xR + tw - 162, y0 + 8), st[:18], fill=(255, 255, 255), font=f_sub)
        det = res["detection"]
        dr.text(
            (xR + 10, y0 + 30),
            f"MAE={res['arcMaePx']:.2f}px max={res['arcMaxPx']:.2f}px scale={res['extraScale']:.3f}x cov={det['coverage']:.2f} sha={res['sourceHash'][:10]}",
            fill=(185, 194, 210),
            font=f_sub,
        )
        copy_r = {k: v for k, v in res.items() if k != "_registeredCanvas"}
        copy_r["originalSha256"] = old_sha
        summary.append(copy_r)
        print(
            f"{pid}_v2_env: {st} | MAE={res['arcMaePx']:.2f}px max={res['arcMaxPx']:.2f}px "
            f"scale={res['extraScale']:.3f}x ovr={res['overrideUsed']} ink={res['ink']}"
        )

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    sheet_path = REPORT_DIR / "refinement_before_after_P01_P02_P07.jpg"
    json_path = REPORT_DIR / "refinement_P01_P02_P07.json"
    sheet.save(sheet_path, quality=92)
    json_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Saved {sheet_path} and {json_path}")


if __name__ == "__main__":
    main()
