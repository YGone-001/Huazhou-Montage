#!/usr/bin/env python3
"""Visual QA for the score: log-frequency spectrogram + loudness curve, cut marks on top."""
import json, sys, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
wav = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "public/audio/score.wav")
w = wave.open(wav); sr = w.getframerate()
x = np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, w.getnchannels()).mean(1) / 32768
tl = json.loads((ROOT / "data/timeline.json").read_text()); fps = tl["fps"]
hop, win = 480, 4096
frames = (len(x) - win) // hop
spec = np.array([np.abs(np.fft.rfft(x[i * hop:i * hop + win] * np.hanning(win))) for i in range(frames)]).T
freqs = np.fft.rfftfreq(win, 1 / sr)
logf = np.geomspace(30, 16000, 400)
spec = np.array([np.interp(logf, freqs, spec[:, j]) for j in range(spec.shape[1])]).T
db = 20 * np.log10(spec + 1e-9); db -= db.max()
img = (np.clip((db + 75) / 75, 0, 1)[::-1] * 255).astype("uint8")
W = 1600
im = Image.fromarray(img).resize((W, 400)).convert("RGB")
d = ImageDraw.Draw(im); T = len(x) / sr
for c in tl["cuts"]:
    X = c / fps / T * W; d.line([(X, 0), (X, 14)], fill=(255, 200, 0))
for t in tl["texts"]:
    X = t["from"] / fps / T * W; d.line([(X, 0), (X, 400)], fill=(0, 255, 120))
X = tl["end"]["from"] / fps / T * W; d.line([(X, 0), (X, 400)], fill=(255, 0, 80), width=2)
for hz in (100, 1000, 10000):
    Y = 400 - np.log(hz / 30) / np.log(16000 / 30) * 400; d.text((4, Y - 6), f"{hz}Hz", fill=(255, 255, 0))
step = sr // 20
rms = np.array([np.sqrt(np.mean(x[i:i + step] ** 2)) for i in range(0, len(x) - step, step)])
env = Image.new("RGB", (W, 160)); de = ImageDraw.Draw(env)
for db_line in (-10, -20, -30, -40):
    Y = 160 - (db_line + 60) / 60 * 150; de.line([(0, Y), (W, Y)], fill=(50, 50, 50)); de.text((4, Y - 10), f"{db_line}dB", fill=(120, 120, 120))
de.line([(i / len(rms) * W, 160 - ((20 * np.log10(r + 1e-6) + 60) / 60) * 150) for i, r in enumerate(rms)], fill=(120, 200, 255), width=2)
out = Image.new("RGB", (W, 560)); out.paste(im, (0, 0)); out.paste(env, (0, 400))
out.save(ROOT / "out/score_check.png"); print("wrote out/score_check.png")
