#!/usr/bin/env python3
"""Decode rendered frames from Pilot and Animatic MP4s to build external-margin contact sheets and before/after comparisons."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FILM = Path(__file__).resolve().parent.parent
ROOT = FILM.parent
TIMELINE_PATH = FILM / "data" / "timeline.json"
OLD_ANIMATIC = FILM / "out" / "HUAZHOU-DIRECTOR-ANIMATIC.mp4"
NEW_ANIMATIC = FILM / "out" / "HUAZHOU-DIRECTOR-ANIMATIC-V2.mp4"
REPORT_DIR = ROOT / "reports" / "visual-direction"


def _font(size: int = 15) -> ImageFont.ImageFont:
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


def extract_frame_map(mp4_path: Path, frame_indices: list[int], width: int = 480, height: int = 270) -> dict[int, Image.Image]:
    """Decode an MP4 once and grab exact scaled RGB frames by 0-based index."""
    needed = set(frame_indices)
    probe = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=width,height",
                "-of",
                "json",
                str(mp4_path),
            ],
            text=True,
        )
    )
    vw, vh = int(probe["streams"][0]["width"]), int(probe["streams"][0]["height"])
    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(mp4_path),
            "-fps_mode",
            "passthrough",
            "-pix_fmt",
            "rgb24",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    frame_bytes = vw * vh * 3
    total = len(raw) // frame_bytes
    out: dict[int, Image.Image] = {}
    for idx in sorted(needed):
        if 0 <= idx < total:
            chunk = raw[idx * frame_bytes : (idx + 1) * frame_bytes]
            arr = np.frombuffer(chunk, dtype=np.uint8).reshape(vh, vw, 3)
            out[idx] = Image.fromarray(arr).resize((width, height), Image.Resampling.LANCZOS)
    return out


def build_contact_sheet_v2() -> None:
    tl = json.loads(TIMELINE_PATH.read_text(encoding="utf-8"))
    shots = tl["allShots"]
    mid_frames = {s["id"]: (s["from"] + s["to"]) // 2 for s in shots}
    # Sample S36 EndCard around frame 645 where title + subtitle are clearly visible
    if "S36" in mid_frames:
        mid_frames["S36"] = 645
    frames_map = extract_frame_map(NEW_ANIMATIC, list(mid_frames.values()), width=480, height=270)

    cols = 6
    rows = (len(shots) + cols - 1) // cols
    tw, th = 480, 270
    bar_h = 54
    pad = 12
    sheet = Image.new("RGB", (cols * tw + (cols + 1) * pad, rows * (th + bar_h) + (rows + 1) * pad), (12, 15, 20))
    dr = ImageDraw.Draw(sheet)
    f_t = _font(15)
    f_s = _font(12)

    for i, s in enumerate(shots):
        r, c = divmod(i, cols)
        x0 = pad + c * (tw + pad)
        y0 = pad + r * (th + bar_h + pad)
        fidx = mid_frames[s["id"]]
        tile = frames_map.get(fidx)
        if tile:
            sheet.paste(tile, (x0, y0 + bar_h))

        dr.rectangle([x0, y0, x0 + tw, y0 + bar_h], fill=(22, 26, 34))
        st = str(s.get("assetStatus") or "PENDING_INPUT")
        aid = s.get("assetId")
        has_real = bool(aid) or s.get("mediaType") == "procedural"
        bcol = (46, 155, 92) if st == "PASS" else ((48, 122, 168) if has_real else ((166, 98, 28) if st == "PARTIAL" else (96, 104, 118)))
        dr.rectangle([x0 + tw - 148, y0 + 6, x0 + tw - 6, y0 + 26], fill=bcol)
        dr.text((x0 + 8, y0 + 6), f"{s['id']} ({s['act']}) · {s['title'][:14]}", fill=(242, 246, 252), font=f_t)
        dr.text((x0 + tw - 142, y0 + 8), st[:18], fill=(255, 255, 255), font=f_s)
        cat = str(s.get("compositionCategory") or "-")
        dr.text(
            (x0 + 8, y0 + 30),
            f"[{s['from']},{s['to']}) {s['to']-s['from']}f | {s.get('mediaType')} | asset={aid or 'PENDING'} | {cat}",
            fill=(178, 188, 204),
            font=f_s,
        )

    out = REPORT_DIR / "storyboard-contact-sheet-v2.jpg"
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, quality=91)
    print(f"Saved {out}")


def build_before_after_comparison() -> None:
    tl = json.loads(TIMELINE_PATH.read_text(encoding="utf-8"))
    by_id = {s["id"]: s for s in tl["allShots"]}
    compare_ids = ["S02", "S04", "S10", "S18", "S21", "S25", "S34"]
    pick_frames = [(by_id[sid]["from"] + by_id[sid]["to"]) // 2 for sid in compare_ids if sid in by_id]

    old_map = extract_frame_map(OLD_ANIMATIC, pick_frames, width=640, height=360) if OLD_ANIMATIC.is_file() else {}
    new_map = extract_frame_map(NEW_ANIMATIC, pick_frames, width=640, height=360)

    tw, th = 640, 360
    bar_h = 46
    pad = 14
    sheet = Image.new("RGB", (2 * tw + 3 * pad, len(compare_ids) * (th + bar_h) + (len(compare_ids) + 1) * pad), (12, 15, 20))
    dr = ImageDraw.Draw(sheet)
    f_t = _font(16)
    f_s = _font(13)

    for idx, sid in enumerate(compare_ids):
        s = by_id[sid]
        fidx = (s["from"] + s["to"]) // 2
        y0 = pad + idx * (th + bar_h + pad)
        xL = pad
        xR = 2 * pad + tw

        if fidx in old_map:
            sheet.paste(old_map[fidx], (xL, y0 + bar_h))
        if fidx in new_map:
            sheet.paste(new_map[fidx], (xR, y0 + bar_h))

        dr.rectangle([xL, y0, xL + tw, y0 + bar_h], fill=(24, 28, 36))
        dr.text((xL + 10, y0 + 6), f"BEFORE (Animatic V1) · {sid} · {s['title']}", fill=(235, 220, 200), font=f_t)
        dr.text((xL + 10, y0 + 26), f"frame={fidx} | legacy placeholder/studio backdrop + HUD clutter", fill=(175, 182, 194), font=f_s)

        dr.rectangle([xR, y0, xR + tw, y0 + bar_h], fill=(24, 28, 36))
        dr.text((xR + 10, y0 + 6), f"AFTER (Animatic V2 Clean) · {sid} · asset={s.get('assetId')}", fill=(160, 240, 190), font=f_t)
        dr.text((xR + 10, y0 + 26), f"frame={fidx} | {s.get('compositionCategory')} | clean viewing, zero HUD", fill=(185, 196, 212), font=f_s)

    out = REPORT_DIR / "before-after-comparison.jpg"
    sheet.save(out, quality=92)
    print(f"Saved {out}")


if __name__ == "__main__":
    build_contact_sheet_v2()
    build_before_after_comparison()
