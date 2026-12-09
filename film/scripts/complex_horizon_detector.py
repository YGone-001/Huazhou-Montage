#!/usr/bin/env python3
"""Complex-background shared-horizon detector & registration tool.

Unlike register_horizons.py (which assumes a uniform sky and picks the topmost
column step edge), this module uses CIE Lab vertical gradient energy evaluated
against a constrained parabolic template search around the target 47%/14% arc,
followed by per-column subpixel refinement and 3-round IRLS, plus SHA-256-bound
manual edge-sample overrides when complex backgrounds require human guidance.
"""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import register_horizons as rh

FILM = Path(__file__).resolve().parent.parent
ROOT = FILM.parent
CFG = json.loads((FILM / "data" / "film.config.json").read_text(encoding="utf-8"))
FW, FH = int(CFG["width"]), int(CFG["height"])
APEX_X = float(CFG["apex"]["x"]) * FW
APEX_Y = float(CFG["apex"]["yStart"]) * FH
SAGITTA_PX = float(CFG["apex"]["sagitta"]) * FH
TARGET_A = SAGITTA_PX / (FW / 2.0) ** 2


def compute_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def detect_arc_lab(
    img_rgb: np.ndarray,
    crest_range: tuple[float, float] = (0.36, 0.58),
    sag_range: tuple[float, float] = (0.04, 0.28),
    tilt_max_px: int = 40,
) -> dict[str, Any]:
    """Detect the dominant physical horizon parabola inside a constrained Lab search window."""
    h, w, _ = img_rgb.shape
    aw, ah = 640, max(120, int(round(640 * h / float(w))))
    small = cv2.resize(img_rgb, (aw, ah), interpolation=cv2.INTER_AREA)
    blur = cv2.GaussianBlur(small, (0, 0), 2.0).astype(np.float32) / 255.0
    lab = cv2.cvtColor(blur, cv2.COLOR_RGB2Lab)

    # Vertical color + luminance gradient magnitude
    grad = np.linalg.norm(lab[6:] - lab[:-6], axis=2)
    grad = np.pad(grad, ((3, 3), (0, 0)))

    u_grid = np.linspace(-0.95, 0.95, 95)
    cols = np.rint((u_grid + 1.0) / 2.0 * (aw - 1)).astype(int)
    g_cols = grad[:, cols]
    col_norm = np.maximum(np.percentile(g_cols, 99.0, axis=0, keepdims=True), 2.5)
    g_norm = np.minimum(g_cols / col_norm, 1.3)

    c_vals = np.arange(int(crest_range[0] * ah), int(crest_range[1] * ah), 2)
    s_vals = np.arange(int(sag_range[0] * ah), int(sag_range[1] * ah), 2)
    t_vals = np.arange(-tilt_max_px, tilt_max_px + 1, 5)

    best_score = -1.0
    best_params = (ah * 0.47, ah * 0.14, 0.0)
    col_idx = np.arange(len(cols))

    for c0 in range(0, len(c_vals), 32):
        cc = c_vals[c0 : c0 + 32]
        y_cand = cc[:, None, None, None] + t_vals[None, None, :, None] * u_grid + s_vals[None, :, None, None] * (u_grid ** 2)
        yi = np.clip(np.rint(y_cand).astype(int), 0, ah - 1)
        in_bounds = (y_cand >= 0.05 * ah) & (y_cand <= 0.95 * ah)
        # Mild prior favoring central apex and target 14% sagitta
        prior = (
            -0.0005 * np.abs(t_vals)[None, None, :]
            - 0.0008 * np.abs(s_vals[None, :, None] - 0.14 * ah)
        )
        score = (g_norm[yi, col_idx] * in_bounds).mean(axis=-1) + prior
        idx = np.unravel_index(np.argmax(score), score.shape)
        if float(score[idx]) > best_score:
            best_score = float(score[idx])
            best_params = (float(cc[idx[0]]), float(s_vals[idx[1]]), float(t_vals[idx[2]]))

    c, s, t = best_params
    y_coarse = c + t * u_grid + s * (u_grid ** 2)

    # Sub-pixel per-column refinement inside ±8 px band around coarse template
    pts = []
    occluded = 0
    for j, (col_x, y0) in enumerate(zip(cols, y_coarse)):
        lo = int(max(1, round(y0 - 8)))
        hi = int(min(ah - 2, round(y0 + 8)))
        if hi <= lo:
            occluded += 1
            continue
        band = g_norm[lo : hi + 1, j]
        if float(band.max()) < 0.22:
            occluded += 1
            continue
        k = int(np.argmax(band))
        pts.append((float(col_x), float(lo + k), float(band[k])))

    if len(pts) < 12:
        return {
            "apex": [w * 0.5, h * 0.47],
            "a": TARGET_A * (FW / float(w)),
            "inliers": 0.0,
            "rmsPx": 999.0,
            "coverage": 0.0,
            "occludedColumns": len(cols),
            "confidence": "low",
            "manualReviewRequired": True,
            "templateScore": round(best_score, 4),
        }

    arr = np.asarray(pts, dtype=float)
    a_sm, x0_sm, y0_sm, inl, rms_sm, keep = rh.fit_parabola(arr, iters=4)
    sc_x = w / float(aw)
    sc_y = h / float(ah)
    x0 = x0_sm * sc_x
    y0 = y0_sm * sc_y
    a = a_sm * sc_y / (sc_x ** 2)
    rms_src = rms_sm * sc_y
    coverage = float(len(pts) / len(cols))

    # Guard against degenerate IRLS collapses (e.g. empty inliers, negative curvature, or apex outside frame)
    if (
        not math.isfinite(rms_src)
        or not math.isfinite(x0)
        or not math.isfinite(y0)
        or a <= 1e-7
        or x0 < 0.1 * w
        or x0 > 0.9 * w
        or y0 < 0.05 * h
        or y0 > 0.92 * h
    ):
        # Fall back to coarse Lab template parameters rather than passing degenerate values to solver
        x0 = (0.5 - t / max(2.0 * s, 1e-6)) * w
        x0 = max(0.2 * w, min(0.8 * w, x0))
        y0 = (c / float(ah)) * h
        a = (s / float(ah)) * h / ((w * 0.5) ** 2)
        return {
            "apex": [round(float(x0), 2), round(float(y0), 2)],
            "a": float(a),
            "inliers": 0.0,
            "rmsPx": 999.0,
            "coverage": round(coverage, 3),
            "occludedColumns": int(len(cols)),
            "confidence": "low",
            "manualReviewRequired": True,
            "templateScore": round(best_score, 4),
        }

    conf = "ok" if (inl >= 0.65 and coverage >= 0.55 and rms_src <= 8.0) else "low"
    return {
        "apex": [round(float(x0), 2), round(float(y0), 2)],
        "a": float(a),
        "inliers": round(float(inl), 3),
        "rmsPx": round(float(rms_src), 2),
        "coverage": round(coverage, 3),
        "occludedColumns": int(occluded + (1.0 - inl) * len(pts)),
        "confidence": conf,
        "manualReviewRequired": conf != "ok",
        "templateScore": round(best_score, 4),
    }


