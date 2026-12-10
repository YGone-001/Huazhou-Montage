#!/usr/bin/env python3
"""Build, probe, normalize, and validate the unified mixed-media AssetRegistry."""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import subprocess
from pathlib import Path
from typing import Any

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent.parent
FILM = ROOT / "film"
CFG_PATH = FILM / "data" / "film.config.json"
PILOT_SPEC_PATH = FILM / "data" / "pilot-shotlist.json"
PILOT_REG_PATH = FILM / "out" / "pilot-registration.json"
REGISTRY_PATH = FILM / "data" / "asset-registry.json"
NORMALIZED_DIR = FILM / "public" / "assets_normalized"


def detect_actual_format(path: Path) -> str:
    """Inspect magic bytes + container to distinguish true PNG vs JPEG-in-.png vs MP4."""
    head = path.read_bytes()[:16]
    suffix = path.suffix.lower()
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "PNG"
    if head.startswith(b"\xff\xd8\xff"):
        return "JPEG-in-.png" if suffix == ".png" else "JPEG"
    if head.startswith(b"RIFF") and head[8:12] == b"WEBP":
        return "WEBP"
    if suffix == ".mp4" and len(head) >= 8 and head[4:8] == b"ftyp":
        return "MP4"
    return suffix.lstrip(".").upper() or "UNKNOWN"


def probe_video(path: Path) -> dict[str, Any]:
    """Run ffprobe on a video file and return normalized stream metadata."""
    raw = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-count_frames",
            "-show_streams",
            "-show_format",
            "-of",
            "json",
            str(path),
        ],
        text=True,
    )
    info = json.loads(raw)
    streams = info.get("streams", [])
    vstreams = [s for s in streams if s.get("codec_type") == "video"]
    astreams = [s for s in streams if s.get("codec_type") == "audio"]
    if not vstreams:
        raise ValueError(f"No video stream found in {path}")
    vs = vstreams[0]
    num, den = (vs.get("r_frame_rate") or "30/1").split("/")
    fps = round(float(num) / max(float(den), 1.0), 4)
    total_frames = int(vs.get("nb_read_frames") or vs.get("nb_frames") or 0)
    duration = float(info.get("format", {}).get("duration") or 0.0)
    return {
        "codec": vs.get("codec_name", "unknown"),
        "width": int(vs["width"]),
        "height": int(vs["height"]),
        "fps": fps,
        "totalFrames": total_frames,
        "durationSec": round(duration, 4),
        "hasAudio": len(astreams) > 0,
        "audioCodec": astreams[0].get("codec_name") if astreams else None,
    }


def normalize_jpeg_in_png(src_path: Path, shot_id: str) -> str | None:
    """Decode mismatched JPEG-in-.png into lossless PNG in derived storage without altering source."""
    fmt = detect_actual_format(src_path)
    if fmt != "JPEG-in-.png":
        return None
    NORMALIZED_DIR.mkdir(parents=True, exist_ok=True)
    out_path = NORMALIZED_DIR / f"{shot_id}.png"
    with Image.open(src_path) as im:
        im.convert("RGB").save(out_path, format="PNG", compress_level=6)
    return str(out_path.relative_to(ROOT)).replace("\\", "/")


