#!/usr/bin/env python3
"""Register qualified Batch-01 complex-background stills and export Flow start frames."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

import complex_horizon_detector as chd

FILM = Path(__file__).resolve().parent.parent
ROOT = FILM.parent
RAW_DIR = FILM / "public" / "shots_raw"
CAND_DIR = FILM / "public" / "shots_candidates"
OUT_REG_DIR = FILM / "public" / "shots_registered"
FLOW_INPUT_DIR = FILM / "out" / "flow-inputs"
REPORT_DIR = ROOT / "reports" / "visual-direction"
DEFAULT_OVERRIDES_PATH = FILM / "data" / "registration-overrides-batch01.json"

DEFAULT_SHOTS = ["S02", "S03", "S09", "S18", "S19", "S20", "S21", "S34"]
FLOW_START_SHOTS = {"S02", "S09", "S21"}


def _font(size: int = 16) -> ImageFont.ImageFont:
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


def resolve_source(shot_id: str, candidate_map: dict[str, str]) -> Path:
    if shot_id in candidate_map:
        p = Path(candidate_map[shot_id])
        return p if p.is_absolute() else (ROOT / p)
    for ext in (".jpg", ".jpeg", ".png", ".webp"):
        p = RAW_DIR / f"{shot_id}{ext}"
        if p.is_file():
            return p
    for ver in ("_v2.jpg", "_v1.jpg"):
        p = CAND_DIR / f"{shot_id}{ver}"
        if p.is_file():
            return p
    raise FileNotFoundError(f"Missing source still for {shot_id}")


def draw_registration_sheet(results: list[dict[str, Any]], out_path: Path) -> None:
    """Build a 2-column external-margin diagnostic sheet showing fitted vs target horizon arcs."""
    cols = 2
    rows = (len(results) + cols - 1) // cols
    tw, th = 640, 360
    bar_h = 56
    pad = 16
    sheet = Image.new(
        "RGB",
        (cols * tw + (cols + 1) * pad, rows * (th + bar_h) + (rows + 1) * pad),
        (14, 17, 22),
    )
    dr = ImageDraw.Draw(sheet)
    f_title = _font(17)
    f_sub = _font(13)

    target_pts = [
        (x / 3.0, (chd.APEX_Y + chd.TARGET_A * (x - chd.APEX_X) ** 2) / 3.0)
        for x in range(0, chd.FW + 1, 24)
    ]

    for idx, res in enumerate(results):
        r, c = divmod(idx, cols)
        x0 = pad + c * (tw + pad)
        y0 = pad + r * (th + bar_h + pad)

        canvas: Image.Image = res["_registeredCanvas"]
        thumb = canvas.resize((tw, th), Image.Resampling.LANCZOS)
        sheet.paste(thumb, (x0, y0 + bar_h))

        td = ImageDraw.Draw(sheet)
        # Green dashed/thin target arc
        td.line([(x0 + px, y0 + bar_h + py) for px, py in target_pts], fill=(95, 225, 145), width=2)
        # Cyan fitted arc
        ax = float(res["apexX"])
        a_scaled = float(res["a"]) / float(res["scale"])
        fit_pts = [
            (
                x0 + x / 3.0,
                y0 + bar_h + (chd.APEX_Y + a_scaled * (x - ax) ** 2) / 3.0,
            )
            for x in range(0, chd.FW + 1, 24)
        ]
        td.line(fit_pts, fill=(85, 210, 255), width=2)

        # External metadata strip ABOVE the frame (zero overlap on subject/frame)
        status = res["geometryStatus"]
        badge_col = (46, 155, 92) if status == "PASS" else ((212, 145, 36) if "MANUAL" in status else (200, 62, 62))
        dr.rectangle([x0, y0, x0 + tw, y0 + bar_h], fill=(24, 28, 36))
        dr.rectangle([x0 + tw - 165, y0 + 6, x0 + tw - 8, y0 + 28], fill=badge_col)
        dr.text((x0 + 10, y0 + 6), f"{res['shotId']}  ({'OVR' if res['overrideUsed'] else 'LAB'})", fill=(242, 245, 250), font=f_title)
        dr.text((x0 + tw - 157, y0 + 8), status[:18], fill=(255, 255, 255), font=f_sub)
        det = res["detection"]
        info = (
            f"MAE={res['arcMaePx']:.2f}px  max={res['arcMaxPx']:.2f}px  scale={res['extraScale']:.3f}x  "
            f"cov={det['coverage']:.2f}  inl={det['inliers']:.2f}  ink={res['ink']}  sha={res['sourceHash'][:10]}"
        )
        dr.text((x0 + 10, y0 + 32), info, fill=(185, 194, 210), font=f_sub)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, quality=92)


def main() -> None:
    parser = argparse.ArgumentParser(description="Register Batch-01 stills and export Flow start frames.")
    parser.add_argument("--shots", nargs="*", default=DEFAULT_SHOTS)
    parser.add_argument("--overrides", default=str(DEFAULT_OVERRIDES_PATH))
    parser.add_argument("--out-json", default=str(REPORT_DIR / "batch01_registration.json"))
    parser.add_argument("--out-sheet", default=str(REPORT_DIR / "batch01_registration_sheet.jpg"))
    parser.add_argument("--export-flow-starts", action="store_true")
    args = parser.parse_args()

    ovr_path = Path(args.overrides)
    overrides = json.loads(ovr_path.read_text(encoding="utf-8")) if ovr_path.is_file() else {}
    cand_map: dict[str, str] = overrides.get("_sources", {}) if isinstance(overrides, dict) else {}

    results: list[dict[str, Any]] = []
    for sid in args.shots:
        src = resolve_source(sid, cand_map)
        ovr = overrides.get(sid) if isinstance(overrides, dict) else None
        edge_samples = ovr.get("edgeSamples") if isinstance(ovr, dict) else None
        expected_sha = ovr.get("expectedSha256") if isinstance(ovr, dict) else None
        res = chd.register_candidate(
            src_path=src,
            shot_id=sid,
            out_dir=OUT_REG_DIR,
            edge_samples=edge_samples,
            expected_sha256=expected_sha,
        )
        if args.export_flow_starts and sid in FLOW_START_SHOTS:
            FLOW_INPUT_DIR.mkdir(parents=True, exist_ok=True)
            start_png = FLOW_INPUT_DIR / f"{sid}_START.png"
            res["_registeredCanvas"].save(start_png, format="PNG")
            res["flowStartPath"] = str(start_png.relative_to(ROOT)).replace("\\", "/")
            res["flowStartSha256"] = hashlib.sha256(start_png.read_bytes()).hexdigest()
        results.append(res)

    draw_registration_sheet(results, Path(args.out_sheet))

    serializable = []
    for r in results:
        copy_r = {k: v for k, v in r.items() if k != "_registeredCanvas"}
        serializable.append(copy_r)
        det = r["detection"]
        print(
            f"{r['shotId']}: {r['geometryStatus']} | MAE={r['arcMaePx']:.2f}px max={r['arcMaxPx']:.2f}px "
            f"scale={r['extraScale']:.3f}x cov={det['coverage']:.2f} inl={det['inliers']:.2f} "
            f"ovr={r['overrideUsed']} ink={r['ink']}"
        )

    out_json = Path(args.out_json)
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(serializable, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Saved {out_json} and {args.out_sheet}")


if __name__ == "__main__":
    main()
