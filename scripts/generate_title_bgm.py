"""Generate a magical yet calming seamless-loop Title Screen BGM for Project Verdant Blade.

Style: gentle fantasy lullaby (D major / Lydian colour), 72 BPM, 16 bars.
Instruments (pure-Python synthesis, no external deps):
  - Warm detuned string/choir pad with slow swells
  - Celesta / music-box lead melody
  - Soft plucked harp arpeggios panned left-right
  - Deep round sine bass
  - Twinkling high "fairy" chimes
  - Stereo Schroeder/Freeverb-style hall reverb, tail wrapped for a seamless loop

Output: public/assets/audio/bgm_title.wav (stereo, 22050 Hz, 16-bit)
"""
from __future__ import annotations

import math
import os
import random
import struct
import wave
from typing import List, Tuple

OUT_PATH = os.path.join("public", "assets", "audio", "bgm_title.wav")
SR = 22050
BPM = 72.0
BEAT = 60.0 / BPM
BARS = 16
BEATS_PER_BAR = 4
LOOP_SEC = BARS * BEATS_PER_BAR * BEAT
TAIL_SEC = 5.0

TABLE_N = 4096
SINE = [math.sin(2.0 * math.pi * i / TABLE_N) for i in range(TABLE_N)]


def mfreq(midi: float) -> float:
    return 440.0 * (2.0 ** ((midi - 69.0) / 12.0))


class Stereo:
    def __init__(self, seconds: float) -> None:
        n = int(seconds * SR)
        self.l = [0.0] * n
        self.r = [0.0] * n
        self.n = n


def pan_gains(pan: float) -> Tuple[float, float]:
    """pan -1 (left) .. +1 (right), equal-power."""
    a = (pan + 1.0) * 0.25 * math.pi
    return math.cos(a), math.sin(a)


def add_voice(
    buf: Stereo,
    start_sec: float,
    dur_sec: float,
    freq: float,
    partials: List[Tuple[float, float, float]],
    attack: float,
    release: float,
    vol: float,
    pan: float,
    vibrato: float = 0.0,
    tremolo: float = 0.0,
) -> None:
    """Additive synth voice. partials = [(ratio, amp, decay_per_sec)]."""
    gl, gr = pan_gains(pan)
    i0 = int(start_sec * SR)
    total = int((dur_sec + release) * SR)
    incs = [freq * ratio * TABLE_N / SR for ratio, _, _ in partials]
    phases = [random.random() * TABLE_N for _ in partials]
    decays = [math.exp(-dec / SR) for _, _, dec in partials]
    amps = [amp for _, amp, _ in partials]
    sustain_n = int(dur_sec * SR)
    att_n = max(1, int(attack * SR))
    rel_n = max(1, int(release * SR))
    vib_inc = 5.2 * TABLE_N / SR
    vib_ph = 0.0
    trem_inc = 0.35 * TABLE_N / SR
    trem_ph = random.random() * TABLE_N
    L, R, N = buf.l, buf.r, buf.n
    for k in range(total):
        idx = i0 + k
        if idx >= N:
            break
        if k < att_n:
            env = k / att_n
            env = env * env * (3.0 - 2.0 * env)
        elif k < sustain_n:
            env = 1.0
        else:
            t = (k - sustain_n) / rel_n
            env = max(0.0, 1.0 - t)
            env *= env
        vmod = 1.0
        if vibrato:
            vmod = 1.0 + vibrato * SINE[int(vib_ph) & (TABLE_N - 1)]
            vib_ph += vib_inc
        s = 0.0
        for p in range(len(incs)):
            s += SINE[int(phases[p]) & (TABLE_N - 1)] * amps[p]
            phases[p] += incs[p] * vmod
            amps[p] *= decays[p]
        if tremolo:
            s *= 1.0 - tremolo * (0.5 + 0.5 * SINE[int(trem_ph) & (TABLE_N - 1)])
            trem_ph += trem_inc
        v = s * env * vol
        L[idx] += v * gl
        R[idx] += v * gr


# ---------------- Instruments ----------------

def celesta(buf: Stereo, t: float, dur: float, midi: int, vol: float = 0.20, pan: float = 0.05) -> None:
    f = mfreq(midi)
    add_voice(
        buf, t, dur * 0.9, f,
        [(1.0, 1.0, 1.6), (2.0, 0.32, 4.5), (3.0, 0.08, 7.0), (4.01, 0.10, 9.0), (0.5, 0.06, 1.2)],
        attack=0.006, release=1.6, vol=vol, pan=pan, vibrato=0.0012,
    )


def harp(buf: Stereo, t: float, midi: int, vol: float = 0.11, pan: float = 0.0) -> None:
    f = mfreq(midi)
    add_voice(
        buf, t, 0.05, f,
        [(1.0, 1.0, 2.4), (2.0, 0.45, 5.0), (3.0, 0.18, 8.0), (4.0, 0.06, 12.0)],
        attack=0.004, release=2.2, vol=vol, pan=pan,
    )


