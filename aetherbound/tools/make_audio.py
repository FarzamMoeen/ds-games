#!/usr/bin/env python3
"""Generates every sound in assets/audio/ from scratch: sound effects, ambience loops and music.

Nothing is sampled or copied. Each sound is synthesised here with numpy (noise, sine and FM
oscillators, filters, envelopes), so the audio is original to Aetherbound. The music is
composed in code below as note lists.

Usage:   python3 tools/make_audio.py            (needs numpy, scipy and ffmpeg with libvorbis)
Output:  assets/audio/{sfx,ambience,music}/*.ogg  (Ogg Vorbis; WAVs are staged in a temp folder)
The random seed is fixed, so running it again gives the same files.
"""
import os
import shutil
import subprocess
import tempfile
import wave

import numpy as np
from scipy.signal import butter, sosfilt

SR = 44100
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "audio")
rng = np.random.default_rng(20261207)


# --- Building blocks -----------------------------------------------------------------------

def t_axis(seconds):
    return np.arange(int(SR * seconds)) / SR


def noise(seconds):
    return rng.uniform(-1.0, 1.0, int(SR * seconds))


def brown(seconds):
    x = np.cumsum(rng.uniform(-1.0, 1.0, int(SR * seconds)))
    x -= np.linspace(x[0], x[-1], len(x))          # remove drift so loops meet
    return x / (np.max(np.abs(x)) + 1e-9)


def filt(x, kind, freq, order=2):
    if kind == "band":
        sos = butter(order, [freq[0] / (SR / 2), freq[1] / (SR / 2)], btype="band", output="sos")
    else:
        sos = butter(order, freq / (SR / 2), btype=kind, output="sos")
    return sosfilt(sos, x)


def env(n, attack, decay_rate):
    """Fast attack, exponential decay. `attack` in seconds, decay rate in 1/s."""
    t = np.arange(n) / SR
    a = np.clip(t / max(attack, 1e-4), 0.0, 1.0)
    return a * np.exp(-t * decay_rate)


def adsr(n, a, d, s, r):
    t = np.arange(n) / SR
    total = n / SR
    out = np.ones(n) * s
    out[t < a] = t[t < a] / max(a, 1e-4)
    m = (t >= a) & (t < a + d)
    out[m] = 1.0 - (1.0 - s) * (t[m] - a) / max(d, 1e-4)
    m = t > total - r
    out[m] *= np.clip((total - t[m]) / max(r, 1e-4), 0.0, 1.0)
    return out


def sine(freq, seconds, phase=0.0):
    t = t_axis(seconds)
    if np.isscalar(freq):
        return np.sin(2 * np.pi * freq * t + phase)
    return np.sin(2 * np.pi * np.cumsum(freq) / SR + phase)


def glide(f0, f1, seconds):
    return np.geomspace(f0, f1, int(SR * seconds))


def bell(freq, seconds, decay=3.0, bright=1.0):
    t = t_axis(seconds)
    out = np.zeros_like(t)
    for ratio, amp, dk in [(1.0, 1.0, 1.0), (2.0, 0.5 * bright, 1.6), (2.76, 0.35 * bright, 2.2),
                           (5.4, 0.18 * bright, 3.5), (8.93, 0.08 * bright, 5.0)]:
        out += amp * np.sin(2 * np.pi * freq * ratio * t) * np.exp(-t * decay * dk)
    return out * np.clip(t / 0.003, 0, 1)


def pluck(freq, seconds, decay=4.0):
    """Karplus-Strong plucked string."""
    n = int(SR * seconds)
    period = max(2, int(SR / freq))
    buf = rng.uniform(-1, 1, period)
    out = np.zeros(n)
    damp = np.exp(-decay / freq)
    for i in range(n):
        j = i % period
        out[i] = buf[j]
        buf[j] = damp * 0.5 * (buf[j] + buf[(j + 1) % period])
    return out


def pad(freq, seconds, detune=0.004, warmth=1200):
    t = t_axis(seconds)
    out = np.zeros_like(t)
    for d in (-detune, 0.0, detune):
        f = freq * (1 + d)
        # Soft saw from a few harmonics.
        for h in range(1, 7):
            out += np.sin(2 * np.pi * f * h * t + h) / (h * 1.4)
    out = filt(out, "low", warmth)
    return out / 6.0


def norm(x, peak=0.9):
    m = np.max(np.abs(x))
    return x * (peak / m) if m > 0 else x


def fade(x, fin=0.005, fout=0.02):
    n = len(x)
    a = min(n, int(SR * fin))
    b = min(n, int(SR * fout))
    x = x.copy()
    if a:
        x[:a] *= np.linspace(0, 1, a)
    if b:
        x[-b:] *= np.linspace(1, 0, b)
    return x


def mix(*parts):
    n = max(len(p) for p in parts)
    out = np.zeros(n)
    for p in parts:
        out[: len(p)] += p
    return out


def place(buf, x, at):
    i = int(at * SR)
    if i >= len(buf):
        return
    end = min(len(buf), i + len(x))
    buf[i:end] += x[: end - i]


def place_loop(buf, x, at):
    """Add x at `at` seconds, wrapping past the end so the loop stays seamless."""
    i = int(at * SR) % len(buf)
    n = len(x)
    first = min(n, len(buf) - i)
    buf[i:i + first] += x[:first]
    rest = n - first
    while rest > 0:
        k = min(rest, len(buf))
        buf[:k] += x[first:first + k]
        first += k
        rest -= k


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


# --- Output --------------------------------------------------------------------------------

STAGE = tempfile.mkdtemp(prefix="aether_audio_", dir=os.path.expanduser("~"))
written = []


def save(folder, name, data, stereo=False, quality=4):
    """data: mono array or (left, right) tuple, float -1..1."""
    if stereo:
        left, right = data
        frames = np.stack([left, right], axis=1)
        ch = 2
    else:
        frames = data[:, None]
        ch = 1
    pcm = (np.clip(frames, -1, 1) * 32767).astype(np.int16)
    wav_path = os.path.join(STAGE, name + ".wav")
    ogg_path = os.path.join(STAGE, name + ".ogg")
    with wave.open(wav_path, "wb") as w:
        w.setnchannels(ch)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav_path, "-c:a", "libvorbis",
                    "-q:a", str(quality), ogg_path], check=True)
    dest_dir = os.path.join(ROOT, folder)
    os.makedirs(dest_dir, exist_ok=True)
    shutil.copy(ogg_path, os.path.join(dest_dir, name + ".ogg"))
    written.append(f"{folder}/{name}.ogg")


# --- Sound effects -------------------------------------------------------------------------

