#!/usr/bin/env python3
"""Stage 3 objective qualification, Lab horizon tracking, 24->30 FPS MCI conversion, and action-strip export."""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor, as_completed
import argparse
import hashlib
import json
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
START_DIR = FILM / "out" / "flow-inputs"
OUT_REPORT_DIR = ROOT / "reports" / "plan-a" / "stage3_flow"

STAGE3_CLIPS = [
    {
        "shotId": "S13",
        "assetId": "PA_S13_MOTION",
        "title": "化州香油鸡 · 浇油动态",
        "rawFile": "PA_S13_action_motion.mp4",
        "derivedFile": "PA_S13_action_motion_30fps_mci.mp4",
        "startFile": "S15_v2_START.png",
        "slotFrames30": 16,
    },
    {
        "shotId": "S16",
        "assetId": "PA_S16_MOTION",
        "title": "化州拖罗饼 · 手掰动态",
        "rawFile": "PA_S16_action_motion.mp4",
        "derivedFile": "PA_S16_action_motion_30fps_mci.mp4",
        "startFile": "S10_v7_START.png",
        "slotFrames30": 14,
    },
    {
        "shotId": "S19",
        "assetId": "PA_S19_MOTION",
        "title": "化州糖水 · 勺浇动态（v2 首帧校准重制）",
        "rawFile": "PA_S19_action_motion_v2.mp4",
        "derivedFile": "PA_S19_action_motion_v2_30fps_mci.mp4",
        "startFile": "S17_v4_START.png",
        "slotFrames30": 14,
    },
    {
        "shotId": "S08",
        "assetId": "PA_S08_MOTION",
        "title": "龙湾生态 · 银瀑流水动态",
        "rawFile": "PA_S08_longwan_motion.mp4",
        "derivedFile": "PA_S08_longwan_motion_30fps_mci.mp4",
        "startFile": "PA_S08_START.png",
        "slotFrames30": 18,
    },
    {
        "shotId": "S09",
        "assetId": "PA_S09_MOTION",
        "title": "化橘红古法七爪 · 炭焙微烟动态",
        "rawFile": "PA_S09_pomelo_motion.mp4",
        "derivedFile": "PA_S09_pomelo_motion_30fps_mci.mp4",
        "startFile": "PA_S09_START.png",
        "slotFrames30": 18,
    },
    {
        "shotId": "S34",
        "assetId": "PA_S34_MOTION",
        "title": "文光塔 · 千秋夜月动态",
        "rawFile": "PA_S34_wenguang_night_motion.mp4",
        "derivedFile": "PA_S34_wenguang_night_motion_30fps_mci.mp4",
        "startFile": "PA_S34_START.png",
        "slotFrames30": 10,
    },
    {
        "shotId": "S35",
        "assetId": "PA_S35_MOTION",
        "title": "破云晨晖山脊 · 云海日出动态",
        "rawFile": "PA_S35_dawn_clouds_motion.mp4",
        "derivedFile": "PA_S35_dawn_clouds_motion_30fps_mci.mp4",
        "startFile": "PA_S35_START.png",
        "slotFrames30": 76,
    },
]


def _font(size: int = 14) -> ImageFont.ImageFont:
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
    streams = info.get("streams", [])
    vs = [s for s in streams if s.get("codec_type") == "video"][0]
    aus = [s for s in streams if s.get("codec_type") == "audio"]
    num, den = (vs.get("r_frame_rate") or "24/1").split("/")
    fps = round(float(num) / max(float(den), 1.0), 4)
    return {
        "codec": vs.get("codec_name", "unknown"),
        "width": int(vs["width"]),
        "height": int(vs["height"]),
        "fps": fps,
        "totalFrames": int(vs.get("nb_read_frames") or vs.get("nb_frames") or 0),
        "durationSec": round(float(info.get("format", {}).get("duration") or 0.0), 4),
        "hasAudio": len(aus) > 0,
        "audioStreamCount": len(aus),
    }


