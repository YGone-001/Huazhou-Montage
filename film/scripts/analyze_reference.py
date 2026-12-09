#!/usr/bin/env python3
"""Study a reference film: cuts, rhythm curve, horizon geometry, palette.

  python3 scripts/analyze_reference.py path/to/reference.mp4 out/reference

Produces in the out dir:
  sheet_N.jpg        timestamped contact sheets (2 fps)
  shots/shot_NN.jpg  one mid-frame per detected shot
  report.json        cut times, per-shot duration, arc apex/sagitta per shot, mean colour
  report.txt         human summary: rhythm phases and suggested film.config values
Needs ffmpeg/ffprobe, numpy, Pillow.
"""
import json, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))


def ff(*args):
    return subprocess.run(["ffmpeg", "-v", "error", "-y", *args], capture_output=True, text=True)


def probe(video):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height,r_frame_rate:format=duration", "-of", "json", video],
                         capture_output=True, text=True).stdout
    d = json.loads(out)
    s = d["streams"][0]
    num, den = s["r_frame_rate"].split("/")
    return s["width"], s["height"], float(num) / float(den), float(d["format"]["duration"])


def detect_cuts(video, thresh):
    r = subprocess.run(["ffmpeg", "-i", video, "-vf", f"select='gt(scene,{thresh})',showinfo", "-f", "null", "-"],
                       capture_output=True, text=True)
    times = []
    for line in r.stderr.splitlines():
        if "pts_time:" in line:
            times.append(float(line.split("pts_time:")[1].split()[0]))
    return times


def arc_of(img):
    """Reuse the registration detector on a reference frame."""
    from register_horizons import column_edges, fit_parabola
    W, H = img.size
    aw = 512
    sc = aw / W
    small = img.convert("RGB").resize((aw, int(H * sc)))
    rgb = np.asarray(small, dtype=float) / 255
    gray = rgb @ np.array([0.299, 0.587, 0.114])
    pts = column_edges(gray, rgb, k=max(6, int(0.035 * small.size[1])))
    if len(pts) < 20:
        return None
    a, x0, y0, inl, rms, _ = fit_parabola(pts)
    h = small.size[1]
    sag = a * (aw / 2) ** 2 / h  # drop from apex to frame edge, in frame heights
    if not (0.05 < y0 / h < 0.95 and 0 < sag < 0.8):
        return None  # no convincing single arc in this shot
    return {"apexX": round(x0 / aw, 3), "apexY": round(y0 / h, 3), "sagitta": round(sag, 3),
            "inliers": round(inl, 2), "rms": round(rms, 2)}


def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    video, out = sys.argv[1], Path(sys.argv[2])
    (out / "shots").mkdir(parents=True, exist_ok=True)
    W, H, fps, dur = probe(video)
    ff("-i", video, "-vf", "fps=2,scale=480:-1,drawtext=text='%{pts\\:hms}':x=8:y=8:fontsize=20:fontcolor=yellow:box=1:boxcolor=black@0.6,tile=5x4",
       str(out / "sheet_%d.jpg"))
    cuts = detect_cuts(video, 0.15)
    # merge cuts closer than 2 frames (flashes / dissolves)
    merged = []
    for c in cuts:
        if not merged or c - merged[-1] > 2.0 / fps:
            merged.append(c)
    bounds = [0.0] + merged + [dur]
    shots = []
    for i in range(len(bounds) - 1):
        a, b = bounds[i], bounds[i + 1]
        mid = (a + b) / 2
        p = out / "shots" / f"shot_{i:02d}.jpg"
        ff("-ss", f"{mid:.3f}", "-i", video, "-frames:v", "1", "-vf", "scale=960:-1", str(p))
        rec = {"index": i, "start": round(a, 3), "end": round(b, 3), "dur": round(b - a, 3),
               "frames": round((b - a) * fps)}
        if p.exists():
            img = Image.open(p)
            rec["meanColor"] = "#%02x%02x%02x" % tuple(int(v) for v in np.asarray(img.convert("RGB")).reshape(-1, 3).mean(0))
            rec["arc"] = arc_of(img)
        shots.append(rec)
    good = [s["arc"] for s in shots if s.get("arc") and s["arc"]["inliers"] > 0.7 and s["arc"]["rms"] < 6]
    summary = {"video": video, "width": W, "height": H, "fps": fps, "duration": dur, "shots": shots}
    if good:
        summary["arcMedian"] = {k: float(np.median([g[k] for g in good])) for k in ("apexY", "sagitta")}
    (out / "report.json").write_text(json.dumps(summary, indent=1))

    lines = [f"{video}: {W}x{H} @ {fps:g} fps, {dur:.2f}s, {len(shots)} shots"]
    lines.append("idx  start   dur  frames  apexY  sag   colour")
    for s in shots:
        arc = s.get("arc") or {}
        lines.append(f"{s['index']:3d} {s['start']:6.2f} {s['dur']:5.2f} {s['frames']:6d}  "
                     f"{arc.get('apexY', '-'):>5}  {arc.get('sagitta', '-'):>4}  {s.get('meanColor', '')}")
    # rhythm phases: group consecutive shots of similar length
    durs = [s["dur"] for s in shots]
    lines.append("")
    lines.append("rhythm (shot length over time): " + " ".join(f"{d:.2f}" for d in durs))
    if good:
        m = summary["arcMedian"]
        lines.append(f"arc median: apexY={m['apexY']:.3f} sagitta={m['sagitta']:.3f}  -> film.config apex.yStart/yEnd, apex.sagitta")
    (out / "report.txt").write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