def sfx():
    for i in range(1, 4):       # soft grass/earth steps
        n = noise(0.12)
        x = filt(n, "low", 700 + 150 * i) * env(len(n), 0.004, 38)
        x += 0.5 * filt(noise(0.12), "band", (1500, 4000)) * env(len(n), 0.002, 70)
        save("sfx", f"step_grass_{i}", fade(norm(x, 0.55)))
    for i in range(1, 4):       # hard stone steps
        n = noise(0.1)
        x = filt(n, "band", (900 + 200 * i, 5000)) * env(len(n), 0.001, 60)
        x += 0.6 * sine(140 + 15 * i, 0.1) * env(len(n), 0.001, 45)
        save("sfx", f"step_stone_{i}", fade(norm(x, 0.55)))
    for name, dur, lo, hi in [("swing_light", 0.22, 600, 2600), ("swing_heavy", 0.38, 300, 1800)]:
        n = noise(dur)
        t = t_axis(dur)
        sweep = np.sin(np.pi * t / dur) ** 2
        x = filt(n, "band", (lo, hi)) * sweep
        x += 0.4 * filt(n, "band", (hi, hi * 2.2)) * sweep ** 3
        save("sfx", name, fade(norm(x, 0.6)))
    for i in range(1, 3):       # weapon hits on bone and armour
        thump = sine(glide(170 - 20 * i, 55, 0.25), 0.25) * env(int(SR * 0.25), 0.001, 16)
        crack = filt(noise(0.25), "band", (1800, 7000)) * env(int(SR * 0.25), 0.0005, 45)
        save("sfx", f"hit_{i}", fade(norm(thump + 0.7 * crack, 0.85)))
    crit = mix(sine(glide(220, 50, 0.4), 0.4) * env(int(SR * 0.4), 0.001, 10),
               0.9 * filt(noise(0.4), "band", (2500, 9000)) * env(int(SR * 0.4), 0.0005, 30),
               0.35 * bell(1320, 0.4, decay=6))
    save("sfx", "hit_crit", fade(norm(crit, 0.9)))
    # Metal clangs: inharmonic partials.
    for name, base, dk, extra in [("block", 520, 7.0, 0.0), ("parry", 880, 4.0, 0.6)]:
        t = t_axis(0.8)
        x = np.zeros_like(t)
        for r, a in [(1.0, 1.0), (2.37, 0.6), (3.6, 0.45), (5.1, 0.3), (6.9, 0.2)]:
            x += a * np.sin(2 * np.pi * base * r * t) * np.exp(-t * dk * (1 + r * 0.25))
        x += 0.8 * filt(noise(0.8), "high", 3000) * env(len(t), 0.0005, 60)
        if extra:
            x += extra * bell(base * 2, 0.8, decay=3.0)
        save("sfx", name, fade(norm(x, 0.8)))
    gb = mix(sine(glide(300, 80, 0.5), 0.5) * env(int(SR * 0.5), 0.001, 8),
             filt(noise(0.5), "band", (400, 3000)) * env(int(SR * 0.5), 0.001, 12))
    save("sfx", "guard_break", fade(norm(gb, 0.85)))
    n = noise(0.35)
    t = t_axis(0.35)
    dodge = filt(n, "band", (250, 1400)) * np.sin(np.pi * t / 0.35) ** 1.5
    save("sfx", "dodge", fade(norm(dodge, 0.5)))
    hurt = mix(sine(glide(140, 60, 0.3), 0.3) * env(int(SR * 0.3), 0.001, 12),
               0.5 * filt(noise(0.3), "band", (300, 1200)) * env(int(SR * 0.3), 0.002, 18))
    save("sfx", "player_hurt", fade(norm(hurt, 0.8)))
    t = t_axis(2.4)
    death = mix(sine(glide(110, 38, 2.4), 2.4) * env(len(t), 0.01, 1.4),
                0.6 * pad(110, 2.4, warmth=500) * env(len(t), 0.3, 1.2),
                0.4 * filt(brown(2.4), "low", 300) * env(len(t), 0.05, 1.5))
    save("sfx", "player_death", fade(norm(death, 0.8), fout=0.3))
    # Bones clattering apart.
    buf = np.zeros(int(SR * 0.9))
    for k in range(14):
        click = filt(noise(0.05), "band", (1200 + rng.uniform(0, 3000), 8000)) * env(int(SR * 0.05), 0.0005, 90)
        place(buf, click * rng.uniform(0.3, 1.0), rng.uniform(0, 0.5) ** 1.3)
    place(buf, 0.6 * sine(glide(120, 60, 0.3), 0.3) * env(int(SR * 0.3), 0.001, 14), 0.0)
    save("sfx", "bones", fade(norm(buf, 0.75)))
    # Level up: a rising major arpeggio of bells over a soft swell.
    buf = np.zeros(int(SR * 2.6))
    for k, m in enumerate([72, 76, 79, 84, 88]):
        place(buf, 0.6 * bell(midi(m), 1.8, decay=2.2), 0.09 * k)
    place(buf, 0.35 * pad(midi(60), 2.4, warmth=2500) * adsr(int(SR * 2.4), 0.3, 0.4, 0.6, 1.2), 0.0)
    save("sfx", "level_up", fade(norm(buf, 0.8), fout=0.4))
    buf = np.zeros(int(SR * 0.5))
    place(buf, bell(midi(81), 0.4, decay=8), 0.0)
    place(buf, bell(midi(88), 0.4, decay=8), 0.07)
    save("sfx", "pickup_item", fade(norm(buf, 0.5)))
    buf = np.zeros(int(SR * 0.6))
    for k in range(5):
        place(buf, bell(rng.uniform(2600, 4200), 0.3, decay=14, bright=0.6) * rng.uniform(0.4, 1.0), 0.04 * k + rng.uniform(0, 0.02))
    save("sfx", "pickup_gold", fade(norm(buf, 0.5)))
    buf = np.zeros(int(SR * 1.6))
    for k, m in enumerate([67, 71, 74]):
        place(buf, bell(midi(m), 1.2, decay=2.5), 0.14 * k)
    save("sfx", "quest_start", fade(norm(buf, 0.6), fout=0.3))
    buf = np.zeros(int(SR * 2.2))
    for k, m in enumerate([72, 76, 79, 84]):
        place(buf, bell(midi(m), 1.6, decay=2.0), 0.12 * k)
    place(buf, 0.4 * bell(midi(91), 1.6, decay=2.0), 0.5)
    save("sfx", "quest_done", fade(norm(buf, 0.7), fout=0.4))
    click = bell(1800, 0.06, decay=60, bright=0.3) + 0.3 * filt(noise(0.06), "high", 4000) * env(int(SR * 0.06), 0.0003, 120)
    save("sfx", "ui_click", fade(norm(click, 0.35)))
    hover = bell(2400, 0.04, decay=90, bright=0.2)
    save("sfx", "ui_hover", fade(norm(hover, 0.15)))
    t = t_axis(2.8)
    rest = np.zeros_like(t)
    for m in [62, 66, 69, 74]:
        rest += pad(midi(m), 2.8, warmth=3000)
    rest *= adsr(len(t), 0.8, 0.5, 0.7, 1.2)
    for k in range(10):
        place(rest, 0.25 * bell(midi(86 + int(rng.integers(0, 8))), 1.0, decay=4), 0.2 + k * 0.18)
    save("sfx", "waystone_rest", fade(norm(rest, 0.7), fout=0.5))
    t = t_axis(1.6)
    grind = filt(noise(1.6), "band", (90, 700)) * (0.6 + 0.4 * np.sin(2 * np.pi * 7 * t)) * adsr(len(t), 0.1, 0.2, 0.8, 0.5)
    grind += 0.7 * sine(55, 1.6) * adsr(len(t), 0.2, 0.2, 0.7, 0.4)
    place(grind, 0.8 * sine(glide(90, 40, 0.4), 0.4) * env(int(SR * 0.4), 0.001, 10), 1.25)
    save("sfx", "gate", fade(norm(grind, 0.75), fout=0.1))
    t = t_axis(0.9)
    creak = np.sin(2 * np.pi * np.cumsum(260 + 120 * np.sin(2 * np.pi * 3 * t) + 400 * np.sin(2 * np.pi * 37 * t) * 0.2) / SR)
    creak = filt(creak, "band", (300, 2200)) * adsr(len(t), 0.05, 0.1, 0.6, 0.2) * 0.5
    place(creak, 0.8 * sine(glide(140, 60, 0.25), 0.25) * env(int(SR * 0.25), 0.001, 16), 0.65)
    save("sfx", "chest_open", fade(norm(creak, 0.7)))
    lever = mix(filt(noise(0.3), "band", (500, 2500)) * env(int(SR * 0.3), 0.001, 25),
                0.8 * sine(glide(200, 90, 0.3), 0.3) * env(int(SR * 0.3), 0.001, 18))
    save("sfx", "lever", fade(norm(lever, 0.7)))
    t = t_axis(1.8)
    growl = filt(noise(1.8), "band", (80, 500)) * (0.6 + 0.4 * np.sin(2 * np.pi * 23 * t))
    growl += 0.7 * filt(np.sign(sine(glide(70, 48, 1.8), 1.8)), "low", 400)
    growl *= adsr(len(t), 0.15, 0.3, 0.8, 0.6)
    save("sfx", "boss_roar", fade(norm(growl, 0.85), fout=0.2))
    boom = mix(sine(glide(90, 30, 1.2), 1.2) * env(int(SR * 1.2), 0.001, 4),
               0.8 * filt(noise(1.2), "low", 900) * env(int(SR * 1.2), 0.001, 6),
               0.4 * filt(noise(1.2), "band", (1500, 5000)) * env(int(SR * 1.2), 0.0005, 25))
    save("sfx", "slam", fade(norm(boom, 0.9)))
    t = t_axis(0.9)
    warn = sine(glide(300, 900, 0.9), 0.9) * adsr(len(t), 0.05, 0.1, 0.6, 0.15) * 0.5
    warn += 0.3 * sine(glide(450, 1350, 0.9), 0.9) * adsr(len(t), 0.05, 0.1, 0.6, 0.15)
    save("sfx", "aoe_warn", fade(norm(warn, 0.4)))
    t = t_axis(1.0)
    rise = mix(filt(noise(1.0), "band", (200, 1500)) * adsr(len(t), 0.5, 0.2, 0.5, 0.3),
               0.6 * sine(glide(60, 120, 1.0), 1.0) * adsr(len(t), 0.4, 0.2, 0.6, 0.3))
    save("sfx", "enemy_rise", fade(norm(rise, 0.6)))
    buf = np.zeros(int(SR * 1.4))
    place(buf, bell(midi(57), 1.3, decay=2.0, bright=0.5), 0.0)
    place(buf, 0.7 * bell(midi(64), 1.2, decay=2.0, bright=0.5), 0.05)
    save("sfx", "lore", fade(norm(buf, 0.5), fout=0.3))
    land = mix(filt(noise(0.2), "low", 600) * env(int(SR * 0.2), 0.001, 22),
               0.6 * sine(glide(110, 50, 0.2), 0.2) * env(int(SR * 0.2), 0.001, 20))
    save("sfx", "land", fade(norm(land, 0.55)))
    drink = np.zeros(int(SR * 0.9))
    for k in range(4):
        place(drink, sine(glide(300 + 80 * k, 700 + 80 * k, 0.12), 0.12) * env(int(SR * 0.12), 0.01, 18), 0.18 * k)
    save("sfx", "drink", fade(norm(drink, 0.45)))
    t = t_axis(0.8)
    skill = mix(filt(noise(0.8), "band", (800, 6000)) * env(len(t), 0.02, 5),
                0.5 * bell(midi(76), 0.8, decay=3.5))
    save("sfx", "skill", fade(norm(skill, 0.65)))