def track_lab_drift(frames: np.ndarray, shot_id: str, sample_step: int = 12) -> dict[str, Any]:
    """Track horizon stability relative to shared 47%/14% reference using Lab detection."""
    n, h, w, _ = frames.shape
    fw, fh = int(CFG["width"]), int(CFG["height"])
    scale_to_out = fw / float(w)
    indices = sorted(set(list(range(0, n, sample_step)) + [min(24, n - 1), n - 1]))
    target_apex_x = float(CFG["apex"]["x"]) * w
    target_apex_y = float(CFG["apex"]["yStart"]) * h
    target_a_src = (float(CFG["apex"]["sagitta"]) * fh / (fw / 2.0) ** 2) * scale_to_out
    cols37 = np.linspace(0.05 * w, 0.95 * w, 37)
    y_tgt = target_apex_y + target_a_src * (cols37 - target_apex_x) ** 2

    rows = []
    for idx in indices:
        det = chd.detect_arc_lab(
            frames[idx],
            crest_range=(0.40, 0.56),
            sag_range=(0.08, 0.22),
            tilt_max_px=20,
        )
        x0, y0 = det["apex"]
        a = det["a"]
        y_fit = y0 + a * (cols37 - x0) ** 2
        mae_out = float(np.mean(np.abs(y_fit - y_tgt)) * scale_to_out)
        rows.append(
            {
                "frame": int(idx),
                "apexXOut": round(x0 * scale_to_out, 2),
                "apexYOut": round(y0 * scale_to_out, 2),
                "maeVsTargetOutPx": round(mae_out, 2),
                "confidence": det["confidence"],
            }
        )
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


def compute_motion_curve(frames: np.ndarray, window_len: int) -> dict[str, Any]:
    """Compute per-frame lower/foreground ROI MAD and find top non-edge action windows."""
    n, h, _, _ = frames.shape
    y0 = int(0.42 * h)
    roi = frames[:, y0:, :, :].astype(np.float32)
    step_mads = np.mean(np.abs(roi[1:] - roi[:-1]), axis=(1, 2, 3))
    per_frame_mad = np.concatenate([[0.0], step_mads])

    win = max(window_len, 24)
    candidates = []
    for s in range(0, max(1, n - win + 1), 6):
        e = min(n, s + win)
        mean_m = float(np.mean(step_mads[max(0, s) : max(1, e - 1)]))
        candidates.append({"start": int(s), "end": int(e), "meanRoiMad": round(mean_m, 3)})
    candidates.sort(key=lambda x: x["meanRoiMad"], reverse=True)
    return {
        "perFrameMad": per_frame_mad,
        "topWindows": candidates[:5],
        "overallMeanRoiMad": round(float(np.mean(step_mads)), 3),
        "peakStepMad": round(float(np.max(step_mads)), 3),
        "peakFrame": int(np.argmax(step_mads) + 1),
    }


def save_12frame_action_strip(
    frames: np.ndarray,
    per_frame_mad: np.ndarray,
    out_path: Path,
    shot_id: str,
    fps: float,
) -> None:
    """Save dense 12-frame action-event contact strip across the full clip."""
    n = len(frames)
    picks = np.linspace(0, n - 1, 12, dtype=int).tolist()
    tw, th = 480, 270
    bar_h = 34
    cols, rows = 4, 3
    sheet = Image.new("RGB", (cols * tw, rows * (th + bar_h)), (14, 17, 22))
    dr = ImageDraw.Draw(sheet)
    f = _font(14)

    fw, fh = float(CFG["width"]), float(CFG["height"])
    coeff = (float(CFG["apex"]["sagitta"]) * fh) / ((fw / 2.0) ** 2)
    arc_pts = [
        (
            int(x),
            int(round((float(CFG["apex"]["yStart"]) * fh + coeff * (x * (fw / tw) - fw / 2.0) ** 2) * (th / fh))),
        )
        for x in range(0, tw + 1, 8)
    ]

    for i, fidx in enumerate(picks):
        r, c = divmod(i, cols)
        x0, y0 = c * tw, r * (th + bar_h)
        tile = Image.fromarray(frames[fidx]).resize((tw, th), Image.Resampling.LANCZOS)
        sheet.paste(tile, (x0, y0 + bar_h))
        dr.line([(x0 + px, y0 + bar_h + py) for px, py in arc_pts], fill=(95, 235, 150), width=2)
        dr.rectangle([x0, y0, x0 + tw, y0 + bar_h], fill=(22, 26, 34))
        dr.text(
            (x0 + 8, y0 + 8),
            f"{shot_id}  f={fidx:03d}/{n} ({fidx/fps:.2f}s)  mad={per_frame_mad[fidx]:.2f}",
            fill=(235, 242, 248),
            font=f,
        )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, quality=92)


