""" anyplot.ai
spectrogram-basic: Spectrogram Time-Frequency Heatmap
Library: altair 6.3.0 | Python 3.14.11
Quality: 84/100 | Updated: 2026-12-26
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image
from scipy.signal import spectrogram


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp for fields (cells that fill the plot), as (position, hex) stops
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
MAX_FREQ = 100  # upper edge of the displayed frequency range in kHz
WINDOW_MS = 1.0  # STFT window length in ms
N_COLUMNS = 250  # about this many time columns across the recording
DYNAMIC_RANGE = 50  # dB below the peak shown on the color scale
LEVEL_STEP = 10  # spacing of the color bar labels in dB
POWER_FLOOR = 1e-12  # keeps log10 finite for empty bins

# Columns: set these to your table's column names
TIME = "Time (ms)"  # role: sample_rate
SIGNAL = "Signal (a.u.)"  # role: signal
FREQUENCY = "Frequency (kHz)"  # role: extra
POWER = "Power (dB re peak)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("recording.csv")
rng = np.random.default_rng(42)
sample_rate = 250_000  # Hz
duration = 0.150  # seconds
t = np.arange(int(sample_rate * duration)) / sample_rate
# Four invented bat calls: each falls steeply from 80 kHz and flattens out at 46 kHz,
# lasts 5 to 6 ms, and follows the previous one sooner than that one followed its own predecessor
call_starts = [0.020, 0.064, 0.102, 0.133]
call_lengths = [0.0055, 0.0060, 0.0055, 0.0050]
calls = np.zeros_like(t)
for start, length in zip(call_starts, call_lengths, strict=True):
    local = t - start
    inside = (local >= 0) & (local < length)
    freq = 46_000 + 34_000 * np.exp(-local / 0.0009)
    phase = 2 * np.pi * np.cumsum(np.where(inside, freq, 0)) / sample_rate
    calls += np.where(inside, np.sin(np.pi * local / length) ** 2 * np.sin(phase), 0)
# Hiss that fades toward high pitches: white noise filtered in the frequency domain
spectrum = np.fft.rfft(rng.normal(0, 1, len(t)))
spectrum *= 1 / (1 + (np.fft.rfftfreq(len(t), 1 / sample_rate) / 25_000) ** 2)
hiss = np.fft.irfft(spectrum, len(t))
df = pd.DataFrame({TIME: t * 1000, SIGNAL: calls + 0.025 * hiss / hiss.std()})

# Plot: reads only df and the constants above
fs = 1000 / np.nanmedian(np.diff(df[TIME]))  # Hz, from the time column in ms
signal = df[SIGNAL].interpolate().fillna(0).to_numpy()  # a missing value is bridged, never fatal
window = max(8, min(round(WINDOW_MS / 1000 * fs), len(signal) // 4))
hop = max(1, round((len(signal) - window) / (N_COLUMNS - 1)))
freqs, times, power = spectrogram(signal, fs=fs, window="hann", nperseg=window, noverlap=window - hop)
times = df[TIME].min() + times * 1000  # window centres, ms
freqs = freqs / 1000  # kHz
power_db = 10 * np.log10(power / power.max() + POWER_FLOOR)
shown = freqs <= MAX_FREQ
freqs, power_db = freqs[shown], power_db[shown]

time_grid, freq_grid = np.meshgrid(times, freqs)
spec = pd.DataFrame({TIME: time_grid.ravel(), FREQUENCY: freq_grid.ravel(), POWER: power_db.ravel()})

# Cell edges: each rectangle spans its own bin, widened by 2 % so no seams show,
# and kept inside the time and frequency ranges of the recording
time_step = times[1] - times[0]
freq_step = freqs[1] - freqs[0]
t_lo, t_hi = df[TIME].min(), df[TIME].max()
f_hi = freqs.max()
spec["t0"] = (spec[TIME] - time_step * 0.51).clip(lower=t_lo)
spec["t1"] = (spec[TIME] + time_step * 0.51).clip(upper=t_hi)
spec["f0"] = (spec[FREQUENCY] - freq_step * 0.51).clip(lower=0)
spec["f1"] = (spec[FREQUENCY] + freq_step * 0.51).clip(upper=f_hi)

# Color scale: strongest level at 0 dB, DYNAMIC_RANGE dB below it at the low end
top = round(float(spec[POWER].max()), 6)  # 0 dB: the strongest cell
bottom = top - DYNAMIC_RANGE
levels = [float(v) for v in np.arange(bottom, top + 1e-9, LEVEL_STEP)]
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
chart = (
    alt.Chart(spec)
    .mark_rect(stroke=None)
    .encode(
        x=alt.X("t0", type="quantitative", title=TIME, scale=alt.Scale(domain=[t_lo, t_hi], nice=False, zero=False)),
        x2=alt.X2("t1"),
        y=alt.Y("f0", type="quantitative", title=FREQUENCY, scale=alt.Scale(domain=[0, f_hi], nice=False)),
        y2=alt.Y2("f1"),
        color=alt.Color(
            POWER.translate(ESCAPE),
            type="quantitative",
            title=POWER,
            scale=alt.Scale(
                domain=[bottom + p * (top - bottom) for p, _ in SEQ_FIELDS],
                range=[c for _, c in SEQ_FIELDS],
                interpolate="rgb",
                clamp=True,
            ),
            legend=alt.Legend(type="gradient", values=levels, gradientLength=330, gradientThickness=16),
        ),
        tooltip=[
            alt.Tooltip(TIME.translate(ESCAPE), type="quantitative", format=".2f", title=TIME),
            alt.Tooltip(FREQUENCY.translate(ESCAPE), type="quantitative", format=".1f", title=FREQUENCY),
            alt.Tooltip(POWER.translate(ESCAPE), type="quantitative", format=".1f", title=POWER),
        ],
    )
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title("Four Calls of a Hunting Bat · spectrogram-basic · python · altair · anyplot.ai", fontSize=14),
    )
    .configure_title(anchor="middle", color=INK)
    .configure_axis(
        labelFontSize=11,
        titleFontSize=13,
        tickSize=6,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        grid=False,
        labelColor=INK_SOFT,
        titleColor=INK,
    )
    .configure_legend(
        labelFontSize=11,
        titleFontSize=13,
        labelOffset=8,
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        padding=8,
    )
    .configure_view(strokeWidth=0, fill=PAGE_BG)
)

# Save outputs
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

# Pad (never crop) the PNG to the 3200 x 1800 landscape target
TARGET_W, TARGET_H = 3200, 1800
img = Image.open(f"plot-{THEME}.png").convert("RGB")
if img.size != (TARGET_W, TARGET_H):
    scale = min(1.0, TARGET_W / img.width, TARGET_H / img.height)
    img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    canvas = Image.new("RGB", (TARGET_W, TARGET_H), PAGE_BG)
    canvas.paste(img, ((TARGET_W - img.width) // 2, (TARGET_H - img.height) // 2))
    canvas.save(f"plot-{THEME}.png")
