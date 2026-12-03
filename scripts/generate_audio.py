"""Generate chiptune BGM loops and retro SFX WAV files for Project Verdant Blade."""
from __future__ import annotations

import math
import os
import random
import struct
import wave
from typing import List, Tuple

OUT_DIR = os.path.join("public", "assets", "audio")
SR = 22050


def note_freq(midi: int) -> float:
    return 440.0 * (2.0 ** ((midi - 69) / 12.0))


def write_wav(name: str, samples: List[float]) -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, name)
    peak = max((abs(s) for s in samples), default=1.0)
    scale = 0.85 / max(1.0, peak)
    data = bytearray()
    for s in samples:
        v = max(-32767, min(32767, int(s * scale * 32767)))
        data.extend(struct.pack("<h", v))
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(bytes(data))


def osc_square(phase: float, duty: float = 0.5) -> float:
    return 1.0 if (phase % 1.0) < duty else -1.0


def osc_tri(phase: float) -> float:
    p = phase % 1.0
    return 4.0 * p - 1.0 if p < 0.5 else 3.0 - 4.0 * p


def synth_note(freq: float, dur: float, wave_type: str = "square", vol: float = 0.25, decay: float = 4.0) -> List[float]:
    n = int(SR * dur)
    out = []
    if freq <= 0:
        return [0.0] * n
    for i in range(n):
        t = i / SR
        env = min(1.0, t / 0.008) * math.exp(-decay * t / max(0.05, dur))
        ph = freq * t
        if wave_type == "square":
            v = osc_square(ph, 0.25)
        elif wave_type == "tri":
            v = osc_tri(ph)
        elif wave_type == "sine":
            v = math.sin(2.0 * math.pi * ph)
        else:
            v = osc_square(ph, 0.5) * 0.5 + osc_tri(ph) * 0.5
        out.append(v * env * vol)
    return out


def mix_into(dest: List[float], src: List[float], offset_sec: float) -> None:
    start = int(offset_sec * SR)
    for i, v in enumerate(src):
        idx = start + i
        if 0 <= idx < len(dest):
            dest[idx] += v


def make_bgm_farm() -> None:
    # Cozy pastoral 16-beat loop (120 BPM -> 0.5s/beat -> 16s loop = 32 beats)
    bpm = 112.0
    beat = 60.0 / bpm
    total_beats = 32
    buf = [0.0] * int(total_beats * beat * SR)

    melody = [
        (0, 72, 1.0), (1, 76, 0.5), (1.5, 79, 0.5), (2, 76, 1.0), (3, 74, 1.0),
        (4, 72, 1.0), (5, 74, 0.5), (5.5, 76, 0.5), (6, 74, 1.5), (7.5, 71, 0.5),
        (8, 69, 1.0), (9, 72, 0.5), (9.5, 76, 0.5), (10, 74, 1.0), (11, 72, 1.0),
        (12, 71, 1.5), (13.5, 69, 0.5), (14, 67, 2.0),
        (16, 72, 1.0), (17, 76, 0.5), (17.5, 79, 0.5), (18, 81, 1.0), (19, 79, 1.0),
        (20, 77, 1.0), (21, 76, 0.5), (21.5, 74, 0.5), (22, 76, 1.5), (23.5, 72, 0.5),
        (24, 74, 1.0), (25, 77, 0.5), (25.5, 76, 0.5), (26, 74, 1.0), (27, 71, 1.0),
        (28, 72, 3.5),
    ]
    chords = [
        (0, [48, 55, 60, 64]), (4, [43, 50, 55, 59]), (8, [45, 52, 57, 60]), (12, [43, 50, 55, 59]),
        (16, [48, 55, 60, 64]), (20, [41, 48, 53, 57]), (24, [43, 50, 55, 59]), (28, [48, 55, 60, 64]),
    ]
    for b, midi, dur in melody:
        mix_into(buf, synth_note(note_freq(midi), dur * beat, "tri", 0.22, 2.5), b * beat)
    for b, notes in chords:
        mix_into(buf, synth_note(note_freq(notes[0]), 3.8 * beat, "tri", 0.16, 1.5), b * beat)
        for step in range(4):
            arp = notes[(step % 3) + 1]
            mix_into(buf, synth_note(note_freq(arp), 0.8 * beat, "sine", 0.08, 3.0), (b + step) * beat)

    write_wav("bgm_farm.wav", buf)


