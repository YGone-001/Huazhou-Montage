#!/usr/bin/env python3
"""Turn data/film.config.json + data/shotlist.json into data/timeline.json.

The timeline is the single source of truth for both the Remotion composition and
the score generator: every cut, title beat and end-card beat in absolute frames.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
cfg = json.loads((ROOT / "data" / "film.config.json").read_text(encoding="utf-8"))
shotlist = json.loads((ROOT / "data" / "shotlist.json").read_text(encoding="utf-8"))
raw_shots = shotlist["shots"]
fps = cfg["fps"]

# Support both legacy 34-montage-only lists and formal 36-shot lists (open + 34 montage + end).
montage_shots = [s for s in raw_shots if s.get("role", "montage") == "montage"]
open_shot = next((s for s in raw_shots if s.get("role") == "open"), None)
end_shot = next((s for s in raw_shots if s.get("role") == "end"), None)

by_act = {}
for s in montage_shots:
    by_act.setdefault(s["act"], []).append(s)

f = round(cfg["open"]["seconds"] * fps)
timeline = {
    "fps": fps,
    "width": cfg["width"],
    "height": cfg["height"],
    "open": {
        "id": open_shot["id"] if open_shot else "S01",
        "title": open_shot.get("title", "序章") if open_shot else "序章",
        "from": 0,
        "to": f,
    },
    "shots": [],
    "allShots": [],
    "texts": [],
    "cuts": [f],
}

if open_shot:
    if open_shot.get("from", 0) != 0 or open_shot.get("to", f) != f:
        raise SystemExit(f"open shot {open_shot['id']} expected [0, {f}), got [{open_shot.get('from')}, {open_shot.get('to')})")
    timeline["allShots"].append({
        "id": open_shot["id"],
        "role": "open",
        "act": "OPEN",
        "editPosition": open_shot.get("editPosition"),
        "chapter": open_shot.get("chapter"),
        "from": 0,
        "to": f,
        "frames": f,
        "title": open_shot.get("title"),
        "catalogRef": open_shot.get("catalogRef"),
        "mediaType": open_shot.get("mediaType", "procedural"),
        "proceduralVariant": open_shot.get("proceduralVariant"),
        "assetId": open_shot.get("assetId"),
        "assetStatus": open_shot.get("assetStatus", "PASS"),
        "ink": open_shot.get("ink", "light"),
        "skyHex": open_shot.get("skyHex"),
        "subjectHex": open_shot.get("subjectHex"),
        "arcCarrier": open_shot.get("arcCarrier"),
        "batch": open_shot.get("batch"),
        "locality": open_shot.get("locality"),
        "culturalName": open_shot.get("culturalName"),
        "captionText": open_shot.get("captionText"),
        "inscriptionZh": open_shot.get("inscriptionZh"),
        "inscriptionEn": open_shot.get("inscriptionEn"),
        "inscriptionRole": open_shot.get("inscriptionRole", "opening"),
    })
else:
    timeline["allShots"].append({"id": "S01", "role": "open", "act": "OPEN", "from": 0, "to": f, "frames": f, "mediaType": "procedural"})

for act in cfg["acts"]:
    items = by_act.get(act["act"], [])
    if len(items) != len(act["frames"]):
        raise SystemExit(f"act {act['act']}: {len(items)} shots but {len(act['frames'])} durations")
    act_from = f
    for s, n in zip(items, act["frames"]):
        if "from" in s and "to" in s and (s["from"] != f or s["to"] != f + n):
            raise SystemExit(f"shot {s['id']} interval mismatch: expected [{f}, {f + n}), got [{s['from']}, {s['to']})")
        slot = {
            "id": s["id"],
            "role": "montage",
            "act": s["act"],
            "editPosition": s.get("editPosition"),
            "chapter": s.get("chapter"),
            "from": f,
            "to": f + n,
            "frames": n,
            "title": s.get("title"),
            "catalogRef": s.get("catalogRef"),
            "mediaType": s.get("mediaType", "still"),
            "proceduralVariant": s.get("proceduralVariant"),
            "assetId": s.get("assetId"),
            "assetStatus": s.get("assetStatus", "PENDING_INPUT"),
            "ink": s.get("ink", "light"),
            "skyHex": s.get("skyHex"),
            "subjectHex": s.get("subjectHex"),
            "arcCarrier": s.get("arcCarrier"),
            "batch": s.get("batch"),
            "compositionCategory": s.get("compositionCategory"),
            "backgroundType": s.get("backgroundType"),
            "spatialScale": s.get("spatialScale"),
            "motionDesign": s.get("motionDesign"),
            "visualComplexity": s.get("visualComplexity"),
            "locality": s.get("locality"),
            "culturalName": s.get("culturalName"),
            "captionText": s.get("captionText"),
            "captionVisibility": s.get("captionVisibility", "always"),
            "captionTiming": s.get("captionTiming"),
            "captionStyle": s.get("captionStyle", "styleA"),
            "inscriptionZh": s.get("inscriptionZh"),
            "inscriptionEn": s.get("inscriptionEn"),
            "inscriptionRole": s.get("inscriptionRole", "body"),
            "inscriptionLiftPx": s.get("inscriptionLiftPx", 0),
        }
        timeline["shots"].append(slot)
        timeline["allShots"].append(slot)
        f += n
        timeline["cuts"].append(f)
    if "text" in act:
        t = {"text": act["text"], "from": act_from, "to": f}
        if "morph" in act:
            m = act["morph"]
            start = timeline["shots"][-len(items) + m["atShot"]]["from"]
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
end_to = tilt_from + tilt_n + 6  # hold the loop frame briefly
timeline["end"] = {
    "id": end_shot["id"] if end_shot else "S36",
    "from": f,
    "to": end_to,
    "beats": beats,
    "tilt": {"from": tilt_from, "to": tilt_from + tilt_n},
    "limbApexStart": end["limbApexStart"],
    "limbApexEnd": end["limbApexEnd"],
}
timeline["allShots"].append({
    "id": end_shot["id"] if end_shot else "S36",
    "role": "end",
    "act": "END",
    "editPosition": end_shot.get("editPosition") if end_shot else None,
    "chapter": end_shot.get("chapter") if end_shot else None,
    "from": f,
    "to": end_to,
    "frames": end_to - f,
    "title": end_shot.get("title", "片尾") if end_shot else "片尾",
    "catalogRef": end_shot.get("catalogRef") if end_shot else None,
    "mediaType": end_shot.get("mediaType", "procedural") if end_shot else "procedural",
    "proceduralVariant": end_shot.get("proceduralVariant") if end_shot else "end_card",
    "assetId": end_shot.get("assetId") if end_shot else "PROC_END_CARD",
    "assetStatus": end_shot.get("assetStatus", "DRAFT") if end_shot else "DRAFT",
    "ink": end_shot.get("ink", "light") if end_shot else "light",
    "skyHex": end_shot.get("skyHex") if end_shot else "#132029",
    "subjectHex": end_shot.get("subjectHex") if end_shot else "#3F1B1B",
    "arcCarrier": end_shot.get("arcCarrier") if end_shot else "程序化星球晨弧闭环",
    "batch": end_shot.get("batch") if end_shot else None,
    "locality": end_shot.get("locality") if end_shot else None,
    "culturalName": end_shot.get("culturalName") if end_shot else None,
    "captionText": end_shot.get("captionText") if end_shot else None,
    "inscriptionZh": end_shot.get("inscriptionZh") if end_shot else None,
    "inscriptionEn": end_shot.get("inscriptionEn") if end_shot else None,
    "inscriptionRole": end_shot.get("inscriptionRole", "finale") if end_shot else "finale",
})

timeline["durationInFrames"] = end_to
timeline["totalShots"] = len(timeline["allShots"])
timeline["status"] = cfg.get("status", "planned")

target_frames = cfg.get("targetTotalFrames", 720)
target_shots = cfg.get("targetTotalShots", 36)
if timeline["durationInFrames"] != target_frames:
    raise SystemExit(f"expected {target_frames} frames, got {timeline['durationInFrames']}")
if timeline["totalShots"] != target_shots:
    raise SystemExit(f"expected {target_shots} total shots (open + montage + end), got {timeline['totalShots']}")

# Contiguity check across all 36 half-open intervals [from, to)
cursor = 0
for s in timeline["allShots"]:
    if s["from"] != cursor or s["to"] <= s["from"]:
        raise SystemExit(f"non-contiguous interval on {s['id']}: expected from={cursor}, got [{s['from']}, {s['to']})")
    cursor = s["to"]
if cursor != target_frames:
    raise SystemExit(f"final cursor {cursor} != {target_frames}")

timeline["camera"] = {
    "apexX": cfg["apex"]["x"],
    "yStart": cfg["apex"]["yStart"],
    "yEnd": cfg["apex"]["yEnd"],
    "openLimbApex": cfg["open"]["limbApex"],
    "zoomStart": cfg.get("camera", {}).get("zoomStart", 1.0),
    "zoomEnd": cfg.get("camera", {}).get("zoomEnd", 1.028),
}
timeline["text"] = cfg["text"]

(ROOT / "data" / "timeline.json").write_text(json.dumps(timeline, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
d = timeline["durationInFrames"]
print(f"{timeline['totalShots']} total shots (open + {len(timeline['shots'])} montage + end), montage {timeline['montage']['from']}-{f}, end {f}-{d} ({d / fps:.2f}s)")
for t in timeline["texts"]:
    print(f"  text {t['text']!r}: {t['from'] / fps:.2f}-{t['to'] / fps:.2f}s")
for bt in beats:
    print(f"  beat {bt['text']!r}: {bt['from'] / fps:.2f}-{bt['to'] / fps:.2f}s")
