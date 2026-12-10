#!/usr/bin/env python3
"""Register 4 living-culture action keyframes to the 47%/14% shared horizon with actor preservation and export 1080p Flow start frames."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import verify_real_edges as vre

FILM = Path(__file__).resolve().parent.parent
ROOT = FILM.parent
CFG = json.loads((FILM / "data" / "film.config.json").read_text(encoding="utf-8"))
CAND_DIR = FILM / "public" / "shots_candidates"
FLOW_DIR = FILM / "out" / "flow-inputs"
REPORT_DIR = ROOT / "reports" / "living-culture"

FW, FH = int(CFG["width"]), int(CFG["height"])
APEX_X = float(CFG["apex"]["x"]) * FW
APEX_Y = float(CFG["apex"]["yStart"]) * FH
SAGITTA_PX = float(CFG["apex"]["sagitta"]) * FH
TARGET_A = SAGITTA_PX / (FW / 2.0) ** 2

# SHA-256 bound, actor-preserving registration targets for the 4 living-culture keyframes
TARGETS = [
    {
        "shotId": "S10",
        "assetId": "S10_V7_ACTION",
        "file": "S10_v7_action.jpg",
        "expectedSha256": "f6ee34519611d34199612c1f8023b3e9241ea9661f5b2317ab26d6b658478b3b",
        "outStart": "S10_v7_START.png",
        "apex": [1190.0, 648.0],
        "scale": 0.812,
        "note": "Pastry crust far rim on parchment & plain wood board (~16cm mooncake scale, hands intact)",
    },
    {
        "shotId": "S15",
        "assetId": "S15_V2_ACTION",
        "file": "S15_v2_action.jpg",
        "expectedSha256": "d14359c53cc7a04a25c530e9d2a31eebaac59f1451b71f9a0114ccfb2764f1d0",
        "outStart": "S15_v2_START.png",
        "apex": [1322.2, 693.7],
        "scale": 0.733,
        "note": "White porcelain serving platter far rim (cook hand & oil ladle fully preserved above)",
    },
    {
        "shotId": "S17",
        "assetId": "S17_V4_ACTION",
        "file": "S17_v4_action.jpg",
        "expectedSha256": "9c280b8278e16867e8d43990a4ed481d55dd0d9a2d064aac49590492378e7c3d",
        "outStart": "S17_v4_START.png",
        "apex": [1360.0, 755.0],
        "scale": 0.742,
        "note": "Street stall off-white bowl rim (left ladle pouring coconut milk over grass jelly/taro/sago)",
    },
    {
        "shotId": "S25",
        "assetId": "S25_V5_LIVING_BANQUET",
        "file": "S25_v5_living_banquet.jpg",
        "expectedSha256": "f456f7d5d6949f6d46f5e8f8a1f7dd4603c94653ac3c62a7ae84fdba48e17f8e",
        "outStart": "S25_v5_START.png",
        "apex": [1350.0, 812.0],
        "scale": 0.805,
        "note": "Rural Nianli red table rim (10+ intact freshly served dishes, villagers & 王老古 carton intact)",
    },
]


def _font(size: int = 16) -> ImageFont.ImageFont:
    for p in ("C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/simhei.ttf", str(FILM / "public/fonts/Newsreader.ttf")):
        if Path(p).is_file():
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                pass
    return ImageFont.load_default()


def main() -> None:
    FLOW_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    summary = []
    tiles = []
    font = _font(15)
    tw, th, bar_h = 960, 540, 48

    for spec in TARGETS:
        src_p = CAND_DIR / spec["file"]
        src_sha = hashlib.sha256(src_p.read_bytes()).hexdigest()
        if src_sha != spec["expectedSha256"]:
            raise SystemExit(f"SHA-256 mismatch for {src_p}: expected {spec['expectedSha256']}, got {src_sha}")

        with Image.open(src_p) as im:
            rgb = np.asarray(im.convert("RGB"), dtype=np.uint8)
        h, w, _ = rgb.shape
        cover = max(FW / float(w), FH / float(h))
        ax_src, ay_src = float(spec["apex"][0]), float(spec["apex"][1])
        scale = float(spec["scale"])
        left = APEX_X - ax_src * scale
        top = APEX_Y - ay_src * scale
        if left > 0 or top > 0 or left + w * scale < FW or top + h * scale < FH:
            raise SystemExit(
                f"{spec['shotId']} does not cover 1920x1080: left={left:.1f} top={top:.1f} "
                f"right={left + w * scale:.1f} bottom={top + h * scale:.1f}"
            )

        mat = np.array([[scale, 0.0, left], [0.0, scale, top]], dtype=np.float64)
        out_arr = cv2.warpAffine(rgb, mat, (FW, FH), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)

        out_p = FLOW_DIR / spec["outStart"]
        Image.fromarray(out_arr, mode="RGB").save(out_p, format="PNG", compress_level=6)
        out_sha = hashlib.sha256(out_p.read_bytes()).hexdigest()
        edge_check = vre.measure_real_pixel_horizon(out_arr)

        item = {
            "shotId": spec["shotId"],
            "assetId": spec["assetId"],
            "sourceFile": f"film/public/shots_candidates/{spec['file']}",
            "sourceSha256": src_sha,
            "startFramePath": f"film/out/flow-inputs/{spec['outStart']}",
            "startFrameSha256": out_sha,
            "startFrameBytes": out_p.stat().st_size,
            "registration": {
                "src": f"shots_candidates/{spec['file']}",
                "w": w,
                "h": h,
                "apex": [ax_src, ay_src],
                "scale": scale,
                "apexX": APEX_X,
                "extraScale": round(scale / cover, 4),
                "sourceHash": src_sha,
            },
            "realEdgeAudit": {
                "validColumns": edge_check["validColumns"],
                "occludedColumns": edge_check["occludedColumns"],
                "visibleEdgeCoverage": edge_check["visibleEdgeCoverage"],
                "realEdgeMaePx": edge_check["realEdgeMaePx"],
                "realEdgeMaxPx": edge_check["realEdgeMaxPx"],
            },
        }
        summary.append(item)

        tile = Image.fromarray(out_arr).resize((tw, th), Image.Resampling.LANCZOS)
        td = ImageDraw.Draw(tile)
        xx = np.arange(0, tw, 4)
        arc_pts = [(int(x), int(round((APEX_Y + TARGET_A * (x * 2.0 - APEX_X) ** 2) / 2.0))) for x in xx]
        td.line(arc_pts, fill=(100, 235, 130), width=2)
        for col_x, my, ty in zip(edge_check["columns"], edge_check["measuredY"], edge_check["targetY"]):
            if my is None:
                td.line((col_x / 2.0 - 4, ty / 2.0 - 4, col_x / 2.0 + 4, ty / 2.0 + 4), fill=(250, 204, 21), width=2)
            else:
                col = (248, 113, 113) if abs(my - ty) > 24.0 else (56, 189, 248)
                td.ellipse((col_x / 2.0 - 3, my / 2.0 - 3, col_x / 2.0 + 3, my / 2.0 + 3), fill=col)

        box = Image.new("RGB", (tw, th + bar_h), (16, 20, 28))
        bd = ImageDraw.Draw(box)
        bd.text(
            (12, 6),
            f"{spec['shotId']} ({spec['outStart']}) | scale={round(scale / cover, 3):.3f}x | realMAE={edge_check['realEdgeMaePx']:.2f}px cov={edge_check['visibleEdgeCoverage']:.2f}",
            fill=(134, 239, 172),
            font=font,
        )
        bd.text((12, 27), f"{spec['note']} | sha={out_sha[:12]}", fill=(185, 195, 210), font=_font(12))
        box.paste(tile, (0, bar_h))
        tiles.append(box)

    sheet = Image.new("RGB", (tw * 2, (th + bar_h) * 2), (12, 15, 20))
    for i, t in enumerate(tiles):
        r, c = divmod(i, 2)
        sheet.paste(t, (c * tw, r * (th + bar_h)))
    sheet.save(REPORT_DIR / "action_startframes_verification_v3.jpg", quality=92)
    (REPORT_DIR / "action_startframes_registration_v3.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(json.dumps([{k: v for k, v in item.items() if k != "registration"} for item in summary], indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
