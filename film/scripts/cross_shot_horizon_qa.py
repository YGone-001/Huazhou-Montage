#!/usr/bin/env python3
"""Audit a frame-exact, clean render against fingerprinted physical-edge observations."""

from __future__ import annotations

import argparse
from collections import Counter
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path

import cv2
import numpy as np

from asset_registry import probe_video
from register_horizons import MAX_EDGE_MAE_PX, MAX_EDGE_RESIDUAL_PX

FILM = Path(__file__).resolve().parents[1]
ROOT = FILM.parent
WIDTH, HEIGHT = 1920, 1080
SAMPLE_X = np.arange(96, 1825, 48)
FIT_X = np.arange(120, 1801, 48)
MIN_COVER = 0.80
PAIR_MAE_LIMIT = 12.0
DRIFT_P95_LIMIT = 24.0


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


@lru_cache(maxsize=None)
def digest(path):
    if not path.is_file():
        return None
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def camera_at(frame, timeline, config):
    montage = timeline["montage"]
    start, end = montage["from"], montage["to"]
    progress = min(1.0, max(0.0, (frame - start) / (end - start - 1)))
    camera = timeline["camera"]
    zoom = camera["zoomStart"] + (camera["zoomEnd"] - camera["zoomStart"]) * progress
    apex_ease = (1 - math.cos(math.pi * min(1.0, max(0.0, (frame - start) / (end - start))))) / 2
    apex = config["apex"]
    y = HEIGHT * (apex["yStart"] + (apex["yEnd"] - apex["yStart"]) * apex_ease)
    return apex["x"] * WIDTH, y, zoom


def target_at(xs, camera, sagitta):
    ax, ay, zoom = camera
    return ay + (sagitta / zoom) * ((xs - ax) / (WIDTH / 2)) ** 2


def source_frame(asset, slot, frame, fps):
    if asset["mediaType"] not in {"video", "sequence"}:
        return None
    start, end = asset["validFrameRange"]
    requested = start + frame - slot["from"]
    if requested >= end:
        raise ValueError(f"{slot['id']} requests a frame outside its registered window")
    input_fps = asset.get("renderFps", asset["fps"])
    return {
        "requestedCompositionRateFrame": requested,
        "inputTimestampSec": requested / fps,
        "renderInputFrame": requested if input_fps == fps else None,
        "renderInputRate": input_fps,
    }


def local_transform(asset, slot, frame, fps, camera):
    reg = asset.get("registration")
    if not reg:
        return None
    ax, ay, zoom = camera
    request = source_frame(asset, slot, frame, fps)
    correction = next((point for point in asset.get("temporalStabilization") or []
                       if request and point["frame"] == request["requestedCompositionRateFrame"] and point["usable"]), None)
    scale = reg["scale"] * zoom
    dx = dy = 0
    if correction:
        scale *= correction["dScale"]
        dx, dy = correction["dx"] * zoom, correction["dy"] * zoom
    return {
        "scale": scale,
        "leftPx": ax + (reg["apexX"] - ax) * zoom - reg["apex"][0] * scale + dx,
        "topPx": ay - reg["apex"][1] * scale + dy,
        "sourceFrame": request,
        "temporalCorrection": correction,
    }


def fingerprints(asset):
    source = asset.get("sourcePath")
    reg = asset.get("registration")
    render = FILM / "public" / reg["src"] if reg else ROOT / source if source else None
    raw_hash = digest(ROOT / source) if source else None
    render_hash = digest(render) if render else None
    return {
        "sourceHash": raw_hash, "renderInputHash": render_hash,
        "sourceMatches": raw_hash is not None and raw_hash == asset.get("sourceHash"),
        "renderInputMatches": render_hash is not None and render_hash == asset.get("renderInputHash", asset.get("sourceHash")),
    }


def approved_region(lock, identity, frame, video_sha):
    if not lock or not identity["sourceMatches"] or not identity["renderInputMatches"]:
        return None
    if any(lock.get(key) != identity[key] for key in ("sourceHash", "renderInputHash")):
        return None
    if not lock.get("edgeSearchRegion") or not lock.get("approvedFrameRange"):
        return None
    start, stop = lock["approvedFrameRange"]
    if not start <= frame < stop:
        return None
    return lock.get("edgeSearchRegion") if video_sha == lock.get("videoHash") else None