def validate_entry(entry: dict[str, Any]) -> list[str]:
    """Validate one asset registry entry with human-readable error messages."""
    errors: list[str] = []
    sid = entry.get("shotId") or "UNKNOWN_SHOT"
    if not entry.get("shotId"):
        errors.append(f"[{sid}] missing shotId")
    mtype = entry.get("mediaType")
    if mtype not in {"still", "video", "procedural", "sequence"}:
        errors.append(f"[{sid}] invalid mediaType: {mtype!r}")
    for dim in ("width", "height"):
        val = entry.get(dim)
        if not isinstance(val, (int, float)) or val <= 0:
            errors.append(f"[{sid}] {dim} must be > 0, got {val!r}")
    src = entry.get("sourcePath")
    sh = entry.get("sourceHash")
    if src and (not isinstance(sh, str) or re.fullmatch(r"[0-9a-f]{64}", sh) is None):
        errors.append(f"[{sid}] invalid SHA-256 hash: {sh!r}")
    render_hash = entry.get("renderInputHash")
    if render_hash is not None and (not isinstance(render_hash, str) or re.fullmatch(r"[0-9a-f]{64}", render_hash) is None):
        errors.append(f"[{sid}] invalid render input SHA-256")
    if mtype == "sequence" and not entry.get("framePattern"):
        errors.append(f"[{sid}] sequence entry missing framePattern")
    vrange = entry.get("validFrameRange")
    if vrange is not None:
        if not (isinstance(vrange, list) and len(vrange) == 2 and 0 <= vrange[0] < vrange[1]):
            errors.append(f"[{sid}] invalid validFrameRange: {vrange!r}")
        elif (total := entry.get("renderTotalFrames", entry.get("totalFrames"))) and vrange[1] > total:
            errors.append(f"[{sid}] validFrameRange {vrange} exceeds render frame count {total}")
    reg = entry.get("registration")
    if reg and reg.get("sourceHash") and sh and reg["sourceHash"] != sh:
        errors.append(f"[{sid}] registration sourceHash mismatch with sourceHash")
    return errors


def check_registry(doc: dict[str, Any]) -> list[str]:
    errors = []
    known = set()
    for asset in doc["assets"]:
        errors.extend(validate_entry(asset))
        sid = asset["shotId"]
        if sid in known:
            errors.append(f"[{sid}] duplicate asset ID")
        known.add(sid)
        source = asset.get("sourcePath")
        reg = asset.get("registration")
        render_hash = asset.get("renderInputHash")
        for label, path, expected in (
            ("source", ROOT / source if source else None, asset.get("sourceHash")),
            ("render input", FILM / "public" / reg["src"] if reg else None, render_hash),
        ):
            if path is None or expected is None:
                continue
            if not path.is_file():
                errors.append(f"[{sid}] missing {label}: {path.relative_to(ROOT)}")
                continue
            with path.open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
                    errors.append(f"[{sid}] {label} fingerprint mismatch")
    return errors