def make_bgm_dungeon() -> None:
    bpm = 128.0
    beat = 60.0 / bpm
    total_beats = 32
    buf = [0.0] * int(total_beats * beat * SR)
    # A minor mysterious pulsing bass + lead
    bass_seq = [45, 45, 52, 45, 43, 43, 50, 43, 41, 41, 48, 41, 40, 40, 47, 40] * 2
    for i, m in enumerate(bass_seq):
        mix_into(buf, synth_note(note_freq(m), beat * 0.85, "square", 0.14, 4.5), i * beat)
    lead = [
        (0, 69, 1.5), (1.5, 72, 0.5), (2, 76, 1.0), (3, 75, 1.0),
        (4, 72, 1.5), (5.5, 71, 0.5), (6, 69, 1.5), (8, 65, 1.5),
        (9.5, 69, 0.5), (10, 72, 1.0), (11, 71, 1.0), (12, 68, 2.0),
        (16, 76, 1.0), (17, 79, 0.5), (17.5, 77, 0.5), (18, 76, 1.0), (19, 72, 1.0),
        (20, 74, 1.5), (21.5, 72, 0.5), (22, 71, 1.5), (24, 69, 1.0),
        (25, 72, 1.0), (26, 71, 1.0), (27, 68, 1.0), (28, 69, 3.0),
    ]
    for b, m, dur in lead:
        mix_into(buf, synth_note(note_freq(m), dur * beat, "blend", 0.18, 2.8), b * beat)
    write_wav("bgm_dungeon.wav", buf)