def sample_edge(lab, xs, region, camera, sky_apex):
    """Sample a designated edge in the real image. Reject ambiguous competing transitions."""
    ax, ay, zoom = camera
    guides = np.asarray(region["centerline"], dtype=float)
    source_x = ax + (xs - ax) / zoom
    reference_y = np.interp(source_x, guides[:, 0], guides[:, 1], left=np.nan, right=np.nan)
    ys = ay + (reference_y - sky_apex) * zoom
    selected = np.full(len(xs), np.nan)
    sign = region.get("luminanceSign", 0)
    half = region["halfBandPx"] * zoom
    for idx, (x, y) in enumerate(zip(xs, ys)):
        if not np.isfinite(y) or any(a <= x <= b for a, b in region.get("occlusionRegions", [])):
            continue
        lo, hi = max(4, math.ceil(y - half)), min(HEIGHT - 5, math.floor(y + half))
        if hi - lo < 4:
            continue
        ab = lab[lo-3:hi-2, x-2:x+3].mean(axis=1)
        be = lab[lo+3:hi+4, x-2:x+3].mean(axis=1)
        delta = be - ab
        strength = sign * delta[:, 0] if sign else np.linalg.norm(delta, axis=1)
        k = int(strength.argmax())
        other = np.concatenate((strength[:max(0, k-8)], strength[k+9:]))
        if strength[k] < region.get("minContrast", 7.0) or (other.size and other.max() >= 0.85 * strength[k]):
            continue
        selected[idx] = lo + k
    return selected


def fit_edge(x, y):
    mask = np.isfinite(y)
    if mask.mean() < MIN_COVER:
        return None
    shape = np.polyfit(x[mask], y[mask], 2)
    residual = np.abs(y[mask] - np.polyval(shape, x[mask]))
    inlier = mask.copy()
    inlier[mask] = residual <= max(2.5, 2.8 * float(np.median(residual)))
    if inlier.mean() < MIN_COVER:
        return None
    a, b, c = np.polyfit(x[inlier], y[inlier], 2)
    if a <= 1e-7:
        return None
    x0 = -b / (2 * a)
    return {"apexX": float(x0), "apexY": float(np.polyval([a,b,c], x0)),
            "curvature": float(a), "sagitta": float(a * (WIDTH / 2)**2)}


def measure_edge(frame_bgr, region, camera, config):
    lab = cv2.cvtColor(cv2.GaussianBlur(frame_bgr, (0,0), 1.2), cv2.COLOR_BGR2LAB)
    lab = lab.astype(np.float32)
    sky_apex = config["apex"]["yStart"] * HEIGHT
    fits = sample_edge(lab, FIT_X, region, camera, sky_apex)
    observed = sample_edge(lab, SAMPLE_X, region, camera, sky_apex)
    valid = np.isfinite(observed)
    shape = fit_edge(FIT_X, fits)
    residuals = abs(observed[valid] - target_at(SAMPLE_X[valid], camera, config["apex"]["sagitta"] * HEIGHT))
    measured = len(residuals) >= math.ceil(MIN_COVER * len(SAMPLE_X))
    return {
        "fit": shape, "coverage": float(valid.mean()),
        "targetMAE": float(residuals.mean()) if measured else None,
        "maximumResidual": float(residuals.max()) if measured else None,
        "fitPoints": [[int(x), int(y)] for x,y in zip(FIT_X,fits) if np.isfinite(y)],
        "holdoutY": [float(y) if np.isfinite(y) else None for y in observed],
        "occlusionRegions": region.get("occlusionRegions", []),
        "detectionConfidence": "measured" if shape and measured else "insufficient",
    }


def pair_metrics(before, after):
    a, b = (np.asarray(item["holdoutY"], dtype=float) for item in (before, after))
    valid = np.isfinite(a) & np.isfinite(b)
    d = abs(a[valid] - b[valid])
    coverage = float(valid.mean())
    return {
        "commonCoverage": coverage,
        "pairwiseMAE": float(d.mean()) if coverage >= MIN_COVER else None,
        "pairwiseP95": float(np.percentile(d, 95)) if coverage >= MIN_COVER else None,
        "pairwiseMax": float(d.max()) if coverage >= MIN_COVER else None,
    }