def qualify_one(spec: dict[str, Any], skip_mci: bool = False) -> dict[str, Any]:
    sid = spec["shotId"]
    raw_mp4 = RAW_VID_DIR / spec["rawFile"]
    if not raw_mp4.is_file():
        raise FileNotFoundError(f"Missing raw video: {raw_mp4}")

    raw_sha = hashlib.sha256(raw_mp4.read_bytes()).hexdigest()
    raw_meta = probe_video(raw_mp4)
    frames_24, _ = thl.decode_video_frames(raw_mp4)

    start_png = START_DIR / spec["startFile"]
    f0_mae = None
    if start_png.is_file():
        with Image.open(start_png) as sim:
            s_arr = np.asarray(
                sim.convert("RGB").resize((raw_meta["width"], raw_meta["height"]), Image.Resampling.LANCZOS),
                dtype=float,
            )
        f0_mae = round(float(np.mean(np.abs(frames_24[0].astype(float) - s_arr))), 3)

    lock_24 = thl.analyze_frames(frames_24, config=CFG, source_sha256=raw_sha)
    stab_24 = msa.analyze_motion_stability(frames_24, config=CFG, lock_report=lock_24)
    lab_drift = track_lab_drift(frames_24, sid, sample_step=12)

    mci_mp4 = DERIVED_VID_DIR / spec["derivedFile"]
    if not (skip_mci and mci_mp4.is_file() and mci_mp4.stat().st_size > 10000):
        derive_30fps_mci(raw_mp4, mci_mp4)
    mci_sha = hashlib.sha256(mci_mp4.read_bytes()).hexdigest()
    mci_meta = probe_video(mci_mp4)
    frames_30, _ = thl.decode_video_frames(mci_mp4)
    lock_30 = thl.analyze_frames(frames_30, config=CFG, source_sha256=mci_sha)
    stab_30 = msa.analyze_motion_stability(frames_30, config=CFG, lock_report=lock_30)

    curve_30 = compute_motion_curve(frames_30, max(spec["slotFrames30"] + 12, 30))
    strip_path = OUT_REPORT_DIR / f"{sid}_30fps_strip.jpg"
    save_12frame_action_strip(
        frames_30,
        curve_30["perFrameMad"],
        strip_path,
        sid,
        fps=mci_meta["fps"],
    )

    entry = {
        "shotId": sid,
        "assetId": spec["assetId"],
        "title": spec["title"],
        "slotFrames30": spec["slotFrames30"],
        "startFrameFile": str(start_png.relative_to(ROOT)).replace("\\", "/"),
        "rawPath": str(raw_mp4.relative_to(ROOT)).replace("\\", "/"),
        "rawSha256": raw_sha,
        "rawSizeBytes": raw_mp4.stat().st_size,
        "rawProbe": raw_meta,
        "frame0VsStartMaeRgb": f0_mae,
        "thlDrift24": lock_24["driftSummary"],
        "thlStableInterval24": lock_24["stableValidInterval"],
        "labHorizonDrift24": lab_drift,
        "stability24": {
            "motionStatus": stab_24["motionEvaluationStatus"],
            "lockedCameraLocalMotionPreserved": stab_24["lockedCameraLocalMotionPreserved"],
            "duplicateFrameCount": stab_24["duplicateFrameCount"],
            "freezeRuns": stab_24["abnormalFreezeRuns"],
            "periodicCadence": stab_24["periodicCadenceJudder"],
            "metrics": stab_24["metrics"],
            "usableMotionIntervals": stab_24["usableMotionIntervals"],
        },
        "mciPath": str(mci_mp4.relative_to(ROOT)).replace("\\", "/"),
        "mciSha256": mci_sha,
        "mciSizeBytes": mci_mp4.stat().st_size,
        "mciProbe": mci_meta,
        "thlDrift30": lock_30["driftSummary"],
        "thlStableInterval30": lock_30["stableValidInterval"],
        "stability30": {
            "motionStatus": stab_30["motionEvaluationStatus"],
            "lockedCameraLocalMotionPreserved": stab_30["lockedCameraLocalMotionPreserved"],
            "duplicateFrameCount": stab_30["duplicateFrameCount"],
            "freezeRuns": stab_30["abnormalFreezeRuns"],
            "periodicCadence": stab_30["periodicCadenceJudder"],
            "metrics": stab_30["metrics"],
            "usableMotionIntervals": stab_30["usableMotionIntervals"],
        },
        "actionCurve30": {
            "overallMeanRoiMad": curve_30["overallMeanRoiMad"],
            "peakStepMad": curve_30["peakStepMad"],
            "peakFrame": curve_30["peakFrame"],
            "topWindows": curve_30["topWindows"],
        },
        "stripPath": str(strip_path.relative_to(ROOT)).replace("\\", "/"),
    }
    print(
        f"{sid}: raw={raw_meta['width']}x{raw_meta['height']}@{raw_meta['fps']} ({raw_meta['totalFrames']}f, audio={raw_meta['hasAudio']}) "
        f"f0_mae={f0_mae} labMae={lab_drift['meanMaeOutPx']}px (dy={lab_drift['apexYRangeOutPx']}px) "
        f"| mci30={mci_meta['totalFrames']}f stab30={stab_30['motionEvaluationStatus']} "
        f"topWin={curve_30['topWindows'][0] if curve_30['topWindows'] else None}",
        flush=True,
    )
    return entry


