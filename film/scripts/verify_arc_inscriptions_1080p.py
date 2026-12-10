#!/usr/bin/env python3
"""Verify centered curved ArcInscription safety at 1920x1080 (pixelsBelowArc = 0, clearance >= 32 px)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import typography_safety_qa as tsq

FILM = Path(__file__).resolve().parent.parent
ROOT = FILM.parent
OUT_DIR = ROOT / "reports" / "plan-a"


def _font(size: int = 16) -> ImageFont.ImageFont:
    for p in ("C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/simhei.ttf", str(FILM / "public/fonts/Newsreader.ttf")):
        if Path(p).is_file():
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                pass
    return ImageFont.load_default()


def _render_pairs_single_bundle(pairs: list[tuple[str, int, str, Path]]) -> None:
    """Render all requested stills inside one single @remotion/bundler + @remotion/renderer session."""
    node_code = """
const fs = require('fs');
const path = require('path');
const {bundle} = require('@remotion/bundler');
const {openBrowser, selectComposition, renderStill} = require('@remotion/renderer');

const chromeCandidates = [
  process.env.CHROME_PATH,
  process.env.PUPPETEER_EXECUTABLE_PATH,
  'C:\\\\Program Files\\\\Google\\\\Chrome\\\\Application\\\\chrome.exe',
  'C:\\\\Program Files (x86)\\\\Google\\\\Chrome\\\\Application\\\\chrome.exe',
  '/usr/bin/google-chrome',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
].filter(Boolean);
const browserExecutable = chromeCandidates.find((p) => fs.existsSync(p)) || undefined;