def make_bgm_inn() -> None:
    """Cozy 3/4 Verdant Inn Tavern Waltz in F Major (16 bars = 48 beats @ 126 BPM)."""
    bpm = 126.0
    beat = 60.0 / bpm
    total_beats = 48
    buf = [0.0] * int(total_beats * beat * SR)
    rng = random.Random(99)

    def flute_note(midi: int, dur_sec: float, vol: float = 0.22) -> List[float]:
        freq = note_freq(midi)
        n = int(SR * dur_sec)
        out = []
        for i in range(n):
            t = i / SR
            attack = min(1.0, t / 0.035)
            release = min(1.0, max(0.0, (dur_sec - t) / 0.045))
            vib = 1.0 + 0.0025 * math.sin(2.0 * math.pi * 5.2 * t)
            ph = freq * vib * t
            tone = 0.72 * math.sin(2.0 * math.pi * ph) + 0.22 * osc_tri(ph) + 0.06 * math.sin(4.0 * math.pi * ph)
            out.append(tone * attack * release * vol)
        return out

    # 16 bars of F Major / D minor cozy waltz chords: (bar_idx, bass_midi, [chord_midis])
    bars = [
        (0, 41, [57, 60, 65]),   # F
        (1, 38, [57, 62, 65]),   # Dm
        (2, 46, [58, 62, 65]),   # Bb
        (3, 48, [55, 58, 64]),   # C7
        (4, 41, [57, 60, 65]),   # F
        (5, 45, [55, 60, 64]),   # Am7
        (6, 43, [58, 62, 67]),   # Gm
        (7, 48, [55, 60, 64]),   # C
        (8, 46, [58, 62, 65]),   # Bb
        (9, 45, [57, 60, 65]),   # F/A
        (10, 43, [58, 62, 65]),  # Gm7
        (11, 48, [55, 58, 64]),  # C7
        (12, 38, [57, 62, 65]),  # Dm
        (13, 43, [58, 62, 67]),  # Gm
        (14, 48, [55, 58, 64]),  # C7
        (15, 41, [57, 60, 65]),  # F -> home
    ]

    for bar, bass_m, triad in bars:
        b0 = bar * 3
        # Warm plucked acoustic bass on beat 1
        mix_into(buf, synth_note(note_freq(bass_m), beat * 1.15, "tri", 0.20, 2.2), b0 * beat)
        # Soft lute chord strums on beats 2 & 3 ("oom-pah-pah")
        for sub in (1, 2):
            for idx, cm in enumerate(triad):
                mix_into(buf, synth_note(note_freq(cm), beat * 0.55, "sine", 0.065, 3.8), (b0 + sub + idx * 0.03) * beat)
            # Subtle brushed tavern tambourine tap
            n_tap = int(SR * 0.025)
            tap = [(rng.random() * 2 - 1) * 0.035 * math.exp(-j / (SR * 0.008)) for j in range(n_tap)]
            mix_into(buf, tap, (b0 + sub) * beat)

    # Charming lilting Inn melody (beat_pos, midi, dur_beats)
    melody = [
        # Bars 0-3
        (0.0, 69, 1.5), (1.5, 72, 0.5), (2.0, 74, 1.0),
        (3.0, 72, 2.0), (5.0, 69, 1.0),
        (6.0, 70, 1.5), (7.5, 69, 0.5), (8.0, 67, 1.0),
        (9.0, 67, 2.5), (11.5, 65, 0.5),
        # Bars 4-7
        (12.0, 69, 1.0), (13.0, 72, 1.0), (14.0, 77, 1.0),
        (15.0, 76, 1.5), (16.5, 74, 0.5), (17.0, 72, 1.0),
        (18.0, 74, 1.5), (19.5, 72, 0.5), (20.0, 70, 1.0),
        (21.0, 72, 2.5), (23.5, 74, 0.5),
        # Bars 8-11
        (24.0, 74, 1.5), (25.5, 77, 0.5), (26.0, 74, 1.0),
        (27.0, 72, 2.0), (29.0, 69, 1.0),
        (30.0, 70, 1.0), (31.0, 72, 1.0), (32.0, 74, 1.0),
        (33.0, 72, 2.0), (35.0, 67, 1.0),
        # Bars 12-15
        (36.0, 69, 1.5), (37.5, 72, 0.5), (38.0, 74, 1.0),
        (39.0, 70, 1.5), (40.5, 69, 0.5), (41.0, 67, 1.0),
        (42.0, 67, 1.0), (43.0, 69, 1.0), (44.0, 70, 1.0),
        (45.0, 69, 2.5),
    ]
    for b, m, dur in melody:
        mix_into(buf, flute_note(m, dur * beat, 0.23), b * beat)

    # Gentle loop-boundary smoothing so playback repeats seamlessly
    fade_len = min(440, len(buf) // 10)
    for i in range(fade_len):
        w = 0.5 * (1.0 - math.cos(math.pi * i / fade_len))
        buf[i] *= w
        buf[len(buf) - 1 - i] *= w

    write_wav("bgm_inn.wav", buf)


def make_bgm_boss() -> None:
    bpm = 152.0
    beat = 60.0 / bpm
    total_beats = 32
    buf = [0.0] * int(total_beats * beat * SR)
    rng = random.Random(42)

    for i in range(total_beats * 2):
        m = 38 if (i // 8) % 2 == 0 else (41 if (i // 8) % 4 == 1 else 40)
        if i % 2 == 1:
            m += 12
        mix_into(buf, synth_note(note_freq(m), beat * 0.45, "square", 0.16, 5.0), i * 0.5 * beat)
        if i % 2 == 0:
            # kick/hat percussive pulse
            n = int(SR * 0.04)
            perc = [((rng.random() * 2 - 1) * 0.09 * math.exp(-j / (SR * 0.012))) for j in range(n)]
            mix_into(buf, perc, i * 0.5 * beat)

    lead = [
        (0, 74, 0.5), (0.5, 77, 0.5), (1, 81, 1.0), (2, 79, 0.5), (2.5, 77, 0.5), (3, 76, 1.0),
        (4, 74, 0.5), (4.5, 76, 0.5), (5, 77, 1.0), (6, 72, 1.0), (7, 74, 1.0),
        (8, 77, 0.5), (8.5, 81, 0.5), (9, 86, 1.0), (10, 84, 0.5), (10.5, 81, 0.5), (11, 79, 1.0),
        (12, 81, 1.5), (13.5, 79, 0.5), (14, 76, 2.0),
    ]
    for rep in (0, 16):
        for b, m, dur in lead:
            mix_into(buf, synth_note(note_freq(m), dur * beat, "square", 0.18, 3.0), (rep + b) * beat)

    write_wav("bgm_boss.wav", buf)


def make_bgm_wilds() -> None:
    """Adventurous Forest & Highland Exploration theme (D Dorian folk-chiptune loop, 122 BPM)."""
    bpm = 122.0
    beat = 60.0 / bpm
    total_beats = 32
    buf = [0.0] * int(total_beats * beat * SR)

    # Rhythmic woodland bass pulse (D2 -> F2 -> C2 -> G2 -> A2)
    bass_bars = [
        (0, 38), (1.5, 45), (2, 38), (3, 45),
        (4, 41), (5.5, 48), (6, 41), (7, 45),
        (8, 36), (9.5, 43), (10, 36), (11, 43),
        (12, 43), (13.5, 50), (14, 45), (15, 40),
        (16, 38), (17.5, 45), (18, 38), (19, 45),
        (20, 41), (21.5, 48), (22, 41), (23, 48),
        (24, 43), (25.5, 50), (26, 45), (27, 48),
        (28, 38), (29.5, 45), (30, 43), (31, 45),
    ]
    for b, m in bass_bars:
        mix_into(buf, synth_note(note_freq(m), beat * 0.9, "tri", 0.18, 3.0), b * beat)

    # Crisp pan-flute lead melody
    melody = [
        (0.0, 74, 1.0), (1.0, 77, 0.5), (1.5, 79, 0.5), (2.0, 81, 1.5), (3.5, 79, 0.5),
        (4.0, 77, 1.0), (5.0, 74, 0.5), (5.5, 72, 0.5), (6.0, 74, 2.0),
        (8.0, 76, 1.0), (9.0, 77, 0.5), (9.5, 79, 0.5), (10.0, 76, 1.0), (11.0, 72, 1.0),
        (12.0, 74, 1.5), (13.5, 72, 0.5), (14.0, 69, 2.0),
        (16.0, 74, 1.0), (17.0, 77, 0.5), (17.5, 81, 0.5), (18.0, 84, 1.5), (19.5, 81, 0.5),
        (20.0, 79, 1.0), (21.0, 77, 0.5), (21.5, 76, 0.5), (22.0, 77, 2.0),
        (24.0, 79, 1.0), (25.0, 81, 0.5), (25.5, 79, 0.5), (26.0, 77, 1.0), (27.0, 76, 1.0),
        (28.0, 74, 3.5),
    ]
    for b, m, dur in melody:
        mix_into(buf, synth_note(note_freq(m), dur * beat, "sine", 0.22, 1.8), b * beat)
        mix_into(buf, synth_note(note_freq(m), dur * beat * 0.7, "tri", 0.08, 2.8), b * beat)

    fade_len = min(400, len(buf) // 10)
    for i in range(fade_len):
        w = 0.5 * (1.0 - math.cos(math.pi * i / fade_len))
        buf[i] *= w
        buf[len(buf) - 1 - i] *= w
    write_wav("bgm_wilds.wav", buf)


def make_sfx() -> None:
    rng = random.Random(7)

    # Hoe: low thud + crunch
    n = int(SR * 0.14)
    hoe = [math.sin(2 * math.pi * (160 - 700 * (i / SR)) * (i / SR)) * math.exp(-22 * i / SR) * 0.45 +
           (rng.random() * 2 - 1) * 0.2 * math.exp(-30 * i / SR) for i in range(n)]
    write_wav("sfx_hoe.wav", hoe)

    # Water: gentle splash
    n = int(SR * 0.22)
    water = [((rng.random() * 2 - 1) * 0.22 + math.sin(2 * math.pi * (500 + 800 * (i / SR)) * (i / SR)) * 0.15)
             * math.exp(-12 * i / SR) for i in range(n)]
    write_wav("sfx_water.wav", water)

    # Harvest: upbeat chime
    buf = [0.0] * int(SR * 0.32)
    for k, m in enumerate([72, 76, 84]):
        mix_into(buf, synth_note(note_freq(m), 0.12, "tri", 0.3, 4.0), k * 0.06)
    write_wav("sfx_harvest.wav", buf)

    # Slash: crisp swoosh
    n = int(SR * 0.12)
    slash = [((rng.random() * 2 - 1) * 0.25 + osc_square((800 - 4000 * (i / SR)) * (i / SR)) * 0.18)
             * math.exp(-25 * i / SR) for i in range(n)]
    write_wav("sfx_slash.wav", slash)

    # Hit: punchy impact
    n = int(SR * 0.14)
    hit = [((rng.random() * 2 - 1) * 0.35 + math.sin(2 * math.pi * (140 - 400 * (i / SR)) * (i / SR)) * 0.4)
           * math.exp(-24 * i / SR) for i in range(n)]
    write_wav("sfx_hit.wav", hit)

    # Magic: sparkling arpeggio whoosh
    buf = [0.0] * int(SR * 0.35)
    for k, m in enumerate([79, 83, 86, 91]):
        mix_into(buf, synth_note(note_freq(m), 0.15, "sine", 0.25, 3.5), k * 0.04)
    write_wav("sfx_magic.wav", buf)

    # Heal: warm ascending chord
    buf = [0.0] * int(SR * 0.45)
    for k, m in enumerate([64, 68, 71, 76]):
        mix_into(buf, synth_note(note_freq(m), 0.25, "sine", 0.24, 2.5), k * 0.06)
    write_wav("sfx_heal.wav", buf)

    # Dash: quick burst
    n = int(SR * 0.10)
    dash = [((rng.random() * 2 - 1) * 0.28) * math.exp(-28 * i / SR) for i in range(n)]
    write_wav("sfx_dash.wav", dash)

    # Forge: metallic anvil clang
    n = int(SR * 0.35)
    forge = [(math.sin(2 * math.pi * 880 * (i / SR)) * 0.3 +
              math.sin(2 * math.pi * 1318 * (i / SR)) * 0.22 +
              math.sin(2 * math.pi * 2110 * (i / SR)) * 0.15) * math.exp(-9 * i / SR) for i in range(n)]
    write_wav("sfx_forge.wav", forge)

    # Coin: B5 -> E6
    buf = [0.0] * int(SR * 0.28)
    mix_into(buf, synth_note(note_freq(83), 0.09, "square", 0.22, 5.0), 0.0)
    mix_into(buf, synth_note(note_freq(88), 0.20, "square", 0.24, 3.5), 0.07)
    write_wav("sfx_coin.wav", buf)

    # Level up: fanfare
    buf = [0.0] * int(SR * 0.65)
    for k, (m, d) in enumerate([(72, 0.10), (76, 0.10), (79, 0.10), (84, 0.35)]):
        mix_into(buf, synth_note(note_freq(m), d, "square", 0.22, 2.5), k * 0.09)
    write_wav("sfx_levelup.wav", buf)

    # Alert: low warning beep
    buf = [0.0] * int(SR * 0.22)
    mix_into(buf, synth_note(note_freq(54), 0.14, "square", 0.22, 4.0), 0.0)
    write_wav("sfx_alert.wav", buf)

    # Cast: crisp fishing rod whoosh
    n = int(SR * 0.18)
    cast = [(osc_tri((650 - 3000 * (i / SR)) * (i / SR)) * 0.24 + (rng.random() * 2 - 1) * 0.12)
            * math.exp(-16 * i / SR) for i in range(n)]
    write_wav("sfx_cast.wav", cast)

    # Splash: cheerful water plop + bubble chime
    buf = [0.0] * int(SR * 0.28)
    mix_into(buf, synth_note(note_freq(72), 0.08, "sine", 0.28, 6.0), 0.0)
    mix_into(buf, synth_note(note_freq(84), 0.14, "sine", 0.26, 4.0), 0.05)
    write_wav("sfx_splash.wav", buf)


def main() -> None:
    make_bgm_farm()
    make_bgm_inn()
    make_bgm_wilds()
    make_bgm_dungeon()
    make_bgm_boss()
    make_sfx()
    print(f"Generated chiptune BGM & SFX in {OUT_DIR}")


if __name__ == "__main__":
    main()
