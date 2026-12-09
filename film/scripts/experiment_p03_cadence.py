#!/usr/bin/env python3
"""Controlled 24 -> 30 FPS cadence experiment on P03_motion.mp4 (no paid API calls)."""

from __future__ import annotations

import hashlib
import json
import subprocess
import time
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import motion_stability_analyzer as msa
import temporal_horizon_lock as thl

FILM = Path(__file__).resolve().parent.parent
ROOT = FILM.parent
SRC_VIDEO = FILM / "public" / "videos_raw" / "P03_motion.mp4"
DERIVED_DIR = FILM / "public" / "videos_derived"
REPORT_DIR = ROOT / "reports" / "cadence-experiment"
CFG = json.loads((FILM / "data" / "film.config.json").read_text(encoding="utf-8"))


def run_ffmpeg_derive(filter_str: str, out_path: Path, trim_sec: float = 2.0) -> float:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-y",
        "-v",
        "error",
        "-i",
        str(SRC_VIDEO),
        "-t",
        f"{trim_sec:.3f}",
        "-vf",
        filter_str,
        "-an",
        "-c:v",
        "libx264",
        "-crf",
        "14",
        "-preset",
        "medium",
        "-pix_fmt",
        "yuv420p",
        str(out_path),
    ]
    t0 = time.perf_counter()
    subprocess.check_call(cmd)
    return round(time.perf_counter() - t0, 3)


def evaluate_clip(video_path: Path, win_start: int = 6, win_end: int = 30, s12_end: int = 24) -> dict[str, Any]:
    frames, fps = thl.decode_video_frames(video_path)
    sub24 = frames[win_start:win_end]
    sub18 = frames[win_start:s12_end]

    lock24 = thl.analyze_frames(sub24, config=CFG)
    stab24 = msa.analyze_motion_stability(sub24, config=CFG, lock_report=lock24)
    lock18 = thl.analyze_frames(sub18, config=CFG)
    stab18 = msa.analyze_motion_stability(sub18, config=CFG, lock_report=lock18)

    # Stepwise RGB & luma MAD across [win_start, win_end)
    rgb_diffs = [
        round(float(np.abs(sub24[i + 1].astype(np.float32) - sub24[i].astype(np.float32)).mean()), 4)
        for i in range(len(sub24) - 1)
    ]
    zero_like_steps = sum(1 for d in rgb_diffs if d < 0.15)
    return {
        "videoPath": str(video_path.relative_to(ROOT)).replace("\\", "/"),
        "bytes": video_path.stat().st_size,
        "sha256": hashlib.sha256(video_path.read_bytes()).hexdigest(),
        "totalDerivedFrames": int(len(frames)),
        "fps": round(float(fps), 4),
        "window_6_30": {
            "frames": [win_start, win_end],
            "count": int(len(sub24)),
            "rgbStepMads": rgb_diffs,
            "meanStepMad": round(float(np.mean(rgb_diffs)), 4),
            "minStepMad": round(float(np.min(rgb_diffs)), 4),
            "maxStepMad": round(float(np.max(rgb_diffs)), 4),
            "stepMadCv": round(float(np.std(rgb_diffs) / max(np.mean(rgb_diffs), 1e-6)), 4),
            "nearHoldStepsUnder015": int(zero_like_steps),
            "horizonLock": lock24["driftSummary"],
            "motionStability": {k: v for k, v in stab24.items() if k != "stepSeries"},
        },
        "window_6_24_S12": {
            "frames": [win_start, s12_end],
            "count": int(len(sub18)),
            "horizonLock": lock18["driftSummary"],
            "motionStability": {k: v for k, v in stab18.items() if k != "stepSeries"},
        },
    }


