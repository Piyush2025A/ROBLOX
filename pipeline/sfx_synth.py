"""Procedural, original sound layers (numpy, seeded, deterministic): no licences, no external assets.

Each generator returns mono float32 at 48 kHz. Used by pipeline.mix through cue sources "synth:<name>".
  musicbox  lullaby-waltz bed: music box arpeggios + pizzicato bass + soft cello drone, A minor, 3/4
  crickets  suburban night bed (several chirping crickets + faint air)
  birds     morning songbird chirps/trills over light air
  wind      gust swell (filtered noise, moving band)
  whoosh    short airy swish
  bell      deep tower-bell strike with a long tail
"""
import numpy as np

SR = 48000


def _t(dur):
    return np.arange(int(dur * SR)) / SR


def _onepole_lp(x, fc):
    """One-pole low-pass with time-varying (array) or fixed cutoff."""
    fc = np.broadcast_to(np.asarray(fc, dtype=np.float64), x.shape)
    a = np.exp(-2 * np.pi * fc / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):          # small signals only (seconds); fine for offline use
        acc = (1 - a[i]) * x[i] + a[i] * acc
        y[i] = acc
    return y


def _bandnoise(dur, lo, hi, rng):
    n = int(dur * SR)
    spec = np.fft.rfft(rng.standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / SR)
    spec[(f < lo) | (f > hi)] = 0
    y = np.fft.irfft(spec, n)
    return y / (np.abs(y).max() + 1e-9)


def _reverb(x, seconds=1.6, mix=0.25, seed=0):
    rng = np.random.default_rng(seed)
    n = int(seconds * SR)
    ir = rng.standard_normal(n) * np.exp(-6.9 * np.arange(n) / n)
    ir[: int(0.012 * SR)] = 0
    ir /= np.sqrt((ir ** 2).sum())
    wet = np.fft.irfft(np.fft.rfft(x, len(x) + n) * np.fft.rfft(ir, len(x) + n), len(x) + n)[: len(x)]
    return (1 - mix) * x + mix * wet


def _norm(y, peak=0.9):
    return (y * peak / (np.abs(y).max() + 1e-9)).astype(np.float32)


def _hz(note):
    names = {"C": -9, "D": -7, "E": -5, "F": -4, "G": -2, "A": 0, "B": 2}
    n = names[note[0]] + (1 if "#" in note else -1 if "b" in note[1:-1] else 0)
    return 440.0 * 2 ** ((n + 12 * (int(note[-1]) - 4)) / 12)


def musicbox(dur=8.0, bpm=96, seed=1):
    """A minor lullaby waltz: Am F C E | Am Dm E Am, 6 eighth-note arpeggio steps per bar."""
    beat = 60 / bpm
    bar = 3 * beat
    prog = [("A", "C", "E"), ("F", "A", "C"), ("C", "E", "G"), ("E", "G#", "B"),
            ("A", "C", "E"), ("D", "F", "A"), ("E", "G#", "B"), ("A", "C", "E")]
    tops = ["E6", "C6", "G5", "B5", "A5", "F5", "G#5", "A5"]       # sparse melody on each downbeat
    n = int(dur * SR) + SR * 3
    y = np.zeros(n)
    rng = np.random.default_rng(seed)

    def tine(f0, start, amp, decay=1.3):
        i0 = int(start * SR)
        L = min(int(2.5 * SR), n - i0)
        if L <= 0:
            return
        tt = np.arange(L) / SR
        s = (np.sin(2 * np.pi * f0 * tt) + 0.35 * np.sin(2 * np.pi * f0 * 2.76 * tt) * np.exp(-tt * 6)
             + 0.12 * np.sin(2 * np.pi * f0 * 5.4 * tt) * np.exp(-tt * 12))
        env = np.exp(-tt * decay) * np.minimum(1, tt / 0.002)
        y[i0:i0 + L] += amp * s * env

    def pluck(f0, start, amp):
        i0 = int(start * SR)
        L = min(int(0.6 * SR), n - i0)
        tt = np.arange(L) / SR
        s = sum(np.sin(2 * np.pi * f0 * k * tt) / k ** 1.4 for k in range(1, 6))
        y[i0:i0 + L] += amp * s * np.exp(-tt * 7) * np.minimum(1, tt / 0.003)

    pattern = [0, 2, 1, 2, 0, 2]          # root, fifth, third ... (indices into chord, octave 5)
    t, k = 0.0, 0
    while t < dur + bar:
        ch = prog[k % len(prog)]
        for j, idx in enumerate(pattern):
            oct_ = 5 if j < 3 else 5
            note = ch[idx]
            f = _hz(note + str(oct_)) if len(note) == 1 else _hz(note[0] + "#" + str(oct_))
            tine(f, t + j * beat / 2 + rng.uniform(-0.004, 0.004), 0.16 * (1.0 if j == 0 else 0.75))
        top = tops[k % len(tops)]
        tine(_hz(top), t, 0.26, decay=0.9)
        root = ch[0] if len(ch[0]) == 1 else ch[0][0] + "#"
        pluck(_hz(root + "2"), t, 0.32)
        pluck(_hz(ch[2][0] + ("#" if "#" in ch[2] else "") + "2"), t + beat, 0.18)
        pluck(_hz(ch[2][0] + ("#" if "#" in ch[2] else "") + "2"), t + 2 * beat, 0.18)
        t += bar
        k += 1
    # cello-ish drone on A2/E3, slow swell
    tt = np.arange(n) / SR
    drone = sum(np.sin(2 * np.pi * f * tt + 0.3 * np.sin(2 * np.pi * 5.2 * tt)) / (1 + i)
                for i, f in enumerate([110.0, 164.81, 220.0]))
    y += 0.05 * drone * (0.7 + 0.3 * np.sin(2 * np.pi * tt / 7.0))
    y = _reverb(y, 1.8, 0.3, seed)
    return _norm(y[: int(dur * SR)])


