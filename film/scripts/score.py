#!/usr/bin/env python3
"""Synthesise an original, cut-synced score from data/timeline.json (numpy only).

Musical shape (follows the picture, not a fixed tempo):
  open      warm pad swells out of silence, airy breath
  montage   felt-piano note on EVERY cut (rising pentatonic zig-zag), so the
            accelerating edit becomes an accelerating arpeggio; pad chords change per act
  text acts soft sub pulse on cuts, ticks, a noise riser that climbs to the end card
  end card  hard drop to near-silence + low bloom, long warm chord, a chime on the lockup,
            high shimmer as the dawn returns

Writes public/audio/score.wav and data/score.json.
"""
import json, wave
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
TL = json.loads((ROOT / "data" / "timeline.json").read_text())
SR = 48000
FPS = TL["fps"]
DUR = TL["durationInFrames"] / FPS + 1.5
N = int(DUR * SR)
rng = np.random.default_rng(11)
t_all = np.arange(N) / SR


def sec(frame):
    return frame / FPS


def midi(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def env_adsr(n, a, r, sustain_len=None):
    e = np.ones(n)
    na, nr = int(a * SR), int(r * SR)
    if na:
        e[:na] = np.linspace(0, 1, na) ** 2
    if nr:
        e[-nr:] *= np.linspace(1, 0, nr) ** 1.5
    return e


def add(buf, sig, start_s, gain=1.0, pan=0.0):
    i = int(start_s * SR)
    if i >= N:
        return
    sig = sig[: N - i]
    l = np.cos((pan + 1) * np.pi / 4)
    r = np.sin((pan + 1) * np.pi / 4)
    buf[0, i : i + len(sig)] += sig * gain * l * 1.414
    buf[1, i : i + len(sig)] += sig * gain * r * 1.414


def pad_voice(freq, length, cutoff=1400.0, detune=(-7, 0, 7)):
    n = int(length * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for c in detune:
        f = freq * 2 ** (c / 1200)
        ph = rng.uniform(0, 2 * np.pi)
        for h in range(1, 18):
            fh = f * h
            if fh > 9000:
                break
            amp = (1 / h) * np.exp(-fh / cutoff)
            out += amp * np.sin(2 * np.pi * fh * t + ph * h)
    # slow breathing tremolo
    out *= 0.85 + 0.15 * np.sin(2 * np.pi * 0.23 * t + rng.uniform(0, 6))
    return out / len(detune)


def chord(notes, start, length, gain, a=1.2, r=1.6, cutoff=1400.0, buf=None):
    for k, m in enumerate(notes):
        v = pad_voice(midi(m), length, cutoff)
        v *= env_adsr(len(v), a, r)
        low = 0.55 if m < 40 else 1.0  # keep the bass from getting muddy
        add(buf, v, start, low * gain / len(notes) ** 0.5, pan=(k / max(1, len(notes) - 1) - 0.5) * 0.7)


def felt_piano(freq, length=2.6, vel=1.0):
    n = int(length * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    B = 0.00035
    for h in range(1, 14):
        fh = h * freq * np.sqrt(1 + B * h * h)
        if fh > 12000:
            break
        amp = (1 / h ** 1.25) * (0.55 + 0.45 * vel) ** (h / 3)
        decay = 1.6 + 0.9 * h * (freq / 440) ** 0.5
        out += amp * np.exp(-decay * t) * np.sin(2 * np.pi * fh * t)
    hammer = rng.normal(0, 1, n) * np.exp(-t * 180)
    hammer = np.convolve(hammer, np.ones(24) / 24, mode="same")
    out = out * (1 - np.exp(-t * 900)) + 0.25 * hammer
    return out * vel


def bell(freq, length=4.0):
    n = int(length * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for ratio, amp, dec in [(1, 1, 1.1), (2.0, 0.5, 1.6), (2.76, 0.35, 2.2), (5.4, 0.18, 3.5), (8.93, 0.08, 5)]:
        out += amp * np.exp(-dec * t) * np.sin(2 * np.pi * freq * ratio * t)
    return out * (1 - np.exp(-t * 400))


def sub_pulse(length=0.6, f0=88, f1=44):
    n = int(length * SR)
    t = np.arange(n) / SR
    f = f1 + (f0 - f1) * np.exp(-t * 18)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t * 6.5)


def tick(length=0.05):
    n = int(length * SR)
    t = np.arange(n) / SR
    x = rng.normal(0, 1, n)
    x = x - np.convolve(x, np.ones(6) / 6, mode="same")  # crude high-pass
    return x * np.exp(-t * 110)


def one_pole_lp(x, cut):
    """Time-varying one-pole low-pass; cut is an array of cutoff Hz."""
    a = np.exp(-2 * np.pi * cut / SR)
    y = np.zeros_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc = (1 - a[i]) * x[i] + a[i] * acc
        y[i] = acc
    return y


def riser(length):
    n = int(length * SR)
    t = np.arange(n) / SR
    p = t / length
    noise = rng.normal(0, 1, n)
    cut = 300 + 7000 * p ** 2.2
    s = one_pole_lp(noise, cut) - one_pole_lp(noise, cut * 0.25)
    tone_f = 220 * 2 ** (p * 1.6)
    tone = np.sin(2 * np.pi * np.cumsum(tone_f) / SR) * 0.15
    return (s * 1.6 + tone) * p ** 2.4


def boom(length=5.0):
    n = int(length * SR)
    t = np.arange(n) / SR
    f = 36 + 40 * np.exp(-t * 7)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 0.9)
    thump = one_pole_lp(rng.normal(0, 1, n), np.full(n, 160.0)) * np.exp(-t * 12) * 2
    return s + thump


def reverb(buf, rt60=3.4, wet=0.33, predelay=0.025):
    n = int(rt60 * SR)
    t = np.arange(n) / SR
    out = np.zeros_like(buf)
    for ch in range(2):
        ir = rng.normal(0, 1, n) * np.exp(-6.9 * t / rt60)
        ir = np.convolve(ir, np.ones(5) / 5, mode="same")  # darken
        ir = np.concatenate([np.zeros(int(predelay * SR)), ir])
        ir /= np.sqrt(np.sum(ir ** 2))
        size = 1 << int(np.ceil(np.log2(len(buf[ch]) + len(ir))))
        y = np.fft.irfft(np.fft.rfft(buf[ch], size) * np.fft.rfft(ir, size), size)[: len(buf[ch])]
        out[ch] = y
    return buf * (1 - wet) + out * wet * 2.2


def main():
    dry = np.zeros((2, N))      # plucks, bells -> reverb
    pads = np.zeros((2, N))     # pads -> light reverb
    hits = np.zeros((2, N))     # subs, ticks, risers -> mostly dry

    open_to = sec(TL["open"]["to"])
    shots = TL["shots"]
    end_from = sec(TL["end"]["from"])
    first_text_frame = TL["texts"][0]["from"]
    first_text = sec(first_text_frame)
    acts = {}
    for s in shots:
        acts.setdefault(s["act"], [sec(s["from"]), sec(s["to"])])
        acts[s["act"]][1] = sec(s["to"])

    # D major world. MIDI: D2=38
    CH = {
        "open":    [38, 45, 54, 61, 64],          # Dmaj9
        "wonder":  [35, 42, 50, 57, 61],          # Bm9
        "gather":  [31, 38, 47, 54, 61],          # Gmaj7(#11-ish)
        "word":    [40, 47, 55, 59, 62, 66],      # Em9
        "becomes": [33, 40, 49, 52, 57, 64],      # A6/9
        "world":   [35, 42, 50, 54, 57, 61, 66],  # Bm(add9) rising tension
        "end":     [38, 45, 50, 54, 57, 64, 69],  # D add9, open and warm
    }
    chord(CH["open"], 0.0, open_to + 0.9, 0.16, a=1.6, r=0.9, cutoff=900, buf=pads)
    roles = ["wonder", "gather", "word", "becomes", "world"]
    for (a0, a1), role, bright in zip(acts.values(), roles, (1000, 1200, 1500, 1900, 2200), strict=True):
        chord(CH[role], a0 - 0.25, a1 - a0 + 0.6, 0.15, a=0.35, r=0.5, cutoff=bright, buf=pads)
    # breath of air under the opening
    n = int(open_to * SR)
    air = one_pole_lp(one_pole_lp(rng.normal(0, 1, n), np.full(n, 700.0)), np.full(n, 700.0))
    air *= np.sin(np.linspace(0, np.pi, n)) ** 2
    add(pads, air / (np.abs(air).max() + 1e-9), 0.0, 0.05)

    # felt piano on every cut: rising pentatonic zig-zag
    penta = [62, 64, 66, 69, 71]  # D E F# A B
    def penta_note(k):
        return penta[k % 5] + 12 * (k // 5)
    zig = []
    k = 3
    for i in range(len(shots)):
        zig.append(k)
        k += 2 if i % 2 == 0 else -1
    total = len(shots)
    for i, s in enumerate(shots):
        t0 = sec(s["from"])
        prog = i / max(1, total - 1)
        note = min(penta_note(zig[i]) - 12 * (prog < 0.25), 88)
        vel = 0.45 + 0.5 * prog
        add(dry, felt_piano(midi(note), vel=vel), t0, 0.22, pan=0.25 * np.sin(i * 1.7))
        if s["from"] >= first_text_frame:
            add(hits, sub_pulse(), t0, 0.24 + 0.2 * prog)
            add(hits, tick(), t0 + 0.005, 0.05 + 0.04 * prog, pan=0.4 * np.cos(i))

    # breath-in before the first title (reversed reverb swell)
    swell = felt_piano(midi(66), length=2.0, vel=0.9)
    decay = np.exp(-np.arange(int(0.9 * SR)) / SR * 3) * 0.002
    fft_size = 1 << (len(swell) + len(decay) - 2).bit_length()
    swell = np.fft.irfft(np.fft.rfft(swell, fft_size) * np.fft.rfft(decay, fft_size))[: int(1.2 * SR)][::-1]
    add(dry, swell / (np.abs(swell).max() + 1e-9), first_text - 1.2, 0.09)

    # the morph: a bright bell when "word" becomes "world"
    morph = next((tx["morph"] for tx in TL["texts"] if "morph" in tx), None)
    if morph:
        add(dry, bell(midi(86)), sec(morph["start"]), 0.06, pan=0.2)
        add(dry, bell(midi(81)), sec(morph["start"]) + 0.07, 0.04, pan=-0.2)

    # riser through the text acts into the end card
    r0 = first_text
    add(hits, riser(end_from - r0), r0, 0.11)

    # end card: drop to near-silence, bloom, warm chord, chime on lockup, dawn shimmer
    add(hits, boom(), end_from, 0.36)
    chord(CH["end"], end_from + 0.35, DUR - end_from, 0.2, a=2.4, r=2.6, cutoff=1100, buf=pads)
    lock = sec(TL["end"]["beats"][1]["from"])
    add(dry, felt_piano(midi(62), length=4.0, vel=0.8), lock, 0.24)
    add(dry, felt_piano(midi(74), length=4.0, vel=0.6), lock + 0.004, 0.12)
    add(dry, bell(midi(90), length=4.5), lock + 0.02, 0.035)
    tilt0, tilt1 = sec(TL["end"]["tilt"]["from"]), sec(TL["end"]["tilt"]["to"])
    for k, m in enumerate([76, 81, 88]):
        v = pad_voice(midi(m), DUR - tilt0, cutoff=5000, detune=(-4, 4))
        v *= env_adsr(len(v), tilt1 - tilt0, 1.4)
        add(pads, v, tilt0, 0.035, pan=(k - 1) * 0.6)

    # duck the pads a little under the cut-synced hits for pump
    duck = np.ones(N)
    for s in shots:
        if s["from"] >= first_text_frame:
            i = int(sec(s["from"]) * SR)
            m = min(N - i, int(0.18 * SR))
            duck[i : i + m] *= 1 - 0.35 * np.exp(-np.arange(m) / SR * 20)
    pads *= duck
    # pull everything under the drop so the silence lands
    gate = np.ones(N)
    i = int(end_from * SR)
    pre = int(0.06 * SR)
    gate[i - pre : i] = np.linspace(1, 0.15, pre)
    gate[i - pre : i] = np.linspace(1, 0.0, pre)
    gate[i:] = 0.0
    pads_before = pads.copy()
    pads_before[:, i:] = 0
    pads_after = pads.copy()
    pads_after[:, :i] = 0

    mix = reverb(dry, rt60=3.6, wet=0.38) + reverb(pads_before * gate, rt60=2.4, wet=0.22) \
        + reverb(pads_after, rt60=3.2, wet=0.3) + reverb(hits, rt60=1.6, wet=0.12)
    # fade in/out at the file edges, soft clip, normalise to -1 dBFS
    fi, fo = int(0.05 * SR), int(1.2 * SR)
    mix[:, :fi] *= np.linspace(0, 1, fi)
    end_n = int(TL["durationInFrames"] / FPS * SR)
    mix = mix[:, :end_n]
    mix[:, -fo:] *= np.linspace(1, 0, fo) ** 1.5
    mix = np.tanh(mix * 1.4) / 1.4
    mix *= 10 ** (-1 / 20) / np.abs(mix).max()
    rms = np.sqrt(np.mean(mix ** 2))
    out = ROOT / "public" / "audio" / "score.wav"
    out.parent.mkdir(parents=True, exist_ok=True)
    pcm = (np.clip(mix.T, -1, 1) * 32767).astype("<i2")
    with wave.open(str(out), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    (ROOT / "data" / "score.json").write_text(json.dumps({"file": "audio/score.wav", "rmsDb": round(20 * np.log10(rms), 1)}))
    print(f"wrote {out} ({mix.shape[1] / SR:.2f}s, rms {20 * np.log10(rms):.1f} dBFS)")


if __name__ == "__main__":
    main()