def compare(before, after, neighborhoods, visual, *, require_drift=True):
    unknown = dict.fromkeys(("apexDeltaX", "apexDeltaY", "sagittaDelta", "curvatureDelta",
                            "commonCoverage", "pairwiseMAE", "pairwiseP95", "pairwiseMax", "nearCutDriftP95"))
    if before is None or after is None:
        return unknown | {"geometryStatus": "MANUAL_REVIEW_REQUIRED",
                          "finalStatus": "FAIL" if visual == "FAIL" else "MANUAL_REVIEW_REQUIRED"}
    pair = pair_metrics(before, after)
    if any(item["fit"] is None for item in (before, after)) or pair["pairwiseMAE"] is None:
        return unknown | pair | {"geometryStatus": "MANUAL_REVIEW_REQUIRED",
                                 "finalStatus": "FAIL" if visual == "FAIL" else "MANUAL_REVIEW_REQUIRED"}
    delta = {k: abs(before["fit"][s] - after["fit"][s]) for k,s in
             (("apexDeltaX","apexX"), ("apexDeltaY","apexY"), ("sagittaDelta","sagitta"), ("curvatureDelta","curvature"))}
    temporal = [pair_metrics(item, reference)["pairwiseP95"] if item else None
                for group, reference in zip(neighborhoods,(before,after)) for item in group]
    drift = max(temporal) if temporal and all(d is not None for d in temporal) else None
    out = unknown | pair | delta | {"nearCutDriftP95": drift}
    bad = (
        any(item["targetMAE"] > MAX_EDGE_MAE_PX or item["maximumResidual"] > MAX_EDGE_RESIDUAL_PX for item in (before,after))
        or pair["pairwiseMAE"] > PAIR_MAE_LIMIT or pair["pairwiseP95"] > 24
        or delta["apexDeltaX"] > 12 or delta["apexDeltaY"] > 8 or delta["sagittaDelta"] > 12
        or (drift is not None and drift > DRIFT_P95_LIMIT)
    )
    geometry = "FAIL" if bad else "PASS" if drift is not None or not require_drift else "MANUAL_REVIEW_REQUIRED"
    final = "FAIL" if geometry == "FAIL" or visual == "FAIL" else geometry if visual == "PASS" else "MANUAL_REVIEW_REQUIRED"
    return out | {"geometryStatus": geometry, "finalStatus": final}


