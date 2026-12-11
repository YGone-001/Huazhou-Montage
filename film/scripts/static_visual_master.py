#!/usr/bin/env python3
"""Produce independent static master stills and audit their actual cut frames."""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import subprocess

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import cross_shot_horizon_qa as qa
from typography_safety_qa import measure_text_bounds_vs_clean

ROOT, FILM = qa.ROOT, qa.FILM
PUBLIC = FILM / "public"
MASTER = PUBLIC / "visual_master"
OUT = ROOT / "reports/static-visual-master"
DATA = FILM / "data"
REGISTRY = DATA / "static-visual-master.json"
DESIGN = DATA / "static-visual-design.json"
SIZE = (qa.WIDTH, qa.HEIGHT)
PASS = "PASS"
REVIEW = "MANUAL_REVIEW_REQUIRED"
DIRECTOR_PENDING = "PENDING_DIRECTOR_APPROVAL"
VERIFICATION_PENDING = "PENDING_VERIFICATION"


def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_registry(registry):
    manifest = {**registry, "shots": []}
    for row in registry["shots"]:
        saved = dict(row)
        if "physicalEdgeEvidence" in saved:
            saved["physicalEdgeEvidence"] = {}
        for phase, entry in row.get("physicalEdgeEvidence", {}).items():
            measure = entry["measurement"]
            saved["physicalEdgeEvidence"][phase] = {**entry, "measurement": {
                name: measure[name] for name in ("fit", "coverage", "targetMAE", "maximumResidual")
            } if measure else None}
        manifest["shots"].append(saved)
    write_json(REGISTRY, manifest)