# --- Ambience (seamless loops) -------------------------------------------------------------

def ambience():
    L = 24.0
    n = int(SR * L)
    t = np.arange(n) / SR
    # Wind: brown noise through a slowly breathing filter (two passes, cross-faded).
    w = brown(L)
    lo = filt(w, "low", 500)
    hi = filt(noise(L), "band", (400, 1600)) * 0.25
    gust = 0.55 + 0.45 * np.sin(2 * np.pi * t / L * 3) * np.sin(2 * np.pi * t / L * 2 + 1)
    wind = (lo + hi) * gust
    wind = loop_smooth(wind)
    save("ambience", "wind", norm(wind, 0.5), quality=3)
    # Meadow: wind plus scattered birdsong (FM chirps).
    birds = np.zeros(len(wind))           # loop_smooth shortened the beds by one second
    for k in range(26):
        at = rng.uniform(0, L - 1.0)
        f0 = rng.uniform(2200, 4200)
        chirps = int(rng.integers(2, 6))
        for c in range(chirps):
            d = rng.uniform(0.05, 0.12)
            tt = t_axis(d)
            fm = f0 * (1 + 0.25 * np.sin(2 * np.pi * rng.uniform(20, 40) * tt)) * np.linspace(1.0, rng.uniform(0.8, 1.3), len(tt))
            chirp = np.sin(2 * np.pi * np.cumsum(fm) / SR) * np.sin(np.pi * tt / d) ** 2
            place_loop(birds, chirp * rng.uniform(0.15, 0.4), at + c * rng.uniform(0.09, 0.16))
    save("ambience", "meadow", norm(0.6 * norm(wind) + norm(birds) * 0.35, 0.5), quality=3)
    # Dungeon: a low hum, distant rumble and water drips.
    hum = 0.25 * np.sin(2 * np.pi * 55 * t) + 0.15 * np.sin(2 * np.pi * 82.5 * t + 1)
    hum *= 0.7 + 0.3 * np.sin(2 * np.pi * t / L * 2)
    rumble = filt(brown(L), "low", 120) * 0.8
    drips = np.zeros(n - SR)
    for k in range(22):
        f = rng.uniform(900, 2000)
        d = 0.25
        tt = t_axis(d)
        drop = np.sin(2 * np.pi * np.cumsum(f * np.geomspace(1.0, 2.2, len(tt))) / SR) * np.exp(-tt * 28)
        place_loop(drips, drop * rng.uniform(0.2, 0.6), rng.uniform(0, L - 1.0))
    save("ambience", "dungeon", norm(loop_smooth(hum + rumble) + drips * 0.5, 0.5), quality=3)
    # Rain: dense filtered noise with a few heavier drops.
    rain = filt(noise(L), "band", (1200, 9000)) * 0.6 + filt(noise(L), "low", 800) * 0.4
    rain = loop_smooth(rain)
    save("ambience", "rain", norm(rain, 0.45), quality=3)
    # Highlands: harder, colder wind with a whistle.
    whistle = np.sin(2 * np.pi * np.cumsum(900 + 120 * np.sin(2 * np.pi * t / L * 4)) / SR) * 0.06
    whistle *= np.clip(np.sin(2 * np.pi * t / L * 2), 0, 1) ** 2
    whistle = whistle[: n - SR]
    gale = filt(brown(L), "low", 800) * (0.6 + 0.4 * np.sin(2 * np.pi * t / L * 5) ** 2)
    save("ambience", "highlands", norm(loop_smooth(gale + filt(noise(L), "band", (600, 2500)) * 0.2) + whistle, 0.5), quality=3)


def loop_smooth(x, overlap=1.0):
    """Make a noise bed loop without a click: cross-fade its tail into its head."""
    k = int(SR * overlap)
    head = x[:k].copy()
    tail = x[-k:].copy()
    ramp = np.linspace(0, 1, k)
    x = x[:-k].copy()
    x[:k] = head * ramp + tail * (1 - ramp)
    return x


# --- Music ---------------------------------------------------------------------------------