def audit(video, output, timeline, config, registry, semantics, reviews):
    meta = probe_video(video)
    if (meta["width"], meta["height"], meta["fps"], meta["totalFrames"]) != (WIDTH, HEIGHT, 30, 720):
        raise ValueError("Expected a clean 1920×1080, 30 FPS, 720-frame render")
    slots = timeline["allShots"]
    if len(slots) != 36 or any(a["to"] != b["from"] for a,b in zip(slots, slots[1:])):
        raise ValueError("Timeline must contain 36 contiguous slots")
    by_frame = {f: slot for slot in slots for f in range(slot["from"],slot["to"])}
    cuts = timeline["cuts"]
    if cuts != [slot["from"] for slot in slots[1:]] or len(by_frame) != 720:
        raise ValueError("Timeline cut map disagrees with shot intervals")
    assets = {asset["shotId"]: asset for asset in registry["assets"]}
    for asset_id in {s["assetId"] for s in slots}:
        if asset_id not in assets:
            raise ValueError(f"Missing registered asset: {asset_id}")
    identity = {key: fingerprints(assets[key]) for key in {s["assetId"] for s in slots}}
    video_sha = digest(video)
    # A reviewed render identity certifies active-picture coordinates. Diagnostic scale/shear is a different input.
    if video_sha != semantics.get("cleanVideoHash"):
        raise ValueError("Use the clean render bound to this measurement manifest")
    evidence_dir = output.parent / (output.stem.replace("-cross-shot-metrics", "") + "-physical-edge-evidence")
    evidence_dir.mkdir(parents=True, exist_ok=True)
    need = {f for cut in cuts for f in range(cut-4,cut+4)}
    cap = cv2.VideoCapture(str(video))
    observed, observations, snapshots = [], {}, {}
    previous = None
    for frame in range(720):
        ok, pixels = cap.read()
        if not ok:
            raise ValueError(f"Missing decoded frame {frame}")
        small = cv2.resize(pixels,(160,90),interpolation=cv2.INTER_AREA)
        if previous is not None and cv2.absdiff(small,previous).mean() >= 16.0:
            observed.append(frame)
        previous = small
        if frame not in need:
            continue
        slot = by_frame[frame]
        asset = assets[slot["assetId"]]
        lock = semantics["shots"].get(slot["id"])
        camera = camera_at(frame, timeline, config)
        region = approved_region(lock,identity[slot["assetId"]],frame,video_sha)
        measurement = measure_edge(pixels,region,camera,config) if region else None
        observations[frame] = {
            "shot": slot["id"], "asset": asset["shotId"], "camera": camera,
            "transform": local_transform(asset,slot,frame,timeline["fps"],camera),
            "physicalEdge": lock.get("primaryHorizonDescription") if lock else slot.get("arcCarrier"),
            "physicalEdgeSource": lock.get("physicalEdgeSource") if lock else None,
            "fingerprints": identity[slot["assetId"]], "edgeSearchRegion": region,
            "measurement": measurement,
        }
        if frame in cuts or frame+1 in cuts:
            small = cv2.resize(pixels,(480,270),interpolation=cv2.INTER_AREA)
            plot_x = np.arange(0, WIDTH, 16)
            target = target_at(plot_x,camera,config["apex"]["sagitta"]*HEIGHT)
            for x,y in zip(plot_x,target):
                cv2.circle(small,(round(x/4),round(y/4)),1,(10,190,245),-1)
            if measurement:
                for x,y in zip(SAMPLE_X,measurement["holdoutY"]):
                    if y is not None:
                        cv2.circle(small,(round(x/4),round(y/4)),2,(70,235,155),-1)
            snapshots[frame] = small
    if cap.read()[0] or observed != cuts:
        raise ValueError(f"Decoded cut map does not match timeline: {observed}")
    cap.release()
    rows, tiles = [], []
    for index, cut in enumerate(cuts,1):
        name = f"C{index:02d}"
        before, after = observations[cut-1], observations[cut]
        visual_review = reviews.get(name,"MANUAL_REVIEW_REQUIRED")
        exception = isinstance(visual_review,dict) and visual_review.get("status") == "ARTISTIC_EXCEPTION"
        visual = visual_review if isinstance(visual_review,str) else "MANUAL_REVIEW_REQUIRED"
        contexts = [[observations[f]["measurement"] for f in indices if observations[f]["shot"] == edge["shot"]]
                    for indices, edge in ((range(cut-4,cut-1),before),(range(cut+1,cut+4),after))]
        tile = cv2.hconcat([snapshots[cut-1],snapshots[cut]])
        tile = cv2.copyMakeBorder(tile,27,0,0,0,cv2.BORDER_CONSTANT,value=(25,30,39))
        result = compare(before["measurement"],after["measurement"],contexts,visual)
        if not all(edge["fingerprints"][key] for edge in (before,after)
                   for key in ("sourceMatches","renderInputMatches")):
            result["geometryStatus"] = "PENDING_INPUT"
            result["finalStatus"] = "FAIL" if visual == "FAIL" else "PENDING_INPUT"
        if exception and visual_review.get("directorConfirmed") and visual_review.get("evidence"):
            result["finalStatus"] = "ARTISTIC_EXCEPTION"
        cv2.putText(tile,f"{name} {before['shot']} > {after['shot']} f{cut} | {result['finalStatus']}",
                    (8,19),cv2.FONT_HERSHEY_SIMPLEX,0.55,(238,238,238),1,cv2.LINE_AA)
        path = evidence_dir / f"{name}-{before['shot']}-{after['shot']}.jpg"
        cv2.imencode(".jpg",tile)[1].tofile(path)
        tiles.append(tile)
        rows.append({
            "cutId": name, "previousShot": before["shot"], "nextShot": after["shot"], "actualFrameIndex": cut,
            "timestamp": cut/timeline["fps"], "previousPhysicalEdge": before["physicalEdge"],
            "nextPhysicalEdge": after["physicalEdge"], "previous": before, "next": after,
            "measurementProvenance": "Real decoded Lab edge samples. Disjoint fit and holdout columns.",
            "visualContinuity": visual, "artisticException": visual_review if exception else None, "evidence": path.name,
            "context": {f: observations[f] for f in range(cut-4,cut+4)},
        } | result)
    sheet = output.with_name(output.stem.replace("-cross-shot-metrics","") + "-cut-boundary-sheet.jpg")
    blank = np.zeros_like(tiles[0])
    cv2.imencode(".jpg",cv2.vconcat([cv2.hconcat([tile,mate]) for tile,mate in zip(tiles[::2],tiles[1::2]+[blank])]))[1].tofile(sheet)
    result = {"videoHash": video_sha, "video": meta, "detectedCuts": observed, "sampleX": SAMPLE_X.tolist(),
              "fitX": FIT_X.tolist(), "counts": dict(Counter(row["finalStatus"] for row in rows)),
              "geometryCounts": dict(Counter(row["geometryStatus"] for row in rows)), "cuts": rows}
    output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--timeline",type=Path,default=FILM/"data/timeline.json")
    parser.add_argument("--registry",type=Path,default=FILM/"data/asset-registry.json")
    parser.add_argument("--semantics",type=Path,required=True)
    args = parser.parse_args()
    manifest = read_json(args.semantics)
    results = audit(args.video,args.output,read_json(args.timeline),read_json(FILM/"data/film.config.json"),
                    read_json(args.registry),manifest,manifest.get("visualReviews",{}))
    print(json.dumps({"continuity":results["counts"],"geometry":results["geometryCounts"]}))


if __name__ == "__main__":
    main()
