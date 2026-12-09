#!/usr/bin/env python3
"""Controllable synthetic verification suite (SYNTHETIC EVIDENCE ONLY) for Mixed-Media modules."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, ImageDraw

FILM = Path(__file__).resolve().parent.parent
ROOT = FILM.parent
sys.path.insert(0, str(FILM / "scripts"))

import asset_registry  # noqa: E402
import motion_stability_analyzer as msa  # noqa: E402
import register_pilot  # noqa: E402
import temporal_horizon_lock as thl  # noqa: E402

CFG = json.loads((FILM / "data" / "film.config.json").read_text(encoding="utf-8"))
OUT_REPORT = ROOT / "reports" / "mixed-media-tests" / "synthetic-test-results.json"


def _make_synthetic_horizon_frame(
    t: float,
    w: int = 960,
    h: int = 540,
    dx: float = 0.0,
    dy: float = 0.0,
    scale: float = 1.0,
    ripple_amp: float = 1.0,
    occlude: bool = False,
) -> np.ndarray:
    """Render clean synthetic pot horizon matching 47% apex / 14% sagitta with interior broth ripples."""
    scale_x = w / float(CFG["width"])
    scale_y = h / float(CFG["height"])
    ax = CFG["apex"]["x"] * w + dx * scale_x
    ay = CFG["apex"]["yStart"] * h + dy * scale_y
    sag_px = CFG["apex"]["sagitta"] * h * scale
    coeff = sag_px / (w / 2.0) ** 2

    xs = np.arange(w, dtype=np.float32)
    ys = np.arange(h, dtype=np.float32)[:, None]
    horizon_y = ay + coeff * (xs - ax) ** 2

    frame = np.zeros((h, w, 3), dtype=np.uint8)
    # Dark calm studio background above horizon
    above = ys < horizon_y[None, :]
    frame[:, :, 0] = np.where(above, 16, 138)
    frame[:, :, 1] = np.where(above, 26, 98)
    frame[:, :, 2] = np.where(above, 42, 48)

    # Bright stainless rim band right along horizon_y
    rim_band = (ys >= horizon_y[None, :]) & (ys < horizon_y[None, :] + 14.0)
    frame[rim_band] = (205, 208, 212)

    # Gentle localized interior broth wave modulation well below the pot rim
    interior = ys >= (horizon_y[None, :] + 22.0)
    if ripple_amp > 0:
        wave = (
            18.0
            * ripple_amp
            * np.sin(0.055 * xs[None, :] + 0.55 * t)
            * np.cos(0.065 * ys - 0.35 * t)
        )
        base_g = np.clip(frame[:, :, 1].astype(np.float32) + wave, 0, 255).astype(np.uint8)
        base_r = np.clip(frame[:, :, 0].astype(np.float32) + wave * 1.1, 0, 255).astype(np.uint8)
        frame[:, :, 0] = np.where(interior, base_r, frame[:, :, 0])
        frame[:, :, 1] = np.where(interior, base_g, frame[:, :, 1])

    if occlude:
        # Large steam/object cloud covering middle 55% of the primary horizon arc
        pil = Image.fromarray(frame)
        draw = ImageDraw.Draw(pil)
        draw.ellipse((int(w * 0.16), int(h * 0.24), int(w * 0.84), int(h * 0.72)), fill=(16, 26, 42))
        frame = np.asarray(pil, dtype=np.uint8)

    return frame


def test_1_zero_drift_locked_camera_local_ripple() -> dict:
    frames = np.stack([_make_synthetic_horizon_frame(t=i, ripple_amp=1.0) for i in range(24)], axis=0)
    lock = thl.analyze_frames(frames, config=CFG)
    stab = msa.analyze_motion_stability(frames, config=CFG, lock_report=lock)
    assert lock["driftSummary"]["meanStabilizedMaePx"] <= 3.5, lock["driftSummary"]
    assert lock["driftSummary"]["apexYRangePx"] <= 2.5, lock["driftSummary"]
    assert stab["duplicateFrameCount"] == 0, stab
    assert stab["periodicCadenceJudder"]["detected"] is False, stab["periodicCadenceJudder"]
    assert stab["lockedCameraLocalMotionPreserved"] is True, stab
    assert stab["motionEvaluationStatus"] == "PASS", stab["motionEvaluationStatus"]
    return {
        "name": "1_zero_drift_locked_camera_local_ripple",
        "evidenceType": "SYNTHETIC_CONTROLLABLE_TEST",
        "passed": True,
        "meanStabilizedMaePx": lock["driftSummary"]["meanStabilizedMaePx"],
        "apexYRangePx": lock["driftSummary"]["apexYRangePx"],
        "motionEvaluationStatus": stab["motionEvaluationStatus"],
    }


def test_2_known_small_translation() -> dict:
    n = 24
    true_dx = np.linspace(-8.0, 10.0, n)
    true_dy = np.linspace(6.0, -7.0, n)
    frames = np.stack(
        [_make_synthetic_horizon_frame(t=i, dx=float(true_dx[i]), dy=float(true_dy[i])) for i in range(n)],
        axis=0,
    )
    lock = thl.analyze_frames(frames, config=CFG)
    meas_dx = np.array([r["dx"] for r in lock["perFrame"]])
    meas_dy = np.array([r["dy"] for r in lock["perFrame"]])
    # Correction dx/dy should track -true_dx / -true_dy closely
    err_x = float(np.sqrt(np.mean((meas_dx + true_dx) ** 2)))
    err_y = float(np.sqrt(np.mean((meas_dy + true_dy) ** 2)))
    assert err_x <= 2.5 and err_y <= 2.5, (err_x, err_y)
    assert lock["driftSummary"]["meanStabilizedMaePx"] <= 4.0, lock["driftSummary"]
    return {
        "name": "2_known_small_translation",
        "evidenceType": "SYNTHETIC_CONTROLLABLE_TEST",
        "passed": True,
        "translationRecoveryRmsPx": {"x": round(err_x, 3), "y": round(err_y, 3)},
        "meanRawMaePx": lock["driftSummary"]["meanRawMaePx"],
        "meanStabilizedMaePx": lock["driftSummary"]["meanStabilizedMaePx"],
    }


def test_3_known_scale_change() -> dict:
    n = 24
    scales = np.linspace(1.0, 1.06, n)
    frames = np.stack(
        [_make_synthetic_horizon_frame(t=i, scale=float(scales[i])) for i in range(n)],
        axis=0,
    )
    lock = thl.analyze_frames(frames, config=CFG)
    meas_dscale = np.array([r["dScale"] for r in lock["perFrame"]])
    err_scale = float(np.sqrt(np.mean((meas_dscale - scales) ** 2)))
    assert err_scale <= 0.015, err_scale
    assert lock["driftSummary"]["sagittaRangePx"] >= 4.0, lock["driftSummary"]
    assert lock["driftSummary"]["meanStabilizedMaePx"] <= 4.5, lock["driftSummary"]
    return {
        "name": "3_known_scale_change",
        "evidenceType": "SYNTHETIC_CONTROLLABLE_TEST",
        "passed": True,
        "scaleRecoveryRms": round(err_scale, 5),
        "sagittaRangePx": lock["driftSummary"]["sagittaRangePx"],
        "meanStabilizedMaePx": lock["driftSummary"]["meanStabilizedMaePx"],
    }


def test_4_local_occlusion_interval_exclusion() -> dict:
    n = 30
    occluded = set(range(12, 20))
    frames = np.stack(
        [_make_synthetic_horizon_frame(t=i, occlude=(i in occluded)) for i in range(n)],
        axis=0,
    )
    lock = thl.analyze_frames(frames, config=CFG)
    flagged = set(lock["unusableFrames"])
    assert occluded.issubset(flagged), f"Missed occluded frames: {occluded - flagged}"
    span = lock["stableValidInterval"]
    assert span is not None and (span == [0, 12] or (span[1] - span[0] >= 10)), span
    assert set(range(span[0], span[1])).isdisjoint(occluded), span
    return {
        "name": "4_local_occlusion_interval_exclusion",
        "evidenceType": "SYNTHETIC_CONTROLLABLE_TEST",
        "passed": True,
        "flaggedFrames": sorted(flagged),
        "stableValidInterval": span,
    }


def test_5_duplicate_frames_and_freezes() -> dict:
    base = [_make_synthetic_horizon_frame(t=i * 1.4, ripple_amp=1.3) for i in range(20)]
    # Inject exact frozen run at frames 6, 7, 8 duplicating frame 5, plus single duplicate at 15
    base[6] = base[5].copy()
    base[7] = base[5].copy()
    base[8] = base[5].copy()
    base[15] = base[14].copy()
    frames = np.stack(base, axis=0)
    stab = msa.analyze_motion_stability(frames, config=CFG)
    assert set(stab["duplicateFrameIndices"]) == {6, 7, 8, 15}, stab["duplicateFrameIndices"]
    assert len(stab["abnormalFreezeRuns"]) == 1, stab["abnormalFreezeRuns"]
    assert stab["abnormalFreezeRuns"][0]["startFrame"] == 6, stab["abnormalFreezeRuns"]
    return {
        "name": "5_duplicate_frames_and_freezes",
        "evidenceType": "SYNTHETIC_CONTROLLABLE_TEST",
        "passed": True,
        "duplicateFrameIndices": stab["duplicateFrameIndices"],
        "abnormalFreezeRuns": stab["abnormalFreezeRuns"],
    }


def test_6_periodic_uneven_sampling_judder() -> dict:
    # Simulate 24fps converted to 30fps by repeating every 4th source frame (every 5th output frame)
    frames_list = []
    t = 0.0
    for idx in range(30):
        if idx > 0 and idx % 5 == 0:
            frames_list.append(frames_list[-1].copy())
        else:
            t += 1.4
            frames_list.append(_make_synthetic_horizon_frame(t=t, ripple_amp=1.4))
    frames = np.stack(frames_list, axis=0)
    stab = msa.analyze_motion_stability(frames, config=CFG)
    assert stab["periodicCadenceJudder"]["detected"] is True, stab["periodicCadenceJudder"]
    assert stab["motionEvaluationStatus"] == "UNSTABLE_OR_DUPLICATED", stab
    return {
        "name": "6_periodic_uneven_sampling_judder",
        "evidenceType": "SYNTHETIC_CONTROLLABLE_TEST",
        "passed": True,
        "periodicCadenceJudder": stab["periodicCadenceJudder"],
        "motionEvaluationStatus": stab["motionEvaluationStatus"],
    }


def test_7_sha256_fingerprint_invalidation() -> dict:
    frames = np.stack([_make_synthetic_horizon_frame(t=i) for i in range(6)], axis=0)
    with TemporaryDirectory() as tmp:
        tmp_img = Path(tmp) / "fake_p01.png"
        Image.fromarray(frames[0]).save(tmp_img)
        old_hash = hashlib.sha256(tmp_img.read_bytes()).hexdigest()
        shot_entry = {
            "id": "SYN",
            "sha256": old_hash,
            "trimOffset": [0, 0],
            "edgeSamples": [[50, 290], [240, 265], [480, 254], [720, 265], [910, 290]],
        }
        assert register_pilot.pilot_override(tmp_img, shot_entry) is not None
        # Mutate 1 byte -> hash changes -> pilot_override MUST return None
        Image.fromarray(frames[1]).save(tmp_img)
        new_hash = hashlib.sha256(tmp_img.read_bytes()).hexdigest()
        assert new_hash != old_hash
        assert register_pilot.pilot_override(tmp_img, shot_entry) is None

        # Also verify TemporalHorizonLock invalidates stale edgeSamples/anchor hash
        lock = thl.analyze_frames(
            frames,
            config=CFG,
            source_sha256=new_hash,
            edge_samples_payload={"sha256": old_hash, "points": shot_entry["edgeSamples"]},
        )
        assert lock["overrideRejectedReason"] is not None

        # And AssetRegistry rejects mismatched registration.sourceHash
        bad_asset = {
            "shotId": "SYN",
            "mediaType": "still",
            "sourcePath": "film/public/shots_raw/P01.png",
            "sourceHash": new_hash,
            "actualFormat": "PNG",
            "width": 960,
            "height": 540,
            "registration": {
                "src": "pilot_shots/P01.jpg",
                "w": 960,
                "h": 540,
                "apex": [480, 254],
                "scale": 1.0,
                "apexX": 480,
                "sourceHash": old_hash,
            },
            "culturalStatus": "PASS",
            "geometryStatus": "PASS",
            "visualStatus": "PASS",
        }
        errs = asset_registry.validate_entry(bad_asset)
        assert errs, "Expected AssetRegistry hash mismatch error"

    return {
        "name": "7_sha256_fingerprint_invalidation",
        "evidenceType": "SYNTHETIC_CONTROLLABLE_TEST",
        "passed": True,
        "pilotOverrideInvalidated": True,
        "temporalLockOverrideRejectedReason": lock["overrideRejectedReason"],
        "assetRegistryErrorCaught": errs[0],
    }


def main() -> None:
    tests = [
        test_1_zero_drift_locked_camera_local_ripple,
        test_2_known_small_translation,
        test_3_known_scale_change,
        test_4_local_occlusion_interval_exclusion,
        test_5_duplicate_frames_and_freezes,
        test_6_periodic_uneven_sampling_judder,
        test_7_sha256_fingerprint_invalidation,
    ]
    results = [fn() for fn in tests]
    payload = {
        "suite": "MixedMediaSyntheticQualification",
        "evidenceType": "SYNTHETIC_CONTROLLABLE_TEST",
        "warning": "Synthetic controllable evidence ONLY — does NOT substitute for real Google Flow video acceptance.",
        "totalTests": len(results),
        "passedTests": sum(1 for r in results if r["passed"]),
        "results": results,
    }
    OUT_REPORT.parent.mkdir(parents=True, exist_ok=True)
    OUT_REPORT.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Synthetic test suite: {payload['passedTests']}/{payload['totalTests']} PASSED -> {OUT_REPORT.relative_to(ROOT)}")
    for r in results:
        print(f"  PASS  {r['name']}")


if __name__ == "__main__":
    main()
