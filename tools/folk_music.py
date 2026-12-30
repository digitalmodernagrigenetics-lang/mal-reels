#!/usr/bin/env python3
"""Original royalty-free Indian-folk-style instrumental (dholak groove + santoor-like plucks + drone + flute).
Usage: python3 tools/folk_music.py <seconds> <out.wav>
"""
import sys, wave
import numpy as np
from scipy.signal import lfilter

SR = 44100
rng = np.random.default_rng(7)

def ks(freq, dur, bright=0.5, decay=0.996):
    """Karplus-Strong plucked string."""
    n = int(dur * SR); L = max(2, int(SR / freq))
    x = np.zeros(n); burst = rng.uniform(-1, 1, L)
    burst = lfilter([bright, 1 - bright], [1], burst)  # soften
    x[:L] = burst
    a = np.zeros(L + 2); a[0] = 1; a[L] = -decay * 0.5; a[L + 1] = -decay * 0.5
    return lfilter([1], a, x)

def env(n, a=0.005, r=0.05):
    e = np.ones(n); ai = int(a * SR); ri = int(r * SR)
    if ai: e[:ai] = np.linspace(0, 1, ai)
    if ri: e[-ri:] *= np.linspace(1, 0, ri)
    return e

def drum_low(dur=0.35, f0=110, f1=60):
    n = int(dur * SR); t = np.arange(n) / SR
    f = f1 + (f0 - f1) * np.exp(-t * 18)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t * 9)

def drum_high(dur=0.18, f=620):
    n = int(dur * SR); t = np.arange(n) / SR
    tone = np.sin(2 * np.pi * f * t) * np.exp(-t * 30)
    noise = lfilter([1, -0.95], [1], rng.uniform(-1, 1, n)) * np.exp(-t * 45) * 0.35
    return tone + noise

def flute(freq, dur):
    n = int(dur * SR); t = np.arange(n) / SR
    vib = 1 + 0.006 * np.sin(2 * np.pi * 5.2 * t) * np.minimum(1, t / 0.3)
    ph = 2 * np.pi * np.cumsum(freq * vib) / SR
    s = np.sin(ph) + 0.25 * np.sin(2 * ph) + 0.08 * np.sin(3 * ph)
    breath = lfilter([1], [1, -0.98], rng.uniform(-1, 1, n)) * 0.004
    return (s + breath) * env(n, 0.08, 0.15)

def make(total, path):
    bpm = 104; beat = 60 / bpm; bar = 4 * beat
    N = int(total * SR) + SR * 2
    mix = {k: np.zeros(N) for k in ('drum', 'pluck', 'drone', 'flute', 'bass')}
    def put(track, sig, t0, g=1.0):
        i = int(t0 * SR); j = min(N, i + len(sig))
        if i < N: mix[track][i:j] += g * sig[:j - i]
    C = 261.63
    deg = {'S': 1, 'R': 9 / 8, 'G': 5 / 4, 'M': 4 / 3, 'P': 3 / 2, 'D': 5 / 3, 'N': 15 / 8}
    def note(s, octv=0):
        return C * deg[s] * (2 ** octv)
    # 4-bar phrases (8 eighths per bar), '-' = rest
    phrA = ['G', 'P', 'D', 'P', 'G', 'R', 'S', '-', 'G', 'P', 'D', 'S+', 'D', 'P', 'G', '-',
            'P', 'D', 'S+', 'D', 'P', 'G', 'R', 'G', 'P', 'G', 'R', 'S', 'R', 'G', 'S', '-']
    phrB = ['S+', '-', 'D', 'P', 'D', 'S+', 'R+', 'S+', 'D', 'P', 'G', 'P', 'D', '-', 'P', '-',
            'G', 'P', 'D', 'P', 'G', 'R', 'G', 'P', 'G', 'R', 'S', 'R', 'S', '-', '-', '-']
    chords = ['S', 'M', 'P', 'S']  # roots per bar of a phrase
    nbars = int(total / bar) + 1
    # flute long-note melody for B sections
    flA = [('G', 2), ('P', 2), ('D', 3), ('P', 1), ('G', 2), ('R', 2), ('S', 4)]
    for b in range(nbars):
        t0 = b * bar
        section = (b // 8) % 4  # 0 intro-ish, 1 groove A, 2 groove B, 3 break
        intro = b < 4
        # drone (tanpura-like): S and P, soft plucks every 2 beats
        for k, s in enumerate(['P', 'S+', 'S+', 'S']):
            f = note(s[0], (1 if '+' in s else 0) - 1)
            put('drone', ks(f, 2.5, 0.3, 0.999), t0 + k * beat, 0.35)
        # bass on chord root
        r = chords[b % 4]
        put('bass', ks(note(r, -2), 1.2, 0.2, 0.997), t0, 0.9)
        put('bass', ks(note(r, -2), 1.0, 0.2, 0.997), t0 + 2.5 * beat, 0.6)
        # dholak (kaherwa-ish), not in first 2 bars and lighter in break
        if b >= 2:
            g = 0.5 if section == 3 else 1.0
            pat = [('L', 1.0), ('H', 0.5), ('H', 0.7), ('L', 0.6), ('L', 0.9), ('H', 0.6), ('H', 0.8), ('H', 0.5)]
            for i, (kind, v) in enumerate(pat):
                tt = t0 + i * beat / 2
                if kind == 'L': put('drum', drum_low(), tt, v * g)
                else: put('drum', drum_high(f=620 if i % 2 else 760), tt, v * g * 0.6)
        # santoor plucks
        phr = phrA if section in (0, 1) else phrB
        if not intro and section != 3 or (section == 3 and b % 2 == 0):
            for i in range(8):
                s = phr[(b % 4) * 8 + i]
                if s == '-': continue
                f = note(s[0], 1 + (1 if '+' in s else 0))
                tt = t0 + i * beat / 2
                put('pluck', ks(f, 1.0, 0.55, 0.995), tt, 0.55)
                put('pluck', ks(f * 1.003, 0.6, 0.6, 0.993), tt + 0.012, 0.2)  # santoor double-strike shimmer
        # flute in B sections, one phrase per 4 bars
        if section == 2 and b % 4 == 0:
            tt = t0
            for s, nb in flA:
                put('flute', flute(note(s, 1), nb * beat * 0.98), tt, 0.35); tt += nb * beat
    out = (0.55 * mix['drum'] + 0.5 * mix['pluck'] + 0.35 * mix['drone'] + 0.55 * mix['flute'] + 0.45 * mix['bass'])
    out = out[:int(total * SR)]
    # simple room reverb
    rev = np.zeros_like(out)
    for d, g in [(0.029, 0.25), (0.041, 0.2), (0.067, 0.15), (0.11, 0.1)]:
        k = int(d * SR); rev[k:] += g * out[:-k]
    out = out + rev
    fi, fo = int(1.5 * SR), int(4 * SR)
    out[:fi] *= np.linspace(0, 1, fi); out[-fo:] *= np.linspace(1, 0, fo)
    out = np.tanh(out / (np.abs(out).max() + 1e-9) * 1.4) * 0.8
    pcm = (out * 32767).astype(np.int16)
    st = np.stack([pcm, pcm], 1)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(st.tobytes())

if __name__ == '__main__':
    make(float(sys.argv[1]), sys.argv[2])