def render_track(name, bpm, bars, chords, melody, *, pad_level=0.35, pluck_level=0.0, bell_level=0.0,
                 bass_level=0.25, drums=None, arp=None, warmth=1400, quality=3):
    """chords: one list of MIDI notes per bar. melody: (beat, midi, beats, instrument)."""
    beat = 60.0 / bpm
    L = bars * 4 * beat
    n = int(SR * L)
    left = np.zeros(n)
    right = np.zeros(n)
    for b, chord in enumerate(chords * (bars // len(chords))):
        at = b * 4 * beat
        dur = 4 * beat + 0.6
        e = adsr(int(SR * dur), 0.6, 0.5, 0.75, 0.9)
        for k, m in enumerate(chord):
            p = pad(midi(m), dur, warmth=warmth) * e * pad_level
            pan = 0.5 + 0.3 * ((k % 3) - 1)
            place_loop(left, p * (1 - pan) * 2, at)
            place_loop(right, p * pan * 2, at)
        if bass_level:
            bass = sine(midi(chord[0] - 12), dur) * adsr(int(SR * dur), 0.05, 0.6, 0.6, 0.6) * bass_level
            place_loop(left, bass, at)
            place_loop(right, bass, at)
        if arp:
            notes = sorted(chord) + [chord[0] + 12]
            for s in range(arp["steps"]):
                m = notes[arp["pattern"][s % len(arp["pattern"])] % len(notes)] + arp.get("octave", 12)
                at2 = at + s * 4 * beat / arp["steps"]
                x = pluck(midi(m), 1.2, decay=arp.get("decay", 3.0)) * arp["level"]
                pan = 0.35 if s % 2 else 0.65
                place_loop(left, x * (1 - pan) * 2, at2)
                place_loop(right, x * pan * 2, at2)
    for (bt, m, beats, inst) in melody:
        at = bt * beat
        dur = beats * beat + 1.2
        if inst == "bell":
            x = bell(midi(m), dur, decay=1.6, bright=0.7) * bell_level
        else:
            x = pluck(midi(m), dur, decay=2.0) * pluck_level
        place_loop(left, x * 0.9, at + 0.006)
        place_loop(right, x * 1.1, at)
    if drums:
        for b in range(bars):
            for s, hit in enumerate(drums["pattern"]):
                at = (b * 4 + s * 0.5) * beat
                if hit == "K":
                    x = sine(glide(120, 40, 0.35), 0.35) * env(int(SR * 0.35), 0.001, 9) * drums["level"]
                elif hit == "T":
                    x = sine(glide(180, 90, 0.4), 0.4) * env(int(SR * 0.4), 0.001, 7) * drums["level"] * 0.7
                    x += filt(noise(0.4), "low", 1200) * env(int(SR * 0.4), 0.001, 20) * drums["level"] * 0.3
                elif hit == "S":
                    x = filt(noise(0.25), "band", (900, 5000)) * env(int(SR * 0.25), 0.001, 22) * drums["level"] * 0.5
                else:
                    continue
                place_loop(left, x, at)
                place_loop(right, x, at)
    # A touch of room: a short stereo echo.
    d1, d2 = int(SR * 0.23), int(SR * 0.31)
    left = left + 0.22 * np.roll(right, d1)
    right = right + 0.22 * np.roll(left, d2)
    peak = max(np.max(np.abs(left)), np.max(np.abs(right)))
    save("music", name, (left / peak * 0.8, right / peak * 0.8), stereo=True, quality=quality)


def music():
    # Title: slow, hopeful, D major.
    d_chords = [[50, 57, 62, 66], [47, 54, 59, 62], [43, 50, 55, 59], [45, 52, 57, 61]]
    mel = []
    line = [(0, 74, 2), (2, 76, 2), (4, 78, 3), (8, 76, 2), (10, 74, 2), (12, 71, 4),
            (16, 74, 2), (18, 78, 2), (20, 81, 3), (24, 79, 2), (26, 78, 2), (28, 76, 4)]
    for rep in (0, 32):
        mel += [(b + rep, m, l, "bell") for b, m, l in line]
    render_track("title", 66, 16, d_chords, mel, pad_level=0.4, bell_level=0.32, bass_level=0.2)
    # Dawnhollow: warm town theme with a plucked arpeggio, G major.
    g_chords = [[43, 55, 59, 62], [48, 55, 60, 64], [45, 52, 57, 60], [50, 54, 57, 62]]
    mel = [(b, m, l, "pluck") for b, m, l in [
        (0, 74, 1), (1, 71, 1), (2, 72, 1), (3, 74, 1), (4, 76, 2), (6, 74, 2), (8, 72, 1), (9, 71, 1),
        (10, 69, 2), (12, 74, 3), (16, 71, 1), (17, 72, 1), (18, 74, 2), (20, 79, 2), (22, 78, 2),
        (24, 76, 1), (25, 74, 1), (26, 72, 2), (28, 74, 4)]]
    render_track("dawnhollow", 84, 16, g_chords, mel + [(b + 32, m, l, i) for b, m, l, i in mel],
                 pad_level=0.25, pluck_level=0.45, bass_level=0.22,
                 arp={"steps": 8, "pattern": [0, 2, 1, 3, 2, 1, 3, 2], "level": 0.16, "octave": 12})
    # The wilds: open, A minor, sparse bells.
    a_chords = [[45, 52, 57, 60], [41, 48, 53, 57], [43, 50, 55, 59], [40, 47, 52, 56]]
    mel = [(b, m, l, "bell") for b, m, l in [(2, 76, 2), (6, 72, 2), (10, 74, 3), (14, 71, 2),
                                            (18, 76, 2), (22, 79, 2), (26, 77, 3), (30, 76, 2)]]
    render_track("wilds", 72, 16, a_chords, mel + [(b + 32, m, l, i) for b, m, l, i in mel],
                 pad_level=0.4, bell_level=0.25, bass_level=0.25, warmth=1000)
    # Dungeon: dark drone, D minor, slow and sparse.
    dm = [[38, 45, 50, 53], [38, 46, 50, 53], [36, 43, 48, 51], [37, 44, 49, 52]]
    mel = [(b, m, l, "bell") for b, m, l in [(4, 62, 4), (12, 61, 4), (20, 65, 4), (28, 57, 4),
                                            (36, 62, 4), (44, 60, 4), (52, 58, 4), (60, 57, 4)]]
    render_track("dungeon", 60, 16, dm, mel, pad_level=0.45, bell_level=0.2, bass_level=0.3, warmth=700)
    # Boss: driving drums and an ostinato, D minor, 132 bpm.
    bm = [[38, 50, 53, 57], [34, 46, 50, 53], [36, 48, 51, 55], [33, 45, 49, 52]]
    mel = []
    for bar in range(16):
        root = [62, 58, 60, 57][bar % 4]
        for s, off in enumerate([0, 0, 12, 0, 7, 0, 12, 10]):
            mel.append((bar * 4 + s * 0.5, root + off - 12, 0.5, "pluck"))
    render_track("boss", 132, 16, bm, mel, pad_level=0.3, pluck_level=0.5, bass_level=0.4, warmth=1600,
                 drums={"pattern": ["K", "", "S", "K", "K", "T", "S", "T"], "level": 0.9})
    # Ironvein Highlands: Dorian mode with a low drone and a plucked figure, E Dorian.
    e_chords = [[40, 47, 52, 55], [42, 49, 54, 57], [45, 52, 57, 61], [40, 47, 52, 54]]
    mel = [(b, m, l, "pluck") for b, m, l in [
        (0, 76, 1.5), (1.5, 74, 0.5), (2, 73, 2), (4, 71, 2), (6, 69, 2), (8, 71, 1), (9, 73, 1),
        (10, 74, 2), (12, 76, 4), (16, 79, 1.5), (17.5, 78, 0.5), (18, 76, 2), (20, 73, 2),
        (22, 71, 2), (24, 69, 1), (25, 71, 1), (26, 73, 2), (28, 71, 4)]]
    render_track("highlands", 76, 16, e_chords, mel + [(b + 32, m, l, i) for b, m, l, i in mel],
                 pad_level=0.35, pluck_level=0.4, bass_level=0.3, warmth=1100)


def floors_3_5():
    """Milestone 11: music and ambience for Thornwild, Mirrorfall Lakes and the Sunken Dunes.
    Generated after everything else, so the earlier files stay identical."""
    L = 24.0
    n = int(SR * L)
    t = np.arange(n) / SR
    # Thornwild ambience: dense leaves rustling, crickets and the odd creak of a bough.
    rustle = filt(noise(L), "band", (2500, 7000)) * (0.4 + 0.6 * np.sin(2 * np.pi * t / L * 6) ** 2) * 0.25
    leaves = filt(brown(L), "low", 400) * 0.5
    crickets = np.zeros(n)
    for k in range(3):
        f = rng.uniform(4200, 5200)
        rate = rng.uniform(14, 20)
        gate = (np.sin(2 * np.pi * rate * t + k) > 0.6).astype(float) * (np.sin(2 * np.pi * t / L * (k + 2)) > -0.2)
        crickets += np.sin(2 * np.pi * f * t) * filt(gate, "low", 120) * 0.05
    bed = loop_smooth(rustle + leaves + crickets)
    creaks = np.zeros(len(bed))
    for k in range(5):
        d = rng.uniform(0.5, 0.9)
        tt = t_axis(d)
        creak = np.sin(2 * np.pi * np.cumsum(np.linspace(rng.uniform(140, 220), rng.uniform(90, 140), len(tt))) / SR)
        creak *= np.sin(np.pi * tt / d) ** 2 * (0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 34 * tt)))
        place_loop(creaks, filt(creak, "band", (100, 900)) * 0.25, rng.uniform(0, L - 1.0))
    save("ambience", "thornwild", norm(bed + creaks, 0.5), quality=3)
    # Mirrorfall: water lapping on stone and a distant waterfall.
    fall = filt(noise(L), "band", (300, 3000)) * 0.35 + filt(brown(L), "low", 250) * 0.4
    lap = filt(noise(L), "band", (200, 900)) * (0.5 + 0.5 * np.sin(2 * np.pi * t / L * 9) ** 4) * 0.5
    bed = loop_smooth(fall + lap)
    plinks = np.zeros(len(bed))
    for k in range(14):
        f = rng.uniform(1400, 2600)
        tt = t_axis(0.3)
        drop = np.sin(2 * np.pi * np.cumsum(f * np.geomspace(1.0, 1.6, len(tt))) / SR) * np.exp(-tt * 22)
        place_loop(plinks, drop * rng.uniform(0.1, 0.3), rng.uniform(0, L - 1.0))
    save("ambience", "mirrorfall", norm(bed + plinks * 0.4, 0.5), quality=3)
    # Sunken Dunes: hot, steady wind with a hiss of moving sand.
    hot = filt(brown(L), "low", 600) * (0.7 + 0.3 * np.sin(2 * np.pi * t / L * 3) ** 2)
    sand = filt(noise(L), "high", 5000) * (0.3 + 0.7 * np.clip(np.sin(2 * np.pi * t / L * 4), 0, 1) ** 2) * 0.3
    save("ambience", "dunes", norm(loop_smooth(hot + sand), 0.5), quality=3)

    # Thornwild: tense, F Lydian, a plucked ostinato over shifting pads.
    f_chords = [[41, 48, 53, 59], [43, 50, 55, 59], [41, 48, 57, 60], [38, 45, 53, 57]]
    mel = [(b, m, l, "pluck") for b, m, l in [
        (0, 72, 1), (1, 71, 1), (2, 69, 2), (4, 67, 1), (5, 69, 1), (6, 71, 2), (8, 72, 3), (12, 77, 2),
        (14, 76, 2), (16, 74, 1), (17, 72, 1), (18, 71, 2), (20, 69, 2), (22, 67, 2), (24, 65, 3), (28, 67, 4)]]
    render_track("thornwild", 80, 16, f_chords, mel + [(b + 32, m, l, i) for b, m, l, i in mel],
                 pad_level=0.32, pluck_level=0.42, bass_level=0.26, warmth=1200,
                 arp={"steps": 8, "pattern": [0, 3, 1, 2, 0, 3, 2, 1], "level": 0.12, "octave": 12, "decay": 4.0})
    # Mirrorfall Lakes: still and glassy, E-flat major, slow bells.
    eb = [[39, 46, 51, 55], [44, 51, 56, 60], [36, 43, 48, 51], [41, 48, 53, 56]]
    mel = [(b, m, l, "bell") for b, m, l in [(0, 75, 3), (4, 79, 2), (6, 77, 2), (8, 75, 4), (12, 72, 4),
                                            (16, 74, 2), (18, 75, 2), (20, 79, 3), (24, 82, 2), (26, 80, 2), (28, 79, 4)]]
    render_track("mirrorfall", 62, 16, eb, mel + [(b + 32, m, l, i) for b, m, l, i in mel],
                 pad_level=0.4, bell_level=0.3, bass_level=0.18, warmth=1700)
    # Sunken Dunes: D Phrygian dominant, hand drums and a winding pluck.
    dp = [[38, 45, 50, 54], [39, 46, 51, 55], [38, 45, 50, 54], [36, 43, 48, 51]]
    mel = [(b, m, l, "pluck") for b, m, l in [
        (0, 74, 1), (1, 75, 0.5), (1.5, 74, 0.5), (2, 72, 1), (3, 70, 1), (4, 69, 2), (6, 70, 1), (7, 72, 1),
        (8, 74, 4), (16, 78, 1), (17, 77, 0.5), (17.5, 75, 0.5), (18, 74, 2), (20, 72, 1), (21, 70, 1),
        (22, 69, 2), (24, 70, 1), (25, 69, 1), (26, 67, 2), (28, 66, 4)]]
    render_track("dunes", 70, 16, dp, mel + [(b + 32, m, l, i) for b, m, l, i in mel],
                 pad_level=0.3, pluck_level=0.45, bass_level=0.28, warmth=1300,
                 drums={"pattern": ["T", "", "", "T", "S", "", "T", ""], "level": 0.5})


