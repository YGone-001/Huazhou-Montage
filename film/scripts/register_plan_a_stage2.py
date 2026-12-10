#!/usr/bin/env python3
"""Stage 2 Plan A registration: register all 20 new 0-credit stills onto 47%/14% shared horizon,
archive into shots_raw/PA_S*.jpg, update asset-registry.json + shotlist.json, export Stage 3 Flow start frames,
and generate visual audit sheet reports/plan-a/stage2_20shots_registration_sheet.jpg."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FILM = Path(__file__).resolve().parent.parent
ROOT = FILM.parent
sys.path.insert(0, str(FILM / "scripts"))

import complex_horizon_detector as chd  # noqa: E402
import register_horizons as rh  # noqa: E402
import verify_real_edges as vre  # noqa: E402

CFG = json.loads((FILM / "data" / "film.config.json").read_text(encoding="utf-8"))
FW, FH = int(CFG["width"]), int(CFG["height"])
APEX_X = float(CFG["apex"]["x"]) * FW
APEX_Y = float(CFG["apex"]["yStart"]) * FH
SAG_PX = float(CFG["apex"]["sagitta"]) * FH
TARGET_A = SAG_PX / (FW / 2.0) ** 2

CAND_DIR = FILM / "public" / "shots_candidates" / "plan_a"
RAW_DIR = FILM / "public" / "shots_raw"
FLOW_DIR = FILM / "out" / "flow-inputs"
REP_DIR = ROOT / "reports" / "plan-a"

STAGE2_SPECS: list[dict[str, Any]] = [
    {"shotId": "S07", "assetId": "PA_S07", "cand": "PA_S07.jpg", "raw": "PA_S07_agro_park.jpg", "ink": "dark", "lift": 0, "flowStart": False,
     "title": "广垦（茂名）国家热带农业公园", "crest": (0.42, 0.52), "maxExtra": 1.12, "manualCenter": [1340.0, 725.0, 1.06]},
    {"shotId": "S08", "assetId": "PA_S08", "cand": "PA_S08.jpg", "raw": "PA_S08_longwan.jpg", "ink": "dark", "lift": 0, "flowStart": True,
     "title": "龙湾生态旅游区（瀑布流水首帧）", "crest": (0.40, 0.54), "maxExtra": 1.24},
    {"shotId": "S09", "assetId": "PA_S09", "cand": "PA_S09.jpg", "raw": "PA_S09_pomelo_roast.jpg", "ink": "light", "lift": 0, "flowStart": True,
     "title": "化橘红古法炭焙七爪（微烟首帧）", "crest": (0.42, 0.56), "maxExtra": 1.28},
    {"shotId": "S10", "assetId": "PA_S10", "cand": "PA_S10.jpg", "raw": "PA_S10_baoshan_pagoda.jpg", "ink": "dark", "lift": 150, "flowStart": False,
     "title": "宝山公园及宝山塔", "crest": (0.44, 0.54), "maxExtra": 1.14, "manualCenter": [1360.0, 770.0, 1.12]},
    {"shotId": "S11", "assetId": "PA_S11", "cand": "PA_S11.jpg", "raw": "PA_S11_juhong_tea.jpg", "ink": "dark", "lift": 0, "flowStart": False,
     "title": "化州橘红茶青瓷盏", "crest": (0.42, 0.54), "maxExtra": 1.16},
    {"shotId": "S14", "assetId": "PA_S14", "cand": "PA_S14.jpg", "raw": "PA_S14_drum_tower.jpg", "ink": "dark", "lift": 345, "flowStart": False,
     "title": "化州鼓楼（两层六开间宽幅）", "crest": (0.46, 0.56), "maxExtra": 1.12, "manualCenter": [1360.0, 785.0, 1.11]},
    {"shotId": "S15", "assetId": "PA_S15", "cand": "PA_S15.jpg", "raw": "PA_S15_juhong_museum.jpg", "ink": "light", "lift": 0, "flowStart": False,
     "title": "中国化橘红博览馆（南药展柜弧）", "crest": (0.42, 0.56), "maxExtra": 1.16, "manualCenter": [1360.0, 758.0, 1.14]},
    {"shotId": "S17", "assetId": "PA_S17", "cand": "PA_S17.jpg", "raw": "PA_S17_nanshan_temple.jpg", "ink": "dark", "lift": 155, "flowStart": False,
     "title": "化州南山寺（红墙金瓦远眺）", "crest": (0.44, 0.56), "maxExtra": 1.14},
    {"shotId": "S20", "assetId": "PA_S20", "cand": "PA_S20.jpg", "raw": "PA_S20_gancun_arch.jpg", "ink": "light", "lift": 30, "flowStart": False,
     "title": "广东南路革命柑村砖拱记忆", "crest": (0.38, 0.54), "maxExtra": 1.24},
    {"shotId": "S21", "assetId": "PA_S21", "cand": "PA_S21.jpg", "raw": "PA_S21_bojichui.jpg", "ink": "light", "lift": 0, "flowStart": False,
     "title": "化州簸箕炊（暗底竹簸箕微距）", "crest": (0.42, 0.54), "maxExtra": 1.28},
    {"shotId": "S23", "assetId": "PA_S23", "cand": "PA_S23.jpg", "raw": "PA_S23_puppet_crown.jpg", "ink": "light", "lift": 0, "flowStart": False,
     "title": "化州木偶戏（黑底鎏金戏冠）", "crest": (0.38, 0.54), "maxExtra": 1.15},
    {"shotId": "S24", "assetId": "PA_S24", "cand": "PA_S24.jpg", "raw": "PA_S24_jianjiang_bridge.jpg", "ink": "dark", "lift": 100, "flowStart": False,
     "title": "鉴江大桥（月景造拱银白钢拱）", "crest": (0.42, 0.56), "maxExtra": 1.12, "manualCenter": [1360.0, 742.0, 1.08]},
    {"shotId": "S25", "assetId": "PA_S25", "cand": "PA_S25.jpg", "raw": "PA_S25_helou_drum.jpg", "ink": "light", "lift": 0, "flowStart": False,
     "title": "禾楼舞（黑底金鼓双槌）", "crest": (0.38, 0.54), "maxExtra": 1.28},
    {"shotId": "S26", "assetId": "PA_S26", "cand": "PA_S26_v2.jpg", "raw": "PA_S26_nianli_lanterns.jpg", "ink": "light", "lift": 125, "flowStart": False,
     "title": "化州年例（万家红灯拱桥夜色）", "crest": (0.40, 0.54), "maxExtra": 1.18, "manualCenter": [1360.0, 692.0, 1.15]},
    {"shotId": "S27", "assetId": "PA_S27", "cand": "PA_S27.jpg", "raw": "PA_S27_huazhou_station.jpg", "ink": "dark", "lift": 0, "flowStart": False,
     "title": "化州站（雾感铁路桥轨弧）", "crest": (0.42, 0.54), "maxExtra": 1.15, "manualCenter": [1360.0, 725.0, 1.10]},
    {"shotId": "S29", "assetId": "PA_S29", "cand": "PA_S29.jpg", "raw": "PA_S29_herbal_tech.jpg", "ink": "light", "lift": 0, "flowStart": False,
     "title": "南药精深萃取现代工艺装置", "crest": (0.42, 0.54), "maxExtra": 1.24},
    {"shotId": "S30", "assetId": "PA_S30", "cand": "PA_S30.jpg", "raw": "PA_S30_wenguang_day.jpg", "ink": "dark", "lift": 270, "flowStart": False,
     "title": "化州文光塔（九层八面花岗岩白昼）", "crest": (0.44, 0.56), "maxExtra": 1.14, "manualCenter": [1360.0, 785.0, 1.12]},
    {"shotId": "S32", "assetId": "PA_S32", "cand": "PA_S32.jpg", "raw": "PA_S32_luojiang_sandbar.jpg", "ink": "light", "lift": 0, "flowStart": False,
     "title": "罗江洲头（垂直航拍翠水金沙弧）", "crest": (0.42, 0.56), "maxExtra": 1.18, "manualCenter": [1360.0, 770.0, 1.14]},
    {"shotId": "S34", "assetId": "PA_S34", "cand": "PA_S34.jpg", "raw": "PA_S34_wenguang_night.jpg", "ink": "light", "lift": 295, "flowStart": True,
     "title": "化州文光塔 · 千秋夜月夜景首帧", "crest": (0.44, 0.56), "maxExtra": 1.14, "manualCenter": [1360.0, 785.0, 1.12]},
    {"shotId": "S35", "assetId": "PA_S35", "cand": "PA_S35.jpg", "raw": "PA_S35_dawn_clouds.jpg", "ink": "light", "lift": 0, "flowStart": True,
     "title": "石龙山破云金光日出揭晓首帧", "crest": (0.44, 0.56), "maxExtra": 1.14, "manualCenter": [1360.0, 785.0, 1.12]},
]


def _font(size: int = 15) -> ImageFont.ImageFont:
    for p in ("C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/simhei.ttf", str(FILM / "public/fonts/Newsreader.ttf")):
        if Path(p).is_file():
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                pass
    return ImageFont.load_default()


def solve_registration(rgb: np.ndarray, spec: dict[str, Any]) -> tuple[float, float, float]:
    h, w, _ = rgb.shape
    # Allow half a source pixel on both sides for the full-coverage checks below.
    cover = max(FW / (w - 1.0), FH / (h - 1.0))
    manual = spec.get("manualCenter")
    if manual:
        ax, ay, extra = float(manual[0]), float(manual[1]), float(manual[2])
        scale = max(cover, max(FW / float(w), FH / float(h)) * extra)
    else:
        det = chd.detect_arc_lab(rgb, crest_range=spec["crest"], sag_range=(0.06, 0.26), tilt_max_px=12)
        if det.get("manualReviewRequired"):
            raise ValueError(f"{spec.get('shotId', 'Source')}: unreliable physical edge, manual registration required")
        ax, ay = float(det["apex"][0]), float(det["apex"][1])
        ideal = rh.curvature_scale(float(det["a"]), TARGET_A)
        max_scale = cover * spec.get("maxExtra", 1.28)
        anchored_cover = max(
            APEX_X / (ax - 0.5), (FW - APEX_X) / (w - ax - 0.5),
            APEX_Y / (ay - 0.5), (FH - APEX_Y) / (h - ay - 0.5),
        )
        if anchored_cover > max_scale:
            raise ValueError(f"{spec.get('shotId', 'Source')}: coverage requires an incompatible crop")
        scale = max(cover, anchored_cover, min(max_scale, ideal))

    # Strict cover invariant: guarantee ZERO border replication on all 4 edges
    ax_min = APEX_X / scale + 0.5
    ax_max = w - (FW - APEX_X) / scale - 0.5
    ay_min = APEX_Y / scale + 0.5
    ay_max = h - (FH - APEX_Y) / scale - 0.5
    ax = max(ax_min, min(ax_max, ax))
    ay = max(ay_min, min(ay_max, ay))
    return ax, ay, scale


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    FLOW_DIR.mkdir(parents=True, exist_ok=True)
    REP_DIR.mkdir(parents=True, exist_ok=True)

    registry = json.loads((FILM / "data" / "asset-registry.json").read_text(encoding="utf-8"))
    shotlist = json.loads((FILM / "data" / "shotlist.json").read_text(encoding="utf-8"))

    reg_by_id = {entry["shotId"]: idx for idx, entry in enumerate(registry["assets"])}
    shot_by_id = {s["id"]: s for s in shotlist["shots"]}

    font = _font(14)
    tw, th, bar = 640, 360, 42
    tiles: list[Image.Image] = []
    reg_summary: list[dict[str, Any]] = []

    for spec in STAGE2_SPECS:
        cand_p = CAND_DIR / spec["cand"]
        raw_p = RAW_DIR / spec["raw"]
        raw_bytes = cand_p.read_bytes()
        if raw_p.exists() and raw_p.read_bytes() != raw_bytes:
            raise FileExistsError(f"Archive a versioned source instead of replacing {raw_p.name}")
        sha = hashlib.sha256(raw_bytes).hexdigest()
        with Image.open(cand_p) as im:
            rgb = np.asarray(im.convert("RGB"), dtype=np.uint8)
        h, w, _ = rgb.shape
        cover = max(FW / float(w), FH / float(h))

        ax, ay, scale = solve_registration(rgb, spec)
        left = APEX_X - ax * scale
        top = APEX_Y - ay * scale
        assert left <= 0.5 and top <= 0.5 and left + w * scale >= FW - 0.5 and top + h * scale >= FH - 0.5, (
            spec["shotId"], left, top, left + w * scale, top + h * scale
        )
        mat = np.array([[scale, 0.0, left], [0.0, scale, top]], dtype=np.float64)
        out_arr = cv2.warpAffine(rgb, mat, (FW, FH), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
        edge_chk = vre.measure_real_pixel_horizon(out_arr)
        threshold_met = (
            edge_chk["realEdgeMaePx"] <= rh.MAX_EDGE_MAE_PX
            and edge_chk["realEdgeMaxPx"] <= rh.MAX_EDGE_RESIDUAL_PX
        )
        if not raw_p.exists():
            shutil.copy2(cand_p, raw_p)

        if spec["flowStart"]:
            start_p = FLOW_DIR / f"{spec['assetId']}_START.png"
            Image.fromarray(out_arr, mode="RGB").save(start_p, format="PNG", compress_level=6)

        entry = {
            "shotId": spec["assetId"],
            "title": spec["title"],
            "mediaType": "still",
            "sourcePath": f"film/public/shots_raw/{spec['raw']}",
            "normalizedPath": None,
            "sourceHash": sha,
            "actualFormat": "JPEG",
            "width": w,
            "height": h,
            "fps": None,
            "durationSec": None,
            "totalFrames": None,
            "validFrameRange": None,
            "registration": {
                "src": f"shots_raw/{spec['raw']}",
                "w": w,
                "h": h,
                "apex": [round(ax, 2), round(ay, 2)],
                "scale": round(scale, 6),
                "apexX": APEX_X,
                "ink": spec["ink"],
                "sourceHash": sha,
            },
            "culturalStatus": "PENDING_VERIFICATION",
            "geometryStatus": "PENDING_VERIFICATION" if threshold_met else "FAIL",
            "visualStatus": "PENDING_VERIFICATION",
            "notes": f"Stage 2 0-cr Nano Banana 3; extraScale={round(scale/cover, 3)}x; realEdgeMAE={edge_chk['realEdgeMaePx']:.2f}px cov={edge_chk['visibleEdgeCoverage']:.2f}.",
        }
        if spec["assetId"] in reg_by_id:
            registry["assets"][reg_by_id[spec["assetId"]]] = entry
        else:
            reg_by_id[spec["assetId"]] = len(registry["assets"])
            registry["assets"].append(entry)

        slot = shot_by_id[spec["shotId"]]
        slot["assetId"] = spec["assetId"]
        slot["assetStatus"] = "PENDING_VERIFICATION"
        slot["ink"] = spec["ink"]
        if spec["lift"] > 0:
            slot["inscriptionLiftPx"] = spec["lift"]
        elif "inscriptionLiftPx" in slot:
            del slot["inscriptionLiftPx"]
        if spec["shotId"] == "S35":
            slot["mediaType"] = "still"
            slot.pop("proceduralVariant", None)

        reg_summary.append({
            "shotId": spec["shotId"],
            "assetId": spec["assetId"],
            "extraScale": round(scale / cover, 3),
            "apex": [round(ax, 1), round(ay, 1)],
            "realEdgeMaePx": round(edge_chk["realEdgeMaePx"], 2),
            "realEdgeMaxPx": round(edge_chk["realEdgeMaxPx"], 2),
            "cov": round(edge_chk["visibleEdgeCoverage"], 2),
            "sha256": sha[:12],
        })

        tile = Image.fromarray(out_arr).resize((tw, th), Image.Resampling.LANCZOS)
        td = ImageDraw.Draw(tile)
        xx = np.arange(0, tw, 4)
        arc_pts = [(int(x), int(round((APEX_Y + TARGET_A * (x * 3.0 - APEX_X) ** 2) / 3.0))) for x in xx]
        td.line(arc_pts, fill=(90, 238, 130), width=2)
        box = Image.new("RGB", (tw, th + bar), (14, 18, 24))
        bd = ImageDraw.Draw(box)
        mae = edge_chk["realEdgeMaePx"]
        c_lbl = (134, 239, 172) if mae <= 10.0 else (251, 191, 36)
        bd.text((10, 4), f"{spec['shotId']} ({spec['assetId']}) | {round(scale/cover, 3):.3f}x | realMAE={mae:.2f}px cov={edge_chk['visibleEdgeCoverage']:.2f}", fill=c_lbl, font=font)
        bd.text((10, 22), f"ink={spec['ink']} lift={spec['lift']}px | sha={sha[:12]}", fill=(185, 195, 210), font=_font(12))
        box.paste(tile, (0, bar))
        tiles.append(box)

    cols = 4
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGB", (tw * cols, (th + bar) * rows), (10, 12, 16))
    for i, t in enumerate(tiles):
        r, c = divmod(i, cols)
        sheet.paste(t, (c * tw, r * (th + bar)))
    sheet.save(REP_DIR / "stage2_20shots_registration_sheet.jpg", quality=92)
    (REP_DIR / "stage2_registration.json").write_text(json.dumps(reg_summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    (FILM / "data" / "asset-registry.json").write_text(json.dumps(registry, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (FILM / "data" / "shotlist.json").write_text(json.dumps(shotlist, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    subprocess.check_call([sys.executable, str(FILM / "scripts" / "build_timeline.py")], cwd=str(ROOT))
    print(json.dumps(reg_summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
