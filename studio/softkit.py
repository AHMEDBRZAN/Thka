"""أصوات ناعمة تُولَّد بالحساب. من Resolui motion-sound (رخصة MIT، ‎© 2026 Resolui contributors)، والنص الكامل للرخصة في آخر الملف."""
import numpy as np
import scipy.signal as sg

SR = 48000
rng = np.random.default_rng(2026)


def seed(s):
    global rng
    rng = np.random.default_rng(int(s))


def norm(x):
    m = np.max(np.abs(x))
    return x / m if m > 0 else x


def lp(x, fc, order=2):
    return sg.sosfilt(sg.butter(order, min(fc, SR * 0.45), 'low', fs=SR, output='sos'), x, axis=0)


def hp(x, fc, order=2):
    return sg.sosfilt(sg.butter(order, fc, 'high', fs=SR, output='sos'), x, axis=0)


def bp(x, lo, hi, order=2):
    return sg.sosfilt(sg.butter(order, [lo, min(hi, SR * 0.45)], 'band', fs=SR, output='sos'), x, axis=0)


def _att(t, a):
    return np.sin(0.5 * np.pi * np.clip(t / a, 0, 1)) ** 2


# ---------------------------------------------------------------- MAIN (tuned, upper register)
def detent(f, vel=1.0, dur=0.5, wood=0.6, bright=1.0):
    """Soft precision-gear detent: woody knock + tuned ring + a tiny air transient."""
    n = int(dur * SR); t = np.arange(n) / SR
    fb = f * 0.5 * (1 + 0.6 * np.exp(-t / 0.012))
    body = np.sin(2 * np.pi * np.cumsum(fb) / SR) * np.exp(-t / 0.035) * wood
    ring = np.zeros(n)
    for r, a, tau in [(1.0, 1.0, 0.16), (2.0, 0.20, 0.08), (3.01, 0.06, 0.04)]:
        ring += a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / tau)
    nz = bp(rng.standard_normal(n), 2200, 7000) * np.exp(-t / 0.0045) * 0.22 * bright
    sig = (body * 0.8 + ring * 0.7 + nz) * _att(t, 0.0018)
    return norm(lp(sig, 8500 * bright + 1500)) * vel


def bell(f, dur=1.6, bright=1.0, detune=0.0025):
    """Soft glass bell, stereo (two micro-detuned copies)."""
    n = int(dur * SR); t = np.arange(n) / SR
    out = []
    for d in (1 - detune, 1 + detune):
        s = np.zeros(n)
        for r, a, tau in [(1.0, 1.0, 0.40), (2.0, 0.26, 0.22), (3.0, 0.09, 0.12), (4.2, 0.03 * bright, 0.06)]:
            s += a * np.sin(2 * np.pi * f * d * r * t + rng.uniform(0, 6.28)) * np.exp(-t / (dur * tau))
        out.append(s * _att(t, 0.005))
    return norm(np.stack(out, axis=1))


def chord(freqs, dur=1.6, bright=1.0, detune=0.0025):
    return norm(sum(bell(f, dur, bright, detune) for f in freqs))


def plink(f, dur=0.7):
    n = int(dur * SR); t = np.arange(n) / SR
    s = np.zeros(n)
    for r, a, tau in [(1.0, 1.0, 0.30), (2.0, 0.22, 0.09), (4.0, 0.10, 0.03)]:
        s += a * np.sin(2 * np.pi * f * r * t) * np.exp(-t / tau)
    s += bp(rng.standard_normal(n), 2500, 6500) * np.exp(-t / 0.003) * 0.15
    return norm(lp(s * _att(t, 0.0015), 9500))


def pop(f, dur=0.25):
    n = int(dur * SR); t = np.arange(n) / SR
    fr = f * (0.62 + 0.38 * (1 - np.exp(-t / 0.018)))
    s = np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t / 0.05)
    s += 0.25 * np.sin(2 * np.pi * np.cumsum(fr * 2) / SR) * np.exp(-t / 0.025)
    return norm(lp(s * _att(t, 0.003), 7000))


def keytick(f, vel=1.0):
    n = int(0.09 * SR); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * f * t) * np.exp(-t / 0.014)
    s += 0.5 * np.sin(2 * np.pi * f * 0.5 * t) * np.exp(-t / 0.02)
    s += bp(rng.standard_normal(n), 2000, 6000) * np.exp(-t / 0.0025) * 0.35
    return norm(lp(s * _att(t, 0.001), 7500)) * vel


