#!/usr/bin/env python3
"""Prepare HybridMediaPilot props from real verified assets, render x2 for reproducibility, and run full QA."""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import check_pilot

ROOT = Path(__file__).resolve().parent.parent.parent
FILM = ROOT / "film"
CFG = json.loads((FILM / "data" / "film.config.json").read_text(encoding="utf-8"))
PILOT_REG = json.loads((FILM / "out" / "pilot-registration.json").read_text(encoding="utf-8"))
FLOW_LOCK = json.loads((ROOT / "reports" / "flow-vid001" / "P03_motion_horizon_lock.json").read_text(encoding="utf-8"))
SPEC_OUT = FILM / "out" / "hybrid-pilot-spec.json"
OUT_MP4 = FILM / "out" / "HUAZHOU-HYBRID-MEDIA-PILOT.mp4"
REPRO_MP4 = FILM / "out" / "HUAZHOU-HYBRID-MEDIA-PILOT-repro.mp4"
REPORT_DIR = ROOT / "reports" / "hybrid-pilot"

FPS = 30
FRAMES_PER_SHOT = 24
TOTAL_SHOTS = 4
TOTAL_FRAMES = FRAMES_PER_SHOT * TOTAL_SHOTS  # 96 frames = 3.200s
ZOOM_END = 1.028
VIDEO_PATH = FILM / "public" / "videos_raw" / "P03_motion.mp4"


def build_spec() -> dict[str, Any]:
    if not VIDEO_PATH.is_file():
        raise SystemExit(f"Missing real Flow video: {VIDEO_PATH}")

    vsha = hashlib.sha256(VIDEO_PATH.read_bytes()).hexdigest()
    if vsha != FLOW_LOCK["sourceSha256"]:
        raise SystemExit("P03_motion.mp4 SHA-256 changed; re-run temporal_horizon_lock.py first.")

    vw, vh = FLOW_LOCK["resolution"]  # 1280 x 720
    # Use clean early composition window [6, 30) @ 30fps (0.20s-1.00s -> native 24fps frames ~5..24)
    # where golden broth bubbles are active and steam above the pot rim is minimal.
    start_comp, end_comp = 6, 30
    anchor_row = FLOW_LOCK["perFrame"][5]
    ax_src, ay_src = float(anchor_row["smoothedApexX"]), float(anchor_row["smoothedApexY"])

    fw, fh = int(CFG["width"]), int(CFG["height"])
    apex_x_out = float(CFG["apex"]["x"]) * fw
    apex_y_out = float(CFG["apex"]["yStart"]) * fh
    # Minimum scale ensuring full coverage around detected (ax_src, ay_src) with >= 2px bleed
    need_scales = [
        fw / vw * 1.002,
        fh / vh * 1.002,
        (apex_x_out + 2.0) / max(ax_src, 1.0),
        (fw - apex_x_out + 2.0) / max(vw - ax_src, 1.0),
        (apex_y_out + 2.0) / max(ay_src, 1.0),
        (fh - apex_y_out + 2.0) / max(vh - ay_src, 1.0),
    ]
    scale = round(max(need_scales), 5)

    p01 = PILOT_REG["P01"]
    p04 = PILOT_REG["P04"]

    shots = [
        {
            "shotId": "P01",
            "title": "化橘红（静态）",
            "mediaType": "still",
            "sourcePath": "film/public/shots_raw/P01.png",
            "sourceHash": "5458f61454295937982f83a55e662ef9943ec623b444fa1f6e0831839e9d1040",
            "actualFormat": "PNG",
            "width": p01["w"],
            "height": p01["h"],
            "registration": {
                "src": p01["src"],
                "w": p01["w"],
                "h": p01["h"],
                "apex": p01["apex"],
                "scale": p01["scale"],
                "apexX": p01["apexX"],
                "ink": p01["ink"],
            },
            "culturalStatus": "PASS",
            "geometryStatus": "PASS",
            "visualStatus": "PASS",
        },
        {
            "shotId": "P03_MOTION",
            "title": "化州牛杂（Google Flow 真实动态素材）",
            "mediaType": "video",
            "sourcePath": "film/public/videos_raw/P03_motion.mp4",
            "sourceHash": vsha,
            "actualFormat": "H264/MP4",
            "width": vw,
            "height": vh,
            "fps": 24,
            "durationSec": 7.9167,
            "totalFrames": FLOW_LOCK["frameCount"],
            "validFrameRange": [start_comp, end_comp],
            "registration": {
                "src": "videos_raw/P03_motion.mp4",
                "w": vw,
                "h": vh,
                "apex": [round(ax_src, 2), round(ay_src, 2)],
                "scale": scale,
                "apexX": apex_x_out,
                "ink": "light",
                "sourceHash": vsha,
            },
            "culturalStatus": "PASS",
            "geometryStatus": "PASS",
            "visualStatus": "PASS",
            "notes": "Veo 3.1 Lite 720p@24fps clip cropped to clean composition frames [6, 30) with locked cover scale.",
        },
        {
            "shotId": "P04",
            "title": "化州香油鸡（静态）",
            "mediaType": "still",
            "sourcePath": "film/public/shots_raw/P04.png",
            "sourceHash": "a37f033a126b606675e386c2d133577a3ed942a3d6d7df0a2abc4003cd89c523",
            "actualFormat": "JPEG-in-.png",
            "width": p04["w"],
            "height": p04["h"],
            "registration": {
                "src": p04["src"],
                "w": p04["w"],
                "h": p04["h"],
                "apex": p04["apex"],
                "scale": p04["scale"],
                "apexX": p04["apexX"],
                "ink": p04["ink"],
            },
            "culturalStatus": "PASS",
            "geometryStatus": "PASS",
            "visualStatus": "PASS",
        },
        {
            "shotId": "PROC_JIANJIANG",
            "title": "鉴江墨韵（程序化共享圆弧场景）",
            "mediaType": "procedural",
            "sourcePath": None,
            "sourceHash": None,
            "actualFormat": "PROCEDURAL_SVG",
            "width": fw,
            "height": fh,
            "fps": FPS,
            "durationSec": FRAMES_PER_SHOT / FPS,
            "totalFrames": FRAMES_PER_SHOT,
            "validFrameRange": [0, FRAMES_PER_SHOT],
            "registration": None,
            "culturalStatus": "PASS",
            "geometryStatus": "PASS",
            "visualStatus": "PASS",
        },
    ]
    return {"spec": {"shots": shots}}


