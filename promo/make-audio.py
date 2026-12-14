# Synthesizes the soundtrack (music bed + UI sound effects) for the promo.
# Fully procedural, no samples. Event times mirror the timeline in index.html.
# Usage: python3 make-audio.py <en|tr> <out.wav>
import sys, wave
import numpy as np

LANG = sys.argv[1] if len(sys.argv) > 1 else 'en'
OUT = sys.argv[2] if len(sys.argv) > 2 else f'audio.{LANG}.wav'
SR = 48000
DUR = 49.0
N = int(SR * DUR)
rng = np.random.default_rng(7)

music = np.zeros((N, 2))
sfx = np.zeros((N, 2))


def put(buf, t, sig, gain=1.0, pan=0.0):
    i = int(t * SR)
    if i >= N:
        return
    sig = sig[: N - i]
    if sig.ndim == 1:
        l, r = np.sqrt(0.5 * (1 - pan)), np.sqrt(0.5 * (1 + pan))
        sig = np.stack([sig * l, sig * r], axis=1)
    buf[i:i + len(sig)] += sig * gain


def tvec(d):
    return np.arange(int(d * SR)) / SR


def env_adsr(d, a, r):
    t = tvec(d)
    e = np.ones_like(t)
    e = np.minimum(e, t / max(a, 1e-4))
    e = np.minimum(e, (d - t) / max(r, 1e-4))
    return np.clip(e, 0, 1)


def lowpass(x, cutoff):
    # one-pole lowpass via FFT magnitude shaping (fast, good enough for sound design)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / np.sqrt(1 + (f / cutoff) ** 4)
    return np.fft.irfft(X, len(x))


def highpass(x, cutoff):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / np.sqrt(1 + (cutoff / np.maximum(f, 1)) ** 4)
    return np.fft.irfft(X, len(x))


def hz(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)


# ---------------------------------------------------------------- music
BPM = 100
BEAT = 60 / BPM
BAR = BEAT * 4
# A minor: Am - F - C - G, two bars each
PROG = [(57, [57, 60, 64, 69]), (53, [53, 57, 60, 65]), (48, [55, 60, 64, 67]), (55, [55, 59, 62, 67])]


def pad_note(freq, d):
    t = tvec(d)
    out = np.zeros((len(t), 2))
    for k, amp in enumerate([1, 0.45, 0.22, 0.12, 0.06], start=1):
        for ch, det in ((0, 0.9985), (1, 1.0015)):
            out[:, ch] += amp * np.sin(2 * np.pi * freq * k * det * t + rng.uniform(0, 6.28))
    return out * env_adsr(d, 1.2, 1.4)[:, None]


seg = BAR * 2
t = 0.0
i = 0
while t < DUR:
    root, chord = PROG[i % 4]
    d = min(seg + 1.4, DUR - t)
    for m in chord:
        put(music, t, pad_note(hz(m), d), 0.035)
    t += seg
    i += 1

