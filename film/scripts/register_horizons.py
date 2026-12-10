#!/usr/bin/env python3
"""Find the convex horizon arc in every shot and register it to one shared arc.

For each image in public/shots_raw/ (first variant per id):
  1. per column, find the sky->subject step edge (topmost strong edge);
  2. robust-fit a parabola y = a (x - x0)^2 + y0 (apex x0,y0; curvature a);
  3. pick a scale that matches the target curvature but still covers the frame
     for every apex height the camera will visit;
  4. decide ink colour (light / dark) from the sky luminance behind the title.

Writes data/registration.json, public/shots/<id>.jpg (web-friendly copies)
and out/registration_sheet.jpg (detected arcs, for a visual check).

Overrides: data/registration_overrides.json  {"<id>": {"apex": [x, y], "a": 0.0003, "ink": "dark"}}
(coordinates in source pixels) — use when detection picks the wrong edge.
"""
import json, math, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
RAW, OUT_SHOTS = ROOT / "public" / "shots_raw", ROOT / "public" / "shots"
CFG = json.loads((ROOT / "data" / "film.config.json").read_text(encoding="utf-8"))
FW, FH = CFG["width"], CFG["height"]
APEX_X = CFG["apex"]["x"] * FW
APEX_Y_RANGE = [v * FH for v in CFG["apex"]["yRange"]]  # every apex height the camera visits
TARGET_A = CFG["apex"]["sagitta"] * FH / (FW / 2) ** 2      # curvature in output px
MAX_SCALE = CFG["apex"].get("maxExtraScale", 1.7)
TEXT_BOX = CFG["text"]["inkProbe"]                          # relative box above apex
MAX_EDGE_MAE_PX = 10.0
MAX_EDGE_RESIDUAL_PX = 24.0


def curvature_scale(a_source, a_target=TARGET_A):
    """Return source-to-canvas scale for coefficients expressed in pixel coordinates."""
    if not (math.isfinite(a_source) and math.isfinite(a_target)) or min(a_source, a_target) <= 1e-7:
        raise ValueError("A finite convex source and target curvature is required")
    return a_source / a_target


def column_edges(gray, rgb, k, min_y=0.12):
    """Topmost strong step edge per column (in analysis pixels)."""
    h, w = gray.shape
    feat = np.concatenate([rgb, gray[..., None] * 1.5], axis=2)  # colour + luminance
    cs = np.cumsum(np.pad(feat, ((1, 0), (0, 0), (0, 0))), axis=0)
    ys = np.arange(k, h - k)
    above = (cs[ys] - cs[ys - k]) / k
    below = (cs[ys + k] - cs[ys]) / k
    score = np.linalg.norm(below - above, axis=2)               # (len(ys), w)
    # sky must be calm: penalise texture just above the candidate edge
    sq = np.cumsum(np.pad(gray ** 2, ((1, 0), (0, 0))), axis=0)
    s1 = np.cumsum(np.pad(gray, ((1, 0), (0, 0))), axis=0)
    m = (s1[ys] - s1[ys - k]) / k
    var = np.maximum((sq[ys] - sq[ys - k]) / k - m ** 2, 0)
    score = score - 1.2 * np.sqrt(var)
    lo, hi = int(min_y * h) - k, int(0.95 * h) - k
    score[: max(lo, 0)] = -1
    score[hi:] = -1
    pts = []
    for x in range(w):
        col = score[:, x]
        mx = col.max()
        if mx < 0.08:
            continue
        cand = np.nonzero(col >= 0.6 * mx)[0]
        pts.append((x, ys[cand[0]], mx))
    return np.array(pts, dtype=float)


def fit_parabola(pts, iters=5):
    x, y = pts[:, 0], pts[:, 1]
    keep = np.ones(len(x), bool)
    for _ in range(iters):
        c = np.polyfit(x[keep], y[keep], 2, w=pts[keep, 2])
        r = y - np.polyval(c, x)
        mad = np.median(np.abs(r[keep])) + 1e-6
        keep = np.abs(r) < max(3.0 * mad, 2.0)
    c2, c1, c0 = c
    if c2 <= 1e-7:
        c2 = 1e-7
    x0 = -c1 / (2 * c2)
    y0 = c0 - c1 ** 2 / (4 * c2)
    rms = float(np.sqrt(np.mean((y[keep] - np.polyval(c, x[keep])) ** 2)))
    return float(c2), float(x0), float(y0), float(keep.mean()), rms, keep