def crickets(dur=8.0, seed=2):
    rng = np.random.default_rng(seed)
    t = _t(dur)
    y = 0.08 * _bandnoise(dur, 200, 1800, rng)        # faint air
    for c in range(4):
        f0 = rng.uniform(4200, 5200)
        pulse_rate = rng.uniform(28, 40)
        period = rng.uniform(0.45, 0.8)
        phase = rng.uniform(0, period)
        chirp_on = ((t + phase) % period) < 0.12
        pulses = 0.5 * (1 + np.sign(np.sin(2 * np.pi * pulse_rate * t)))
        env = _onepole_lp(chirp_on * pulses, 600.0)
        y += rng.uniform(0.25, 0.6) * np.sin(2 * np.pi * f0 * t) * env
    return _norm(_reverb(y, 0.9, 0.2, seed))


def birds(dur=8.0, seed=3):
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    y = 0.05 * _bandnoise(dur, 300, 2500, rng)
    t = 0.05
    while t < dur:
        kind = rng.integers(0, 3)
        f_a, f_b = rng.uniform(2600, 3600), rng.uniform(3800, 5600)
        reps = 1 if kind == 0 else rng.integers(3, 7)
        for r in range(reps):
            L = int(rng.uniform(0.04, 0.09) * SR)
            i0 = int((t + r * rng.uniform(0.07, 0.11)) * SR)
            if i0 + L >= n:
                break
            tt = np.arange(L) / SR
            sweep = np.linspace(f_a, f_b, L) if kind != 2 else np.linspace(f_b, f_a, L)
            ph = 2 * np.pi * np.cumsum(sweep) / SR
            env = np.sin(np.pi * tt / tt[-1]) ** 2
            y[i0:i0 + L] += rng.uniform(0.3, 0.8) * np.sin(ph + 0.6 * np.sin(2 * np.pi * 90 * tt)) * env
        t += rng.uniform(0.25, 0.7)
    return _norm(_reverb(y, 1.2, 0.25, seed))


def wind(dur=1.6, seed=4):
    rng = np.random.default_rng(seed)
    t = _t(dur)
    x = rng.standard_normal(len(t))
    swell = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 1.5
    fc = 300 + 1500 * swell
    y = _onepole_lp(_onepole_lp(x, fc), fc) * swell
    y += 0.3 * _bandnoise(dur, 1800, 4000, rng) * swell ** 3          # curtain flutter hiss
    return _norm(y)


def whoosh(dur=0.45, seed=5):
    rng = np.random.default_rng(seed)
    t = _t(dur)
    env = np.sin(np.pi * t / dur) ** 2
    fc = 400 + 5000 * (t / dur) ** 1.5
    y = _onepole_lp(_onepole_lp(rng.standard_normal(len(t)), fc), fc) * env
    return _norm(y)


def bell(dur=4.0, f0=233.1, seed=6):
    """Church/tower bell: hum, prime, minor third, fifth, nominal + upper partials, each with its own decay."""
    t = _t(dur)
    partials = [(0.5, 0.25, 1.2), (1.0, 1.0, 1.4), (1.2, 0.5, 1.6), (1.5, 0.35, 1.9), (2.0, 0.7, 2.2),
                (2.5, 0.2, 3.0), (3.0, 0.25, 3.6), (4.2, 0.12, 5.0)]
    y = sum(a * np.sin(2 * np.pi * f0 * r * t + r) * np.exp(-t * d) for r, a, d in partials)
    y *= np.minimum(1, t / 0.003)
    strike = np.random.default_rng(seed).standard_normal(len(t)) * np.exp(-t * 90) * 0.15
    return _norm(_reverb(y + strike, 2.5, 0.35, seed))


GENERATORS = {"musicbox": musicbox, "crickets": crickets, "birds": birds, "wind": wind, "whoosh": whoosh, "bell": bell}