# bass: sustained before the logo, pulsing eighths after
t = 0.0
i = 0
while t < DUR - 0.5:
    root, _ = PROG[int(t // seg) % 4]
    f = hz(root - 12)
    if t < 9.6:
        d = min(seg, 9.6 - t)
        tt = tvec(d)
        s = (np.sin(2 * np.pi * f * tt) + 0.2 * np.sin(4 * np.pi * f * tt)) * env_adsr(d, 0.6, 0.6)
        put(music, t, s, 0.10)
        t += d
    else:
        d = BEAT / 2
        tt = tvec(d)
        s = (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(4 * np.pi * f * tt)) * np.exp(-tt * 6) * env_adsr(d, 0.005, 0.03)
        put(music, t, s, 0.12)
        t += d

# drums from the logo drop until the outro
def kick():
    tt = tvec(0.35)
    f = 45 + 90 * np.exp(-tt * 28)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-tt * 9)


def hat():
    n = highpass(rng.standard_normal(int(0.06 * SR)), 7000)
    return n * np.exp(-tvec(0.06) * 70)


K, H = kick(), hat()
t = 9.6
while t < 47.0:
    put(music, t, K, 0.38)
    if t >= 13.4:
        put(music, t + BEAT / 2, H, 0.05, pan=0.3)
    t += BEAT

# arpeggio from the polish scene on: soft bell plucks on eighths
def bell(freq, d=0.5):
    tt = tvec(d)
    return (np.sin(2 * np.pi * freq * tt) + 0.25 * np.sin(2 * np.pi * freq * 2.01 * tt)) * np.exp(-tt * 7)


t = 21.6
k = 0
while t < 46.0:
    _, chord = PROG[int(t // seg) % 4]
    m = chord[[0, 2, 1, 3, 2, 1, 3, 2][k % 8]] + 12
    put(music, t, bell(hz(m)), 0.035, pan=0.35 if k % 2 else -0.35)
    t += BEAT / 2
    k += 1

# riser into the logo + impact
rise_d = 1.1
tt = tvec(rise_d)
noise = rng.standard_normal(len(tt))
chunks = np.array_split(noise, 24)
riser = np.concatenate([lowpass(c, 300 + 9000 * (j / 23) ** 2) for j, c in enumerate(chunks)])
riser = riser * (tt / rise_d) ** 2
riser += 0.3 * np.sin(2 * np.pi * np.cumsum(200 + 700 * (tt / rise_d) ** 2) / SR) * (tt / rise_d) ** 2
put(music, 9.6 - rise_d, riser, 0.18)


def impact():
    tt = tvec(1.6)
    f = 38 + 70 * np.exp(-tt * 14)
    boom = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 3.2)
    air = lowpass(rng.standard_normal(len(tt)), 2500) * np.exp(-tt * 5)
    return boom + 0.25 * air


put(music, 9.6, impact(), 0.55)
put(music, 42.4, impact(), 0.40)

# global music fades
fade_in = np.clip(np.arange(N) / (SR * 1.5), 0, 1)
fade_out = np.clip((DUR - np.arange(N) / SR) / 2.0, 0, 1)
music *= (fade_in * fade_out)[:, None]

# ---------------------------------------------------------------- sfx
def keyclick():
    d = 0.022
    n = rng.standard_normal(int(d * SR))
    n = lowpass(highpass(n, 1500), 5500) * np.exp(-tvec(d) * 260)
    return n


def pop(f0=820):
    tt = tvec(0.12)
    f = f0 * (1 - 0.25 * tt / 0.12)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 38)


def tick(f=1500):
    tt = tvec(0.04)
    return np.sin(2 * np.pi * f * tt) * np.exp(-tt * 90)


def chime():
    tt = tvec(1.4)
    s = sum(a * np.sin(2 * np.pi * f * tt) for f, a in ((1046.5, 1), (1568, 0.6), (2093, 0.35), (2637, 0.2)))
    return s * np.exp(-tt * 3.5) * np.minimum(1, tt / 0.004)


def whoosh(d=0.7):
    tt = tvec(d)
    n = rng.standard_normal(len(tt))
    chunks = np.array_split(n, 14)
    sweep = np.concatenate([lowpass(c, 500 + 4000 * np.sin(np.pi * j / 13)) for j, c in enumerate(chunks)])
    return sweep * np.sin(np.pi * tt / d) ** 2


def typing(t0, chars, cps):
    for j in range(chars):
        put(sfx, t0 + j / cps + rng.uniform(-0.01, 0.01), keyclick(), rng.uniform(0.09, 0.16), pan=rng.uniform(-0.2, 0.2))


# scene transitions
for s in (5.2, 13.4, 21.6, 29.6, 36.0):
    put(sfx, s - 0.35, whoosh(), 0.22)

# 1. hook reveals
for t, f in ((0.3, 660), (2.0, 740), (3.0, 880)):
    put(sfx, t, pop(f), 0.22)
# 2. why
for t, f in ((5.4, 660), (6.6, 740), (7.0, 820), (7.5, 880), (8.0, 990)):
    put(sfx, t, pop(f), 0.2)
# 3. logo tagline
put(sfx, 10.1, whoosh(0.5), 0.12)
put(sfx, 10.6, pop(990), 0.15)

# 4. brief
typing(13.4 + 0.4, 42, 32)
for off in (2.3, 3.3, 4.3):
    put(sfx, 13.4 + off, tick(1300), 0.12)
for off in (2.7, 3.7, 4.7):
    put(sfx, 13.4 + off, tick(1700), 0.08)
put(sfx, 13.4 + 5.5, chime(), 0.16)

# 5. polish
typing(21.6 + 0.4, 32, 32)
put(sfx, 21.6 + 2.2, pop(700), 0.18)
# score counter 9 -> 17, eased: find times each integer is crossed
lt = np.linspace(0, 2.2, 2000)
p = 1 - (1 - np.clip(lt / 2.2, 0, 1)) ** 3
v = 9 + 8 * p
for n in range(10, 18):
    tcross = lt[np.argmax(v >= n - 0.5)]
    put(sfx, 21.6 + 3.2 + tcross, tick(900 + (n - 10) * 120), 0.15)
for r in range(6):
    put(sfx, 21.6 + 3.4 + r * 0.32, pop(1100), 0.07)
put(sfx, 21.6 + 5.4, chime(), 0.15)

# 6. audit
typing(29.6 + 0.4, 13, 26)
put(sfx, 29.6 + 1.6, pop(700), 0.18)
tt = tvec(1.6)
fill = np.sin(2 * np.pi * np.cumsum(300 + 500 * (1 - (1 - tt / 1.6) ** 3)) / SR) * np.sin(np.pi * tt / 1.6) * 0.5
put(sfx, 29.6 + 2.0, fill, 0.10)
for r in range(5):
    put(sfx, 29.6 + 2.4 + r * 0.45, pop(900 + r * 60), 0.10)
put(sfx, 29.6 + 3.7, chime(), 0.14)

# 7. coach note typing (length depends on language) + track cards
note_len = {'en': 166, 'tr': 168}[LANG]
typing(36.0 + 0.3, note_len, 70)
for r in range(6):
    put(sfx, 36.0 + 2.9 + r * 0.18, pop(780 + r * 70), 0.10)

# 8. cta
for t in (42.4 + 0.4, 42.4 + 1.2, 42.4 + 1.8):
    put(sfx, t, pop(880), 0.16)
put(sfx, 42.4 + 2.6, chime(), 0.12)

# ---------------------------------------------------------------- mix
mix = music * 1.0 + sfx * 0.9
mix = np.tanh(mix * 1.4) / np.tanh(1.4)
mix /= np.max(np.abs(mix)) / 0.89
pcm = (mix * 32767).astype('<i2')
with wave.open(OUT, 'wb') as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print('wrote', OUT)