def floors_6_20():
    """Milestone 14: seven pairs of music and ambience shared by Floors 6-20 (see make_floors.py).
    Generated after everything else, so the earlier files stay identical."""
    L = 24.0
    n = int(SR * L)
    t = np.arange(n) / SR

    def chimes(count, lo, hi, decay, level):
        out = np.zeros(n - SR)
        for k in range(count):
            place_loop(out, bell(rng.uniform(lo, hi), 2.5, decay=decay, bright=0.5) * level, rng.uniform(0, L - 1.0))
        return out

    # Frost: a thin, high wind with ice chimes.
    gale = filt(brown(L), "low", 700) * (0.5 + 0.5 * np.sin(2 * np.pi * t / L * 3) ** 2)
    hiss = filt(noise(L), "band", (2000, 6000)) * 0.12
    save("ambience", "frost", norm(loop_smooth(gale + hiss) + chimes(9, 1800, 3200, 4.0, 0.08), 0.5), quality=3)
    # Ember: a deep rumble of lava, and crackling.
    rumble = filt(brown(L), "low", 140) * (0.8 + 0.2 * np.sin(2 * np.pi * t / L * 2))
    bed = loop_smooth(rumble + filt(noise(L), "low", 400) * 0.2)
    pops = np.zeros(len(bed))
    for k in range(60):
        d = rng.uniform(0.01, 0.04)
        place_loop(pops, filt(noise(d), "band", (800, 4000)) * env(int(SR * d), 0.0005, 60) * rng.uniform(0.2, 0.7),
                   rng.uniform(0, L - 1.0))
    save("ambience", "ember", norm(bed + pops * 0.5, 0.5), quality=3)
    # Kingdom: a mild breeze, birds far off and a distant tower bell.
    breeze = loop_smooth(filt(brown(L), "low", 500) * 0.6)
    save("ambience", "kingdom", norm(breeze + chimes(3, 300, 420, 1.2, 0.18), 0.5), quality=3)
    # Gloam: night insects and owls.
    crick = np.zeros(n)
    for k in range(4):
        f = rng.uniform(3800, 5400)
        gate = (np.sin(2 * np.pi * rng.uniform(10, 18) * t + k) > 0.5).astype(float)
        crick += np.sin(2 * np.pi * f * t) * filt(gate, "low", 100) * 0.04
    bed = loop_smooth(filt(brown(L), "low", 300) * 0.3 + crick)
    owls = np.zeros(len(bed))
    for k in range(4):
        at = rng.uniform(0, L - 2.0)
        for h in range(2):
            d = 0.35
            tt = t_axis(d)
            hoot = sine(glide(420, 360, d), d) * np.sin(np.pi * tt / d) ** 2
            place_loop(owls, hoot * 0.2, at + h * 0.5)
    save("ambience", "gloam", norm(bed + owls, 0.5), quality=3)
    # Bastion: a great hall, a hum and a slow wind through arches.
    hum = 0.2 * np.sin(2 * np.pi * 49 * t) + 0.12 * np.sin(2 * np.pi * 73.5 * t)
    arch = filt(noise(L), "band", (200, 700)) * (0.4 + 0.6 * np.sin(2 * np.pi * t / L * 2) ** 2) * 0.4
    save("ambience", "bastion", norm(loop_smooth(hum + arch), 0.5), quality=3)
    # Coast: breaking waves and gulls.
    swell = (0.3 + 0.7 * np.sin(2 * np.pi * t / 6.0) ** 6)
    waves = filt(noise(L), "low", 1800) * swell + filt(brown(L), "low", 200) * 0.3
    bed = loop_smooth(waves)
    gulls = np.zeros(len(bed))
    for k in range(6):
        d = rng.uniform(0.25, 0.4)
        tt = t_axis(d)
        cry = sine(glide(rng.uniform(1300, 1700), rng.uniform(800, 1000), d), d) * np.sin(np.pi * tt / d) ** 2
        place_loop(gulls, filt(cry, "band", (600, 3000)) * 0.12, rng.uniform(0, L - 1.0))
    save("ambience", "coast", norm(bed + gulls, 0.5), quality=3)
    # Crystal: a resonant cave, drips and singing stone.
    hum = filt(brown(L), "low", 160) * 0.4
    bed = loop_smooth(hum)
    drips = np.zeros(len(bed))
    for k in range(18):
        f = rng.uniform(1600, 2800)
        tt = t_axis(0.3)
        drop = np.sin(2 * np.pi * np.cumsum(f * np.geomspace(1.0, 1.8, len(tt))) / SR) * np.exp(-tt * 26)
        place_loop(drips, drop * rng.uniform(0.1, 0.35), rng.uniform(0, L - 1.0))
    save("ambience", "crystal", norm(bed + drips * 0.5 + chimes(7, 900, 1500, 1.5, 0.1), 0.5), quality=3)

    def mel(notes, inst):
        line = [(b, m, l, inst) for b, m, l in notes]
        return line + [(b + 32, m, l, i) for b, m, l, i in line]

    # Frost: B minor, slow and bright bells.
    render_track("frost", 64, 16, [[47, 54, 59, 62], [43, 50, 55, 59], [45, 52, 57, 61], [42, 49, 54, 57]],
                 mel([(0, 78, 3), (4, 76, 2), (6, 74, 2), (8, 73, 4), (12, 71, 4), (16, 74, 2), (18, 76, 2),
                      (20, 78, 3), (24, 81, 2), (26, 79, 2), (28, 78, 4)], "bell"),
                 pad_level=0.38, bell_level=0.3, bass_level=0.2, warmth=1800)
    # Ember: C minor, heavy drums and a low ostinato.
    render_track("ember", 96, 16, [[36, 43, 48, 51], [32, 39, 44, 48], [34, 41, 46, 50], [31, 38, 43, 47]],
                 mel([(0, 60, 1), (1, 63, 1), (2, 67, 2), (4, 65, 1), (5, 63, 1), (6, 62, 2), (8, 60, 4), (16, 67, 1),
                      (17, 68, 1), (18, 67, 2), (20, 65, 2), (22, 63, 2), (24, 62, 4)], "pluck"),
                 pad_level=0.3, pluck_level=0.45, bass_level=0.38, warmth=900,
                 drums={"pattern": ["K", "", "T", "", "K", "K", "T", ""], "level": 0.7})
    # Kingdom: B-flat major, a stately march.
    render_track("kingdom", 88, 16, [[46, 53, 58, 62], [51, 55, 58, 63], [41, 48, 53, 57], [46, 50, 53, 58]],
                 mel([(0, 70, 1), (1, 74, 1), (2, 77, 2), (4, 75, 1), (5, 74, 1), (6, 72, 2), (8, 74, 3), (12, 70, 4),
                      (16, 72, 1), (17, 74, 1), (18, 75, 2), (20, 77, 2), (22, 79, 2), (24, 77, 1), (25, 75, 1),
                      (26, 74, 2), (28, 70, 4)], "pluck"),
                 pad_level=0.3, pluck_level=0.42, bass_level=0.25, warmth=1500,
                 drums={"pattern": ["K", "", "S", "", "K", "", "S", "S"], "level": 0.45})
    # Gloam: G-sharp minor, eerie and sparse.
    render_track("gloam", 58, 16, [[44, 51, 56, 59], [40, 47, 52, 56], [42, 49, 54, 57], [39, 46, 51, 55]],
                 mel([(2, 68, 3), (8, 71, 2), (12, 70, 4), (18, 66, 3), (24, 63, 4), (28, 64, 4)], "bell"),
                 pad_level=0.45, bell_level=0.22, bass_level=0.28, warmth=800,
                 arp={"steps": 4, "pattern": [0, 2, 1, 3], "level": 0.08, "octave": 24, "decay": 5.0})
    # Bastion: D major, solemn and wide.
    render_track("bastion", 60, 16, [[38, 45, 50, 54], [43, 50, 55, 59], [45, 52, 57, 61], [47, 54, 59, 62]],
                 mel([(0, 74, 4), (4, 76, 4), (8, 78, 4), (12, 81, 4), (16, 79, 4), (20, 78, 4), (24, 76, 4), (28, 74, 4)], "bell"),
                 pad_level=0.45, bell_level=0.28, bass_level=0.3, warmth=1300,
                 drums={"pattern": ["T", "", "", "", "", "", "", ""], "level": 0.5})
    # Coast: A Mixolydian, a rolling sea shanty feel.
    render_track("coast", 92, 16, [[45, 52, 57, 61], [43, 50, 55, 59], [45, 52, 57, 61], [50, 54, 57, 62]],
                 mel([(0, 69, 1), (1, 73, 1), (2, 76, 1), (3, 73, 1), (4, 74, 2), (6, 71, 2), (8, 69, 3), (12, 76, 1),
                      (13, 78, 1), (14, 79, 2), (16, 78, 1), (17, 76, 1), (18, 74, 2), (20, 73, 2), (22, 71, 2), (24, 69, 4)], "pluck"),
                 pad_level=0.28, pluck_level=0.45, bass_level=0.26, warmth=1400,
                 arp={"steps": 6, "pattern": [0, 1, 2, 3, 2, 1], "level": 0.12, "octave": 12})
    # Crystal: F-sharp Lydian, shimmering arpeggios.
    render_track("crystal", 70, 16, [[42, 49, 54, 60], [44, 51, 56, 60], [42, 49, 58, 61], [39, 46, 54, 58]],
                 mel([(0, 78, 2), (2, 80, 2), (4, 82, 4), (8, 85, 2), (10, 84, 2), (12, 82, 4), (16, 78, 4), (24, 80, 4)], "bell"),
                 pad_level=0.35, bell_level=0.26, bass_level=0.2, warmth=2000,
                 arp={"steps": 8, "pattern": [0, 1, 2, 3, 4, 3, 2, 1], "level": 0.13, "octave": 24, "decay": 3.5})


