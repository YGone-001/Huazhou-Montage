#!/usr/bin/env python3
"""Rasterize the registration target and its review overlay."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from register_horizons import APEX_X, APEX_Y_RANGE, FH, FW, ROOT, TARGET_A

BACKGROUND, SUBJECT = 224, 56
APEX_Y = sum(APEX_Y_RANGE) / 2


def curve(x):
    return APEX_Y + TARGET_A * (x - APEX_X) ** 2


def main():
    output = ROOT / "reference"
    output.mkdir(exist_ok=True)
    # Work in continuous frame coordinates. Integrate coverage vertically with
    # subpixel sampling across each column so the silhouette stays antialiased.
    rows = np.arange(FH)[:, None] + 1
    columns = np.arange(FW)
    coverage = np.zeros((FH, FW))
    for subpixel in (np.arange(8) + 0.5) / 8:
        coverage += np.clip(rows - curve(columns + subpixel), 0, 1) / 8
    pixels = np.rint(BACKGROUND + (SUBJECT - BACKGROUND) * coverage).astype(np.uint8)
    guide = Image.fromarray(pixels).convert("RGB")
    guide.save(output / "arc-guide.png")

    annotated = guide.copy()
    draw = ImageDraw.Draw(annotated)
    font_file = ROOT / "public/fonts/Newsreader.ttf"
    title = ImageFont.truetype(str(font_file), 56)
    body = ImageFont.truetype(str(font_file), 32)
    ink, accent, warm = "#1C2330", "#006A70", "#F9CB82"
    drop = curve(0) - APEX_Y
    draw.text((72, 65), "Huazhou shared horizon", font=title, fill=ink)
    draw.text((74, 136), f"{FW} × {FH} px  ·  Origin at the upper left", font=body, fill=ink)
    draw.text((74, 182), f"y(x) = {APEX_Y:.1f} + {drop:.1f} × ((x − {APEX_X:.0f}) / {FW / 2:.0f})²", font=body, fill=ink)
    draw.line([(0, APEX_Y), (FW, APEX_Y)], fill=accent, width=2)
    draw.line([(APEX_X, 255), (APEX_X, APEX_Y)], fill=accent, width=2)
    draw.line([(x, curve(x)) for x in range(FW)], fill=warm, width=4)
    for x, anchor, label_x in ((0, "la", 36), (FW, "ra", FW - 36)):
        edge_y = curve(x)
        draw.line([(x, edge_y), (label_x, edge_y + 50)], fill=warm, width=2)
        draw.text((label_x, edge_y + 61), f"({x}, {edge_y:.1f})  ·  Y 61%", font=body, fill=warm, anchor=anchor)
    draw.ellipse((APEX_X - 7, APEX_Y - 7, APEX_X + 7, APEX_Y + 7), fill=accent)
    draw.text((APEX_X + 20, APEX_Y - 50), f"Apex ({APEX_X:.0f}, {APEX_Y:.1f})  ·  X 50%, Y 47%", font=body, fill=accent)
    draw.text((FW / 2, 848), f"Drop on each side  {drop:.1f} px  ·  14% of frame height", font=body, fill=warm, anchor="ma")
    annotated.save(output / "arc-guide-annotated.png")


if __name__ == "__main__":
    main()