def paper(dur=0.22):
    n = int(dur * SR); t = np.arange(n) / SR
    s = np.zeros(n)
    for off, a in [(0.0, 1.0), (0.028, 0.7), (0.07, 0.5), (0.12, 0.3)]:
        i = int(off * SR); m = n - i
        if m <= 0:
            continue
        tt = np.arange(m) / SR
        s[i:] += bp(rng.standard_normal(m), 2500, 7500) * np.exp(-tt / 0.018) * a
    return norm(s) * _att(t, 0.004)


# ---------------------------------------------------------------- motion (noise / glides)
def _svf_bp(x, fc, Q):
    g = np.tan(np.pi * np.clip(fc, 20, SR * 0.45) / SR)
    k = 1.0 / Q
    a1 = (1 / (1 + g * (g + k))).tolist(); gl = g.tolist(); xl = x.tolist()
    ic1 = ic2 = 0.0
    y = [0.0] * len(xl)
    for i in range(len(xl)):
        gi = gl[i]; a = a1[i]; a2 = gi * a
        v3 = xl[i] - ic2
        v1 = a * ic1 + a2 * v3
        v2 = ic2 + a2 * ic1 + gi * a2 * v3
        ic1 = 2 * v1 - ic1; ic2 = 2 * v2 - ic2
        y[i] = v1
    return np.array(y)


def whoosh(dur, f0, f1, peak=0.55, q=0.8):
    """Air whoosh/sweep: noise through a gliding band-pass, asymmetric envelope (peak in 0..1)."""
    n = int(dur * SR); t = np.linspace(0, 1, n)
    sm = t * t * (3 - 2 * t)
    fc = f0 * (f1 / f0) ** sm
    y = _svf_bp(rng.standard_normal(n), fc, q)
    env = np.where(t < peak, np.sin(0.5 * np.pi * t / max(peak, 1e-3)) ** 2,
                   np.cos(0.5 * np.pi * (t - peak) / max(1 - peak, 1e-3)) ** 2)
    return norm(lp(y * env, 9000))


def gliss(f0, f1, dur, vib=5.0, vdepth=0.004, peak=0.8):
    n = int(dur * SR); t = np.arange(n) / SR; u = t / dur
    fr = f0 * (f1 / f0) ** (u * u * (3 - 2 * u)) * (1 + vdepth * np.sin(2 * np.pi * vib * t))
    ph = 2 * np.pi * np.cumsum(fr) / SR
    env = np.where(u < peak, np.sin(0.5 * np.pi * u / max(peak, 1e-3)) ** 2,
                   np.cos(0.5 * np.pi * (u - peak) / max(1 - peak, 1e-3)) ** 2)
    return norm((np.sin(ph) + 0.25 * np.sin(2 * ph)) * env)


# ---------------------------------------------------------------- DEPTH (low, warm, >= ~90 Hz)
def thump(f0=120, f1=52, dur=0.35):
    n = int(dur * SR); t = np.arange(n) / SR
    fr = f1 + (f0 - f1) * np.exp(-t / 0.05)
    s = np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t / 0.075) * _att(t, 0.004)
    return norm(lp(s, 260))


def tock(f, dur=0.35):
    """Warm rounded 'thock': low sine, tiny pitch drop, woody puff, no sharp edge."""
    n = int(dur * SR); t = np.arange(n) / SR
    fr = f * (1 + 0.35 * np.exp(-t / 0.02))
    s = np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t / 0.08)
    s += 0.30 * np.sin(2 * np.pi * np.cumsum(fr * 2) / SR) * np.exp(-t / 0.04)
    s += bp(rng.standard_normal(n), 350, 1400) * np.exp(-t / 0.006) * 0.25
    return norm(lp(s * _att(t, 0.003), 1800))


def bloom(f, dur=2.6, attack=0.28):
    n = int(dur * SR); t = np.arange(n) / SR
    env = _att(t, attack) * np.exp(-np.clip(t - attack, 0, None) / (dur * 0.35))
    s = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 2 * f * t + 0.6) + 0.1 * np.sin(2 * np.pi * 3 * f * t)
    return norm(lp(s * env, 900))


def reverse(x):
    return x[::-1].copy()


LICENSE = """
MIT License

Copyright (c) 2026 Resolui contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""