def make_comparison_sheet(direct_mp4: Path, mci_mp4: Path, out_jpg: Path) -> dict[str, Any]:
    frames_a, _ = thl.decode_video_frames(direct_mp4)
    frames_b, _ = thl.decode_video_frames(mci_mp4)
    # Inspect interpolated/boundary derived 30fps frames where 24->30 differs most:
    # At 30fps, t = k/30 -> k=7 (0.2333s, between src 5&6), k=8 (0.2667s), k=9 (0.3000s), k=12 (0.4000s), k=13 (0.4333s)
    inspect_frames = [7, 8, 9, 12, 13]
    font = ImageFont.truetype(str(FILM / "public" / "fonts" / "Newsreader.ttf"), 18)

    # Crops in 1280x720 source space:
    # 1) Pot rim apex region: (460, 300, 820, 420) -> 360x120
    # 2) Simmering broth region: (260, 400, 620, 560) -> 360x160
    # 3) Scissors & tripe region: (540, 490, 900, 670) -> 360x180
    crops = [
        ("Rim (460..820, 300..420)", (460, 300, 820, 420)),
        ("Broth (260..620, 400..560)", (260, 400, 620, 560)),
        ("Scissors/Tripe (540..900, 490..670)", (540, 490, 900, 670)),
    ]
    cw, ch = 360, 150
    pad = 16
    row_h = 34 + ch + 10
    sheet_w = 180 + (cw * 3 + pad * 4)
    sheet_h = 56 + len(inspect_frames) * row_h
    sheet = Image.new("RGB", (sheet_w, sheet_h), "#12161c")
    draw = ImageDraw.Draw(sheet)
    draw.text(
        (16, 14),
        "P03 24->30 FPS Cadence Comparison (3x Zoomed Crops: Left=Direct fps=30 | Mid=MCI Optical Flow | Right=4x |MCI - Direct|)",
        font=font,
        fill="#f2f4f8",
    )

    crop_diffs = []
    # For compact visual inspection, show Broth & Scissors + Rim interleaved across the 5 frames:
    for r_idx, drv_f in enumerate(inspect_frames):
        y0 = 52 + r_idx * row_h
        t_sec = drv_f / 30.0
        src_nearest = round(t_sec * 24.0)
        comp_f_s12 = 324 + (drv_f - 6)
        im_a = Image.fromarray(frames_a[drv_f])
        im_b = Image.fromarray(frames_b[drv_f])

        # Combine Rim + Broth/Scissors in 3 columns: show Rim on even rows, Broth/Scissors on all
        crop_box = crops[r_idx % 3][1]
        crop_name = crops[r_idx % 3][0]
        ca = im_a.crop(crop_box).resize((cw, ch), Image.Resampling.NEAREST)
        cb = im_b.crop(crop_box).resize((cw, ch), Image.Resampling.NEAREST)
        arr_a = np.asarray(ca, dtype=np.int16)
        arr_b = np.asarray(cb, dtype=np.int16)
        diff_vis = np.clip(np.abs(arr_b - arr_a) * 4, 0, 255).astype(np.uint8)
        cd = Image.fromarray(diff_vis)
        mad_crop = round(float(np.abs(arr_b - arr_a).mean()), 3)
        max_crop = int(np.abs(arr_b - arr_a).max())
        crop_diffs.append({"drvFrame": drv_f, "tSec": round(t_sec, 4), "srcNearest": src_nearest, "crop": crop_name, "mad": mad_crop, "max": max_crop})

        draw.text((14, y0 + 24), f"drv f{drv_f:02d} (t={t_sec:.3f}s)", font=font, fill="#e6edf3")
        draw.text((14, y0 + 50), f"src ~f{src_nearest:02d} (24fps)", font=font, fill="#9cb0c4")
        draw.text((14, y0 + 76), f"S12 f{comp_f_s12}", font=font, fill="#9cb0c4")
        draw.text((14, y0 + 102), f"MAD={mad_crop} Max={max_crop}", font=font, fill="#ffd166")

        x1 = 180 + pad
        x2 = x1 + cw + pad
        x3 = x2 + cw + pad
        draw.text((x1, y0 + 4), f"Direct fps=30 | {crop_name}", font=font, fill="#8ad8ff")
        draw.text((x2, y0 + 4), f"MCI Optical Flow | {crop_name}", font=font, fill="#9cef69")
        draw.text((x3, y0 + 4), f"4x |MCI - Direct| Diff", font=font, fill="#ff9f68")
        sheet.paste(ca, (x1, y0 + 30))
        sheet.paste(cb, (x2, y0 + 30))
        sheet.paste(cd, (x3, y0 + 30))

    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_jpg, quality=93)
    return {"inspectedFrames": crop_diffs, "sheetPath": str(out_jpg.relative_to(ROOT)).replace("\\", "/")}


