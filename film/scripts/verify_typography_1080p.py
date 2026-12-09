#!/usr/bin/env python3
"""Render clean vs titled 1080p still pairs across Acts B/C/D/E + EndCard and run TypographySafetyQA."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import typography_safety_qa as tsq

FILM = Path(__file__).resolve().parent.parent
OUT_PAIRS = FILM.parent / "reports" / "visual-direction" / "typo_pairs"

TARGETS = [
    {"label": "Act B 一方水土 (S10 拖罗饼)", "frame": 296},
    {"label": "Act C 万般烟火 (S18 化州学宫)", "frame": 438},
    {"label": "Act C 万般烟火 (S21 合江龙舟)", "frame": 474},
    {"label": "Act D 皆是化州 (S27 鉴江墨韵)", "frame": 540},
    {"label": "Act E 皆是化州 (S34 化州夜色)", "frame": 591},
    {"label": "EndCard S36 广东·化州", "frame": 645},
]


def main() -> None:
    OUT_PAIRS.mkdir(parents=True, exist_ok=True)
    npx = "npx.cmd" if os.name == "nt" else "npx"
    pairs = []
    for t in TARGETS:
        f = int(t["frame"])
        clean_p = OUT_PAIRS / f"f{f:03d}_clean.png"
        titled_p = OUT_PAIRS / f"f{f:03d}_titled.png"
        subprocess.check_call(
            [npx, "remotion", "still", "src/director-animatic.tsx", "CleanFilmPreview1080", str(clean_p), f"--frame={f}", "--timeout=120000"],
            cwd=str(FILM),
        )
        subprocess.check_call(
            [npx, "remotion", "still", "src/director-animatic.tsx", "TitledFilmPreview1080", str(titled_p), f"--frame={f}", "--timeout=120000"],
            cwd=str(FILM),
        )
        # Zoom interpolation matches camera.ts
        zoom = 1.0 + (0.028 * max(0, min(552, f - 48)) / 551.0) if 48 <= f < 600 else 1.0
        pairs.append({
            "label": t["label"],
            "frame": f,
            "cleanPath": str(clean_p),
            "titledPath": str(titled_p),
            "zoom": zoom,
        })
    report = tsq.run_qa_on_frame_pairs(pairs)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    if not report["allPass"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