def hash_file(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def decode(path):
    image = cv2.imdecode(np.fromfile(path, dtype=np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError(f"Cannot decode {path}")
    return image


def png(path, pixels):
    path.parent.mkdir(parents=True, exist_ok=True)
    ok, encoded = cv2.imencode(".png", pixels, [cv2.IMWRITE_PNG_COMPRESSION, 2])
    if not ok:
        raise ValueError(f"Cannot export {path}")
    encoded.tofile(path)


def frame_from(path, index, fps):
    cap = cv2.VideoCapture(str(path))
    try:
        if not cap.isOpened() or abs(cap.get(cv2.CAP_PROP_FPS) - fps) > 0.001:
            raise ValueError(f"Unexpected video time base: {path}")
        if not cap.set(cv2.CAP_PROP_POS_FRAMES, index):
            raise ValueError(f"Cannot seek frame {index}: {path}")
        ok, pixels = cap.read()
        if not ok or int(cap.get(cv2.CAP_PROP_POS_FRAMES)) != index + 1:
            raise ValueError(f"Cannot verify requested frame {index}: {path}")
        return pixels
    finally:
        cap.release()


def register(pixels, transform, apex_x, apex_y):
    """Use the existing registered source transform, increasing crop only if required for coverage."""
    height, width = pixels.shape[:2]
    scale = transform["scale"]
    x0 = (apex_x - transform["leftPx"]) / scale
    y0 = (apex_y - transform["topPx"]) / scale
    sides = (x0, width - 1 - x0, y0, height - 1 - y0)
    if min(sides) <= 0:
        raise ValueError("The registration pivot lies outside the actual source")
    required = max(a / s for a, s in zip((apex_x, SIZE[0]-1-apex_x, apex_y, SIZE[1]-1-apex_y), sides))
    safe_scale = max(scale, required)
    left, top = apex_x - x0 * safe_scale, apex_y - y0 * safe_scale
    matrix = np.array([[safe_scale, 0, left], [0, safe_scale, top]])
    rendered = cv2.warpAffine(pixels, matrix, SIZE, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    return rendered, {"scale": safe_scale, "leftPx": left, "topPx": top,
                      "originalScale": scale, "sourcePivot": [x0, y0]}


def render_jobs(registry, jobs, filename):
    props = {s["shotId"]: {"registered": s["registeredStillPath"].split("film/public/", 1)[1],
                           **s["inscriptionOverrides"]} for s in registry["shots"]}
    job_path = OUT / filename
    write_json(job_path, {"registry": props, "jobs": jobs})
    subprocess.run(["node", str(FILM / "scripts/render_static_stills.cjs"), str(job_path)], check=True, cwd=FILM)


def build(timeline, config, design):
    assets = {x["shotId"]: x for x in qa.read_json(DATA / "asset-registry.json")["assets"]}
    rows, jobs = [], []
    camera = (SIZE[0] * config["apex"]["x"], SIZE[1] * config["apex"]["yStart"], 1)
    for shot in timeline["allShots"]:
        sid = shot["id"]
        notes = design["shots"][sid]
        asset = assets[shot["assetId"]]
        chosen_frame = notes.get("selectedFrame", (shot["from"] + shot["to"]) // 2)
        if not shot["from"] <= chosen_frame < shot["to"]:
            raise ValueError(f"{sid} selected frame is outside the edit")
        registered = MASTER / "registered" / f"{sid}.png"
        selected = MASTER / "source" / f"{sid}.png"
        alternate = notes.get("imageCandidate")
        if not alternate:
            source = ROOT / asset["sourcePath"]
            source_type = asset["mediaType"]
            source_hash = hash_file(source)
            if source_hash != asset["sourceHash"]:
                raise ValueError(f"{sid} source fingerprint mismatch")
            render_input = PUBLIC / asset["registration"]["src"] if asset.get("registration") else source
        transform = None
        if alternate:
            render_input = source = ROOT / alternate["path"]
            if not source.is_file():
                raise ValueError(f"{sid} requires its local image candidate: {alternate['path']}")
            source_hash = hash_file(source)
            if source_hash != alternate["sha256"]:
                raise ValueError(f"{sid} generated candidate fingerprint mismatch")
            pixels = decode(source)
            selected = source
            source_type = "still"
            transform = alternate["registrationTransform"]
            production = "NATIVE_IMAGE_EDIT"
        elif source_type == "procedural":
            jobs.append({"frame": chosen_frame, "output": str(registered), "inscribed": False, "registeredView": True})
            selected = registered
            production = "DETERMINISTIC_PROCEDURAL_STILL"
        elif source_type == "video":
            time = qa.source_frame(asset, shot, chosen_frame, timeline["fps"])
            pixels = frame_from(render_input, time["renderInputFrame"], time["renderInputRate"])
            png(selected, pixels)
            production = "ACTUAL_VIDEO_FRAME"
        else:
            pixels = decode(render_input)
            selected = render_input
            production = "REUSED_STILL"
        render_input_hash = hash_file(render_input)
        edge_source_hash = notes.get("edgeSearchSourceSha256")
        if edge_source_hash and edge_source_hash != source_hash:
            raise ValueError(f"{sid} edge search source fingerprint mismatch")
        override = notes.get("localRegistration")
        if override:
            if (source_hash, render_input_hash) != (override["sourceHash"], override["renderInputHash"]):
                raise ValueError(f"{sid} local registration fingerprint mismatch")
            transform = override["transform"]
        if source_type != "procedural":
            transform = transform or qa.local_transform(asset, shot, chosen_frame, timeline["fps"], camera)
            decoded_size = list(pixels.shape[1::-1])
            raster, actual = register(pixels, transform, *camera[:2])
            png(registered, raster)
        else:
            decoded_size, actual = list(SIZE), {"scale": 1, "leftPx": 0, "topPx": 0}
        source_format = ("TSX" if source_type == "procedural" else source.suffix.lstrip(".").upper()
                         if source_type == "video" else Image.open(render_input).format)
        rows.append({
            "shotId": sid, "editPosition": shot.get("editPosition"), "chapter": shot.get("chapter"),
            "culturalTheme": shot.get("title"), "caption": shot.get("inscriptionZh"),
            "finalMediaType": shot["mediaType"], "sourceMediaType": source_type,
            "originalAssetId": asset["shotId"], "sourcePath": source.relative_to(ROOT).as_posix(),
            "sourceHash": source_hash, "renderInputPath": render_input.relative_to(ROOT).as_posix(),
            "renderInputHash": render_input_hash, "selectedCompositionFrame": chosen_frame,
            "originalAssetStatus": shot.get("assetStatus"),
            "originalCulturalStatus": asset["culturalStatus"],
            "sourceFormat": source_format,
            "selectedSourceFrame": time if source_type == "video" else None,
            "selectedStillPath": selected.relative_to(ROOT).as_posix(),
            "registeredStillPath": registered.relative_to(ROOT).as_posix(),
            "actualImageDimensions": decoded_size, "registeredDimensions": list(SIZE),
            "registrationTransform": actual, "cropSafety": "FULL_CANVAS_UNIFORM_SCALE",
            "compositionStatus": notes.get("compositionStatus", REVIEW),
            "culturalAuthenticityStatus": notes.get("culturalAuthenticityStatus", asset["culturalStatus"]),
            "publicationClearanceStatus": notes.get("publicationClearanceStatus"),
            "primaryHorizonDescription": notes["primaryHorizonDescription"],
            "edgeSearchRegion": notes.get("edgeSearchRegion"), "edgeRegionAssessment": notes.get("edgeRegionAssessment", REVIEW),
            "edgeSearchSourceSha256": edge_source_hash,
            "futureMotionRequirement": notes.get("futureMotionRequirement"), "flowRequired": notes.get("flowRequired"),
            "existingVideoReuseStatus": notes.get("existingVideoReuseStatus"),
            "imageProductionMethod": production, "actualImageGenerationTool": alternate.get("tool") if alternate else None,
            "inscriptionOverrides": notes.get("inscriptionOverrides", {}),
            "triage": notes["triage"],
            "historicalComparisonOnly": notes.get("historicalComparisonOnly", False),
            "workingAssetState": notes.get("workingAssetState"),
            "sourceCandidatePath": alternate.get("originalCandidate") if alternate else None,
            "referenceSources": notes.get("referenceSources", []),
            "reviewNote": notes.get("directorReviewNote", notes["reviewNote"]),
        })
    registry = {"schemaVersion": 1, "imageLock": VERIFICATION_PENDING, "shots": rows}
    if jobs:
        render_jobs(registry, jobs, "procedural-still-jobs.json")
    for row in rows:
        for kind in ("selected", "registered"):
            row[f"{kind}StillHash"] = hash_file(ROOT / row[f"{kind}StillPath"])
        pixels = decode(ROOT / row["registeredStillPath"])
        if pixels.shape[1::-1] != SIZE:
            raise ValueError(f"{row['shotId']} is not 1920x1080")
        row["hasPictureContent"] = bool(np.std(cv2.cvtColor(pixels, cv2.COLOR_BGR2GRAY)) > 1)
    write_json(REGISTRY, registry)
    return registry


def still_images(registry, timeline, *, boundary_titles=False, shot_ids=()):
    jobs = []
    for shot, master in zip(timeline["allShots"], registry["shots"], strict=True):
        sid = master["shotId"]
        if shot_ids and sid not in shot_ids:
            continue
        if boundary_titles:
            for label, frame in (("in", shot["from"]), ("out", shot["to"] - 1)):
                jobs.append({"frame": frame, "output": str(OUT / "frames" / f"{sid}-{label}-inscribed.png"),
                             "inscribed": True})
            continue
        for label, frame in (("in", shot["from"]), ("out", shot["to"] - 1), ("mid", master["selectedCompositionFrame"])):
            jobs.append({"frame": frame, "output": str(OUT / "frames" / f"{sid}-{label}.png"), "inscribed": False})
        jobs.append({"frame": master["selectedCompositionFrame"],
                     "output": str(OUT / "frames" / f"{sid}-inscribed.png"), "inscribed": True})
    (OUT / "frames").mkdir(exist_ok=True)
    if not jobs:
        raise ValueError("No still jobs match the requested shots")
    render_jobs(registry, jobs, "static-boundary-title-jobs.json" if boundary_titles else "static-still-jobs.json")


def geometry_status(measurement):
    if not measurement or measurement["fit"] is None or measurement["targetMAE"] is None:
        return REVIEW
    return (PASS if measurement["targetMAE"] <= qa.MAX_EDGE_MAE_PX
            and measurement["maximumResidual"] <= qa.MAX_EDGE_RESIDUAL_PX else "FAIL")


def gate_result(shots, cuts, timeline):
    ids = [s["id"] for s in timeline["allShots"]]
    complete = set(ids) == {f"S{i:02}" for i in range(1, 37)} and [s["shotId"] for s in shots] == ids
    expected_cuts = list(zip(ids[:-1], ids[1:], timeline["cuts"], strict=True))
    ordered_cuts = len(cuts) == 35 and [(c["previousShot"], c["nextShot"], c["cutFrame"]) for c in cuts] == expected_cuts
    return {
        "GATE_STATIC_ASSET_COMPLETENESS": complete and all(s.get("registeredStillHash") and not s.get("historicalComparisonOnly") for s in shots),
        "GATE_STATIC_GEOMETRY": complete and all(s["staticGeometryStatus"] == PASS for s in shots),
        "GATE_STATIC_CROSS_SHOT_ALIGNMENT": ordered_cuts and all(c["finalStatus"] == PASS for c in cuts),
        "GATE_STATIC_VISUAL_QUALITY": complete and all(s["compositionStatus"] == PASS for s in shots),
        "GATE_CULTURAL_AUTHENTICITY": complete and all(s["culturalAuthenticityStatus"] == PASS for s in shots),
        "GATE_STATIC_TYPOGRAPHY": complete and all(s["typographyStatus"] == PASS for s in shots),
        "GATE_NO_PLACEHOLDERS": complete and all(s.get("hasPictureContent") and s.get("registeredDimensions") == list(SIZE)
            and not s.get("historicalComparisonOnly") for s in shots),
    }


def paint(frame, measurement, camera, config):
    tile = cv2.resize(frame,(480,270),interpolation=cv2.INTER_AREA)
    points = np.arange(0,SIZE[0],16)
    ideal = qa.target_at(points,camera,SIZE[1]*config["apex"]["sagitta"])
    for x,y in zip(points,ideal):
        cv2.circle(tile,(round(x/4),round(y/4)),1,(10,190,245),-1)
    if measurement:
        for x,y in measurement["fitPoints"]:
            cv2.circle(tile,(round(x/4),round(y/4)),1,(235,170,80),-1)
        for x,y in zip(qa.SAMPLE_X,measurement["holdoutY"]):
            if y is not None:
                cv2.circle(tile,(round(x/4),round(y/4)),2,(70,235,155),-1)
    return Image.fromarray(cv2.cvtColor(tile,cv2.COLOR_BGR2RGB))


def font(size):
    return ImageFont.truetype(str(PUBLIC / "fonts/NotoSerifSC.ttf"),size)


def make_contact(path, caption, items, cols, *, thumb_width=480):
    thumb_w, thumb_h, bar_h = thumb_width, thumb_width * 9 // 16, 28
    rows = (len(items) + cols - 1) // cols
    canvas = Image.new("RGB",(cols*thumb_w,44+rows*(thumb_h+bar_h)),"#131c27")
    draw = ImageDraw.Draw(canvas)
    draw.text((15,6),caption,font=font(23),fill="#ffffff")
    for i,(label,pixels) in enumerate(items):
        x,y=i%cols*thumb_w,44+i//cols*(thumb_h+bar_h)
        draw.text((x+12,y+1),label,font=font(16),fill="#daf0fa")
        canvas.paste(pixels.resize((thumb_w,thumb_h),Image.Resampling.LANCZOS),(x,y+bar_h))
    canvas.save(path,quality=92,optimize=True)


def make_chapter_contact(path, timeline, config, clean_items, rows):
    pictures = dict(clean_items)
    by_id = {row["shotId"]: row for row in rows}
    sections = []
    for index, act in enumerate(config["acts"], 1):
        caption = act["title"]
        slots = [s for s in timeline["allShots"] if s["chapter"] == caption]
        sections.append((caption, slots))
        items = []
        for slot in slots:
            row = by_id[slot["id"]]
            label = working_label(row)
            items.append((f"{label} · {slot['title']}", pictures[slot["id"]]))
        make_contact(path.parent / f"CHAPTER-{index:02}-STILLS.jpg", f"{caption} · 静态画面", items, 2, thumb_width=960)
    cols, width, height, bar = 7, 200, 113, 28
    canvas = Image.new("RGB", (cols * width, 40 + sum(bar + ((len(slots) + cols - 1) // cols) * (height + 20)
                                                      for _, slots in sections)), "#131c27")
    draw = ImageDraw.Draw(canvas)
    draw.text((12, 6), "《化州 · 一城万象》 · 36 镜分主题剪辑", font=font(21), fill="#ffffff")
    y = 40
    for chapter, slots in sections:
        draw.text((12, y + 3), f"{chapter}   {slots[0]['from'] / 30:.2f}–{slots[-1]['to'] / 30:.2f}s",
                  font=font(17), fill="#f4d9a3")
        y += bar
        for index, item in enumerate(slots):
            x = index % cols * width
            top = y + index // cols * (height + 20)
            canvas.paste(pictures[item["id"]].resize((width, height), Image.Resampling.LANCZOS), (x, top))
            draw.text((x + 6, top + height + 1), item["id"], font=font(13), fill="#daf0fa")
        y += ((len(slots) + cols - 1) // cols) * (height + 20)
    canvas.save(path, quality=92, optimize=True)


def physical_text_clearance(clean, text, measurement):
    if not measurement:
        return None
    ys,xs = np.nonzero(cv2.absdiff(clean,text).max(axis=2) > 12)
    if not len(xs):
        return None
    points = np.asarray(measurement["holdoutY"],dtype=float)
    valid = np.isfinite(points)
    anchors = qa.SAMPLE_X[valid]
    if len(anchors) < 30 or xs.min() < anchors.min() or xs.max() > anchors.max():
        return None
    x_steps = np.diff(anchors)
    # Keep measurements null if glyphs bridge a rejected or occluded sample.
    if any(a < xs.max() and b > xs.min() and gap > 48 for a,b,gap in zip(anchors,anchors[1:],x_steps)):
        return None
    return float(np.min(np.interp(xs,anchors,points[valid])-ys))


def write_flow_queue(rows, timeline):
    slots = {s["id"]: s for s in timeline["allShots"]}
    guarded_shots = {"S13", "S16", "S19"}
    rows = [m for m in rows if m["finalMediaType"] == "video"]
    queue = []
    for master in rows:
        sid = master["shotId"]
        frames = slots[sid]["to"] - slots[sid]["from"]
        reuse = ("RECHECK_EXISTING_ACTION_AGAINST_NEW_FRAME" if sid in guarded_shots else
                 "RECHECK_EXISTING_CLOUD_MOTION_AGAINST_NEW_RIDGE" if sid == "S35" else
                 "REUSE_FIRST_TEST_ALTERNATIVE_WINDOW")
        keyframes = [f"film/public/visual_master/flow_inputs/{sid}_START.png"]
        if sid in {"S16", "S19"}:
            keyframes.append(f"film/public/visual_master/flow_inputs/{sid}_END.png")
        queue.append({"shotId": sid, "originalAssetId": master["originalAssetId"],
            "reuseAssessment": reuse, "flowRequired": None, "futureKeyframePaths": keyframes,
            "keyframeReadiness": "PENDING_VERIFICATION", "effectiveFramesAt30Fps": frames,
            "effectiveSeconds": frames / 30, "motionRequirement": master["futureMotionRequirement"],
            "lockedArc": master["primaryHorizonDescription"], "prompt": (
                f"16:9 写实电影摄影，主题为{master['culturalTheme']}。固定机位与景别，延续输入无字画面中的真实材质及光线。"
                f"局部动作：{master['futureMotionRequirement']}保留肩部和两侧的可见跨度，始终锁定{master['primaryHorizonDescription']}。"
                "只允许既定局部运动。禁止主体与边缘拉伸、镜头呼吸、液体悬空、手指畸变、额外人物、改造地标、字幕和叠图。"
                "如有尾帧，保持与首帧同一物理轮廓，动作自然连接。")})
    write_json(OUT / "flow-production-queue.json", {"calls": 0, "creditsUsed": 0, "shots": queue})
    lines = ["# 未来动态素材队列", "", "本轮现有动作保留，Flow 调用 0 次，积分消耗 0。"
             "合格无字关键帧须待 `IMAGE_LOCK` 与两侧切点复核后出库。", "",
             "| 镜号 | 旧资产 | 复用检查 | 有效入片 | 计划关键帧 | 运动与固定边缘 |",
             "|---|---|---|---:|---|---|"]
    for item in queue:
        paths = "、".join(Path(p).name for p in item["futureKeyframePaths"])
        lines.append(f"| {item['shotId']} | {item['originalAssetId']} | {item['reuseAssessment']} | "
                     f"{item['effectiveFramesAt30Fps']}f | {paths} | {item['motionRequirement']} 固定{item['lockedArc']}。 |")
    (OUT / "FLOW-PRODUCTION-QUEUE.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def working_label(row):
    identifier = f"{row['editPosition']} / {row['shotId']}"
    if row["historicalComparisonOnly"]:
        return f"{identifier} · 缺工作底图"
    if row.get("shotQualification") == "SHOT_QUALIFIED":
        return f"{identifier} · 单镜通过"
    return f"{identifier} · 工作暂用"


def audit(registry,timeline,config):
    rows = registry["shots"]
    design = qa.read_json(DESIGN)
    visual_reviews = design.get("cutVisualReviews", {})
    frame_data, clean_items, titled_items, marked = {}, [], [], []
    title_bounds = {}
    dirty = {s["shotId"] for s in rows if hash_file(ROOT / s["registeredStillPath"]) != s["registeredStillHash"]}
    if dirty:
        raise ValueError(f"Static master fingerprint mismatch: {', '.join(sorted(dirty))}")
    frames_dir = OUT / "frames"
    for master, shot in zip(rows,timeline["allShots"],strict=True):
        sid=master["shotId"]
        if sid!=shot["id"]:
            raise ValueError("Static shot ID and timeline disagree")
        results = {}
        for label, frame in (("in",shot["from"]),("mid",master["selectedCompositionFrame"]),("out",shot["to"]-1)):
            path=frames_dir/f"{sid}-{label}.png"
            clean=decode(path)
            if clean.shape[1::-1] != SIZE:
                raise ValueError(f"Invalid 1080p still {path}")
            cam=qa.camera_at(frame,timeline,config)
            region=master["edgeSearchRegion"]
            m=qa.measure_edge(clean,region,cam,config) if region else None
            results[label] = {"frame":frame,"zoom":cam[2],"frameHash":hash_file(path),"measurement":m}
            frame_data[sid,label]=(clean,cam,m)
        path=frames_dir/f"{sid}-inscribed.png"
        titled=decode(path)
        clean,cam,m=frame_data[sid,"mid"]
        type_qa=measure_text_bounds_vs_clean(clean[:,:,::-1],titled[:,:,::-1],zoom=cam[2],diff_thresh=12,min_component_px=12)
        type_qa["physicalClearancePx"]=physical_text_clearance(clean,titled,m) if master["edgeRegionAssessment"]==PASS else None
        type_qa["titledFrameHash"]=hash_file(path)
        clearance=type_qa["physicalClearancePx"]
        visual_title = design["shots"][sid].get("inscriptionVisualStatus", REVIEW)
        type_qa["visualAssessment"] = visual_title
        master["typographyStatus"] = ("FAIL" if visual_title == "FAIL" or not type_qa.get("clearancePass32px")
                                      or (clearance is not None and clearance < 32) else
                                      PASS if clearance is not None and visual_title == PASS else REVIEW)
        master["typographyEvidence"]=type_qa
        for label in ("in", "out"):
            boundary_path = frames_dir / f"{sid}-{label}-inscribed.png"
            boundary_clean, boundary_zoom, boundary_edge = frame_data[sid, label]
            boundary_title = decode(boundary_path)
            bounds = measure_text_bounds_vs_clean(boundary_clean[:, :, ::-1], boundary_title[:, :, ::-1],
                                                 zoom=boundary_zoom[2], diff_thresh=12, min_component_px=12)
            bounds["physicalClearancePx"] = physical_text_clearance(boundary_clean, boundary_title, boundary_edge) if master["edgeRegionAssessment"] == PASS else None
            bounds["titledFrameHash"] = hash_file(boundary_path)
            title_bounds[sid, label] = bounds
            if bounds["hasTextPixels"]:
                clearance = bounds["physicalClearancePx"]
                if not bounds["clearancePass32px"] or (clearance is not None and clearance < 32):
                    master["typographyStatus"] = "FAIL"
                elif clearance is None and master["typographyStatus"] == PASS:
                    master["typographyStatus"] = REVIEW
        master["typographyEvidence"]["boundaries"] = {label: title_bounds[sid, label] for label in ("in", "out")}
        statuses = [geometry_status(d["measurement"]) for d in results.values()]
        status = "FAIL" if "FAIL" in statuses else PASS if all(s == PASS for s in statuses) else REVIEW
        master["staticGeometryStatus"]=status if master["edgeRegionAssessment"]==PASS else REVIEW
        master["physicalEdgeEvidence"]=results
        criteria = ("staticGeometryStatus", "compositionStatus", "culturalAuthenticityStatus", "typographyStatus")
        master["shotQualification"] = ("SHOT_QUALIFIED" if not master["historicalComparisonOnly"]
                                       and all(master[field] == PASS for field in criteria) else "CANDIDATE")
        review_label = working_label(master)
        clean_tile = Image.fromarray(cv2.cvtColor(clean,cv2.COLOR_BGR2RGB))
        titled_tile = Image.fromarray(cv2.cvtColor(titled,cv2.COLOR_BGR2RGB))
        if master["historicalComparisonOnly"]:
            clean_tile = titled_tile = Image.new("RGB", (480, 270), "#2a3541")
        clean_items.append((review_label,clean_tile))
        titled_items.append((review_label,titled_tile))
        marked.append((f"{review_label}  {master['staticGeometryStatus']}",paint(clean,m,cam,config)))
    cuts=[]
    pairs=[]
    for i,(a,b) in enumerate(zip(rows,rows[1:]),1):
        l,r=a["shotId"],b["shotId"]
        first,lc,lm=frame_data[l,"out"]
        second,rc,rm=frame_data[r,"in"]
        visual_review = visual_reviews.get(f"{l}>{r}", {})
        if (visual_review.get("previousFrameSha256"), visual_review.get("nextFrameSha256")) != (
                a["physicalEdgeEvidence"]["out"]["frameHash"], b["physicalEdgeEvidence"]["in"]["frameHash"]):
            visual_review = {}
        explicit = visual_review.get("status", REVIEW)
        preliminary = qa.compare(lm,rm,([],[]),explicit,require_drift=False)
        final=preliminary if a["edgeRegionAssessment"]==b["edgeRegionAssessment"]==PASS else (
            qa.compare(None,None,([],[]),explicit,require_drift=False))
        cid=f"C{i:02}"
        cuts.append({"cutId":cid,"previousShot":l,"nextShot":r,"cutFrame":timeline["cuts"][i-1],
            "previousPhysicalEdge":a["primaryHorizonDescription"],"nextPhysicalEdge":b["primaryHorizonDescription"],
            "visualContinuity":explicit,"evidenceQualification":"BOUNDARIES_REAL_PIXELS",
            "provisionalSearchProbe":preliminary if final is not preliminary else None, **final})
        left_text, right_text = (title_bounds[l, "out"].get("bbox"), title_bounds[r, "in"].get("bbox"))
        cuts[-1]["inscriptionTopDeltaPx"] = abs(left_text[1] - right_text[1]) if left_text and right_text else None
        a["nextCutStatus"]=b["previousCutStatus"]=final["finalStatus"]
        cuts[-1]["openItems"] = [s["reviewNote"] for s in (a, b) if s["compositionStatus"] != PASS or s["staticGeometryStatus"] != PASS]
        cuts[-1]["visualNote"] = visual_review.get("note")
        result=final["pairwiseMAE"]
        label=f"{cid} {l}→{r}  {result:.2f}px" if result is not None else f"{cid} {l}→{r} 待测"
        pairs.append([(f"{label}  末帧",Image.fromarray(cv2.cvtColor(first,cv2.COLOR_BGR2RGB))),
                      (f"{label}  首帧",Image.fromarray(cv2.cvtColor(second,cv2.COLOR_BGR2RGB))),
                      (f"{cid} {l} {final['finalStatus']}",paint(first,lm,lc,config)),
                      (f"{cid} {r} 入点 / 绿点实测",paint(second,rm,rc,config))])
    rows[0]["previousCutStatus"]=rows[-1]["nextCutStatus"]=None
    make_contact(OUT/"STORYBOARD-36-NO-TEXT.jpg","36 镜静态母版 · 无字",clean_items,4)
    make_chapter_contact(OUT / "STORYBOARD-EDIT-BY-CHAPTER.jpg", timeline, config,
                         [(row["shotId"], item[1]) for row, item in zip(rows, clean_items, strict=True)], rows)
    make_contact(OUT/"STORYBOARD-36-WITH-INSCRIPTION.jpg","36 镜静态母版 · 双语铭文",titled_items,4)
    make_contact(OUT/"STORYBOARD-36-PHYSICAL-HORIZON.jpg","绿点 实际留出列 · 蓝点 拟合列 · 金色 基准",marked,4)
    make_contact(OUT/"ALL-35-STATIC-CUTS.jpg","35 个静态硬切 · 末帧 / 首帧",
                 [item for pair in pairs for item in pair[:2]],2)
    for i in range(0,35,7):
        part=pairs[i:i+7]
        make_contact(OUT/f"C{i+1:02}-C{i+7:02}-STATIC-CUTS.jpg",f"静态切帧 C{i+1:02}–C{i+7:02} · 左原图 / 右叠图",
                     [item for pair in part for item in pair],4)
    artwork=[]
    for m in rows:
        sid=m["shotId"]
        if m["imageProductionMethod"]!="NATIVE_IMAGE_EDIT":
            continue
        old=OUT/"baseline-v7"/f"{sid}.png"
        if old.is_file():
            artwork.append((f"{sid} V7 实际画面",Image.open(old).convert("RGB")))
        artwork.append((f"{sid} 本轮候选",Image.open(ROOT/m["registeredStillPath"]).convert("RGB")))
    if artwork:
        make_contact(OUT/"STATIC-IMAGE-BEFORE-AFTER.jpg","原画面与本轮图像编辑",artwork,2)
    missing = Image.new("RGB", (480, 270), "#2a3541")
    make_contact(OUT/"SHOT-QUALIFIED-ONLY.jpg","36 个播放位 · 单镜验收通过的素材",
                 [item if row["shotQualification"] == "SHOT_QUALIFIED"
                  else (f"{row['editPosition']} / {row['shotId']} · 缺合格底图", missing)
                  for row, item in zip(rows, clean_items, strict=True)], 4)
    gates=gate_result(rows,cuts,timeline)
    registry["gates"]=gates
    design_hash = hash_file(DESIGN)
    timeline_hash = hash_file(DATA / "timeline.json")
    video = FILM / "out/HUAZHOU-STATIC-VISUAL-MASTER.mp4"
    delivered = (all(gates.values()) and registry.get("imageLock") == DIRECTOR_PENDING
                 and registry.get("qualifiedDesignHash") == design_hash
                 and registry.get("qualifiedTimelineHash") == timeline_hash
                 and video.is_file() and registry.get("reviewVideoHash") == hash_file(video))
    if not delivered:
        registry["imageLock"] = VERIFICATION_PENDING
        registry.pop("reviewVideoHash", None)
    registry["qualifiedDesignHash"] = design_hash
    registry["qualifiedTimelineHash"] = timeline_hash
    write_registry(registry)
    write_json(OUT/"static-shot-qa.json",{"shots":rows,"gates":gates})
    write_json(OUT/"static-cut-qa.json",{"cuts":cuts,"counts":dict(Counter(c["finalStatus"] for c in cuts))})
    write_json(OUT/"image-production-ledger.json",rows)
    lines=["# 36 镜静态母版生产台账","",
           "| 镜头 | 制作来源 | 当前处理 | 几何 | 入点 / 出点 | 备注 |","|---|---|---|---|---|---|"]
    for m in rows:
        lines.append(f"| {m['shotId']} | {m['imageProductionMethod']} | {m['triage']} | {m['staticGeometryStatus']} | {m['previousCutStatus'] or '—'} / {m['nextCutStatus'] or '—'} | {m['reviewNote']} |")
    (OUT/"image-production-ledger.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    write_flow_queue(rows, timeline)
    print(json.dumps(gates))
    return registry


def render_review(registry, timeline):
    cuts=qa.read_json(OUT/"static-cut-qa.json")["cuts"]
    if not all(gate_result(registry["shots"],cuts,timeline).values()):
        raise SystemExit("Static preflight is open; full encoding is disabled")
    if (registry.get("qualifiedDesignHash") != hash_file(DESIGN)
            or registry.get("qualifiedTimelineHash") != hash_file(DATA / "timeline.json")):
        raise SystemExit("The design or timeline changed since preflight")
    if any(hash_file(ROOT / s["registeredStillPath"]) != s["registeredStillHash"] for s in registry["shots"]):
        raise SystemExit("Static inputs changed since approval")
    props={"preflightPassed":True,"showInscriptions":True,"shots":{
        s["shotId"]: {"registered":s["registeredStillPath"].split("film/public/",1)[1],**s["inscriptionOverrides"]}
        for s in registry["shots"]}}
    path=OUT/"static-render-props.json"
    write_json(path,props)
    output=FILM/"out/HUAZHOU-STATIC-VISUAL-MASTER.mp4"
    if output.exists():
        raise SystemExit("An existing static master render is already present")
    executable="npx.cmd" if os.name=="nt" else "npx"
    subprocess.run([executable,"remotion","render","src/static-visual-master.tsx","StaticVisualMaster",
                    str(output),"--props",str(path),"--muted","--codec=h264"],cwd=FILM,check=True)
    metadata = qa.probe_video(output)
    if (metadata["width"], metadata["height"], metadata["fps"], metadata["totalFrames"]) != (*SIZE, 30, 720):
        raise ValueError("The encoded static review does not match the locked output specification")
    verify_review_cuts(output, cuts, registry["shots"])
    registry["imageLock"] = DIRECTOR_PENDING
    registry["reviewVideoHash"] = hash_file(output)
    write_registry(registry)


def verify_review_cuts(video, cuts, shots):
    by_id = {s["shotId"]: s for s in shots}
    config = qa.read_json(DATA / "film.config.json")
    evidence = []
    for cut in cuts:
        boundary = []
        for key, phase, frame in (("previousShot", "out", cut["cutFrame"] - 1),
                                  ("nextShot", "in", cut["cutFrame"])):
            sid = cut[key]
            master = by_id[sid]
            expected = decode(OUT / "frames" / f"{sid}-{phase}-inscribed.png")
            actual = frame_from(video, frame, 30)
            delta = float(cv2.absdiff(actual, expected).mean())
            if delta > 4:
                raise ValueError(f"{cut['cutId']} frame {frame} differs from the qualified still by {delta:.2f}")
            zoom = master["physicalEdgeEvidence"][phase]["zoom"]
            camera = (SIZE[0] * config["apex"]["x"], SIZE[1] * config["apex"]["yStart"], zoom)
            measurement = qa.measure_edge(actual, master["edgeSearchRegion"], camera, config)
            boundary.append((measurement, delta))
        comparison = qa.compare(boundary[0][0], boundary[1][0], ([], []), PASS, require_drift=False)
        evidence.append({"cutId": cut["cutId"], "meanBgrDifferenceFromStills": [b[1] for b in boundary], **comparison})
    write_json(OUT / "encoded-static-cut-qa.json", {"videoHash": hash_file(video), "cuts": evidence})
    if any(cut["finalStatus"] != PASS for cut in evidence):
        raise ValueError("An encoded boundary failed physical-edge revalidation")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation",choices=("prepare","make-stills","make-boundary-titles","audit","render"))
    parser.add_argument("--shot", action="append", default=[], help="Render only this shot; repeat for multiple shots.")
    args=parser.parse_args()
    if args.shot and args.operation not in {"make-stills", "make-boundary-titles"}:
        parser.error("--shot applies to still rendering operations")
    timeline=qa.read_json(DATA/"timeline.json")
    config=qa.read_json(DATA/"film.config.json")
    unknown_shots = set(args.shot) - {shot["id"] for shot in timeline["allShots"]}
    if unknown_shots:
        parser.error(f"Unknown shot IDs: {', '.join(sorted(unknown_shots))}")
    if args.operation=="prepare":
        build(timeline,config,qa.read_json(DESIGN))
    else:
        registry=qa.read_json(REGISTRY)
        if args.operation in {"make-stills", "make-boundary-titles"}:
            still_images(registry,timeline,boundary_titles=args.operation == "make-boundary-titles",shot_ids=args.shot)
        elif args.operation=="audit":
            audit(registry,timeline,config)
        else:
            render_review(registry,timeline)


if __name__=="__main__":
    main()