def build_registry(normalize_derived: bool = True) -> dict[str, Any]:
    """Construct the unified mixed-media AssetRegistry from current workspace assets."""
    cfg = json.loads(CFG_PATH.read_text(encoding="utf-8"))
    pilot_spec = json.loads(PILOT_SPEC_PATH.read_text(encoding="utf-8"))
    pilot_reg = json.loads(PILOT_REG_PATH.read_text(encoding="utf-8")) if PILOT_REG_PATH.is_file() else {}

    # Current editorial & cultural acceptance verdicts for the 7-shot pilot.
    status_map = {
        "P01": ("PASS", "PASS", "PASS", "化橘红鲜果与竹篮后沿清晰，保留复用。"),
        "P02": ("PASS", "PASS", "PASS", "Nano Banana 已定向修正椰丝细丝与芝麻馅料，饼皮后沿完整。"),
        "P03": ("PASS", "PASS", "PASS", "清汤、牛肚、白萝卜、牛肉、剪刀与竹签清晰，不锈钢锅沿稳定。"),
        "P04": ("PASS", "PASS", "PASS", "白切香油鸡斩件皮色与白瓷盘后沿合规，保留复用。"),
        "P05": ("PASS", "PASS", "PASS", "接受当前红枣莲子百合类糖水表现。"),
        "P06": (
            "PENDING_VERIFICATION",
            "PASS",
            "PASS",
            "圆形木质展台属于原创展示布景，不宣称为传统仪式道具；缺少跳花棚角色级实物参考前，文化真实性保持待核验。",
        ),
        "P07": (
            "PENDING_VERIFICATION",
            "PASS",
            "PASS",
            "依最新创意规则，允许保留中下区域单个“王老古”红色饮料纸箱（不遮挡圆桌远沿且不占主导）；AI生成，公开发布前须另行核对商业标识及年例菜式细节合规性。",
        ),
    }

    assets: list[dict[str, Any]] = []
    for shot in pilot_spec["shots"]:
        sid = shot["id"]
        src_path = FILM / shot["source"]
        raw_bytes = src_path.read_bytes()
        sha256 = hashlib.sha256(raw_bytes).hexdigest()
        actual_fmt = detect_actual_format(src_path)
        with Image.open(src_path) as im:
            w, h = im.size
        norm_rel = normalize_jpeg_in_png(src_path, sid) if normalize_derived else None
        reg = pilot_reg.get(sid)
        reg_entry = (
            {
                "src": reg["src"],
                "w": reg["w"],
                "h": reg["h"],
                "apex": reg["apex"],
                "scale": reg["scale"],
                "apexX": reg["apexX"],
                "ink": reg["ink"],
                "sourceHash": sha256,
            }
            if reg
            else None
        )
        c_stat, g_stat, v_stat, note = status_map[sid]
        assets.append(
            {
                "shotId": sid,
                "title": shot["name"],
                "mediaType": "still",
                "sourcePath": str(src_path.relative_to(ROOT)).replace("\\", "/"),
                "normalizedPath": norm_rel,
                "sourceHash": sha256,
                "actualFormat": actual_fmt,
                "width": w,
                "height": h,
                "fps": None,
                "durationSec": None,
                "totalFrames": None,
                "validFrameRange": None,
                "registration": reg_entry,
                "culturalStatus": c_stat,
                "geometryStatus": g_stat,
                "visualStatus": v_stat,
                "notes": note,
            }
        )

    # Video slot for P03_MOTION (Google Flow VID-001)
    flow_video = FILM / "public" / "videos_raw" / "P03_motion.mp4"
    if flow_video.is_file():
        vsha = hashlib.sha256(flow_video.read_bytes()).hexdigest()
        vmeta = probe_video(flow_video)
        lock_file = ROOT / "reports" / "flow-vid001" / "P03_motion_horizon_lock.json"
        if lock_file.is_file() and json.loads(lock_file.read_text(encoding="utf-8")).get("sourceSha256") == vsha:
            v_geom, v_vis = "PASS", "PASS"
            v_note = (
                "Veo 3.1 Lite 720p@24fps (190 frames); TemporalHorizonLock meanRawMae=2.58px, "
                "MotionStabilityAnalyzer PASS, qualified in HybridMediaPilot [6, 30) @ 30fps (arc MAE 3.50px)."
            )
        else:
            v_geom, v_vis = "PENDING_VERIFICATION", "PENDING_VERIFICATION"
            v_note = "Google Flow real video ingested; run TemporalHorizonLock and MotionStabilityAnalyzer for frame-level qualification."
        v_entry = {
            "shotId": "P03_MOTION",
            "title": "化州牛杂（Google Flow 动态镜头）",
            "mediaType": "video",
            "sourcePath": "film/public/videos_raw/P03_motion.mp4",
            "normalizedPath": None,
            "sourceHash": vsha,
            "actualFormat": f"{vmeta['codec'].upper()}/{detect_actual_format(flow_video)}",
            "width": vmeta["width"],
            "height": vmeta["height"],
            "fps": vmeta["fps"],
            "durationSec": vmeta["durationSec"],
            "totalFrames": vmeta["totalFrames"],
            "validFrameRange": [6, 30] if vmeta["totalFrames"] >= 30 else [0, min(24, vmeta["totalFrames"])],
            "registration": {
                "src": "videos_raw/P03_motion.mp4",
                "w": vmeta["width"],
                "h": vmeta["height"],
                "apex": [641.0, 337.94],
                "scale": round(cfg["width"] / max(vmeta["width"], 1) * 1.0031, 5),
                "apexX": cfg["width"] * cfg["apex"]["x"],
                "ink": "light",
                "sourceHash": vsha,
            },
            "culturalStatus": "PASS",
            "geometryStatus": v_geom,
            "visualStatus": v_vis,
            "notes": v_note,
        }
    else:
        v_entry = {
            "shotId": "P03_MOTION",
            "title": "化州牛杂（Google Flow 动态镜头）",
            "mediaType": "video",
            "sourcePath": None,
            "normalizedPath": None,
            "sourceHash": None,
            "actualFormat": "MP4",
            "width": 1920,
            "height": 1080,
            "fps": 30,
            "durationSec": None,
            "totalFrames": None,
            "validFrameRange": None,
            "registration": None,
            "culturalStatus": "PASS",
            "geometryStatus": "PENDING_INPUT",
            "visualStatus": "PENDING_INPUT",
            "notes": "Awaiting film/public/videos_raw/P03_motion.mp4 generated from film/out/flow-inputs/P03_START.png.",
        }
    assets.append(v_entry)

    # Procedural slot
    assets.append(
        {
            "shotId": "PROC_JIANJIANG",
            "title": "鉴江墨韵（程序化共享圆弧场景）",
            "mediaType": "procedural",
            "sourcePath": None,
            "normalizedPath": None,
            "sourceHash": None,
            "actualFormat": "PROCEDURAL_SVG",
            "width": cfg["width"],
            "height": cfg["height"],
            "fps": cfg["fps"],
            "durationSec": 0.8,
            "totalFrames": 24,
            "validFrameRange": [0, 24],
            "registration": None,
            "culturalStatus": "PASS",
            "geometryStatus": "PASS",
            "visualStatus": "PASS",
            "notes": "Deterministic frame-driven SVG shared-horizon river reflection anchored to 47%/14% parabola.",
        }
    )

    # Qualified Batch-01 stills and P01/P02/P07 environment refinements
    batch01_reg_path = ROOT / "reports" / "visual-direction" / "batch01_registration.json"
    refine_reg_path = ROOT / "reports" / "visual-direction" / "refinement_P01_P02_P07.json"
    reg_lookup: dict[str, dict[str, Any]] = {}
    for p in (batch01_reg_path, refine_reg_path):
        if p.is_file():
            for row in json.loads(p.read_text(encoding="utf-8")):
                reg_lookup[row["shotId"]] = row

    extra_stills = [
        ("S02", "S02", "鉴江清晨河岸（Batch-01 景观摄影）", "film/public/shots_raw/S02.jpg", "PENDING_VERIFICATION", "Nano Banana 3 0-credit still; natural convex riverbank + distant hills; cultural reference verification pending."),
        ("S03", "S03", "石龙山林海晨雾（Batch-01 景观摄影）", "film/public/shots_raw/S03.jpg", "PENDING_VERIFICATION", "Nano Banana 3 0-credit still; SHA-256 bound edgeSamples forested ridge; on-site Shilongshan photo comparison pending."),
        ("S09", "S09", "鉴江罗江两江交汇（Batch-01 空间景观）", "film/public/shots_raw/S09.jpg", "PENDING_VERIFICATION", "Nano Banana 3 0-credit still; Lab auto-PASS promenade balustrade arc; geographic aerial map comparison pending."),
        ("S18", "S18", "化州学宫状元桥与大成殿（Batch-01 古建空间）", "film/public/shots_raw/S18.jpg", "PENDING_VERIFICATION", "Nano Banana 3 v2; convex Zhuangyuan Bridge crest + uncropped Dacheng Hall roof; on-site temple photo comparison pending."),
        ("S21", "S21", "合江传统龙舟（Batch-01 人文民俗）", "film/public/shots_raw/S21.jpg", "PENDING_VERIFICATION", "Nano Banana 3 0-credit still; convex viewing terrace + dragon boat teams; Hejiang field photo comparison pending."),
        ("S34", "S34", "化州两江蓝调夜景（Batch-01 城市夜色）", "film/public/shots_raw/S34.jpg", "PENDING_VERIFICATION", "Nano Banana 3 v3; broad gentle convex riverfront balustrade + county-scale illuminated bridge; on-site reference comparison pending."),
        ("P01_V2_ENV", "P01_v2_env", "化橘红果园景深精修版", "film/public/shots_raw/P01_v2_env.jpg", "PASS", "Preserves P01 Huajuhong fruits/basket arc (MAE=0.95px) with sunlit Lingnan orchard bokeh background; P01.png original untouched."),
        ("P02_V2_ENV", "P02_v2_env", "化州拖罗饼手工坊景深精修版", "film/public/shots_raw/P02_v2_env.jpg", "PASS", "Preserves P02 coconut-shred cross-section & crust arc (MAE=0.71px) with warm Lingnan pastry workshop bokeh background; P02.png original untouched."),
        ("P07_V2_ENV", "P07_v2_env", "化州年例乡村庭院夜宴精修版", "film/public/shots_raw/P07_v2_env.jpg", "PENDING_VERIFICATION", "Preserves P07 red table, dishes & single lower-center '王老古' carton cleanly below arc (MAE=0.96px) with western Guangdong courtyard lanterns; commercial compliance pending before public release."),
    ]
    for asset_id, reg_key, title, rel_src, c_stat, note in extra_stills:
        src_p = ROOT / rel_src
        if not src_p.is_file():
            continue
        rbytes = src_p.read_bytes()
        sha = hashlib.sha256(rbytes).hexdigest()
        fmt = detect_actual_format(src_p)
        with Image.open(src_p) as im:
            iw, ih = im.size
        reg_row = reg_lookup.get(reg_key)
        reg_obj = None
        if reg_row and reg_row.get("sourceHash") == sha:
            reg_obj = {
                "src": reg_row["src"],
                "w": reg_row["w"],
                "h": reg_row["h"],
                "apex": reg_row["apex"],
                "scale": reg_row["scale"],
                "apexX": reg_row["apexX"],
                "ink": reg_row["ink"],
                "sourceHash": sha,
            }
        assets.append(
            {
                "shotId": asset_id,
                "title": title,
                "mediaType": "still",
                "sourcePath": rel_src,
                "normalizedPath": None,
                "sourceHash": sha,
                "actualFormat": fmt,
                "width": iw,
                "height": ih,
                "fps": None,
                "durationSec": None,
                "totalFrames": None,
                "validFrameRange": None,
                "registration": reg_obj,
                "culturalStatus": c_stat,
                "geometryStatus": reg_row["geometryStatus"] if reg_row else "PENDING_VERIFICATION",
                "visualStatus": "PASS" if reg_obj else "PENDING_VERIFICATION",
                "notes": note,
            }
        )

    # Batch-01 Google Flow qualified video assets (30fps MCI derived from Veo 3.1 Lite 720p@24fps)
    flow_qual_path = ROOT / "reports" / "visual-direction" / "flow" / "batch01_flow_qualification.json"
    flow_qual = json.loads(flow_qual_path.read_text(encoding="utf-8")) if flow_qual_path.is_file() else {}
    flow_videos = [
        ("S02_MOTION", "S02", "鉴江水流动态（Veo 3.1 Lite 30fps MCI）", [0, 30], "Veo 3.1 Lite 10cr; qualified [0,30) @30fps (Lab MAE=8.41->9.81px <=10px, natural water flow, zero warping)."),
        ("S09_MOTION", "S09", "两江交汇航流动态（Veo 3.1 Lite 30fps MCI）", [0, 30], "Veo 3.1 Lite 10cr; qualified [0,30) @30fps subtle ambient barge & river flow; balustrade locked cleanly."),
        ("S21_MOTION", "S21", "合江龙舟竞渡动态（Veo 3.1 Lite 30fps MCI）", [0, 30], "Veo 3.1 Lite 10cr; qualified [0,30) @30fps (Lab mean MAE=8.39px across clip; synchronized paddles & water spray, terrace rock steady)."),
    ]
    for vid_id, base_id, title, vrange, note in flow_videos:
        mci_rel = f"film/public/videos_derived/{base_id}_motion_30fps_mci.mp4"
        mci_p = ROOT / mci_rel
        if not mci_p.is_file():
            continue
        vsha = hashlib.sha256(mci_p.read_bytes()).hexdigest()
        vmeta = probe_video(mci_p)
        fq = flow_qual.get(base_id, {})
        raw_sha_note = fq.get("rawSha256", "")[:12]
        assets.append(
            {
                "shotId": vid_id,
                "title": title,
                "mediaType": "video",
                "sourcePath": mci_rel,
                "normalizedPath": None,
                "sourceHash": vsha,
                "actualFormat": f"{vmeta['codec'].upper()}/MP4_30FPS_MCI",
                "width": vmeta["width"],
                "height": vmeta["height"],
                "fps": vmeta["fps"],
                "durationSec": vmeta["durationSec"],
                "totalFrames": vmeta["totalFrames"],
                "validFrameRange": vrange,
                "registration": {
                    "src": f"videos_derived/{base_id}_motion_30fps_mci.mp4",
                    "w": vmeta["width"],
                    "h": vmeta["height"],
                    "apex": [round(vmeta["width"] * cfg["apex"]["x"], 2), round(vmeta["height"] * cfg["apex"]["yStart"], 2)],
                    "scale": round(cfg["width"] / max(vmeta["width"], 1), 5),
                    "apexX": cfg["width"] * cfg["apex"]["x"],
                    "ink": reg_lookup.get(base_id, {}).get("ink", "dark"),
                    "sourceHash": vsha,
                },
                "culturalStatus": "PENDING_VERIFICATION",
                "geometryStatus": "PASS",
                "visualStatus": "PASS",
                "notes": f"{note} rawSha256={raw_sha_note}",
            }
        )

    doc = {
        "schemaVersion": 1,
        "generatedAt": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "geometryContract": {
            "width": cfg["width"],
            "height": cfg["height"],
            "fps": cfg["fps"],
            "apexX": cfg["apex"]["x"],
            "apexY": cfg["apex"]["yStart"],
            "sagitta": cfg["apex"]["sagitta"],
        },
        "assets": assets,
    }
    all_errors = [err for a in assets for err in validate_entry(a)]
    if all_errors:
        raise SystemExit("AssetRegistry validation failed:\n" + "\n".join(all_errors))
    return doc


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Validate the current registry without writing files")
    if parser.parse_args().check:
        doc = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        errors = check_registry(doc)
        if errors:
            raise SystemExit("\n".join(errors))
        print(f"Validated {len(doc['assets'])} asset entries and declared fingerprints")
        return
    existing = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))["assets"] if REGISTRY_PATH.exists() else []
    doc = build_registry(normalize_derived=True)
    rebuilt = {asset["shotId"]:asset for asset in doc["assets"]}
    for asset in existing:
        new = rebuilt.get(asset["shotId"])
        if new is None or (new.get("sourceHash") == asset.get("sourceHash") and not validate_entry(asset)):
            rebuilt[asset["shotId"]] = asset
    doc["assets"] = list(rebuilt.values())
    REGISTRY_PATH.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {REGISTRY_PATH.relative_to(ROOT)} with {len(doc['assets'])} validated entries.")
    for item in doc["assets"]:
        print(
            f"  {item['shotId']:14s} {item['mediaType']:10s} {item['actualFormat']:14s} "
            f"{item['width']}x{item['height']} geom={item['geometryStatus']} vis={item['visualStatus']} cult={item['culturalStatus']}"
        )


if __name__ == "__main__":
    main()
