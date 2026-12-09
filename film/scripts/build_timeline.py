#!/usr/bin/env python3
"""Turn data/film.config.json + data/shotlist.json into data/timeline.json.

The timeline is the single source of truth for both the Remotion composition and
the score generator: every cut, title beat and end-card beat in absolute frames.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
cfg = json.loads((ROOT / "data" / "film.config.json").read_text(encoding="utf-8"))
shots = json.loads((ROOT / "data" / "shotlist.json").read_text(encoding="utf-8"))["shots"]
fps = cfg["fps"]

by_act = {}
for s in shots:
    by_act.setdefault(s["act"], []).append(s["id"])

f = round(cfg["open"]["seconds"] * fps)
timeline = {"fps": fps, "width": cfg["width"], "height": cfg["height"],
            "open": {"from": 0, "to": f}, "shots": [], "texts": [], "cuts": [f]}
for act in cfg["acts"]:
    ids = by_act.get(act["act"], [])
    if len(ids) != len(act["frames"]):
        raise SystemExit(f"act {act['act']}: {len(ids)} shots but {len(act['frames'])} durations")
    act_from = f
    for i, (sid, n) in enumerate(zip(ids, act["frames"])):
        timeline["shots"].append({"id": sid, "act": act["act"], "from": f, "to": f + n})
        f += n
        timeline["cuts"].append(f)
    if "text" in act:
        t = {"text": act["text"], "from": act_from, "to": f}
        if "morph" in act:
            m = act["morph"]
            start = timeline["shots"][-len(ids) + m["atShot"]]["from"]
            t["morph"] = {"from": m["from"], "start": start, "frames": m["frames"]}
        previous = timeline["texts"][-1] if timeline["texts"] else None
        if previous and previous["to"] == t["from"] and previous["text"] == t["text"] and "morph" not in previous and "morph" not in t:
            previous["to"] = t["to"]
        else:
            timeline["texts"].append(t)

timeline["montage"] = {"from": timeline["open"]["to"], "to": f}
end = cfg["end"]
beats, b = [], f
for beat in end["beats"]:
    n = round(beat["seconds"] * fps)
    beats.append({**beat, "from": b, "to": b + n})
    b += n
tilt_n = round(end["tiltSeconds"] * fps)
tilt_from = beats[-1]["to"] - round(0.45 * tilt_n)
beats[-1]["to"] = tilt_from + tilt_n  # the lockup rides the tilt out of frame
timeline["end"] = {"from": f, "beats": beats, "tilt": {"from": tilt_from, "to": tilt_from + tilt_n},
                   "limbApexStart": end["limbApexStart"], "limbApexEnd": end["limbApexEnd"]}
timeline["durationInFrames"] = tilt_from + tilt_n + 6  # hold the loop frame briefly
timeline["totalShots"] = 1 + len(timeline["shots"]) + 1  # open + montage slots + end card
timeline["status"] = cfg.get("status", "planned")
target_frames = cfg.get("targetTotalFrames", 720)
target_shots = cfg.get("targetTotalShots", 36)
if timeline["durationInFrames"] != target_frames:
    raise SystemExit(f"expected {target_frames} frames, got {timeline['durationInFrames']}")
if timeline["totalShots"] != target_shots:
    raise SystemExit(f"expected {target_shots} total shots (open + montage + end), got {timeline['totalShots']}")
timeline["camera"] = {"apexX": cfg["apex"]["x"], "yStart": cfg["apex"]["yStart"], "yEnd": cfg["apex"]["yEnd"],
                      "openLimbApex": cfg["open"]["limbApex"]}
timeline["text"] = cfg["text"]

(ROOT / "data" / "timeline.json").write_text(json.dumps(timeline, indent=1))
d = timeline["durationInFrames"]
print(f"{timeline['totalShots']} total shots (open + {len(timeline['shots'])} montage + end), montage {timeline['montage']['from']}-{f}, end {f}-{d} ({d / fps:.2f}s)")
for t in timeline["texts"]:
    print(f"  text {t['text']!r}: {t['from'] / fps:.2f}-{t['to'] / fps:.2f}s")
for bt in beats:
    print(f"  beat {bt['text']!r}: {bt['from'] / fps:.2f}-{bt['to'] / fps:.2f}s")