def floors_21_50():
    """Milestone 15: six more pairs of music and ambience for Floors 21-50 (see make_floors.py).
    Generated after everything else, so the earlier files stay identical."""
    L = 24.0
    n = int(SR * L)
    t = np.arange(n) / SR

    def scatter(count, make, level):
        out = np.zeros(n - SR)
        for k in range(count):
            place_loop(out, make() * level, rng.uniform(0, L - 1.0))
        return out

    def mel(notes, inst):
        line = [(b, m, l, inst) for b, m, l in notes]
        return line + [(b + 32, m, l, i) for b, m, l, i in line]

    # Autumn: a soft breeze through dry leaves, and a distant cart bell.
    leaves = filt(noise(L), "band", (1500, 5000)) * (0.3 + 0.7 * np.sin(2 * np.pi * t / L * 5) ** 2) * 0.18
    save("ambience", "autumn", norm(loop_smooth(filt(brown(L), "low", 450) * 0.55 + leaves)
                                    + scatter(3, lambda: bell(rng.uniform(600, 800), 2.0, decay=2.0, bright=0.4), 0.08), 0.5), quality=3)
    # Bloom: a warm garden, bees and birds.
    bees = np.zeros(n)
    for k in range(3):
        f = rng.uniform(180, 240)
        bees += np.sin(2 * np.pi * f * t + 3 * np.sin(2 * np.pi * 7 * t)) * (0.5 + 0.5 * np.sin(2 * np.pi * t / L * (k + 2))) * 0.03
    def chirp():
        d = rng.uniform(0.06, 0.12)
        tt = t_axis(d)
        return np.sin(2 * np.pi * np.cumsum(rng.uniform(2500, 4200) * np.linspace(1, 1.2, len(tt))) / SR) * np.sin(np.pi * tt / d) ** 2
    save("ambience", "bloom", norm(loop_smooth(filt(brown(L), "low", 400) * 0.4 + bees) + scatter(30, chirp, 0.25), 0.5), quality=3)
    # Wastes: a dry, hollow wind and grit.
    hollow = filt(brown(L), "band", (80, 400)) * (0.6 + 0.4 * np.sin(2 * np.pi * t / L * 3))
    grit = filt(noise(L), "high", 4000) * (0.2 + 0.8 * np.clip(np.sin(2 * np.pi * t / L * 5), 0, 1) ** 3) * 0.15
    save("ambience", "wastes", norm(loop_smooth(hollow + grit), 0.5), quality=3)
    # Haunt: creaks, a far-off chime and a slow breath of wind.
    def creak():
        d = rng.uniform(0.4, 0.8)
        tt = t_axis(d)
        c = np.sin(2 * np.pi * np.cumsum(np.linspace(rng.uniform(150, 260), rng.uniform(90, 140), len(tt))) / SR)
        return filt(c * np.sin(np.pi * tt / d) ** 2, "band", (100, 900))
    breath = filt(brown(L), "low", 300) * (0.3 + 0.7 * np.sin(2 * np.pi * t / 8.0) ** 4) * 0.6
    save("ambience", "haunt", norm(loop_smooth(breath) + scatter(6, creak, 0.25)
                                   + scatter(2, lambda: bell(rng.uniform(1000, 1300), 2.5, decay=1.5, bright=0.3), 0.06), 0.5), quality=3)
    # Wind: high open air, a steady gale with whistling.
    gale = filt(brown(L), "low", 900) * (0.6 + 0.4 * np.sin(2 * np.pi * t / L * 4) ** 2)
    whistle = np.sin(2 * np.pi * np.cumsum(1100 + 200 * np.sin(2 * np.pi * t / L * 3)) / SR) * 0.04 * np.clip(np.sin(2 * np.pi * t / L * 2), 0, 1)
    save("ambience", "wind_high", norm(loop_smooth(gale + whistle), 0.5), quality=3)
    # Lumen: a broken world, a hum that drops out, digital ticks.
    hum = 0.2 * np.sin(2 * np.pi * 110 * t) * (np.sin(2 * np.pi * t / 3.0) > -0.7)
    def tick():
        d = 0.03
        return np.sign(np.sin(2 * np.pi * rng.uniform(800, 2400) * t_axis(d))) * env(int(SR * d), 0.001, 80)
    save("ambience", "lumen", norm(loop_smooth(hum + filt(brown(L), "low", 200) * 0.3) + scatter(40, tick, 0.12), 0.5), quality=3)

    # Autumn: A-flat major, gentle and warm.
    render_track("autumn", 74, 16, [[44, 51, 56, 60], [49, 56, 61, 65], [41, 48, 53, 56], [46, 53, 58, 61]],
                 mel([(0, 72, 2), (2, 75, 2), (4, 77, 3), (8, 75, 2), (10, 72, 2), (12, 70, 4), (16, 72, 2), (18, 73, 2),
                      (20, 75, 3), (24, 77, 2), (26, 75, 2), (28, 72, 4)], "pluck"),
                 pad_level=0.34, pluck_level=0.42, bass_level=0.24, warmth=1300,
                 arp={"steps": 8, "pattern": [0, 1, 2, 1, 3, 1, 2, 1], "level": 0.1, "octave": 12})
    # Bloom: D Lydian, light and bright bells.
    render_track("bloom", 82, 16, [[50, 57, 62, 68], [52, 59, 64, 68], [47, 54, 59, 62], [45, 52, 57, 61]],
                 mel([(0, 81, 2), (2, 80, 1), (3, 78, 1), (4, 76, 2), (6, 78, 2), (8, 80, 4), (16, 74, 2), (18, 76, 2), (20, 78, 3), (24, 81, 4)], "bell"),
                 pad_level=0.3, bell_level=0.3, bass_level=0.2, warmth=1900,
                 arp={"steps": 8, "pattern": [0, 2, 1, 3, 0, 2, 1, 3], "level": 0.11, "octave": 12})
    # Wastes: E Phrygian, slow and dusty with low drums.
    render_track("wastes", 66, 16, [[40, 47, 52, 55], [41, 48, 53, 56], [40, 47, 52, 55], [38, 45, 50, 53]],
                 mel([(0, 64, 2), (2, 65, 1), (3, 64, 1), (4, 62, 4), (8, 60, 2), (10, 59, 2), (12, 57, 4), (16, 64, 4), (24, 65, 2), (26, 64, 6)], "pluck"),
                 pad_level=0.36, pluck_level=0.38, bass_level=0.32, warmth=900,
                 drums={"pattern": ["T", "", "", "", "T", "", "S", ""], "level": 0.5})
    # Haunt: F minor, a music-box melody over cold pads.
    render_track("haunt", 64, 16, [[41, 48, 53, 56], [37, 44, 49, 53], [39, 46, 51, 55], [36, 43, 48, 52]],
                 mel([(0, 77, 1), (1, 80, 1), (2, 84, 2), (4, 82, 1), (5, 80, 1), (6, 79, 2), (8, 77, 4), (16, 72, 1), (17, 75, 1),
                      (18, 77, 2), (20, 80, 2), (22, 79, 2), (24, 77, 4)], "bell"),
                 pad_level=0.42, bell_level=0.26, bass_level=0.24, warmth=800)
    # Wind: G Mixolydian, soaring.
    render_track("wind_high", 96, 16, [[43, 50, 55, 59], [41, 48, 53, 57], [48, 55, 60, 64], [43, 50, 55, 59]],
                 mel([(0, 74, 2), (2, 79, 2), (4, 81, 4), (8, 77, 2), (10, 79, 2), (12, 74, 4), (16, 79, 2), (18, 81, 2), (20, 83, 4), (24, 81, 2), (26, 77, 2), (28, 79, 4)], "pluck"),
                 pad_level=0.3, pluck_level=0.42, bass_level=0.22, warmth=1700,
                 arp={"steps": 6, "pattern": [0, 1, 2, 3, 2, 1], "level": 0.1, "octave": 24})
    # Lumen: C whole-tone, unsettled, glitched bells.
    render_track("lumen", 60, 16, [[36, 46, 52, 56], [38, 48, 54, 58], [40, 46, 50, 56], [42, 48, 52, 58]],
                 mel([(0, 72, 3), (4, 78, 3), (8, 76, 2), (10, 70, 2), (12, 74, 4), (18, 80, 3), (24, 72, 2), (26, 66, 6)], "bell"),
                 pad_level=0.42, bell_level=0.28, bass_level=0.26, warmth=1000,
                 arp={"steps": 5, "pattern": [0, 3, 1, 4, 2], "level": 0.08, "octave": 24, "decay": 6.0})