def pad(buf: Stereo, t: float, dur: float, midis: List[int], vol: float = 0.050) -> None:
    for j, m in enumerate(midis):
        f = mfreq(m)
        spread = -0.75 + 1.5 * (j / max(1, len(midis) - 1))
        for det, side in ((-0.0035, -1.0), (0.0035, 1.0)):
            add_voice(
                buf, t, dur, f * (1.0 + det),
                [(1.0, 1.0, 0.0), (2.0, 0.22, 0.0), (3.0, 0.06, 0.0)],
                attack=1.4, release=1.8, vol=vol,
                pan=max(-0.95, min(0.95, spread * 0.8 + side * 0.25)),
                vibrato=0.0008, tremolo=0.18,
            )


def bass(buf: Stereo, t: float, dur: float, midi: int, vol: float = 0.17) -> None:
    f = mfreq(midi)
    add_voice(
        buf, t, dur, f,
        [(1.0, 1.0, 0.25), (2.0, 0.18, 0.8)],
        attack=0.25, release=1.4, vol=vol, pan=0.0,
    )


def chime(buf: Stereo, t: float, midi: int, vol: float, pan: float) -> None:
    f = mfreq(midi)
    add_voice(
        buf, t, 0.03, f,
        [(1.0, 1.0, 2.2), (2.76, 0.35, 6.0), (5.40, 0.15, 10.0)],
        attack=0.003, release=2.6, vol=vol, pan=pan,
    )


# ---------------- Composition ----------------

# (bass midi, pad voicing, arp pool)
CHORDS: List[Tuple[int, List[int], List[int]]] = [
    (38, [50, 54, 57, 61, 64], [62, 66, 69, 73, 76]),        # 1  Dmaj9
    (35, [47, 50, 54, 57, 61], [59, 62, 66, 69, 73]),        # 2  Bm9
    (43, [55, 59, 62, 66, 69], [67, 71, 73, 78, 81]),        # 3  Gmaj7(#11)
    (45, [57, 62, 64, 69], [64, 69, 71, 74, 76]),            # 4  Asus4
    (38, [50, 54, 57, 61, 64], [62, 66, 69, 73, 76]),        # 5  Dmaj9
    (42, [54, 57, 61, 64], [61, 66, 69, 73, 76]),            # 6  F#m7
    (43, [55, 59, 62, 66], [62, 67, 71, 74, 78]),            # 7  Gmaj7
    (45, [57, 61, 64, 69], [64, 69, 73, 76, 81]),            # 8  A
    (35, [47, 50, 54, 57, 61], [59, 62, 66, 69, 73]),        # 9  Bm9
    (43, [55, 59, 62, 66, 69], [62, 67, 71, 74, 79]),        # 10 Gmaj9
    (42, [54, 57, 62, 61], [61, 66, 69, 74, 78]),            # 11 Dmaj7/F#
    (40, [52, 55, 59, 62, 66], [59, 64, 67, 71, 74]),        # 12 Em9
    (43, [55, 59, 62, 66, 69], [67, 71, 73, 78, 81]),        # 13 Gmaj7(#11)
    (45, [57, 62, 64, 66, 69], [64, 69, 71, 76, 78]),        # 14 A6sus
    (38, [50, 54, 57, 61, 64], [62, 66, 69, 73, 76]),        # 15 Dmaj9
    (45, [57, 62, 64, 69], [64, 69, 71, 74, 76]),            # 16 Asus4 -> loops to D
]

# bar -> [(beat_in_bar, midi, beats)]
MELODY = {
    3: [(0, 78, 1.5), (1.5, 76, 0.5), (2, 74, 1.0), (3, 76, 1.0)],
    4: [(0, 76, 2.0), (2, 69, 2.0)],
    5: [(0, 78, 1.0), (1, 81, 1.0), (2, 85, 1.5), (3.5, 83, 0.5)],
    6: [(0, 81, 2.0), (2, 78, 1.0), (3, 76, 1.0)],
    7: [(0, 74, 1.5), (1.5, 76, 0.5), (2, 78, 1.0), (3, 79, 1.0)],
    8: [(0, 76, 3.0), (3, 73, 1.0)],
    9: [(0, 74, 1.5), (1.5, 78, 0.5), (2, 81, 2.0)],
    10: [(0, 83, 1.5), (1.5, 81, 0.5), (2, 79, 1.0), (3, 78, 1.0)],
    11: [(0, 78, 2.0), (2, 76, 1.0), (3, 74, 1.0)],
    12: [(0, 76, 1.5), (1.5, 74, 0.5), (2, 71, 2.0)],
    13: [(0, 78, 1.0), (1, 81, 1.0), (2, 85, 1.0), (3, 86, 1.0)],
    14: [(0, 88, 3.0), (3, 85, 1.0)],
    15: [(0, 86, 2.0), (2, 81, 2.0)],
    16: [(0, 78, 2.0), (2, 76, 2.0)],
}

