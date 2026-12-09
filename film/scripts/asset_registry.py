#!/usr/bin/env python3
"""Build, probe, normalize, and validate the unified mixed-media AssetRegistry."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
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
    if src and sh is not None and (not isinstance(sh, str) or len(sh) != 64):
        errors.append(f"[{sid}] invalid SHA-256 hash: {sh!r}")
    if mtype == "sequence" and not entry.get("framePattern"):
        errors.append(f"[{sid}] sequence entry missing framePattern")
    vrange = entry.get("validFrameRange")
    if vrange is not None:
        if not (isinstance(vrange, list) and len(vrange) == 2 and 0 <= vrange[0] < vrange[1]):
            errors.append(f"[{sid}] invalid validFrameRange: {vrange!r}")
        elif entry.get("totalFrames") and vrange[1] > entry["totalFrames"]:
            errors.append(f"[{sid}] validFrameRange {vrange} exceeds totalFrames {entry['totalFrames']}")
    reg = entry.get("registration")
    if reg and reg.get("sourceHash") and sh and reg["sourceHash"] != sh:
        errors.append(f"[{sid}] registration sourceHash mismatch with sourceHash")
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
    doc = build_registry(normalize_derived=True)
    REGISTRY_PATH.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {REGISTRY_PATH.relative_to(ROOT)} with {len(doc['assets'])} validated entries.")
    for item in doc["assets"]:
        print(
            f"  {item['shotId']:14s} {item['mediaType']:10s} {item['actualFormat']:14s} "
            f"{item['width']}x{item['height']} geom={item['geometryStatus']} vis={item['visualStatus']} cult={item['culturalStatus']}"
        )


if __name__ == "__main__":
    main()