(async () => {
  const jobs = JSON.parse(process.argv[1]);
  const bundleLocation = await bundle({
    entryPoint: path.resolve('src/director-animatic.tsx'),
  });
  const puppeteerInstance = await openBrowser('chrome', {browserExecutable});
  try {
    const cleanComp = await selectComposition({serveUrl: bundleLocation, id: 'PlanACleanStill1080', puppeteerInstance});
    const inscrComp = await selectComposition({serveUrl: bundleLocation, id: 'PlanAInscribedStill1080', puppeteerInstance});
    for (const j of jobs) {
      const comp = j.comp === 'PlanACleanStill1080' ? cleanComp : inscrComp;
      await renderStill({
        composition: comp,
        serveUrl: bundleLocation,
        output: j.out,
        frame: j.frame,
        puppeteerInstance,
        timeoutInMilliseconds: 120000,
      });
    }
  } finally {
    await puppeteerInstance.close({silent: false});
  }
})();
"""
    jobs = [{"comp": comp, "frame": frame, "out": str(out_p)} for _, frame, comp, out_p in pairs]
    subprocess.check_call(["node", "-e", node_code, json.dumps(jobs)], cwd=str(FILM))


def main() -> None:
    cfg = json.loads((FILM / "data" / "film.config.json").read_text(encoding="utf-8"))
    tl = json.loads((FILM / "data" / "timeline.json").read_text(encoding="utf-8"))
    by_id = {s["id"]: s for s in tl["allShots"]}

    sample_ids = [
        "S01", "S02", "S05", "S06", "S10", "S12", "S13", "S14", "S16", "S17",
        "S18", "S19", "S22", "S24", "S26", "S30", "S31", "S34", "S35", "S36",
    ]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    pairs_dir = OUT_DIR / "inscription_pairs"
    pairs_dir.mkdir(parents=True, exist_ok=True)

    mon = tl["montage"]
    mon_span = max(mon["to"] - mon["from"] - 1, 1)
    zoom_start = float(cfg.get("camera", {}).get("zoomStart", 1.0))
    zoom_end = float(cfg.get("camera", {}).get("zoomEnd", 1.028))

    results: list[dict[str, Any]] = []
    tiles: list[Image.Image] = []
    font_bar = _font(15)

    render_jobs: list[tuple[str, int, str, Path]] = []
    shot_meta: list[tuple[str, int, Path, Path]] = []
    for sid in sample_ids:
        slot = by_id[sid]
        frame = (slot["from"] + slot["to"]) // 2
        clean_p = pairs_dir / f"{sid}_f{frame:03d}_clean.png"
        titled_p = pairs_dir / f"{sid}_f{frame:03d}_inscribed.png"
        shot_meta.append((sid, frame, clean_p, titled_p))
        render_jobs.append((sid, frame, "PlanACleanStill1080", clean_p))
        render_jobs.append((sid, frame, "PlanAInscribedStill1080", titled_p))

    _render_pairs_single_bundle(render_jobs)

    for sid, frame, clean_p, titled_p in shot_meta:
        slot = by_id[sid]
        if frame < tl["open"]["to"]:
            zoom = zoom_start
        elif frame >= tl["end"]["from"]:
            zoom = zoom_end
        else:
            t = max(0.0, min(1.0, (frame - mon["from"]) / float(mon_span)))
            zoom = zoom_start + (zoom_end - zoom_start) * t

        clean_arr = np.asarray(Image.open(clean_p).convert("RGB"))
        titled_arr = np.asarray(Image.open(titled_p).convert("RGB"))
        metrics = tsq.measure_text_bounds_vs_clean(clean_arr, titled_arr, zoom=zoom, diff_thresh=11.0, min_component_px=12)

        row = {
            "shotId": sid,
            "role": slot.get("inscriptionRole", "body"),
            "frame": frame,
            "zoom": round(zoom, 5),
            "inscriptionZh": slot.get("inscriptionZh"),
            "inscriptionEn": slot.get("inscriptionEn"),
            **metrics,
        }
        results.append(row)

        tw, th, bar_h = 640, 360, 36
        im = Image.open(titled_p).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        ov = ImageDraw.Draw(im)
        xx = np.arange(tw)
        scale_xy = tw / 1920.0
        yy_arc = tsq.target_arc_y(xx / scale_xy, zoom=zoom) * scale_xy
        yy_safe = yy_arc - 32.0 * scale_xy
        ov.line(list(zip(xx.tolist(), yy_arc.tolist())), fill=(74, 222, 128), width=2)
        ov.line(list(zip(xx.tolist(), yy_safe.tolist())), fill=(250, 204, 21), width=1)

        box = Image.new("RGB", (tw, th + bar_h), (14, 18, 24))
        bd = ImageDraw.Draw(box)
        passed = bool(metrics.get("hasTextPixels") and metrics.get("clearancePass32px") and metrics.get("pixelsBelowArc", 1) == 0)
        color = (134, 239, 172) if passed else (248, 113, 113)
        clr = metrics.get("minClearancePx")
        bd.text(
            (10, 9),
            f"{sid} ({row['role']}) f={frame} | below={metrics.get('pixelsBelowArc')} | minGap={clr}px | {'PASS' if passed else 'FAIL'}",
            fill=color,
            font=font_bar,
        )
        box.paste(im, (0, bar_h))
        tiles.append(box)

    cols = 3
    rows_cnt = (len(tiles) + cols - 1) // cols
    tw, th_full = tiles[0].size
    sheet = Image.new("RGB", (tw * cols, th_full * rows_cnt), (10, 12, 16))
    for i, t in enumerate(tiles):
        r, c = divmod(i, cols)
        sheet.paste(t, (c * tw, r * th_full))
    sheet_path = OUT_DIR / "arc_inscription_qa_sheet.jpg"
    sheet.save(sheet_path, quality=92)

    all_pass = all(
        bool(r.get("hasTextPixels") and r.get("clearancePass32px") and r.get("pixelsBelowArc", 1) == 0)
        for r in results
    )
    report = {
        "allPass": all_pass,
        "testedCount": len(results),
        "sheetPath": str(sheet_path.relative_to(ROOT)).replace("\\", "/"),
        "results": results,
    }
    report_path = OUT_DIR / "arc_inscription_qa.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"allPass": all_pass, "testedCount": len(results), "summary": [{k: r[k] for k in ("shotId", "role", "pixelsBelowArc", "minClearancePx", "contrastRatio", "clearancePass32px")} for r in results]}, indent=2, ensure_ascii=False))
    if not all_pass:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