def floors_51_90():
    """Milestone 16: five more pairs of music and ambience for Floors 51-90 (see make_floors.py).
    Generated after everything else, so the earlier files stay identical."""
    L = 24.0
    n = int(SR * L)
    t = np.arange(n) / SR

    def scatter(count, make, level):
        out = np.zeros(n - SR)
        for k in range(count):
            place_loop(out, make() * level, rng.uniform(0, L - 1.0))
        return out

    def mel(notes, inst):
        line = [(b, m, l, inst) for b, m, l in notes]
        return line + [(b + 32, m, l, i) for b, m, l, i in line]

    # Undercurrent: a deep pull, like water under ice, with distant voices.
    pull = filt(brown(L), "low", 90) * (0.6 + 0.4 * np.sin(2 * np.pi * t / 12.0))
    def voice():
        d = rng.uniform(1.0, 2.0)
        tt = t_axis(d)
        f = rng.uniform(180, 320)
        v = np.sin(2 * np.pi * f * tt + 2 * np.sin(2 * np.pi * 5 * tt)) * np.sin(np.pi * tt / d) ** 2
        return filt(v, "band", (150, 1200))
    save("ambience", "undercurrent", norm(loop_smooth(pull) + scatter(6, voice, 0.08), 0.5), quality=3)
    # Carnival: a far-off calliope and wind through canvas.
    canvas = filt(noise(L), "band", (300, 1500)) * (0.3 + 0.7 * np.sin(2 * np.pi * t / L * 4) ** 2) * 0.3
    save("ambience", "carnival", norm(loop_smooth(canvas) + scatter(5, lambda: bell(rng.uniform(500, 900), 1.2, decay=3.0, bright=1.0), 0.06), 0.5), quality=3)
    # Heaven: a bright, high shimmer and soft wind.
    shimmer = sum(np.sin(2 * np.pi * f * t) * (0.5 + 0.5 * np.sin(2 * np.pi * t / L * (k + 1))) for k, f in enumerate([880, 1320, 1760])) * 0.02
    save("ambience", "heaven", norm(loop_smooth(filt(brown(L), "low", 600) * 0.4 + shimmer), 0.5), quality=3)
    # Machine: ticking gears, hisses and a steady thrum.
    thrum = 0.15 * np.sin(2 * np.pi * 60 * t) * (0.7 + 0.3 * np.sign(np.sin(2 * np.pi * 2 * t)))
    def hiss():
        d = rng.uniform(0.3, 0.7)
        return filt(noise(d), "high", 3000) * env(int(SR * d), 0.01, 5)
    ticks = np.zeros(n)
    for k in range(int(L * 4)):
        place_loop(ticks, filt(noise(0.01), "band", (2000, 6000)) * 0.3, k * 0.25)
    save("ambience", "machine", norm(loop_smooth(thrum + ticks) + scatter(8, hiss, 0.15), 0.5), quality=3)
    # Abyss: pressure, a slow heartbeat of the deep, and whale-like calls.
    pressure = filt(brown(L), "low", 70) * 0.9
    def call():
        d = rng.uniform(1.5, 2.5)
        return sine(glide(rng.uniform(120, 200), rng.uniform(60, 110), d), d) * np.sin(np.pi * t_axis(d) / d) ** 2
    save("ambience", "abyss", norm(loop_smooth(pressure) + scatter(4, call, 0.2), 0.5), quality=3)

    # Undercurrent: C-sharp minor, slow, heavy, a falling line.
    render_track("undercurrent", 56, 16, [[37, 44, 49, 52], [33, 40, 45, 49], [35, 42, 47, 50], [32, 39, 44, 48]],
                 mel([(0, 68, 4), (4, 66, 4), (8, 64, 4), (12, 61, 4), (16, 64, 3), (20, 63, 3), (24, 59, 8)], "bell"),
                 pad_level=0.5, bell_level=0.22, bass_level=0.35, warmth=650,
                 drums={"pattern": ["T", "", "", "", "", "", "", ""], "level": 0.45})
    # Carnival: a crooked waltz feel in A minor.
    render_track("carnival", 108, 16, [[45, 52, 57, 60], [44, 52, 56, 59], [45, 52, 57, 60], [40, 47, 52, 56]],
                 mel([(0, 76, 1), (1, 72, 0.5), (1.5, 72, 0.5), (2, 75, 1), (3, 76, 1), (4, 81, 2), (6, 80, 2), (8, 76, 1), (9, 72, 1),
                      (10, 69, 2), (12, 71, 1), (13, 68, 1), (14, 64, 2), (16, 76, 1), (17, 77, 1), (18, 76, 2), (20, 75, 2), (22, 76, 2),
                      (24, 72, 4)], "bell"),
                 pad_level=0.25, bell_level=0.32, bass_level=0.3, warmth=1500,
                 drums={"pattern": ["K", "", "S", "", "S", "", "", ""], "level": 0.45})
    # Heaven: E major, very slow and open.
    render_track("heaven", 54, 16, [[40, 52, 56, 59], [45, 52, 57, 61], [47, 54, 59, 63], [40, 47, 56, 59]],
                 mel([(0, 80, 4), (4, 83, 4), (8, 85, 4), (12, 88, 4), (16, 87, 4), (20, 83, 4), (24, 80, 8)], "bell"),
                 pad_level=0.5, bell_level=0.26, bass_level=0.18, warmth=2200)
    # Machine: D minor, mechanical sixteenths.
    mm = []
    for bar in range(16):
        root = [62, 60, 58, 57][bar % 4]
        for s, off in enumerate([0, 7, 12, 7, 3, 7, 12, 15]):
            mm.append((bar * 4 + s * 0.5, root + off, 0.5, "pluck"))
    render_track("machine", 112, 16, [[38, 45, 50, 53], [36, 43, 48, 51], [34, 41, 46, 50], [33, 40, 45, 49]], mm,
                 pad_level=0.22, pluck_level=0.3, bass_level=0.35, warmth=1100,
                 drums={"pattern": ["K", "S", "K", "S", "K", "S", "K", "S"], "level": 0.35})
    # Abyss: B-flat minor, deep pads and very sparse bells.
    render_track("abyss", 50, 16, [[34, 41, 46, 49], [30, 37, 42, 46], [32, 39, 44, 47], [29, 36, 41, 45]],
                 mel([(4, 65, 6), (16, 61, 6), (28, 58, 4)], "bell"),
                 pad_level=0.55, bell_level=0.2, bass_level=0.4, warmth=500)


if __name__ == "__main__":
    try:
        sfx()
        ambience()
        music()
        floors_3_5()
        floors_6_20()
        floors_21_50()
        floors_51_90()
    finally:
        shutil.rmtree(STAGE, ignore_errors=True)
    for w in written:
        print(w)
    print(f"{len(written)} files")
