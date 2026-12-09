#!/usr/bin/env python3
"""Decode DirectorAnimatic and generate all 36-shot storyboard contact sheets & analytics charts."""

from __future__ import annotations

import hashlib
import json
import subprocess
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FILM = Path(__file__).resolve().parent.parent
ROOT = FILM.parent
TIMELINE = json.loads((FILM / "data" / "timeline.json").read_text(encoding="utf-8"))
SHOTLIST = json.loads((FILM / "data" / "shotlist.json").read_text(encoding="utf-8"))
ANIMATIC_MP4 = FILM / "out" / "HUAZHOU-DIRECTOR-ANIMATIC.mp4"
OUT_DIR = ROOT / "reports" / "formal-storyboard"
LUMA = np.array([0.2126, 0.7152, 0.0722]) / 255.0

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def decode_frames(mp4_path: Path, frame_indices: list[int], width: int = 1280, height: int = 720) -> dict[int, np.ndarray]:
    unique = sorted(set(frame_indices))
    expr = "+".join(f"eq(n\\,{f})" for f in unique)
    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(mp4_path),
            "-vf",
            f"select={expr},scale={width}:{height}:flags=area",
            "-fps_mode",
            "passthrough",
            "-pix_fmt",
            "rgb24",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    arr = np.frombuffer(raw, dtype=np.uint8).reshape(len(unique), height, width, 3)
    return dict(zip(unique, arr, strict=True))


def build_contact_sheet(all_shots: list[dict], decoded: dict[int, np.ndarray]) -> None:
    tw, th, cap_h = 426, 240, 26
    cols, rows = 6, 6
    sheet = Image.new("RGB", (cols * tw, rows * (th + cap_h) + 46), "#0f1318")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype(str(FILM / "public" / "fonts" / "Newsreader.ttf"), 15)
    draw.text(
        (14, 12),
        "HUAZHOU — A WORLD WITHIN | Formal 36-Shot Director Animatic Contact Sheet (720f / 24.000s @ 30fps)",
        font=font,
        fill="#f2f4f8",
    )
    for idx, s in enumerate(all_shots):
        mid_f = (s["from"] + s["to"]) // 2
        if s["id"] == "S36":
            mid_f = 648
        im = Image.fromarray(decoded[mid_f]).resize((tw, th), Image.Resampling.LANCZOS)
        r, c = divmod(idx, cols)
        x0, y0 = c * tw, 44 + r * (th + cap_h)
        status = s.get("assetStatus", "PENDING_INPUT")
        tag = f"{s['id']} [{s['act']}] {s['to']-s['from']}f | {s.get('mediaType','still')} | {status}"
        color = "#86efac" if status == "PASS" else ("#fcd34d" if "PENDING_VERIFICATION" in status or status == "DRAFT" else "#93c5fd")
        draw.text((x0 + 8, y0 + 4), tag, font=font, fill=color)
        sheet.paste(im, (x0, y0 + cap_h))
    sheet.save(OUT_DIR / "storyboard-contact-sheet.jpg", quality=92)


def build_adjacent_cuts(all_shots: list[dict], decoded: dict[int, np.ndarray]) -> None:
    # Show 10 representative cross-act / real-to-placeholder / high-contrast transitions
    cuts = [
        (47, 48, "S01 Open -> S02 Jianjiang"),
        (107, 108, "S03 Shilongshan -> S04 P01"),
        (287, 288, "S09 Confluence -> S10 P02"),
        (323, 324, "S11 Bojichui -> S12 P03_MOTION"),
        (431, 432, "S17 P05 -> S18 Xuegong"),
        (479, 480, "S21 DragonBoat -> S22 P06"),
        (515, 516, "S24 Baimei -> S25 P07"),
        (535, 536, "S26 RiceRoll -> S27 PROC_JIANJIANG"),
        (593, 594, "S34 NightCity -> S35 CityDawn"),
        (599, 600, "S35 CityDawn -> S36 EndCard"),
    ]
    tw, th, cap = 480, 270, 28
    sheet = Image.new("RGB", (tw * 2 + 20, len(cuts) * (th + cap) + 42), "#13171e")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype(str(FILM / "public" / "fonts" / "Newsreader.ttf"), 16)
    draw.text((14, 10), "Key Adjacent Cut Composition Pairs (Animatic Decoded Frames)", font=font, fill="#f3f4f6")
    for idx, (fa, fb, label) in enumerate(cuts):
        y0 = 40 + idx * (th + cap)
        draw.text((10, y0 + 4), f"f{fa:03d} -> f{fb:03d}  |  {label}", font=font, fill="#cbd5e1")
        ima = Image.fromarray(decoded[fa]).resize((tw, th), Image.Resampling.LANCZOS)
        imb = Image.fromarray(decoded[fb]).resize((tw, th), Image.Resampling.LANCZOS)
        sheet.paste(ima, (0, y0 + cap))
        sheet.paste(imb, (tw + 20, y0 + cap))
    sheet.save(OUT_DIR / "adjacent-cut-composition.jpg", quality=92)


