#!/usr/bin/env python3
"""Produce 1× and half-speed review clips, a diagnostic render and a metric chart."""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

from cross_shot_horizon_qa import FILM, ROOT, digest, read_json

GROUPS = [("S06","S08"),("S09","S11"),("S12","S14"),("S15","S20"),
          ("S23","S28"),("S29","S31"),("S33","S36")]


def ffmpeg(source, destination, vf):
    destination.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg","-v","error","-y","-i",str(source),"-vf",vf,"-an","-c:v","libx264",
                    "-threads","2","-crf","17","-preset","fast","-movflags","+faststart",str(destination)],check=True,cwd=ROOT)


def make_diagnostic(clean, destination, slots, cuts, output):
    ass = output / "v7-diagnostic-labels.ass"
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Title,Arial,26,&H00F8F2ED,&H00F8F2ED,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,0,0,7,96,96,10,1
Style: Detail,Arial,21,&H00DFD0BD,&H00DFD0BD,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,96,96,52,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    def tc(frame):
        cs = frame*100//30
        return f"0:{cs//6000:02d}:{cs//100%60:02d}.{cs%100:02d}"

    def info(cut, direction):
        mae = cut["pairwiseMAE"]
        cover = cut["commonCoverage"]
        value = "unmeasured" if mae is None else f"{mae:.2f}px / {cover:.0%} coverage"
        return f"{direction} {cut['cutId']}  {value}  {cut['finalStatus']}"

    lines = [header]
    for i, slot in enumerate(slots):
        a,b = tc(slot["from"]),tc(slot["to"])
        title = f"V7 DIAGNOSTIC    /    {slot['id']}    f{slot['from']:03d}-{slot['to']-1:03d}    /    MEASURED PHYSICAL EDGES"
        incoming, outgoing = (" | ".join([info(cuts[i-1],"IN")] if i else []),
                              " | ".join([info(cuts[i],"OUT")] if i<len(cuts) else []))
        lines += [f"Dialogue: 0,{a},{b},Title,,0,0,0,,{title}\n",
                  f"Dialogue: 0,{a},{b},Detail,,0,0,0,,{'   |   '.join(filter(None,(incoming,outgoing)))}\n"]
    ass.write_text("".join(lines),encoding="utf8")
    # Encode ASS in the external bar. The graphic coordinates in the active image remain clean.
    ass_path=ass.relative_to(ROOT).as_posix()
    ffmpeg(clean,destination,f"scale=1728:972:flags=lanczos,pad=1920:1080:96:108:color=0x121821,setsar=1,ass={ass_path}")


def write_chart(cuts, output):
    art=Image.new("RGB",(1500,670),"#111821")
    pen=ImageDraw.Draw(art)
    font=Path(FILM/"public/fonts/Newsreader.ttf")
    title=ImageFont.truetype(str(font),36)
    small=ImageFont.truetype(str(font),18)
    pen.text((40,30),"V7 shared horizon · measured pairwise MAE",font=title,fill="#f5f7f8")
    pen.text((40,82),"Measured values use designated physical edges. Empty columns indicate unavailable measurements.",font=small,fill="#bacbd8")
    bottom=540
    step=36
    limit_x=82
    scale=5.9
    for val in (0,12,24,48,72):
        y=bottom-val*scale
        pen.line((limit_x,y,1420,y),fill="#d6ad65" if val==12 else "#364455",width=1)
        pen.text((38,y-8),str(val),font=small,fill="#bacbd8")
    for i,cut in enumerate(cuts):
        x=94+i*step
        y=cut["pairwiseMAE"]
        if y is not None:
            pen.rectangle((x,bottom-min(y,72)*scale,x+20,bottom),fill="#80d2a8" if cut["geometryStatus"]=="PASS" else "#ed9a84")
        else:
            pen.line((x,bottom,x+20,bottom),fill="#6e8092",width=2)
        if i%2==0:
            pen.text((x-4,bottom+18),cut["cutId"],font=small,fill="#bacbd8")
    pen.text((40,620),"Amber line  ·  12 px pairwise MAE gate",font=small,fill="#d6ad65")
    art.save(output,quality=94)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,default=ROOT/"reports/cross-shot-qa")
    args=p.parse_args()
    out=args.output.resolve()
    audit=read_json(out/"v7-cross-shot-metrics.json")
    tl=read_json(FILM/"data/timeline.json")
    slots={s["id"]:s for s in tl["allShots"]}
    clean=FILM/"out/HUAZHOU-DIRECTOR-ANIMATIC-V7.mp4"
    diag=FILM/"out/HUAZHOU-DIRECTOR-ANIMATIC-V7-DIAGNOSTIC.mp4"
    old=FILM/"out/HUAZHOU-DIRECTOR-ANIMATIC-V6.mp4"
    if digest(clean)!=audit["videoHash"]:
        raise SystemExit("Clean render has changed since the audit")
    make_diagnostic(clean,diag,list(slots.values()),audit["cuts"],out)
    write_chart(audit["cuts"],out/"v7-horizon-continuity-chart.jpg")
    work=[]
    for first,last in GROUPS:
        start,end=slots[first]["from"],slots[last]["to"]
        trim=f"trim=start_frame={start}:end_frame={end},setpts=PTS-STARTPTS"
        half=trim+f",setpts=2*PTS,fps=30,tpad=stop_mode=clone:stop_duration=0.04,trim=end_frame={2*(end-start)}"
        folder=out/"v7-review-clips"
        work += [(old,folder/f"V6-{first}-{last}-normal.mp4",trim),
                 (clean,folder/f"V7-{first}-{last}-normal.mp4",trim),
                 (diag,folder/f"V7-{first}-{last}-half-speed.mp4",half)]
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(lambda task: ffmpeg(*task),work))


if __name__=="__main__":
    main()