def register_candidate(
    src_path: Path,
    shot_id: str,
    out_dir: Path,
    edge_samples: list[list[float]] | None = None,
    expected_sha256: str | None = None,
    crest_range: tuple[float, float] = (0.34, 0.60),
    sag_range: tuple[float, float] = (0.04, 0.28),
    allow_sky_pad: bool = False,
) -> dict[str, Any]:
    """Register a still candidate (supports complex backgrounds without destructive stripe padding)."""
    sha256 = compute_sha256(src_path)
    with Image.open(src_path) as raw_im:
        rgb_im = rh.trim_borders(raw_im.convert("RGB"))
    w, h = rgb_im.size
    rgb_arr = np.asarray(rgb_im, dtype=np.uint8)

    override_used = False
    override_rejected_reason = None
    if edge_samples:
        if expected_sha256 and expected_sha256 != sha256:
            override_rejected_reason = f"sha256_mismatch(expected={expected_sha256[:12]},actual={sha256[:12]})"
        else:
            pts = np.column_stack((np.asarray(edge_samples, dtype=float), np.ones(len(edge_samples))))
            a, x0, y0, inl, rms, _ = rh.fit_parabola(pts)
            det = {
                "apex": [round(float(x0), 2), round(float(y0), 2)],
                "a": float(a),
                "inliers": round(float(inl), 3),
                "rmsPx": round(float(rms), 2),
                "coverage": round(len(edge_samples) / 11.0, 3),
                "occludedColumns": 0,
                "confidence": "ok" if rms <= 10.0 else "low",
                "manualReviewRequired": rms > 10.0,
                "templateScore": 1.0,
            }
            override_used = True
    if not override_used:
        det = detect_arc_lab(rgb_arr, crest_range=crest_range, sag_range=sag_range)

    x0, y0 = det["apex"]
    a = det["a"]
    s, ax, s_cover, s_curv = rh.solve_scale(w, h, x0, y0, a)
    pad = 0
    if allow_sky_pad and rh.sky_is_calm(rgb_im):
        top_need = APEX_Y / max(y0, 1.0) * 1.015
        if top_need >= s * 0.999:
            pad = int(min(APEX_Y * 1.03 / s - y0, 0.5 * h))
            if pad > 8:
                rgb_im = rh.extend_sky(rgb_im, pad)
                y0 += pad
                h += pad
                s, ax, s_cover, s_curv = rh.solve_scale(w, h, x0, y0, a)
            else:
                pad = 0

    lum = rh.ink_for(rgb_im, s, ax, x0, y0)
    ink = "dark" if lum > float(CFG["text"]["darkInkAbove"]) else "light"

    out_dir.mkdir(parents=True, exist_ok=True)
    out_jpg = out_dir / f"{shot_id}.jpg"
    rgb_im.save(out_jpg, quality=94)

    # Render registered 1920x1080 preview and evaluate 37 columns against target parabola
    canvas = Image.new("RGB", (FW, FH))
    if math.isfinite(s) and 0.1 <= s <= 4.0:
        scaled = rgb_im.resize((int(round(w * s)), int(round(h * s))), Image.Resampling.LANCZOS)
        left = int(round(ax - x0 * s))
        top = int(round(APEX_Y - y0 * s))
        canvas.paste(scaled, (left, top))
    else:
        scaled = rgb_im.resize((FW, FH), Image.Resampling.LANCZOS)
        canvas.paste(scaled, (0, 0))

    cols37 = np.linspace(0.05 * FW, 0.95 * FW, 37)
    y_target = APEX_Y + TARGET_A * (cols37 - APEX_X) ** 2
    y_fitted = APEX_Y + (a / s) * (cols37 - ax) ** 2
    errs = np.abs(y_fitted - y_target)
    mae_px = round(float(np.mean(errs)), 2)
    max_px = round(float(np.max(errs)), 2)
    extra_scale = round(float(s / max(FW / float(w), FH / float(h))), 4)
    geom_pass = bool(mae_px <= 10.0 and max_px <= 24.0 and extra_scale <= 1.6)

    return {
        "shotId": shot_id,
        "sourcePath": str(src_path).replace("\\", "/"),
        "sourceHash": sha256,
        "registeredPath": str(out_jpg).replace("\\", "/"),
        "src": f"{out_dir.name}/{shot_id}.jpg",
        "w": w,
        "h": h,
        "apex": [round(float(x0), 2), round(float(y0), 2)],
        "a": float(a),
        "scale": round(float(s), 5),
        "extraScale": extra_scale,
        "apexX": round(float(ax), 1),
        "skyLum": round(float(lum), 3),
        "ink": ink,
        "skyPad": pad,
        "detection": det,
        "overrideUsed": override_used,
        "overrideRejectedReason": override_rejected_reason,
        "arcMaePx": mae_px,
        "arcMaxPx": max_px,
        "geometryStatus": "PASS" if (geom_pass and not det["manualReviewRequired"]) else ("MANUAL_REVIEW_REQUIRED" if geom_pass else "FAIL"),
        "_registeredCanvas": canvas,
    }