def build_charts(all_shots: list[dict], decoded: dict[int, np.ndarray]) -> dict:
    # 1) Shot duration chart
    ids = [s["id"] for s in all_shots]
    durs = [s["to"] - s["from"] for s in all_shots]
    act_colors = {
        "OPEN": "#334155",
        "A": "#0f766e",
        "B": "#b45309",
        "C": "#be123c",
        "D": "#4338ca",
        "E": "#1d4ed8",
        "END": "#0f172a",
    }
    colors = [act_colors[s["act"]] for s in all_shots]
    fig, ax = plt.subplots(figsize=(14, 5), dpi=150)
    bars = ax.bar(ids, durs, color=colors)
    ax.set_title("Formal 36-Shot Timeline Duration Profile (720 Frames / 24.000s @ 30 FPS)")
    ax.set_ylabel("Frames (30 fps)")
    ax.set_xlabel("Shot ID (S01 - S36)")
    ax.tick_params(axis="x", rotation=60, labelsize=8)
    for bar, d in zip(bars, durs):
        ax.text(bar.get_x() + bar.get_width() / 2, d + 1.5, f"{d}", ha="center", va="bottom", fontsize=7)
    legend_handles = [mpatches.Patch(color=c, label=k) for k, c in act_colors.items()]
    ax.legend(handles=legend_handles, ncol=7, loc="upper center", frameon=False)
    fig.tight_layout()
    fig.savefig(OUT_DIR / "shot-duration-chart.png")
    plt.close(fig)

    # 2) Color & Luma planning curve
    sky_lumas, subj_lumas = [], []
    for s in all_shots:
        mid_f = 648 if s["id"] == "S36" else (s["from"] + s["to"]) // 2
        img = decoded[mid_f]
        # In 720p: sky band y=60..220, lower subject band y=480..680
        sky_lumas.append(float(img[60:220, 120:1160].mean(axis=(0, 1)) @ LUMA))
        subj_lumas.append(float(img[480:680, 120:1160].mean(axis=(0, 1)) @ LUMA))

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 6), dpi=150, gridspec_kw={"height_ratios": [2.2, 1]})
    x = np.arange(len(all_shots))
    ax1.plot(x, sky_lumas, marker="o", label="Sky / Backdrop Luma (0..1)", color="#38bdf8", linewidth=2)
    ax1.plot(x, subj_lumas, marker="s", label="Lower Subject Luma (0..1)", color="#f59e0b", linewidth=2)
    ax1.axhline(0.47, color="#ef4444", linestyle="--", linewidth=1, label="Dark-Ink Threshold (0.47)")
    ax1.set_xticks(x)
    ax1.set_xticklabels(ids, rotation=60, fontsize=8)
    ax1.set_ylim(0, 1.0)
    ax1.set_title("Planned Palette & Luminance Alternation Across 36 Shots")
    ax1.legend(loc="upper right", frameon=False)
    ax1.grid(alpha=0.25)

    for idx, s in enumerate(SHOTLIST["shots"]):
        sky_hex = s.get("skyHex", "#1e293b")
        subj_hex = s.get("subjectHex", "#475569")
        ax2.add_patch(mpatches.Rectangle((idx - 0.45, 0.5), 0.9, 0.45, facecolor=sky_hex, edgecolor="#111"))
        ax2.add_patch(mpatches.Rectangle((idx - 0.45, 0.05), 0.9, 0.45, facecolor=subj_hex, edgecolor="#111"))
    ax2.set_xlim(-0.6, len(all_shots) - 0.4)
    ax2.set_ylim(0, 1)
    ax2.set_yticks([0.275, 0.725])
    ax2.set_yticklabels(["Subject", "Sky"])
    ax2.set_xticks(x)
    ax2.set_xticklabels(ids, rotation=60, fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT_DIR / "color-luma-plan.png")
    plt.close(fig)

    # 3) Media type distribution
    media_counts = Counter(s.get("mediaType", "still") for s in SHOTLIST["shots"])
    fig, ax = plt.subplots(figsize=(8, 4.8), dpi=150)
    labels = ["still (静帧摄影)", "video (Flow 动态)", "procedural (程序化)", "sequence (三维/序列)"]
    keys = ["still", "video", "procedural", "sequence"]
    vals = [media_counts.get(k, 0) for k in keys]
    b = ax.barh(labels, vals, color=["#2563eb", "#059669", "#7c3aed", "#d97706"])
    ax.set_xlim(0, max(vals) + 4)
    ax.set_title("Formal 36-Shot Media Type Distribution (Total = 36)")
    for bar, v in zip(b, vals):
        ax.text(v + 0.4, bar.get_y() + bar.get_height() / 2, f"{v} ({v/36*100:.1f}%)", va="center")
    fig.tight_layout()
    fig.savefig(OUT_DIR / "media-type-distribution.png")
    plt.close(fig)

    # 4) Asset readiness & pending production map
    status_counts = Counter()
    for s in SHOTLIST["shots"]:
        st = s.get("assetStatus", "PENDING_INPUT")
        if s.get("batch") == "Batch-01":
            status_counts["Batch-01 Priority (PENDING_INPUT)"] += 1
        elif st == "PASS":
            status_counts["Verified PASS (Reused/Code)"] += 1
        elif st == "PENDING_VERIFICATION":
            status_counts["Existing Asset (PENDING_VERIFICATION)"] += 1
        elif st == "DRAFT":
            status_counts["Procedural DRAFT"] += 1
        else:
            status_counts["Batch-02+ PENDING_INPUT"] += 1

    fig, ax = plt.subplots(figsize=(9, 4.8), dpi=150)
    s_labels = list(status_counts.keys())
    s_vals = list(status_counts.values())
    s_cols = ["#16a34a", "#f59e0b", "#ea580c", "#6366f1", "#64748b"][:len(s_labels)]
    b2 = ax.barh(s_labels, s_vals, color=s_cols)
    ax.set_xlim(0, max(s_vals) + 4)
    ax.set_title("Asset Readiness & Production Backlog Map (36 Shots)")
    for bar, v in zip(b2, s_vals):
        ax.text(v + 0.3, bar.get_y() + bar.get_height() / 2, f"{v}", va="center")
    fig.tight_layout()
    fig.savefig(OUT_DIR / "asset-readiness-map.png")
    plt.close(fig)

    return {
        "mediaCounts": dict(media_counts),
        "readinessCounts": dict(status_counts),
        "skyLumaRange": [round(min(sky_lumas), 3), round(max(sky_lumas), 3)],
        "subjLumaRange": [round(min(subj_lumas), 3), round(max(subj_lumas), 3)],
    }


