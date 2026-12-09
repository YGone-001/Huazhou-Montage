#!/usr/bin/env python3
"""Archive, probe, analyze temporal horizon stability, and derive 30fps MCI clips for Batch-01 Flow videos."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import complex_horizon_detector as chd
import motion_stability_analyzer as msa
import temporal_horizon_lock as thl

FILM = Path(__file__).resolve().parent.parent
ROOT = FILM.parent
CFG = json.loads((FILM / "data" / "film.config.json").read_text(encoding="utf-8"))
RAW_VID_DIR = FILM / "public" / "videos_raw"
DERIVED_VID_DIR = FILM / "public" / "videos_derived"
OUT_REPORT_DIR = ROOT / "reports" / "visual-direction" / "flow"
DOWNLOADS = Path(
    r"C:\Users\YGone\.gemini\antigravity\brain\5696fb17-9d1e-4117-a7d7-c8f1b38f90f2\browser_sandbox\downloads"
)

FLOW_DOWNLOAD_MAP = {
    "S02": "Teal_riverbank_and_morning_mist_ba0f91ab.mp4",
    "S09": "River_confluence_with_stone_balu__fefc8f93.mp4",
    "S21": "Dragon_boat_teams_racing_river_b9ffcdc4.mp4",
}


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


def probe_video(path: Path) -> dict[str, Any]:
    raw = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-count_frames",
            "-show_streams",
            "-show_format",
            "-of",
            "json",
            str(path),
        ],
        text=True,
    )
    info = json.loads(raw)
    vs = [s for s in info.get("streams", []) if s.get("codec_type") == "video"][0]
    num, den = (vs.get("r_frame_rate") or "24/1").split("/")
    fps = round(float(num) / max(float(den), 1.0), 4)
    return {
        "codec": vs.get("codec_name", "unknown"),
        "width": int(vs["width"]),
        "height": int(vs["height"]),
        "fps": fps,
        "totalFrames": int(vs.get("nb_read_frames") or vs.get("nb_frames") or 0),
        "durationSec": round(float(info.get("format", {}).get("duration") or 0.0), 4),
    }


def track_lab_drift(frames: np.ndarray, shot_id: str, sample_step: int = 8) -> dict[str, Any]:
    """Track horizon stability relative to Frame 0 using complex-background Lab detection."""
    n, h, w, _ = frames.shape
    fw, fh = int(CFG["width"]), int(CFG["height"])
    scale_to_out = fw / float(w)
    indices = sorted(set(list(range(0, n, sample_step)) + [min(30, n - 1), n - 1]))
    target_apex_x = 0.5 * w
    target_apex_y = 0.47 * h
    target_a_src = (0.14 * fh / (fw / 2.0) ** 2) * scale_to_out
    cols37 = np.linspace(0.05 * w, 0.95 * w, 37)
    y_tgt = target_apex_y + target_a_src * (cols37 - target_apex_x) ** 2

    rows = []
    for idx in indices:
        det = chd.detect_arc_lab(frames[idx], crest_range=(0.40, 0.56), sag_range=(0.08, 0.22), tilt_max_px=20)
        x0, y0 = det["apex"]
        a = det["a"]
        y_fit = y0 + a * (cols37 - x0) ** 2
        mae_out = float(np.mean(np.abs(y_fit - y_tgt)) * scale_to_out)
        rows.append({
            "frame": int(idx),
            "apexXOut": round(x0 * scale_to_out, 2),
            "apexYOut": round(y0 * scale_to_out, 2),
            "maeVsTargetOutPx": round(mae_out, 2),
            "confidence": det["confidence"],
        })
    maes = [r["maeVsTargetOutPx"] for r in rows]
    ys = [r["apexYOut"] for r in rows]
    return {
        "shotId": shot_id,
        "sampledFrames": len(rows),
        "meanMaeOutPx": round(float(np.mean(maes)), 2),
        "maxMaeOutPx": round(float(np.max(maes)), 2),
        "apexYRangeOutPx": round(float(max(ys) - min(ys)), 2),
        "samples": rows,
    }


def save_strip(frames: np.ndarray, out_path: Path, title: str, arc_overlay: bool = True) -> None:
    n, h, w, _ = frames.shape
    picks = [0, 8, 16, 24, 36, 48, 72, min(n - 1, 120)]
    picks = sorted(set(min(p, n - 1) for p in picks))
    tw, th = 480, 270
    bar_h = 34
    cols = 4
    rows = (len(picks) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw, rows * (th + bar_h)), (14, 17, 22))
    dr = ImageDraw.Draw(sheet)
    f = _font(14)
    xs = np.arange(tw)
    coeff = (0.14 * 1080) / (960.0 ** 2)
    arc_pts = [(int(x), int(round((0.47 * 1080 + coeff * (x * 4 - 960.0) ** 2) / 4.0))) for x in xs[::8]]

    for i, fidx in enumerate(picks):
        r, c = divmod(i, cols)
        x0, y0 = c * tw, r * (th + bar_h)
        tile = Image.fromarray(frames[fidx]).resize((tw, th), Image.Resampling.LANCZOS)
        sheet.paste(tile, (x0, y0 + bar_h))
        if arc_overlay:
            dr.line([(x0 + px, y0 + bar_h + py) for px, py in arc_pts], fill=(95, 225, 145), width=2)
        dr.rectangle([x0, y0, x0 + tw, y0 + bar_h], fill=(24, 28, 36))
        dr.text((x0 + 8, y0 + 8), f"{title}  frame={fidx:03d}/{n} ({fidx/24.0:.2f}s)", fill=(235, 242, 248), font=f)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, quality=90)


def derive_30fps_mci(src_mp4: Path, out_mp4: Path) -> None:
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-i",
            str(src_mp4),
            "-vf",
            "minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1",
            "-c:v",
            "libx264",
            "-crf",
            "16",
            "-pix_fmt",
            "yuv420p",
            "-an",
            str(out_mp4),
        ],
        check=True,
    )


def main() -> None:
    RAW_VID_DIR.mkdir(parents=True, exist_ok=True)
    DERIVED_VID_DIR.mkdir(parents=True, exist_ok=True)
    OUT_REPORT_DIR.mkdir(parents=True, exist_ok=True)

    summary = {}
    for sid, dl_name in FLOW_DOWNLOAD_MAP.items():
        dl_path = DOWNLOADS / dl_name
        raw_mp4 = RAW_VID_DIR / f"{sid}_motion.mp4"
        shutil.copy2(dl_path, raw_mp4)
        raw_sha = hashlib.sha256(raw_mp4.read_bytes()).hexdigest()
        raw_meta = probe_video(raw_mp4)

        frames_24, fps_24 = thl.decode_video_frames(raw_mp4)
        # Pixel diff vs Sxx_START.png scaled to 1280x720
        start_png = FILM / "out" / "flow-inputs" / f"{sid}_START.png"
        f0_diff_mae = None
        if start_png.is_file():
            with Image.open(start_png) as sim:
                s_arr = np.asarray(sim.convert("RGB").resize((raw_meta["width"], raw_meta["height"]), Image.Resampling.LANCZOS), dtype=float)
            f0_diff_mae = round(float(np.mean(np.abs(frames_24[0].astype(float) - s_arr))), 2)

        lock_rep = thl.analyze_frames(frames_24, config=CFG, source_sha256=raw_sha)
        stab_24 = msa.analyze_motion_stability(frames_24, config=CFG, lock_report=lock_rep)
        lab_drift = track_lab_drift(frames_24, sid, sample_step=12)
        save_strip(frames_24, OUT_REPORT_DIR / f"{sid}_24fps_strip.jpg", f"{sid} 24fps")

        mci_mp4 = DERIVED_VID_DIR / f"{sid}_motion_30fps_mci.mp4"
        derive_30fps_mci(raw_mp4, mci_mp4)
        mci_sha = hashlib.sha256(mci_mp4.read_bytes()).hexdigest()
        mci_meta = probe_video(mci_mp4)
        frames_30, _ = thl.decode_video_frames(mci_mp4)
        stab_30 = msa.analyze_motion_stability(frames_30[:60], config=CFG)
        save_strip(frames_30[:90], OUT_REPORT_DIR / f"{sid}_30fps_mci_strip.jpg", f"{sid} 30fps MCI")

        summary[sid] = {
            "rawPath": str(raw_mp4.relative_to(ROOT)).replace("\\", "/"),
            "rawSha256": raw_sha,
            "rawSizeBytes": raw_mp4.stat().st_size,
            "rawProbe": raw_meta,
            "frame0DiffVsStartPngMaeRgb": f0_diff_mae,
            "thlDriftSummary": lock_rep["driftSummary"],
            "thlStableInterval24": lock_rep["stableValidInterval"],
            "labHorizonDrift": lab_drift,
            "stability24fps": {
                "motionStatus": stab_24["motionEvaluationStatus"],
                "lockedCameraLocalMotionPreserved": stab_24["lockedCameraLocalMotionPreserved"],
                "freezeRuns": stab_24["abnormalFreezeRuns"],
                "periodicCadence": stab_24["periodicCadenceJudder"]["detected"],
                "duplicateFrameCount": stab_24["duplicateFrameCount"],
                "metrics": stab_24["metrics"],
                "usableMotionIntervals": stab_24["usableMotionIntervals"],
            },
            "mciPath": str(mci_mp4.relative_to(ROOT)).replace("\\", "/"),
            "mciSha256": mci_sha,
            "mciProbe": mci_meta,
            "stability30fpsFirst60": {
                "motionStatus": stab_30["motionEvaluationStatus"],
                "freezeRuns": stab_30["abnormalFreezeRuns"],
                "periodicCadence": stab_30["periodicCadenceJudder"]["detected"],
                "duplicateFrameCount": stab_30["duplicateFrameCount"],
                "metrics": stab_30["metrics"],
            },
        }
        print(
            f"{sid}: 24fps={raw_meta['width']}x{raw_meta['height']}@{raw_meta['fps']} ({raw_meta['totalFrames']}f) "
            f"f0_diff={f0_diff_mae} stab24={stab_24['motionEvaluationStatus']} labMae={lab_drift['meanMaeOutPx']}px (dy={lab_drift['apexYRangeOutPx']}px) "
            f"| 30fps_mci={mci_meta['totalFrames']}f stab30={stab_30['motionEvaluationStatus']} mad30={stab_30['metrics']['meanFullMad']:.2f}"
        )

    out_json = OUT_REPORT_DIR / "batch01_flow_qualification.json"
    out_json.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Saved {out_json}")


if __name__ == "__main__":
    main()
