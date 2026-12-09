#!/usr/bin/env python3
"""Export P03_START.png (1920x1080) as an exact Shared-Horizon start frame for Google Flow."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import check_pilot
import register_horizons as registrar

ROOT = Path(__file__).resolve().parent.parent.parent
FILM = ROOT / "film"
RAW_P03 = FILM / "public" / "shots_raw" / "P03.png"
PILOT_REG = FILM / "out" / "pilot-registration.json"
CFG_PATH = FILM / "data" / "film.config.json"
OUT_PNG = FILM / "out" / "flow-inputs" / "P03_START.png"
REPORT_DIR = ROOT / "reports" / "flow-vid001"
EXPECTED_P03_SHA256 = "a47fc20a45a5fcec5bb09043e3f52c98e635f6655c40c2e998dbdeb8a88abc45"


def main() -> None:
    if not RAW_P03.is_file():
        raise SystemExit(f"Missing P03 source image: {RAW_P03}")
    raw_bytes = RAW_P03.read_bytes()
    src_sha256 = hashlib.sha256(raw_bytes).hexdigest()
    if src_sha256 != EXPECTED_P03_SHA256:
        raise SystemExit(
            f"P03 SHA-256 mismatch: expected {EXPECTED_P03_SHA256}, got {src_sha256}"
        )

    cfg = json.loads(CFG_PATH.read_text(encoding="utf-8"))
    reg_all = json.loads(PILOT_REG.read_text(encoding="utf-8"))
    reg = reg_all["P03"]

    trimmed = registrar.trim_borders(Image.open(RAW_P03).convert("RGB"))
    w, h = trimmed.size
    if (w, h) != (reg["w"], reg["h"]):
        raise SystemExit(f"Trimmed dimensions mismatch: {(w, h)} != {(reg['w'], reg['h'])}")

    fw, fh = int(cfg["width"]), int(cfg["height"])
    target_apex_y = float(cfg["apex"]["yStart"]) * fh
    scale = float(reg["scale"])
    apex_x = float(reg["apexX"])
    src_apex_x, src_apex_y = float(reg["apex"][0]), float(reg["apex"][1])
    left = apex_x - src_apex_x * scale
    top = target_apex_y - src_apex_y * scale

    if left > 0 or top > 0 or left + w * scale < fw or top + h * scale < fh:
        raise SystemExit(
            f"Registered P03 does not cover 1920x1080 canvas: left={left:.2f}, top={top:.2f}, "
            f"right={left + w * scale:.2f}, bottom={top + h * scale:.2f}"
        )

    src_arr = np.asarray(trimmed, dtype=np.uint8)
    matrix = np.array([[scale, 0.0, left], [0.0, scale, top]], dtype=np.float64)
    rendered = cv2.warpAffine(
        src_arr,
        matrix,
        (fw, fh),
        flags=cv2.INTER_LANCZOS4,
        borderMode=cv2.BORDER_REPLICATE,
    )

    OUT_PNG.parent.mkdir(parents=True, exist_ok=True)
    out_img = Image.fromarray(rendered, mode="RGB")
    out_img.save(OUT_PNG, format="PNG", compress_level=6)

    out_bytes = OUT_PNG.read_bytes()
    out_sha256 = hashlib.sha256(out_bytes).hexdigest()

    # Verify rendered horizon against target 47% apex / 14% sagitta parabola.
    columns = np.rint(np.linspace(0.05 * fw, 0.95 * fw, 37)).astype(int)
    sagitta_px = float(cfg["apex"]["sagitta"]) * fh
    coeff = sagitta_px / (fw / 2.0) ** 2
    target_y = target_apex_y + coeff * (columns - apex_x) ** 2
    measured_y = check_pilot.visible_edge(rendered, columns, target_y)
    err = np.abs(measured_y - target_y)
    valid = np.isfinite(err)
    mae = float(np.nanmean(err))
    max_err = float(np.nanmax(err))

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    overlay = out_img.copy()
    draw = ImageDraw.Draw(overlay)
    xs = np.arange(fw)
    arc_pts = list(zip(xs.tolist(), (target_apex_y + coeff * (xs - apex_x) ** 2).tolist()))
    draw.line(arc_pts, fill="#9cef69", width=2)
    for x, val, goal in zip(columns.tolist(), measured_y.tolist(), target_y.tolist()):
        if np.isfinite(val):
            color = "#ff6b61" if abs(val - goal) > 24 else "#5ee8ff"
            draw.ellipse((x - 4, val - 4, x + 4, val + 4), fill=color)
    font = ImageFont.truetype(str(FILM / "public" / "fonts" / "Newsreader.ttf"), 24)
    draw.rectangle((16, 16, 1080, 62), fill=(15, 18, 23))
    draw.text(
        (28, 24),
        f"P03_START.png  |  1920x1080  |  {int(valid.sum())}/37 samples  |  MAE {mae:.2f}px  |  Max {max_err:.2f}px",
        font=font,
        fill="#f2f3f5",
    )
    overlay_path = REPORT_DIR / "P03_START_overlay.jpg"
    overlay.save(overlay_path, format="JPEG", quality=94)

    verification = {
        "shotId": "P03",
        "sourcePath": str(RAW_P03.relative_to(ROOT)).replace("\\", "/"),
        "sourceSha256": src_sha256,
        "outputPath": str(OUT_PNG.relative_to(ROOT)).replace("\\", "/"),
        "outputSha256": out_sha256,
        "outputBytes": len(out_bytes),
        "outputFormat": "PNG",
        "width": fw,
        "height": fh,
        "targetApexX": apex_x,
        "targetApexY": target_apex_y,
        "targetSagittaPx": sagitta_px,
        "registrationScale": scale,
        "registrationSourceApex": [src_apex_x, src_apex_y],
        "validEdgeSamples": int(valid.sum()),
        "totalColumns": int(len(columns)),
        "arcMaePx": round(mae, 3),
        "arcMaxErrPx": round(max_err, 3),
        "overlayPath": str(overlay_path.relative_to(ROOT)).replace("\\", "/"),
    }
    (REPORT_DIR / "P03_START_verification.json").write_text(
        json.dumps(verification, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(verification, indent=2))


if __name__ == "__main__":
    main()