def main() -> None:
    if not SRC_VIDEO.is_file():
        raise SystemExit(f"Missing source video: {SRC_VIDEO}")
    src_sha = hashlib.sha256(SRC_VIDEO.read_bytes()).hexdigest()

    direct_mp4 = DERIVED_DIR / "P03_motion_30fps_direct.mp4"
    mci_mp4 = DERIVED_DIR / "P03_motion_30fps_mci.mp4"

    t_direct = run_ffmpeg_derive("fps=30:round=near", direct_mp4, trim_sec=2.0)
    t_mci = run_ffmpeg_derive(
        "minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1:scd=none",
        mci_mp4,
        trim_sec=2.0,
    )

    res_a = evaluate_clip(direct_mp4, 6, 30, 24)
    res_a["processingSeconds"] = t_direct
    res_b = evaluate_clip(mci_mp4, 6, 30, 24)
    res_b["processingSeconds"] = t_mci

    # Full 4-coordinate frame mapping table for [6, 30) @ 30fps (S12 starts at comp frame 324)
    mapping_table = []
    for drv_f in range(6, 30):
        t_sec = drv_f / 30.0
        src_exact = t_sec * 24.0
        mapping_table.append({
            "derived30fpsFrame": drv_f,
            "sourceTimestampSec": round(t_sec, 4),
            "source24fpsFloat": round(src_exact, 3),
            "source24fpsNearest": int(round(src_exact)),
            "hybridPilotCompFrame": 24 + (drv_f - 6),
            "formalS12CompFrame": 324 + (drv_f - 6) if drv_f < 24 else None,
            "inFormalS12_18f": drv_f < 24,
        })

    sheet_info = make_comparison_sheet(direct_mp4, mci_mp4, REPORT_DIR / "p03_24vs30_compare_sheet.jpg")

    report = {
        "sourceVideo": "film/public/videos_raw/P03_motion.mp4",
        "sourceSha256": src_sha,
        "sourceSpec": {"width": 1280, "height": 720, "fps": 24, "totalFrames": 190, "durationSec": 7.9167},
        "methodA_direct": res_a,
        "methodB_mci": res_b,
        "frameMappingTable_6_30": mapping_table,
        "comparisonSheet": sheet_info,
    }
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    (REPORT_DIR / "p03_cadence_metrics.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print("Direct processing:", t_direct, "s | meanStepMad:", res_a["window_6_30"]["meanStepMad"], "cv:", res_a["window_6_30"]["stepMadCv"], "nearHold:", res_a["window_6_30"]["nearHoldStepsUnder015"])
    print("MCI processing:   ", t_mci, "s | meanStepMad:", res_b["window_6_30"]["meanStepMad"], "cv:", res_b["window_6_30"]["stepMadCv"], "nearHold:", res_b["window_6_30"]["nearHoldStepsUnder015"])
    print("Method A stability:", res_a["window_6_30"]["motionStability"]["motionEvaluationStatus"], "cadence:", res_a["window_6_30"]["motionStability"]["periodicCadenceJudder"])
    print("Method B stability:", res_b["window_6_30"]["motionStability"]["motionEvaluationStatus"], "cadence:", res_b["window_6_30"]["motionStability"]["periodicCadenceJudder"])
    print("Method A lock:", res_a["window_6_30"]["horizonLock"])
    print("Method B lock:", res_b["window_6_30"]["horizonLock"])


if __name__ == "__main__":
    main()
