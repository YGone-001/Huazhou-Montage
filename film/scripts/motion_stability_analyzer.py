#!/usr/bin/env python3
"""MotionStabilityAnalyzer: objective freeze, judder, drift, and local-motion evaluation."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import cv2
import numpy as np

import temporal_horizon_lock as thl


def _find_duplicate_runs(
    dup_flags: np.ndarray, min_run: int = 1
) -> list[dict[str, int]]:
    runs: list[dict[str, int]] = []
    start: int | None = None
    for idx, flag in enumerate(dup_flags):
        if flag and start is None:
            start = idx + 1  # transition idx -> frame idx+1 duplicates frame idx
        elif not flag and start is not None:
            length = (idx + 1) - start
            if length >= min_run:
                runs.append({"startFrame": start, "endFrame": idx + 1, "count": length})
            start = None
    if start is not None:
        length = (len(dup_flags) + 1) - start
        if length >= min_run:
            runs.append(
                {"startFrame": start, "endFrame": len(dup_flags) + 1, "count": length}
            )
    return runs


def _detect_periodic_cadence(
    mad_series: np.ndarray,
    dup_flags: np.ndarray,
    active_motion: bool,
) -> dict[str, Any]:
    """Detect uneven frame-rate sampling / periodic cadence judder without false positives on gentle ripples."""
    n = len(mad_series)
    if not active_motion or n < 8:
        return {"detected": False, "dominantLag": None, "autocorrPeak": 0.0, "dupRatio": 0.0}

    # Case 1: periodic inserted duplicates (e.g. 24->30 pulldown every ~4-5 steps)
    dup_idx = np.where(dup_flags)[0]
    if len(dup_idx) >= 2:
        gaps = np.diff(dup_idx)
        if len(gaps) >= 1 and np.std(gaps) <= 1.25 and 2 <= float(np.mean(gaps)) <= 8:
            return {
                "detected": True,
                "reason": "periodic_duplicate_cadence",
                "dominantLag": round(float(np.mean(gaps)), 2),
                "autocorrPeak": 1.0,
                "dupRatio": round(float(dup_flags.mean()), 4),
            }

    # Case 2: periodic high/low step amplitude oscillation in global or ROI step energy
    centered = mad_series - np.mean(mad_series)
    std = float(np.std(centered))
    rel_cv = std / max(float(np.mean(mad_series)), 1e-6)
    if std < 1e-5 or rel_cv < 0.25:
        return {
            "detected": False,
            "dominantLag": None,
            "autocorrPeak": 0.0,
            "dupRatio": round(float(dup_flags.mean()), 4),
        }

    ac_scores: list[tuple[int, float]] = []
    denom = float(np.dot(centered, centered)) + 1e-9
    for lag in range(2, min(7, n // 2)):
        num = float(np.dot(centered[:-lag], centered[lag:]))
        ac_scores.append((lag, num / denom))

    if not ac_scores:
        return {"detected": False, "dominantLag": None, "autocorrPeak": 0.0, "dupRatio": 0.0}

    best_lag, best_ac = max(ac_scores, key=lambda x: x[1])
    # Require both strong positive periodicity AND alternating dips near zero to avoid flagging wavy smooth motion
    zero_dips = int((mad_series < 0.28 * float(np.median(mad_series[mad_series > 0])) if (mad_series > 0).any() else 0).sum())
    detected = bool(best_ac >= 0.45 and (len(dup_idx) >= 2 or (zero_dips >= 2 and rel_cv >= 0.45)))
    return {
        "detected": detected,
        "reason": "periodic_step_oscillation" if detected else None,
        "dominantLag": int(best_lag) if detected else None,
        "autocorrPeak": round(float(best_ac), 4),
        "dupRatio": round(float(dup_flags.mean()), 4),
    }


def analyze_motion_stability(
    frames: np.ndarray,
    config: dict[str, Any] | None = None,
    lock_report: dict[str, Any] | None = None,
    dup_mad_thresh: float = 0.08,
    dup_flow_p95_thresh: float = 0.06,
    min_eval_flow_p95: float = 0.14,
) -> dict[str, Any]:
    """Evaluate duplicate frames, freezes, periodic judder, drift, arc stability, and usable intervals."""
    n, h, w, _ = frames.shape
    if n < 3:
        return {
            "frameCount": n,
            "motionEvaluationStatus": "INSUFFICIENT_MOTION",
            "usableIntervals": [],
            "notes": "Fewer than 3 frames; cannot assess temporal motion stability.",
        }

    if lock_report is None:
        lock_report = thl.analyze_frames(frames, config=config)

    # Downscale to max 480p width for calibrated dense optical flow + noise resilience
    aw = min(480, w)
    ah = int(round(h * (aw / float(w))))
    gray_seq = np.stack(
        [cv2.cvtColor(cv2.resize(f, (aw, ah), interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2GRAY) for f in frames],
        axis=0,
    )

    tgt = lock_report["targetContract"]
    # Build interior subject mask cleanly BELOW the target parabola (avoid header backdrop & horizon rim itself)
    sx = aw / float(tgt["width"])
    sy = ah / float(tgt["height"])
    xs_grid = np.arange(aw, dtype=float)
    coeff_small = (tgt["sagittaPx"] * sy) / ((tgt["width"] * sx / 2.0) ** 2)
    horizon_small_y = tgt["apexY"] * sy + coeff_small * (xs_grid - tgt["apexX"] * sx) ** 2
    yy = np.arange(ah, dtype=float)[:, None]
    roi_mask = yy >= (horizon_small_y[None, :] + 12.0)
    bg_mask = yy <= np.maximum(horizon_small_y[None, :] - 16.0, 4.0)

    full_mads = np.zeros(n - 1, dtype=float)
    roi_mads = np.zeros(n - 1, dtype=float)
    roi_flow_p95 = np.zeros(n - 1, dtype=float)
    roi_active_frac = np.zeros(n - 1, dtype=float)
    bg_median_flow = np.zeros(n - 1, dtype=float)
    dup_flags = np.zeros(n - 1, dtype=bool)

    for i in range(n - 1):
        g0, g1 = gray_seq[i], gray_seq[i + 1]
        diff = np.abs(g1.astype(np.float32) - g0.astype(np.float32))
        full_mads[i] = float(diff.mean())
        roi_diff = diff[roi_mask] if roi_mask.any() else diff.ravel()
        roi_mads[i] = float(roi_diff.mean())

        flow = cv2.calcOpticalFlowFarneback(
            g0, g1, None, pyr_scale=0.5, levels=2, winsize=13, iterations=2, poly_n=5, poly_sigma=1.1, flags=0
        )
        mag = np.linalg.norm(flow, axis=2)
        roi_mag = mag[roi_mask] if roi_mask.any() else mag.ravel()
        bg_mag = mag[bg_mask] if bg_mask.any() else np.zeros(1)
        roi_flow_p95[i] = float(np.percentile(roi_mag, 95))
        roi_active_frac[i] = float((roi_mag > 0.15).mean())
        bg_median_flow[i] = float(np.median(bg_mag))

        # Both pixel MAD and interior flow must be nearly zero to classify a duplicate/freeze step
        dup_flags[i] = bool(roi_mads[i] < dup_mad_thresh and roi_flow_p95[i] < dup_flow_p95_thresh)

    duplicate_indices = [int(i + 1) for i, d in enumerate(dup_flags) if d]
    freeze_runs = [r for r in _find_duplicate_runs(dup_flags, min_run=2)]
    all_dup_runs = _find_duplicate_runs(dup_flags, min_run=1)

    max_roi_flow = float(np.max(roi_flow_p95))
    median_roi_flow = float(np.median(roi_flow_p95))
    has_sufficient_motion = max_roi_flow >= min_eval_flow_p95
    locked_camera_local_motion = bool(
        has_sufficient_motion
        and float(np.median(bg_median_flow)) < 0.12
        and lock_report["driftSummary"]["apexYRangePx"] <= 8.0
    )

    cadence = _detect_periodic_cadence(roi_mads, dup_flags, active_motion=has_sufficient_motion)

    # Local arc deformation check per frame from TemporalHorizonLock
    per_frame_lock = lock_report["perFrame"]
    horizon_deform_flags = np.array([not r["usable"] for r in per_frame_lock], dtype=bool)
    step_bad = np.zeros(n, dtype=bool)
    for i, d in enumerate(dup_flags):
        if d:
            step_bad[i + 1] = True
    usable_mask = (~horizon_deform_flags) & (~step_bad)

    usable_intervals: list[list[int]] = []
    cur: int | None = None
    for idx, ok in enumerate(usable_mask):
        if ok and cur is None:
            cur = idx
        elif not ok and cur is not None:
            if idx - cur >= 6:
                usable_intervals.append([cur, idx])
            cur = None
    if cur is not None and n - cur >= 6:
        usable_intervals.append([cur, n])

    if not has_sufficient_motion:
        eval_status = "INSUFFICIENT_MOTION"
    elif cadence["detected"] or len(freeze_runs) > 0 or len(usable_intervals) == 0:
        eval_status = "UNSTABLE_OR_DUPLICATED"
    else:
        eval_status = "PASS"

    return {
        "frameCount": n,
        "motionEvaluationStatus": eval_status,
        "lockedCameraLocalMotionPreserved": locked_camera_local_motion,
        "thresholds": {
            "dupMadThresh": dup_mad_thresh,
            "dupFlowP95Thresh": dup_flow_p95_thresh,
            "minEvalFlowP95": min_eval_flow_p95,
        },
        "metrics": {
            "meanFullMad": round(float(full_mads.mean()), 4),
            "meanRoiMad": round(float(roi_mads.mean()), 4),
            "medianRoiFlowP95": round(median_roi_flow, 4),
            "maxRoiFlowP95": round(max_roi_flow, 4),
            "meanRoiActiveFrac": round(float(roi_active_frac.mean()), 4),
            "medianBgFlow": round(float(np.median(bg_median_flow)), 4),
        },
        "duplicateFrameCount": len(duplicate_indices),
        "duplicateFrameIndices": duplicate_indices,
        "duplicateRuns": all_dup_runs,
        "abnormalFreezeRuns": freeze_runs,
        "periodicCadenceJudder": cadence,
        "horizonDriftSummary": lock_report["driftSummary"],
        "horizonUnusableFrames": lock_report["unusableFrames"],
        "usableMotionIntervals": usable_intervals,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze motion stability and cadences on video")
    parser.add_argument("--video", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()

    sha = hashlib.sha256(args.video.read_bytes()).hexdigest()
    frames, _ = thl.decode_video_frames(args.video)
    lock_report = thl.analyze_frames(frames, source_sha256=sha)
    stability = analyze_motion_stability(frames, lock_report=lock_report)
    stability["sourceSha256"] = sha
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(stability, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "motionEvaluationStatus": stability["motionEvaluationStatus"],
        "duplicateFrameIndices": stability["duplicateFrameIndices"],
        "periodicCadenceJudder": stability["periodicCadenceJudder"],
        "usableMotionIntervals": stability["usableMotionIntervals"],
    }, indent=2))


if __name__ == "__main__":
    main()