def solve_scale(W, H, x0, y0, a):
    """Total scale S (source px -> output px) and apex X in output."""
    cover = max(FW / W, FH / H)
    s_curv = curvature_scale(a)
    ax = APEX_X
    need = [cover * 1.01]
    for yt in APEX_Y_RANGE:
        need += [ax / max(x0, 1), (FW - ax) / max(W - x0, 1), yt / max(y0, 1), (FH - yt) / max(H - y0, 1)]
    s_cover = max(need) * 1.015
    S = min(max(s_curv, s_cover), cover * MAX_SCALE)
    S = max(S, s_cover)
    return S, ax, s_cover, s_curv


def ink_for(img, S, ax, x0, y0):
    """Luminance of the sky region behind the title, in output coordinates."""
    yt = sum(APEX_Y_RANGE) / 2
    bx0, bx1 = TEXT_BOX["x"]
    by0, by1 = TEXT_BOX["yAbove"]
    ox = lambda X: x0 + (X - ax) / S
    oy = lambda Y: y0 + (Y - yt) / S
    box = (ox(bx0 * FW), oy(yt - by0 * FH), ox(bx1 * FW), oy(yt - by1 * FH))
    box = tuple(int(round(v)) for v in box)
    crop = np.asarray(img.crop(box).convert("L"), dtype=float) / 255.0
    lum = float(np.mean(crop))
    return lum


def trim_borders(img, probe=12, safety=2):
    """Generated 16:9 frames often carry 3-5 px letterbox lines (pure black/white)
    on some edges. Cut them, plus a small safety margin, so seams never show."""
    a = np.asarray(img.convert("L"), dtype=float)

    def run(lines):
        n = 0
        for i in range(probe):
            if abs(lines[i] - lines[probe]) > 25 and (lines[i] < 20 or lines[i] > 235):
                n = i + 1
        return n + safety

    t, b = run(a.mean(1)), run(a.mean(1)[::-1])
    l, r = run(a.mean(0)), run(a.mean(0)[::-1])
    W, H = img.size
    return img.crop((l, t, W - r, H - b))


