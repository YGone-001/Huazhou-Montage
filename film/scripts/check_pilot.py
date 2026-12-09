#!/usr/bin/env python3
"""Measure delivered pilot frames and publish the six hard-cut pairs."""

import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FILM = Path(__file__).resolve().parent.parent
OUT = FILM / "out"
VIDEO = OUT / "HUAZHOU-SEVEN-ICONS-PILOT.mp4"
LUMA = np.array([0.2126, 0.7152, 0.0722]) / 255


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def ffmpeg_frames(width, height, selection=None):
    filters = [f"scale={width}:{height}:flags=area"]
    if selection:
        filters.insert(0, "select=" + "+".join(f"eq(n\\,{frame})" for frame in selection))
    raw = subprocess.check_output(
        ["ffmpeg", "-v", "error", "-i", str(VIDEO), "-vf", ",".join(filters),
         "-fps_mode", "passthrough", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"],
    )
    return np.frombuffer(raw, dtype=np.uint8).reshape(-1, height, width, 3)


def visible_edge(image, columns, target):
    """Locate the first pronounced color step near the shared arc in decoded pixels."""
    values = []
    for x, y in zip(columns, target):
        lo, hi = round(y - 195), round(y + 95)
        span = image[lo - 4:hi + 5, x - 3:x + 4].mean(axis=1)
        gradient = np.linalg.norm(span[8:] - span[:-8], axis=1)
        near = gradient[round(y) - lo - 28:round(y) - lo + 29]
        threshold = max(16, 0.34 * float(np.max(near)))
        peaks = np.where(
            (gradient[1:-1] >= threshold)
            & (gradient[1:-1] > gradient[:-2])
            & (gradient[1:-1] >= gradient[2:])
        )[0] + 1
        values.append(int(lo + peaks[0]) if len(peaks) else np.nan)
    return np.array(values)


def main():
    spec = read_json(FILM / "data/pilot-shotlist.json")
    cfg = read_json(FILM / "data/film.config.json")
    shots, length = spec["shots"], spec["framesPerShot"]
    width, height, fps = cfg["width"], cfg["height"], spec["fps"]
    total = len(shots) * length
    cuts = list(range(length, total, length))
    probe = json.loads(subprocess.check_output(
        ["ffprobe", "-v", "error", "-count_frames", "-show_streams", "-show_format", "-of", "json", str(VIDEO)]
    ))
    stream, = probe["streams"]
    assert (stream["codec_name"], stream["codec_type"]) == ("h264", "video")
    assert (stream["width"], stream["height"], stream["r_frame_rate"], int(stream["nb_read_frames"])) == (width, height, f"{fps}/1", total)
    assert float(probe["format"]["duration"]) == total / fps

    small = ffmpeg_frames(192, 108).astype(np.float32) / 255
    differences = np.abs(np.diff(small, axis=0)).mean(axis=(1, 2, 3))
    ranked = set(np.argsort(differences)[-len(cuts):] + 1)
    if ranked != set(cuts):
        raise ValueError(f"Decoded cut frames differ from schedule: {sorted(ranked)}")
    print(f"H.264, {width}x{height}, {fps} fps, {total} frames, no audio; hard cuts {cuts}")
    print(f"Decoded RGB changes: within-shot max {max(np.delete(differences, np.array(cuts) - 1)):.4f}, "
          f"cut min {min(differences[np.array(cuts) - 1]):.4f}")

    mids = [i * length + length // 2 for i in range(len(shots))]
    selection = sorted(set(mids + [f for cut in cuts for f in (cut - 1, cut)]))
    images = dict(zip(selection, ffmpeg_frames(width, height, selection), strict=True))
    columns = np.rint(np.linspace(0.05 * width, 0.95 * width, 37)).astype(int)
    ax, ay = width * cfg["apex"]["x"], height * cfg["apex"]["yStart"]
    coefficient = cfg["apex"]["sagitta"] * height / (width / 2) ** 2

    def target(frame, x):
        zoom = 1 + (spec["zoomEnd"] - 1) * frame / (total - 1)
        return ay + coefficient * (x - ax) ** 2 / zoom

    edges = {f: visible_edge(image, columns, target(f, columns)) for f, image in images.items()}
    for frame in mids:
        image = images[frame]
        shot = shots[frame // length]["id"]
        error = np.abs(edges[frame] - target(frame, columns))
        sky = float(image[90:300, 100:width - 100].mean(axis=(0, 1)) @ LUMA)
        subject = float(image[750:1000, 100:width - 100].mean(axis=(0, 1)) @ LUMA)
        print(f"{shot} f{frame}: {np.isfinite(error).sum()}/37 samples, "
              f"arc MAE {np.nanmean(error):.1f}px, max {np.nanmax(error):.1f}px; sky {sky:.3f}, lower {subject:.3f}")

    tile_width, tile_height, caption_height = 640, 360, 30
    row_height = tile_height + caption_height
    sheet = Image.new("RGB", (tile_width * 2, row_height * len(cuts) + 40), "#1b2026")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype(str(FILM / "public/fonts/Newsreader.ttf"), 18)
    draw.text((12, 8), "Green: target at this frame   •   Cyan: visible edge sample   •   Red: error above 24 px", font=font, fill="#f2f3f5")
    for i, cut in enumerate(cuts):
        pair = np.abs(edges[cut - 1] - edges[cut])
        pair_mean, pair_max = np.nanmean(pair), np.nanmax(pair)
        print(f"{cut - 1}/{cut}: {np.isfinite(pair).sum()}/37 pairs, arc MAE {pair_mean:.1f}px, max {pair_max:.1f}px")
        for column, frame in enumerate((cut - 1, cut)):
            visual = Image.fromarray(images[frame]).resize((tile_width, tile_height), Image.Resampling.LANCZOS)
            overlay = ImageDraw.Draw(visual)
            ratio = tile_width / width
            xx = np.arange(tile_width)
            overlay.line(list(zip(xx, target(frame, xx / ratio) * ratio)), fill="#9cef69", width=1)
            for x, val, goal in zip(columns * ratio, edges[frame], target(frame, columns)):
                if np.isfinite(val):
                    y = val * ratio
                    color = "#ff6b61" if abs(val - goal) > 24 else "#5ee8ff"
                    overlay.ellipse((x - 2, y - 2, x + 2, y + 2), fill=color)
            left, top = column * tile_width, 40 + i * row_height
            label = f"{shots[frame // length]['id']}  |  f{frame:03d}   •   cut mean {pair_mean:.1f}px   •   max {pair_max:.1f}px"
            draw.text((left + 10, top + 3), label, font=font, fill="#f2f3f5")
            sheet.paste(visual, (left, top + caption_height))
    sheet.save(OUT / "pilot-cut-boundary-sheet.jpg", quality=93)


if __name__ == "__main__":
    main()