ARP_SHAPE = [0, 1, 2, 3, 4, 3, 2, 1]


def compose(buf: Stereo) -> None:
    rnd = random.Random(7)
    bar_sec = BEATS_PER_BAR * BEAT
    for b, (bm, voicing, pool) in enumerate(CHORDS):
        t0 = b * bar_sec
        bass(buf, t0, bar_sec * 0.95, bm)
        pad(buf, t0, bar_sec, voicing)
        # Harp 8th-note arpeggio, gently panned L <-> R
        for step, ix in enumerate(ARP_SHAPE):
            m = pool[ix % len(pool)]
            pan = -0.55 + 1.1 * (step / 7.0)
            vel = 0.10 if step % 2 == 0 else 0.075
            harp(buf, t0 + step * BEAT * 0.5, m, vel, pan)
        # Fairy chimes sprinkled across the stereo field
        if b % 2 == 1 or b >= 12:
            for _ in range(2 if b >= 12 else 1):
                beat_pos = rnd.choice([0.5, 1.5, 2.5, 3.5, 3.0, 1.0])
                note = rnd.choice([86, 88, 90, 93, 95, 98])
                chime(buf, t0 + beat_pos * BEAT, note, 0.045, rnd.uniform(-0.9, 0.9))
        # Celesta melody (doubled an octave below very softly in the climax)
        for beat_in_bar, m, beats in MELODY.get(b + 1, []):
            st = t0 + beat_in_bar * BEAT
            celesta(buf, st, beats * BEAT, m)
            if 13 <= b + 1 <= 15:
                celesta(buf, st, beats * BEAT, m - 12, vol=0.07, pan=-0.2)


# ---------------- Reverb ----------------

def comb(src: List[float], delay: int, fb: float, damp: float) -> List[float]:
    n = len(src)
    out = [0.0] * n
    line = [0.0] * delay
    pos = 0
    store = 0.0
    for i in range(n):
        y = line[pos]
        store = y * (1.0 - damp) + store * damp
        line[pos] = src[i] + store * fb
        out[i] = y
        pos += 1
        if pos == delay:
            pos = 0
    return out


def allpass(src: List[float], delay: int, g: float = 0.5) -> List[float]:
    n = len(src)
    out = [0.0] * n
    line = [0.0] * delay
    pos = 0
    for i in range(n):
        b = line[pos]
        x = src[i]
        y = b - x
        line[pos] = x + b * g
        out[i] = y
        pos += 1
        if pos == delay:
            pos = 0
    return out


def reverb(ch: List[float], offset: int) -> List[float]:
    scale = SR / 44100.0
    combs = [1557, 1617, 1491, 1422]
    aps = [556, 441]
    acc = [0.0] * len(ch)
    for d in combs:
        c = comb(ch, int((d + offset) * scale), 0.86, 0.32)
        for i, v in enumerate(c):
            acc[i] += v
    for d in aps:
        acc = allpass(acc, int((d + offset) * scale))
    return [v * 0.25 for v in acc]


def main() -> None:
    random.seed(11)
    buf = Stereo(LOOP_SEC + TAIL_SEC)
    print(f"Composing {LOOP_SEC:.1f}s loop ...")
    compose(buf)

    print("Applying stereo hall reverb ...")
    wet_l = reverb(buf.l, 0)
    wet_r = reverb(buf.r, 23)
    dry, wet = 0.78, 0.42
    L = [buf.l[i] * dry + wet_l[i] * wet for i in range(buf.n)]
    R = [buf.r[i] * dry + wet_r[i] * wet for i in range(buf.n)]

    # Wrap tail onto the beginning so the loop point is perfectly seamless
    loop_n = int(LOOP_SEC * SR)
    for i in range(loop_n, buf.n):
        L[i - loop_n] += L[i]
        R[i - loop_n] += R[i]
    L = L[:loop_n]
    R = R[:loop_n]

    peak = max(max(abs(v) for v in L), max(abs(v) for v in R), 1e-6)
    gain = 0.82 / peak
    data = bytearray()
    for i in range(loop_n):
        l = max(-32767, min(32767, int(L[i] * gain * 32767)))
        r = max(-32767, min(32767, int(R[i] * gain * 32767)))
        data += struct.pack("<hh", l, r)

    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with wave.open(OUT_PATH, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(bytes(data))
    print(f"Wrote {OUT_PATH} ({LOOP_SEC:.1f}s, stereo {SR} Hz)")


if __name__ == "__main__":
    main()