def extend_sky(img, pad, band_frac=0.035, seam=28):
    """Grow a calm sky upward by `pad` px instead of zooming in (keeps resolution).

    Continues the top band's per-column colour, re-adds matching noise and blends
    the seam; film grain in the edit hides the rest."""
    W, H = img.size
    a = np.asarray(img, dtype=float)
    b = max(8, int(band_frac * H))
    band = a[:b]
    row = band.mean(0)
    k = 61
    ker = np.ones(k) / k
    row = np.stack([np.convolve(np.pad(row[:, c], k // 2, mode="edge"), ker, mode="valid") for c in range(3)], 1)
    std = band.std(0).mean(0) * 0.8
    rng = np.random.default_rng(3)
    ext = row[None].repeat(pad + seam, 0) + rng.normal(0, 1, (pad + seam, W, 3)) * std
    out = np.concatenate([ext[:pad], a], 0)
    w = np.linspace(1, 0, seam)[:, None, None]
    out[pad:pad + seam] = ext[pad:] * w + a[:seam] * (1 - w)
    return Image.fromarray(np.clip(out, 0, 255).astype("uint8"))


def sky_is_calm(img, band_frac=0.06):
    g = np.asarray(img.convert("L"), dtype=float) / 255
    band = g[: max(8, int(band_frac * g.shape[0]))]
    return float(band.std()) < 0.07


def main():
    overrides_p = ROOT / "data" / "registration_overrides.json"
    overrides = json.loads(overrides_p.read_text()) if overrides_p.exists() else {}
    OUT_SHOTS.mkdir(parents=True, exist_ok=True)
    only = set(sys.argv[1:])
    reg_p = ROOT / "data" / "registration.json"
    reg = json.loads(reg_p.read_text()) if reg_p.exists() else {}
    files = sorted(p for p in RAW.iterdir() if "__v" not in p.stem and p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"))
    tiles = []
    for p in files:
        sid = p.stem
        if only and sid not in only:
            continue
        img = trim_borders(Image.open(p).convert("RGB"))
        W, H = img.size
        aw = 512
        sc = aw / W
        small = img.resize((aw, int(H * sc)), Image.LANCZOS)
        rgb = np.asarray(small, dtype=float) / 255.0
        gray = rgb @ np.array([0.299, 0.587, 0.114])
        ov = overrides.get(sid, {})
        pts = column_edges(gray, rgb, k=max(6, int(0.035 * small.size[1])), min_y=ov.get("minY", 0.12))
        a, x0, y0, inl, rms, keep = fit_parabola(pts)
        # Bumpy rims (lace, agate, fur) poke above the mean fit and crowd the title.
        # Register the upper envelope near the centre instead: lift the apex by the
        # 8th-percentile residual of the points under the title.
        centre = np.abs(pts[:, 0] - x0) < 0.3 * aw
        resid = pts[centre, 1] - (a * (pts[centre, 0] - x0) ** 2 + y0)
        lift = float(min(0.0, np.percentile(resid, 8))) if centre.sum() > 10 else 0.0
        y0 += lift
        a, x0, y0 = a * sc, x0 / sc, y0 / sc  # back to source px (a scales by sc)
        lift /= sc
        if "apex" in ov:
            x0, y0 = ov["apex"]
            lift = 0.0
        if "a" in ov:
            a = ov["a"]
        S, ax, s_cover, s_curv = solve_scale(W, H, x0, y0, a)
        # If the horizon sits too high, zooming in to push it down costs resolution;
        # extend a calm sky upward instead until the top no longer limits the scale.
        pad = 0
        top_need = max(APEX_Y_RANGE) / max(y0, 1) * 1.015
        if top_need >= S * 0.999 and sky_is_calm(img) and not ov.get("noExtend"):
            S_free = max(s_curv, max(FW / W, FH / H) * 1.01,
                         ax / max(x0, 1) * 1.015, (FW - ax) / max(W - x0, 1) * 1.015)
            S_free = min(S_free, max(FW / W, FH / H) * MAX_SCALE)
            pad = int(min(max(APEX_Y_RANGE) * 1.03 / S_free - y0, 0.6 * H))
            if pad > 8:
                img = extend_sky(img, pad)
                y0 += pad
                H += pad
                S, ax, s_cover, s_curv = solve_scale(W, H, x0, y0, a)
            else:
                pad = 0
        lum = ink_for(img, S, ax, x0, y0)
        ink = ov.get("ink") or ("dark" if lum > CFG["text"]["darkInkAbove"] else "light")
        conf = "low" if (inl < 0.6 or rms > 6 or not (0.15 * H < y0 < 0.85 * H)) else "ok"
        reg[sid] = dict(src=f"shots/{sid}.jpg", w=W, h=H, apex=[round(x0, 1), round(y0, 1)],
                        a=a, scale=round(S, 5), apexX=round(ax, 1), coverScale=round(s_cover, 4),
                        curvScale=round(s_curv, 4), skyLum=round(lum, 3), ink=ink,
                        inliers=round(inl, 2), rms=round(rms, 2), confidence=conf, skyPad=pad, lift=round(lift, 1),
                        overridden=bool(ov))
        img.save(OUT_SHOTS / f"{sid}.jpg", quality=92)
        # debug tile: registered frame at mid apex height with target arc
        yt = sum(APEX_Y_RANGE) / 2
        frame = Image.new("RGB", (FW, FH))
        big = img.resize((int(W * S), int(H * S)), Image.BILINEAR)
        frame.paste(big, (int(round(ax - x0 * S)), int(round(yt - y0 * S))))
        d = ImageDraw.Draw(frame)
        tgt = [(X, yt + TARGET_A * (X - APEX_X) ** 2) for X in range(0, FW, 8)]
        d.line(tgt, fill=(0, 255, 120), width=4)
        fitted = [(X, yt + (a / S) * (X - ax) ** 2) for X in range(0, FW, 8)]
        d.line(fitted, fill=(255, 40, 200), width=3)
        tile = frame.resize((480, 270))
        dd = ImageDraw.Draw(tile)
        dd.rectangle((0, 0, 480, 18), fill=(0, 0, 0))
        dd.text((4, 3), f"{sid} {conf} inl={inl:.2f} rms={rms:.1f} S={S:.2f} ink={ink} L={lum:.2f}", fill=(255, 255, 0))
        tiles.append(tile)
        print(f"{sid:18s} apex=({x0:6.0f},{y0:6.0f}) a={a:.2e} S={S:.3f} (cover {s_cover:.2f} curv {s_curv:.2f}) pad={pad:4d} lift={lift:5.1f} ink={ink:5s} L={lum:.2f} {conf}")
    reg_p.write_text(json.dumps(reg, indent=1))
    if tiles:
        cols = 5
        rows = math.ceil(len(tiles) / cols)
        sheet = Image.new("RGB", (cols * 480, rows * 270))
        for i, t in enumerate(tiles):
            sheet.paste(t, ((i % cols) * 480, (i // cols) * 270))
        (ROOT / "out").mkdir(exist_ok=True)
        sheet.save(ROOT / "out" / "registration_sheet.jpg", quality=85)


if __name__ == "__main__":
    main()