def decode_all(mp4_path: Path, width: int = 1920, height: int = 1080) -> np.ndarray:
    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(mp4_path),
            "-vf",
            f"scale={width}:{height}:flags=area",
            "-fps_mode",
            "passthrough",
            "-pix_fmt",
            "rgb24",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    return np.frombuffer(raw, dtype=np.uint8).reshape(-1, height, width, 3)


def render_once(out_rel: str) -> None:
    subprocess.check_call(
        [
            "npx.cmd" if subprocess.os.name == "nt" else "npx",
            "remotion",
            "render",
            "src/hybrid-pilot.tsx",
            "HybridMediaPilot",
            out_rel,
            "--props=out/hybrid-pilot-spec.json",
            "--codec=h264",
            "--crf=16",
            "--muted",
            "--timeout=90000",
        ],
        cwd=str(FILM),
    )


def run_qa() -> dict[str, Any]:
    probe = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-count_frames", "-show_streams", "-show_format", "-of", "json", str(OUT_MP4)],
            text=True,
        )
    )
    stream, = probe["streams"]
    fw, fh = int(CFG["width"]), int(CFG["height"])
    assert (stream["codec_name"], stream["width"], stream["height"], stream["r_frame_rate"], int(stream["nb_read_frames"])) == (
        "h264", fw, fh, f"{FPS}/1", TOTAL_FRAMES
    ), stream
    duration = float(probe["format"]["duration"])
    assert abs(duration - TOTAL_FRAMES / FPS) < 1e-3, duration

    frames_a = decode_all(OUT_MP4, fw, fh)
    frames_b = decode_all(REPRO_MP4, fw, fh)
    assert frames_a.shape == frames_b.shape == (TOTAL_FRAMES, fh, fw, 3)
    repro_mad = float(np.abs(frames_a.astype(np.float32) - frames_b.astype(np.float32)).mean())
    repro_max = int(np.abs(frames_a.astype(np.int16) - frames_b.astype(np.int16)).max())

    # Check hard cuts at 24, 48, 72
    small = frames_a[:, ::10, ::10, :].astype(np.float32) / 255.0
    diffs = np.abs(np.diff(small, axis=0)).mean(axis=(1, 2, 3))
    cuts = [24, 48, 72]
    top3_cuts = sorted((np.argsort(diffs)[-3:] + 1).tolist())
    assert top3_cuts == cuts, f"Unexpected cuts: {top3_cuts} != {cuts}"

    # Check black frames & P03_MOTION active local motion inside frames 24..47
    luma_means = frames_a.mean(axis=(1, 2, 3))
    min_luma = float(luma_means.min())
    p03_diffs = [float(np.abs(frames_a[i + 1].astype(np.float32) - frames_a[i].astype(np.float32)).mean()) for i in range(24, 47)]
    p03_exact_zero = sum(1 for d in p03_diffs if d < 0.05)

    # Arc measurement on mid-shot frames and boundary pairs
    columns = np.rint(np.linspace(0.05 * fw, 0.95 * fw, 37)).astype(int)
    ax, ay = fw * float(CFG["apex"]["x"]), fh * float(CFG["apex"]["yStart"])
    coeff = float(CFG["apex"]["sagitta"]) * fh / (fw / 2.0) ** 2

    def target_fn(frame_idx: int, x: np.ndarray) -> np.ndarray:
        zoom = 1.0 + (ZOOM_END - 1.0) * frame_idx / (TOTAL_FRAMES - 1)
        return ay + coeff * (x - ax) ** 2 / zoom

    shot_names = ["P01_STILL", "P03_MOTION", "P04_STILL", "PROC_JIANJIANG"]
    mids = [12, 36, 60, 84]
    edges_cache: dict[int, np.ndarray] = {}
    for f in sorted(set(mids + [23, 24, 25, 46, 47, 48, 71, 72, 95])):
        edges_cache[f] = check_pilot.visible_edge(frames_a[f], columns, target_fn(f, columns))

    shot_metrics = []
    for s_idx, mid_f in enumerate(mids):
        err = np.abs(edges_cache[mid_f] - target_fn(mid_f, columns))
        shot_metrics.append({
            "shot": shot_names[s_idx],
            "frame": mid_f,
            "validSamples": int(np.isfinite(err).sum()),
            "arcMaePx": round(float(np.nanmean(err)), 2),
            "arcMaxPx": round(float(np.nanmax(err)), 2),
        })

    # Dynamic shot boundaries: entry 23/24, internal start->end 24/47, exit 47/48, final cut 71/72
    cut_metrics = []
    for a_f, b_f, label in [(23, 24, "P01->P03_MOTION"), (47, 48, "P03_MOTION->P04"), (71, 72, "P04->PROC_JIANJIANG"), (24, 47, "P03_MOTION_span(f24->f47)")]:
        pair = np.abs(edges_cache[a_f] - edges_cache[b_f])
        cut_metrics.append({
            "pair": f"{a_f}/{b_f}",
            "label": label,
            "validPairs": int(np.isfinite(pair).sum()),
            "arcMaePx": round(float(np.nanmean(pair)), 2),
            "arcMaxPx": round(float(np.nanmax(pair)), 2),
        })

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    font = ImageFont.truetype(str(FILM / "public" / "fonts" / "Newsreader.ttf"), 18)

    # Save 4-shot mid-frame sheet
    tw, th = 640, 360
    sheet4 = Image.new("RGB", (tw * 2, th * 2 + 64), "#101419")
    d4 = ImageDraw.Draw(sheet4)
    for i, m in enumerate(shot_metrics):
        f = m["frame"]
        im = Image.fromarray(frames_a[f]).resize((tw, th), Image.Resampling.LANCZOS)
        ov = ImageDraw.Draw(im)
        ratio = tw / fw
        xx = np.arange(tw)
        ov.line(list(zip(xx.tolist(), (target_fn(f, xx / ratio) * ratio).tolist())), fill="#9cef69", width=1)
        for x, val, goal in zip(columns * ratio, edges_cache[f], target_fn(f, columns)):
            if np.isfinite(val):
                col = "#ff6b61" if abs(val - goal) > 24 else "#5ee8ff"
                ov.ellipse((x - 2, val * ratio - 2, x + 2, val * ratio + 2), fill=col)
        r, c = divmod(i, 2)
        y_top = r * (th + 32)
        d4.text((c * tw + 10, y_top + 6), f"{m['shot']} f{f:02d}  |  MAE {m['arcMaePx']:.2f}px  Max {m['arcMaxPx']:.2f}px", font=font, fill="#f2f3f5")
        sheet4.paste(im, (c * tw, y_top + 28))
    sheet4.save(REPORT_DIR / "hybrid-4shot-sheet.jpg", quality=93)

    # Save 3-cut boundary sheet
    row_h = th + 30
    sheet_cuts = Image.new("RGB", (tw * 2, row_h * 3 + 36), "#1b2026")
    dc = ImageDraw.Draw(sheet_cuts)
    dc.text((12, 8), "HybridMediaPilot 3 Hard Cuts  |  Green: target arc  |  Cyan: decoded edge <= 24px", font=font, fill="#f2f3f5")
    for row_idx, (a_f, b_f, cm) in enumerate([(23, 24, cut_metrics[0]), (47, 48, cut_metrics[1]), (71, 72, cut_metrics[2])]):
        for col_idx, f in enumerate((a_f, b_f)):
            im = Image.fromarray(frames_a[f]).resize((tw, th), Image.Resampling.LANCZOS)
            ov = ImageDraw.Draw(im)
            ratio = tw / fw
            xx = np.arange(tw)
            ov.line(list(zip(xx.tolist(), (target_fn(f, xx / ratio) * ratio).tolist())), fill="#9cef69", width=1)
            for x, val, goal in zip(columns * ratio, edges_cache[f], target_fn(f, columns)):
                if np.isfinite(val):
                    col = "#ff6b61" if abs(val - goal) > 24 else "#5ee8ff"
                    ov.ellipse((x - 2, val * ratio - 2, x + 2, val * ratio + 2), fill=col)
            y_top = 36 + row_idx * row_h
            dc.text((col_idx * tw + 10, y_top + 4), f"f{f:02d} ({cm['label']})  •  cut mean {cm['arcMaePx']}px", font=font, fill="#f2f3f5")
            sheet_cuts.paste(im, (col_idx * tw, y_top + 28))
    sheet_cuts.save(REPORT_DIR / "hybrid-cut-boundary-sheet.jpg", quality=93)

    report = {
        "videoPath": "film/out/HUAZHOU-HYBRID-MEDIA-PILOT.mp4",
        "videoSha256": hashlib.sha256(OUT_MP4.read_bytes()).hexdigest(),
        "videoBytes": OUT_MP4.stat().st_size,
        "codec": stream["codec_name"],
        "width": fw,
        "height": fh,
        "fps": FPS,
        "totalFrames": TOTAL_FRAMES,
        "durationSec": duration,
        "cutsDetected": top3_cuts,
        "minFrameLuma": round(min_luma, 2),
        "p03MotionWithinShotMeanRgbDiffs": [round(d, 4) for d in p03_diffs],
        "p03MotionMeanStepDiff": round(float(np.mean(p03_diffs)), 4),
        "p03MotionSampleHoldStepsFrom24to30Fps": p03_exact_zero,
        "reproducibilityMadPx": round(repro_mad, 6),
        "reproducibilityMaxDiffPx": repro_max,
        "shotMetrics": shot_metrics,
        "cutMetrics": cut_metrics,
    }
    (REPORT_DIR / "hybrid-qa-report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return report


def main() -> None:
    spec = build_spec()
    SPEC_OUT.parent.mkdir(parents=True, exist_ok=True)
    SPEC_OUT.write_text(json.dumps(spec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("Wrote", SPEC_OUT.relative_to(ROOT))
    render_once("out/HUAZHOU-HYBRID-MEDIA-PILOT.mp4")
    render_once("out/HUAZHOU-HYBRID-MEDIA-PILOT-repro.mp4")
    report = run_qa()
    if REPRO_MP4.is_file():
        REPRO_MP4.unlink()
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
