#!/usr/bin/env python3
"""Contact sheet of a rendered film: one frame per shot/beat, labelled.

  python3 scripts/qa_sheet.py out/horizon-film.mp4

Grabs the middle frame of every timeline slot (open, each shot, morph frames,
each end beat, the last frame next to the first for the loop seam) and writes
out/qa_sheet.jpg. Look for: horizon drifting off the shared arc, unreadable
title ink, stray text/logos in generated images, seams from sky extension,
a visible jump at the loop point.
"""
import json, math, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent


def grab(video, frame, fps, path):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{frame / fps:.4f}", "-i", str(video),
                    "-frames:v", "1", "-vf", "scale=480:-1", str(path)], check=True)


def main():
    video = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "out" / "horizon-film.mp4")
    tl = json.loads((ROOT / "data" / "timeline.json").read_text())
    fps = tl["fps"]
    slots = [("open", (tl["open"]["from"] + tl["open"]["to"]) // 2)]
    slots += [(s["id"], (s["from"] + s["to"]) // 2) for s in tl["shots"]]
    for t in tl["texts"]:
        if "morph" in t:
            m = t["morph"]
            slots += [("morph start", m["start"]), ("morph end", m["start"] + m["frames"])]
    slots += [(b["text"][:18], b["from"] + 12) for b in tl["end"]["beats"]]
    slots += [("LAST frame", tl["durationInFrames"] - 1), ("FIRST frame", 0)]
    tiles = []
    with tempfile.TemporaryDirectory() as tmp:
        for i, (label, f) in enumerate(slots):
            p = Path(tmp) / f"{i}.jpg"
            grab(video, f, fps, p)
            im = Image.open(p).convert("RGB")
            d = ImageDraw.Draw(im)
            d.rectangle((0, 0, im.width, 16), fill=(0, 0, 0))
            d.text((4, 2), f"{f:4d}  {f / fps:5.2f}s  {label}", fill=(255, 230, 0))
            tiles.append(im)
    cols = 6
    w, h = tiles[0].size
    sheet = Image.new("RGB", (cols * w, math.ceil(len(tiles) / cols) * h))
    for i, t in enumerate(tiles):
        sheet.paste(t, ((i % cols) * w, (i // cols) * h))
    out = ROOT / "out" / "qa_sheet.jpg"
    sheet.save(out, quality=85)
    print(f"wrote {out} ({len(tiles)} frames)")


if __name__ == "__main__":
    main()
