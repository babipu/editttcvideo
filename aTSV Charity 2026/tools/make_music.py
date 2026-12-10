#!/usr/bin/env python3
"""Placeholder score (original, synthesized): sad/emotional 0:00–2:21, uplifting 2:21–3:36."""
import numpy as np, wave, sys
from scipy.signal import fftconvolve, butter, sosfilt

SR = 48000
rng = np.random.default_rng(7)
def hz(m): return 440.0 * 2 ** ((m - 69) / 12)

def piano(m, dur, vel=0.5, bright=1.0):
    n = int(dur * SR); t = np.arange(n) / SR; f = hz(m)
    out = np.zeros(n)
    for k, a in enumerate([1, .45, .22, .12, .06, .03], 1):
        out += a * bright ** (k - 1) * np.sin(2 * np.pi * f * k * t * (1 + 0.0004 * k)) * np.exp(-t * (1.1 + 0.9 * k))
    att = np.minimum(1, t / 0.004)
    return vel * out * att

def pad(ms, dur, vel=0.12, att=1.5):
    n = int(dur * SR); t = np.arange(n) / SR; out = np.zeros(n)
    for m in ms:
        for d in (-0.06, 0.0, 0.07):
            f = hz(m) * 2 ** (d / 12)
            out += np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t) + 0.12 * np.sin(2 * np.pi * 3 * f * t)
    env = np.minimum(1, t / att) * np.minimum(1, (dur - t) / att)
    return vel * out * env / (3 * len(ms))

def bassn(m, dur, vel=0.25):
    n = int(dur * SR); t = np.arange(n) / SR; f = hz(m)
    return vel * (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(4 * np.pi * f * t)) * np.exp(-t * 0.9) * np.minimum(1, t / 0.01)

def kick(vel=0.35):
    n = int(0.35 * SR); t = np.arange(n) / SR
    f = 50 + 70 * np.exp(-t * 30)
    return vel * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)

def place(buf, x, at):
    i = int(at * SR); j = min(len(buf), i + len(x))
    if j > i: buf[i:j] += x[: j - i]

def reverb(x, secs=2.6, wet=0.28):
    n = int(secs * SR); t = np.arange(n) / SR
    out = []
    for ch in range(2):
        ir = rng.standard_normal(n) * np.exp(-t / (secs / 5))
        ir = sosfilt(butter(2, 5000, fs=SR, output="sos"), ir); ir /= np.sqrt((ir ** 2).sum())
        out.append((1 - wet) * x + wet * fftconvolve(x, ir)[: len(x)])
    return np.stack(out, 1)

def chord(root, minor):  # triad around middle register
    return [root, root + (3 if minor else 4), root + 7]

# ---------- SAD (A minor, 64 bpm) ----------
def sad(total):
    bpm = 64; beat = 60 / bpm; bar = 4 * beat
    prog = [(57, True), (53, False), (48, False), (55, False)]  # Am F C G (roots, low)
    prog2 = [(57, True), (53, False), (50, True), (52, False)]  # Am F Dm E
    buf = np.zeros(int((total + 4) * SR)); t = 0.0; b = 0
    while t < total:
        root, mi = (prog if (b // 8) % 2 == 0 else prog2)[(b // 2) % 4]
        ch = chord(root, mi)
        if b % 2 == 0:
            place(buf, pad([c + 12 for c in ch], 2 * bar + 1.5, vel=0.10), t)
            place(buf, bassn(root - 12, 2 * bar, 0.22), t)
        # broken-chord piano, quarter notes, gentle
        for k in range(4):
            note = [ch[0] + 12, ch[1] + 12, ch[2] + 12, ch[1] + 12][k]
            place(buf, piano(note, 3.0, 0.22 + 0.04 * (k == 0), 0.7), t + k * beat + rng.uniform(0, 0.012))
        # sparse melody from bar 4 on
        if b >= 4 and b % 2 == 1:
            mel = rng.choice([ch[0] + 24, ch[1] + 24, ch[2] + 24, ch[0] + 26 if mi else ch[0] + 28])
            place(buf, piano(int(mel), 4.0, 0.30, 0.85), t + rng.choice([0, beat, 2 * beat]))
        t += bar; b += 1
    return buf

# ---------- UPLIFTING (C major, 96 bpm) ----------
def uplift(total):
    bpm = 96; beat = 60 / bpm; bar = 4 * beat
    prog = [(48, False), (55, False), (57, True), (53, False)]  # C G Am F
    buf = np.zeros(int((total + 4) * SR)); t = 0.0; b = 0
    while t < total:
        root, mi = prog[b % 4]; ch = chord(root, mi)
        place(buf, pad([c + 12 for c in ch] + [ch[0] + 24], bar + 1.0, vel=0.09, att=0.6), t)
        for k in range(4):
            place(buf, bassn(root - 12, beat, 0.20), t + k * beat)
            if b >= 2: place(buf, kick(0.28 if k % 2 == 0 else 0.18), t + k * beat)
        arp = [ch[0] + 12, ch[1] + 12, ch[2] + 12, ch[0] + 24]
        for k in range(8):  # eighth-note arpeggio
            place(buf, piano(arp[[0, 1, 2, 3, 2, 1, 2, 3][k]], 1.6, 0.17, 0.9), t + k * beat / 2 + rng.uniform(0, 0.008))
        if b >= 4:
            mel = [ch[2] + 24, ch[1] + 24, ch[0] + 24, ch[1] + 24][b % 4]
            place(buf, piano(mel, 2.5, 0.27, 1.0), t)
            place(buf, piano(mel + (2 if b % 2 else -1), 2.0, 0.2, 1.0), t + 2 * beat)
        t += bar; b += 1
    return buf

def write(path, x):
    x = x / np.max(np.abs(x)) * 0.8
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype("<i2").tobytes())

out = sys.argv[1]
write(f"{out}/music_sad.wav", reverb(sad(146), 3.2, 0.32))
write(f"{out}/music_uplift.wav", reverb(uplift(80), 2.2, 0.22))
print("music ok")