def build_typography_sheet() -> None:
    picks = [
        ("typo_f024_S01_open.png", "S01 Open (f024, no text, 47%/14% limb)"),
        ("typo_f297_ActB_P02.png", "Act B DRAFT Headline on P02 (f297)"),
        ("typo_f486_ActC_P06.png", "Act C DRAFT Headline on P06 (f486)"),
        ("typo_f540_ActD_PROC.png", "Act D DRAFT Headline on PROC_JIANJIANG (f540)"),
        ("typo_f648_S36_EndCard.png", "S36 EndCard Lockup Hierarchy DRAFT (f648)"),
    ]
    tw, th, cap = 960, 540, 34
    cols = 2
    rows = 3
    sheet = Image.new("RGB", (cols * tw, rows * (th + cap) + 44), "#101419")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype(str(FILM / "public" / "fonts" / "Newsreader.ttf"), 19)
    draw.text((16, 10), "1080p Typography & Bookend Layout Previews (DRAFT Copy)", font=font, fill="#f3f4f6")
    for idx, (fname, title) in enumerate(picks):
        fpath = OUT_DIR / fname
        if not fpath.is_file():
            continue
        r, c = divmod(idx, cols)
        x0, y0 = c * tw, 42 + r * (th + cap)
        draw.text((x0 + 12, y0 + 5), title, font=font, fill="#e5e7eb")
        im = Image.open(fpath).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        sheet.paste(im, (x0, y0 + cap))
    sheet.save(OUT_DIR / "typography-preview-sheet.jpg", quality=92)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    all_shots = TIMELINE["allShots"]
    needed = set()
    for s in all_shots:
        needed.add(648 if s["id"] == "S36" else (s["from"] + s["to"]) // 2)
    for fa, fb in [(47, 48), (107, 108), (287, 288), (323, 324), (431, 432), (479, 480), (515, 516), (535, 536), (593, 594), (599, 600)]:
        needed.add(fa)
        needed.add(fb)

    decoded = decode_frames(ANIMATIC_MP4, sorted(needed))
    build_contact_sheet(all_shots, decoded)
    build_adjacent_cuts(all_shots, decoded)
    stats = build_charts(all_shots, decoded)
    build_typography_sheet()

    summary = {
        "animaticVideo": "film/out/HUAZHOU-DIRECTOR-ANIMATIC.mp4",
        "animaticBytes": ANIMATIC_MP4.stat().st_size,
        "animaticSha256": hashlib.sha256(ANIMATIC_MP4.read_bytes()).hexdigest(),
        "totalShots": len(all_shots),
        "totalFrames": TIMELINE["durationInFrames"],
        "stats": stats,
    }
    (OUT_DIR / "animatic-analytics.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("Generated storyboard contact sheet & analytics in", OUT_DIR)
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
