"""Generates menu_background/menu_music.wav: a dark, seamless ambient loop (original, royalty-free).

Run once:  python make_music.py      (requires numpy)
"""
import os
import wave
import numpy as np

SR = 22050
BPM = 70
BEAT = 60 / BPM
BARS = 8
LOOP_LEN = int(SR * BEAT * 4 * BARS)


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


def add(buf, start, sig):
    """Add a signal into the loop buffer, wrapping around the end for seamless looping."""
    idx = (start + np.arange(len(sig))) % LOOP_LEN
    np.add.at(buf, idx, sig)


def pad_note(freq, dur):
    t = np.arange(int(SR * dur)) / SR
    sig = (np.sin(2 * np.pi * freq * t)
           + 0.5 * np.sin(2 * np.pi * freq * 2.003 * t)
           + 0.3 * np.sin(2 * np.pi * freq * 0.997 * t)
           + 0.15 * np.sin(2 * np.pi * freq * 3 * t))
    a, r = int(SR * 1.2), int(SR * 1.5)
    env = np.ones_like(t)
    env[:a] = np.linspace(0, 1, a)
    env[-r:] = np.linspace(1, 0, r)
    return sig * env


def pluck(freq, dur=1.6):
    t = np.arange(int(SR * dur)) / SR
    sig = (np.sin(2 * np.pi * freq * t)
           + 0.4 * np.sin(2 * np.pi * freq * 2 * t) * np.exp(-3 * t)
           + 0.2 * np.sin(2 * np.pi * freq * 3 * t) * np.exp(-5 * t))
    env = np.minimum(t / 0.01, 1) * np.exp(-2.8 * t)
    return sig * env


def kick_drum(dur=0.6):
    t = np.arange(int(SR * dur)) / SR
    f = 55 * np.exp(-6 * t) + 38
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-6 * t)


def main():
    rng = np.random.default_rng(7)
    pad = np.zeros(LOOP_LEN)
    bass = np.zeros(LOOP_LEN)
    lead = np.zeros(LOOP_LEN)
    perc = np.zeros(LOOP_LEN)

    bar = int(SR * BEAT * 4)
    # Am - F - Dm - E  (two bars each)
    chords = [
        ([57, 60, 64], 45, [69, 72, 76, 72, 64, 67, 69, 72]),
        ([53, 57, 60], 41, [65, 69, 72, 69, 60, 64, 65, 69]),
        ([50, 53, 57], 38, [62, 65, 69, 65, 57, 60, 62, 65]),
        ([52, 56, 59], 40, [64, 68, 71, 68, 59, 62, 64, 68]),
    ]
    for i, (notes, root, arp) in enumerate(chords):
        start = i * 2 * bar
        dur = 2 * bar / SR
        for n in notes:
            add(pad, start, 0.25 * pad_note(midi(n), dur))
        add(bass, start, 0.5 * pad_note(midi(root), dur))
        # arpeggio: eighth notes over two bars, every other one rests for space
        for k in range(16):
            if k % 2 == 0 or k % 4 == 3:
                note = arp[k % len(arp)] + (12 if k % 8 == 6 else 0)
                add(lead, start + int(k * SR * BEAT / 2), 0.28 * pluck(midi(note)))

    # slow war-drum on beat 1 of every bar, soft tap on beat 3
    for b in range(BARS):
        add(perc, b * bar, 0.7 * kick_drum())
        add(perc, b * bar + int(2 * SR * BEAT), 0.3 * kick_drum())

    # circular-convolution reverb keeps the loop seamless
    ir_len = int(SR * 2.5)
    ir = rng.standard_normal(ir_len) * np.exp(-np.arange(ir_len) / (SR * 0.7))
    ir_full = np.zeros(LOOP_LEN)
    ir_full[:ir_len] = ir
    wet_src = pad + lead
    wet = np.fft.irfft(np.fft.rfft(wet_src) * np.fft.rfft(ir_full), LOOP_LEN)
    wet *= np.abs(wet_src).max() / (np.abs(wet).max() + 1e-9)

    mix = pad + bass + lead + perc + 0.6 * wet
    mix = np.tanh(mix / np.abs(mix).max() * 1.4) * 0.85
    pcm = (mix * 32767).astype(np.int16)

    here = os.path.dirname(os.path.abspath(__file__))
    folders = [os.path.join(os.path.dirname(here), "menu_background"), os.path.join(here, "menu_background")]
    out = os.path.join(next((f for f in folders if os.path.isdir(f)), folders[0]), "menu_music.wav")   # next to "Game Files"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with wave.open(out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print(f"Wrote {out} ({LOOP_LEN / SR:.1f}s loop)")


if __name__ == "__main__":
    main()
