#!/usr/bin/env python3
"""TemporalHorizonLock: frame-by-frame shared-horizon tracking, smoothing, and safe stabilization."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw
from scipy.signal import savgol_filter

import register_horizons as registrar

FILM = Path(__file__).resolve().parent.parent
DEFAULT_CFG_PATH = FILM / "data" / "film.config.json"


def decode_video_frames(video_path: Path) -> tuple[np.ndarray, float]:
    """Decode all video frames via ffmpeg into (N, H, W, 3) uint8 array and return fps."""
    probe = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=width,height,r_frame_rate",
                "-of",
                "json",
                str(video_path),
            ],
            text=True,
        )
    )
    stream = probe["streams"][0]
    w, h = int(stream["width"]), int(stream["height"])
    num, den = stream["r_frame_rate"].split("/")
    fps = float(num) / max(float(den), 1.0)
    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(video_path),
            "-fps_mode",
            "passthrough",
            "-pix_fmt",
            "rgb24",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    frames = np.frombuffer(raw, dtype=np.uint8).reshape(-1, h, w, 3).copy()
    return frames, fps


def _measure_frame_horizon(
    frame_rgb: np.ndarray,
    target_apex_x: float,
    target_apex_y: float,
    target_a: float,
    band_half_px: int = 48,
    override_pts: np.ndarray | None = None,
) -> dict[str, Any]:
    """Measure convex horizon on a single RGB frame, anchored around expected horizon."""
    h, w, _ = frame_rgb.shape
    aw = min(640, w)
    sc = aw / float(w)
    ah = int(round(h * sc))
    small = np.asarray(
        Image.fromarray(frame_rgb).resize((aw, ah), Image.Resampling.LANCZOS), dtype=float
    ) / 255.0
    gray = small @ np.array([0.299, 0.587, 0.114])

    if override_pts is not None and len(override_pts) >= 5:
        pts_fit = np.column_stack((override_pts, np.ones(len(override_pts))))
        a, x0, y0, inl, rms, _ = registrar.fit_parabola(pts_fit)
        coverage = 1.0
        span_frac = float(
            (override_pts[:, 0].max() - override_pts[:, 0].min()) / max(w, 1)
        )
    else:
        k_edge = max(6, int(0.032 * ah))
        raw_pts = registrar.column_edges(
            gray, small, k=k_edge, min_y=0.12
        )
        # Refine rising shoulder (0.6 * max in column_edges) to the exact local step edge peak
        if len(raw_pts) > 0:
            diff_y = np.linalg.norm(small[2:] - small[:-2], axis=2)  # central vertical gradient (ah-2, aw)
            refined = []
            for rx, ry, rw in raw_pts:
                cx = int(rx)
                y_lo = max(1, int(ry) - 2)
                y_hi = min(ah - 2, int(ry) + k_edge + 2)
                if y_hi > y_lo:
                    peak_y = y_lo + int(np.argmax(diff_y[y_lo - 1 : y_hi - 1, cx]))
                else:
                    peak_y = int(ry)
                refined.append((rx, float(peak_y), rw))
            raw_pts = np.asarray(refined, dtype=float)
        if len(raw_pts) < 12:
            return {
                "apexX": float(target_apex_x),
                "apexY": float(target_apex_y),
                "a": float(target_a),
                "sagittaPx": float(target_a * (w / 2.0) ** 2),
                "coverage": 0.0,
                "spanFrac": 0.0,
                "inliers": 0.0,
                "rmsPx": 999.0,
                "confidence": 0.0,
                "validArcPct": 0.0,
            }
        # Reject text/steam far away from expected horizon band when anchor is known
        pts_src = np.column_stack(
            (raw_pts[:, 0] / sc, raw_pts[:, 1] / sc, raw_pts[:, 2])
        )
        expected_y = target_apex_y + target_a * (pts_src[:, 0] - target_apex_x) ** 2
        band_mask = np.abs(pts_src[:, 1] - expected_y) <= band_half_px
        band_pts = pts_src[band_mask]
        coverage = float(len(band_pts) / max(aw, 1))
        if len(band_pts) < max(20, int(0.15 * aw)):
            return {
                "apexX": float(target_apex_x),
                "apexY": float(target_apex_y),
                "a": float(target_a),
                "sagittaPx": float(target_a * (w / 2.0) ** 2),
                "coverage": round(coverage, 4),
                "spanFrac": 0.0,
                "inliers": 0.0,
                "rmsPx": 999.0,
                "confidence": 0.0,
                "validArcPct": round(coverage * 100.0, 2),
            }
        span_frac = float((band_pts[:, 0].max() - band_pts[:, 0].min()) / max(w, 1))
        a, x0, y0, inl, rms, keep = registrar.fit_parabola(band_pts)
        kept_pts = band_pts[keep]
        coverage = float(len(kept_pts) / max(aw, 1))

    sagitta_px = float(a * (w / 2.0) ** 2)
    target_sagitta = float(target_a * (w / 2.0) ** 2)
    curv_err = abs(sagitta_px - target_sagitta) / max(target_sagitta, 1.0)
    conf = (
        max(0.0, min(1.0, coverage / 0.75))
        * max(0.0, min(1.0, inl / 0.85))
        * max(0.0, 1.0 - max(0.0, rms - 1.5) / 14.0)
        * max(0.0, 1.0 - max(0.0, curv_err - 0.06) / 0.45)
    )
    return {
        "apexX": float(x0),
        "apexY": float(y0),
        "a": float(a),
        "sagittaPx": sagitta_px,
        "coverage": round(coverage, 4),
        "spanFrac": round(span_frac, 4),
        "inliers": round(float(inl), 4),
        "rmsPx": round(float(rms), 3),
        "confidence": round(float(conf), 4),
        "validArcPct": round(coverage * 100.0, 2),
    }


def _longest_true_run(flags: np.ndarray) -> tuple[int, int] | None:
    best_len = 0
    best_span: tuple[int, int] | None = None
    cur_start: int | None = None
    for idx, ok in enumerate(flags):
        if ok and cur_start is None:
            cur_start = idx
        elif not ok and cur_start is not None:
            if idx - cur_start > best_len:
                best_len = idx - cur_start
                best_span = (cur_start, idx)
            cur_start = None
    if cur_start is not None and len(flags) - cur_start > best_len:
        best_span = (cur_start, len(flags))
    return best_span


def analyze_frames(
    frames: np.ndarray,
    config: dict[str, Any] | None = None,
    source_sha256: str | None = None,
    anchor_reg: dict[str, Any] | None = None,
    edge_samples_payload: dict[str, Any] | None = None,
    max_crop_frac: float = 0.08,
    min_confidence: float = 0.48,
    max_sagitta_drift_px: float = 16.0,
) -> dict[str, Any]:
    """Track, smooth, and compute safe translation + uniform-scale stabilization for a sequence."""
    cfg = config or json.loads(DEFAULT_CFG_PATH.read_text(encoding="utf-8"))
    n_frames, h, w, _ = frames.shape
    fw, fh = int(cfg["width"]), int(cfg["height"])

    # Fingerprint binding verification for anchor/edge overrides
    override_rejected_reason: str | None = None
    override_pts: np.ndarray | None = None
    if edge_samples_payload:
        bound_hash = edge_samples_payload.get("sha256")
        if source_sha256 and bound_hash != source_sha256:
            override_rejected_reason = (
                f"Fingerprint mismatch: override sha256={bound_hash!r} != source sha256={source_sha256!r}; invalidated."
            )
        elif edge_samples_payload.get("points"):
            override_pts = np.asarray(edge_samples_payload["points"], dtype=float)

    if anchor_reg and source_sha256 and anchor_reg.get("sourceHash") and anchor_reg["sourceHash"] != source_sha256:
        override_rejected_reason = (
            f"Anchor registration sourceHash mismatch ({anchor_reg['sourceHash']} != {source_sha256}); ignored."
        )
        anchor_reg = None

    # Target parabola in source-video pixel coordinates
    src_scale_to_out = fw / float(w)
    target_apex_x = float(cfg["apex"]["x"]) * w
    target_apex_y = float(cfg["apex"]["yStart"]) * h
    target_sagitta_out = float(cfg["apex"]["sagitta"]) * fh
    target_a_src = (target_sagitta_out / (fw / 2.0) ** 2) * src_scale_to_out
    if anchor_reg:
        target_apex_x = float(anchor_reg.get("apex", [target_apex_x, target_apex_y])[0])
        target_apex_y = float(anchor_reg.get("apex", [target_apex_x, target_apex_y])[1])

    raw_rows = [
        _measure_frame_horizon(
            frames[i],
            target_apex_x=target_apex_x,
            target_apex_y=target_apex_y,
            target_a=target_a_src,
            override_pts=override_pts if i == 0 else None,
        )
        for i in range(n_frames)
    ]

    xs = np.array([r["apexX"] for r in raw_rows], dtype=float)
    ys = np.array([r["apexY"] for r in raw_rows], dtype=float)
    sagittas = np.array([r["sagittaPx"] for r in raw_rows], dtype=float)
    confs = np.array([r["confidence"] for r in raw_rows], dtype=float)

    # Smooth only using high-confidence observations; linearly interpolate occluded frames first
    good = confs >= min_confidence
    idx_all = np.arange(n_frames)
    if good.sum() >= 2:
        xs_interp = np.interp(idx_all, idx_all[good], xs[good])
        ys_interp = np.interp(idx_all, idx_all[good], ys[good])
        sag_interp = np.interp(idx_all, idx_all[good], sagittas[good])
    else:
        xs_interp, ys_interp, sag_interp = xs.copy(), ys.copy(), sagittas.copy()

    win = min(7, n_frames if n_frames % 2 == 1 else n_frames - 1)
    if win >= 5:
        xs_smooth = savgol_filter(xs_interp, window_length=win, polyorder=2)
        ys_smooth = savgol_filter(ys_interp, window_length=win, polyorder=2)
        sag_smooth = savgol_filter(sag_interp, window_length=win, polyorder=2)
    else:
        xs_smooth, ys_smooth, sag_smooth = xs_interp, ys_interp, sag_interp

    # Stabilization corrections ONLY allow uniform scale + translation inside safe crop bounds
    target_sag_src = target_a_src * (w / 2.0) ** 2
    per_frame: list[dict[str, Any]] = []
    usable_flags = np.zeros(n_frames, dtype=bool)
    unusable_reasons: dict[int, list[str]] = {}

    for i, row in enumerate(raw_rows):
        reasons: list[str] = []
        if row["confidence"] < min_confidence:
            reasons.append(f"low_confidence({row['confidence']:.2f}<{min_confidence})")
        if row["coverage"] < 0.45:
            reasons.append(f"occluded_arc(coverage={row['coverage']:.2f}<0.45)")
        if abs(row["sagittaPx"] - target_sag_src) > max_sagitta_drift_px:
            reasons.append(
                f"curvature_deformation(|dSag|={abs(row['sagittaPx'] - target_sag_src):.1f}>{max_sagitta_drift_px})"
            )

        # Solve uniform scale + translation to pull smoothed horizon back to target
        raw_dscale = float(sag_smooth[i] / max(target_sag_src, 1e-6))
        dscale = float(np.clip(raw_dscale, 1.0 - max_crop_frac, 1.0 + max_crop_frac))
        # Ensure scaled frame still covers 1920x1080 with <= max_crop_frac zoom overhead
        dx_src = target_apex_x - xs_smooth[i] * dscale
        dy_src = target_apex_y - ys_smooth[i] * dscale
        dx_out = dx_src * src_scale_to_out
        dy_out = dy_src * src_scale_to_out

        # Compute residual horizon MAE after uniform scale + translation vs target (before crop clamp)
        cols = np.linspace(0.05 * w, 0.95 * w, 37)
        a_meas = row["a"]
        y_corr = (
            target_apex_y
            + dy_src * 0.0  # stabilized frame shifts row apex to target_apex
            + (a_meas / max(dscale, 1e-6)) * (cols - target_apex_x) ** 2
            + (row["apexY"] * dscale + dy_src - target_apex_y)
        )
        y_tgt = target_apex_y + target_a_src * (cols - target_apex_x) ** 2
        corr_mae_px = float(np.mean(np.abs(y_corr - y_tgt)) * src_scale_to_out)

        uncorrected_y = row["apexY"] + a_meas * (cols - row["apexX"]) ** 2
        raw_mae_px = float(np.mean(np.abs(uncorrected_y - y_tgt)) * src_scale_to_out)

        if abs(raw_dscale - 1.0) > max_crop_frac or abs(dx_out) > w * max_crop_frac or abs(dy_out) > h * max_crop_frac:
            reasons.append("exceeds_safe_crop_bound")

        usable = len(reasons) == 0
        usable_flags[i] = usable
        if reasons:
            unusable_reasons[i] = reasons

        per_frame.append(
            {
                "frame": i,
                "rawApexX": round(row["apexX"], 2),
                "rawApexY": round(row["apexY"], 2),
                "smoothedApexX": round(float(xs_smooth[i]), 2),
                "smoothedApexY": round(float(ys_smooth[i]), 2),
                "sagittaPx": round(row["sagittaPx"] * src_scale_to_out, 2),
                "coverage": row["coverage"],
                "rmsPx": row["rmsPx"],
                "confidence": row["confidence"],
                "rawTargetMaePx": round(raw_mae_px, 2),
                "stabilizedTargetMaePx": round(corr_mae_px, 2),
                "dx": round(float(dx_out), 2),
                "dy": round(float(dy_out), 2),
                "dScale": round(float(dscale), 5),
                "usable": usable,
                "reasons": reasons,
            }
        )

    best_span = _longest_true_run(usable_flags)
    unusable_indices = [i for i, ok in enumerate(usable_flags) if not ok]
    valid_rows = [r for r in per_frame if r["usable"]] or per_frame

    return {
        "sourceSha256": source_sha256,
        "overrideRejectedReason": override_rejected_reason,
        "resolution": [w, h],
        "frameCount": n_frames,
        "targetContract": {
            "width": fw,
            "height": fh,
            "apexX": fw * cfg["apex"]["x"],
            "apexY": fh * cfg["apex"]["yStart"],
            "sagittaPx": target_sagitta_out,
        },
        "driftSummary": {
            "apexXRangePx": round(float((xs.max() - xs.min()) * src_scale_to_out), 2),
            "apexYRangePx": round(float((ys.max() - ys.min()) * src_scale_to_out), 2),
            "sagittaRangePx": round(float((sagittas.max() - sagittas.min()) * src_scale_to_out), 2),
            "meanRawMaePx": round(float(np.mean([r["rawTargetMaePx"] for r in valid_rows])), 2),
            "meanStabilizedMaePx": round(float(np.mean([r["stabilizedTargetMaePx"] for r in valid_rows])), 2),
            "usableFrameCount": int(usable_flags.sum()),
        },
        "stableValidInterval": list(best_span) if best_span else None,
        "unusableFrames": unusable_indices,
        "perFrame": per_frame,
    }


def save_diagnostic_sheet(frames: np.ndarray, report: dict[str, Any], out_path: Path) -> None:
    """Render a compact contact sheet sampling keyframes with tracked vs target horizon overlays."""
    n = len(frames)
    picks = sorted(set(np.linspace(0, n - 1, min(8, n), dtype=int).tolist()))
    tw, th = 480, 270
    cols = 4
    rows = (len(picks) + cols - 1) // cols
    sheet = Image.new("RGB", (tw * cols, th * rows), "#101419")
    tgt = report["targetContract"]
    w_src, h_src = report["resolution"]
    sx, sy = tw / w_src, th / h_src
    xs_out = np.arange(tw)
    coeff = tgt["sagittaPx"] / (tgt["width"] / 2.0) ** 2
    target_y = (tgt["apexY"] + coeff * (xs_out / (tw / tgt["width"]) - tgt["apexX"]) ** 2) * (th / tgt["height"])

    for idx, fidx in enumerate(picks):
        tile = Image.fromarray(frames[fidx]).resize((tw, th), Image.Resampling.LANCZOS)
        draw = ImageDraw.Draw(tile)
        draw.line(list(zip(xs_out.tolist(), target_y.tolist())), fill="#9cef69", width=1)
        info = report["perFrame"][fidx]
        color = "#5ee8ff" if info["usable"] else "#ff6b61"
        draw.rectangle((6, 6, 300, 30), fill=(15, 18, 23))
        draw.text(
            (12, 11),
            f"f{fidx:03d} conf={info['confidence']:.2f} mae={info['stabilizedTargetMaePx']:.1f}px {'OK' if info['usable'] else 'SKIP'}",
            fill=color,
        )
        r, c = divmod(idx, cols)
        sheet.paste(tile, (c * tw, r * th))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, format="JPEG", quality=92)


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze and temporally lock shared horizon on video")
    parser.add_argument("--video", required=True, type=Path)
    parser.add_argument("--config", type=Path, default=DEFAULT_CFG_PATH)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--sheet", type=Path, default=None)
    args = parser.parse_args()

    sha256 = hashlib.sha256(args.video.read_bytes()).hexdigest()
    cfg = json.loads(args.config.read_text(encoding="utf-8"))
    frames, _ = decode_video_frames(args.video)
    report = analyze_frames(frames, config=cfg, source_sha256=sha256)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if args.sheet:
        save_diagnostic_sheet(frames, report, args.sheet)
    print(json.dumps(report["driftSummary"], indent=2))
    print("stableValidInterval:", report["stableValidInterval"])


if __name__ == "__main__":
    main()