def main() -> None:
    parser = argparse.ArgumentParser(description="Qualify Stage 3 Flow videos & export 12-frame action strips.")
    parser.add_argument("--shots", nargs="*", help="Optional subset of shotIds, e.g. S13 S16")
    parser.add_argument("--skip-mci", action="store_true", help="Reuse existing derived 30fps MP4s if present.")
    parser.add_argument("--workers", type=int, default=4, help="Parallel worker processes.")
    args = parser.parse_args()

    OUT_REPORT_DIR.mkdir(parents=True, exist_ok=True)
    results_path = OUT_REPORT_DIR / "stage3_flow_qualification.json"
    summary: dict[str, Any] = (
        json.loads(results_path.read_text(encoding="utf-8"))
        if results_path.is_file()
        else {}
    )

    wanted = set(args.shots) if args.shots else None
    specs = [s for s in STAGE3_CLIPS if not wanted or s["shotId"] in wanted]
    if args.workers <= 1 or len(specs) <= 1:
        for spec in specs:
            entry = qualify_one(spec, skip_mci=args.skip_mci)
            summary[entry["shotId"]] = entry
            results_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    else:
        with ProcessPoolExecutor(max_workers=min(args.workers, len(specs))) as pool:
            futs = {pool.submit(qualify_one, spec, args.skip_mci): spec["shotId"] for spec in specs}
            for fut in as_completed(futs):
                entry = fut.result()
                summary[entry["shotId"]] = entry
                results_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"SAVED {results_path}", flush=True)


if __name__ == "__main__":
    main()
