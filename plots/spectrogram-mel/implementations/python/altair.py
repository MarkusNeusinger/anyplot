"""anyplot.ai
spectrogram-mel: Mel-Spectrogram for Audio Analysis
Library: altair 6.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-06-03
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint continuous ramp for colored cells that fill the plot (fields), as (position, hex) stops
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
DYNAMIC_RANGE_DB = 60  # power below the peak by more than this is drawn at the low end of the ramp
EVENT_SPLIT = 4  # an event band is a fraction 1/EVENT_SPLIT of the frequency or time range

# Columns: set these to your table's column names
TIME_START = "Time start (s)"  # role: extra
TIME_END = "Time end (s)"  # role: extra
FREQ_LOW = "Band lower edge (Hz)"  # role: extra
FREQ_HIGH = "Band upper edge (Hz)"  # role: extra
POWER = "Power (dB)"  # role: audio_signal
SAMPLE_RATE = "Sample rate (Hz)"  # role: sample_rate
N_MELS = "Mel bands"  # role: n_mels

# Data: replace this block with your own tile table, one row per mel band and frame, for example df = pd.read_csv("mel.csv")
np.random.seed(42)
sample_rate = 22050
duration = 4.0
n_samples = int(sample_rate * duration)
t = np.linspace(0, duration, n_samples, endpoint=False)

# Descending frequency sweep with harmonics
sweep_freq = np.cumsum(1200 * np.exp(-0.35 * t)) / sample_rate
signal = 0.6 * np.sin(2 * np.pi * sweep_freq)
signal += 0.3 * np.sin(2 * np.pi * 2 * sweep_freq)
signal += 0.15 * np.sin(2 * np.pi * 3 * sweep_freq)

# Pulsed 440 Hz tone (A4) with amplitude modulation
envelope = 0.5 * (1 + np.sin(2 * np.pi * 2.5 * t))
signal += 0.4 * envelope * np.sin(2 * np.pi * 440 * t)

# High-frequency chirp burst in the 1.5-2.5 s window
chirp_mask = (t > 1.5) & (t < 2.5)
chirp_phase = np.cumsum(chirp_mask * (2000 + 3000 * (t - 1.5))) / sample_rate
signal += 0.35 * chirp_mask * np.sin(2 * np.pi * chirp_phase)

# Subtle noise floor
signal += 0.05 * np.random.randn(n_samples)

# Short-time Fourier transform: power per frequency bin and frame
n_fft = 2048
hop_length = 512
window = np.hanning(n_fft)
n_freq_bins = n_fft // 2 + 1
n_frames = 1 + (n_samples - n_fft) // hop_length
frames = np.stack([signal[i * hop_length : i * hop_length + n_fft] * window for i in range(n_frames)], axis=1)
stft_power = np.abs(np.fft.rfft(frames, axis=0)) ** 2

# Mel filter bank (triangular filters, equal steps on the mel scale)
n_mels = 128
f_max = sample_rate / 2.0
mel_max = 2595.0 * np.log10(1.0 + f_max / 700.0)
mel_edges = np.linspace(0, mel_max, n_mels + 2)
hz_edges = 700.0 * (10.0 ** (mel_edges / 2595.0) - 1.0)
fft_freqs = np.linspace(0, f_max, n_freq_bins)
lower, centre, upper = hz_edges[:-2, None], hz_edges[1:-1, None], hz_edges[2:, None]
filterbank = np.clip(
    np.minimum((fft_freqs - lower) / (centre - lower), (upper - fft_freqs) / (upper - centre)), 0.0, None
)

mel_spec = np.maximum(filterbank @ stft_power, 1e-10)
mel_spec_db = 10.0 * np.log10(mel_spec)
mel_spec_db -= mel_spec_db.max()
mel_spec_db = np.maximum(mel_spec_db, -80.0)

# One tile per mel band and every second frame
frame_step = 2
time_idx = np.arange(0, n_frames, frame_step)
time_start = time_idx * hop_length / sample_rate
time_width = frame_step * hop_length / sample_rate
band, frame = np.meshgrid(np.arange(n_mels), np.arange(len(time_idx)), indexing="ij")
df = pd.DataFrame(
    {
        TIME_START: time_start[frame.ravel()].round(4),
        TIME_END: (time_start[frame.ravel()] + time_width).round(4),
        FREQ_LOW: np.maximum(hz_edges[band.ravel()], 20.0).round(1),
        FREQ_HIGH: hz_edges[band.ravel() + 2].round(1),
        POWER: mel_spec_db[band.ravel(), time_idx[frame.ravel()]].round(1),
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
t_lo, t_hi = df[TIME_START].min(), df[TIME_END].max()
f_lo, f_hi = df[FREQ_LOW].min(), df[FREQ_HIGH].max()
p_hi = df[POWER].max()
ramp_lo = max(df[POWER].min(), p_hi - DYNAMIC_RANGE_DB)
ramp_domain = [ramp_lo + p * (p_hi - ramp_lo) for p, _ in SEQ_FIELDS]
f_mid = df[[FREQ_LOW, FREQ_HIGH]].mean(axis=1)


def loudest(mask, label):
    """Loudest tile inside the mask, as one annotation row at its time and band centre."""
    if not mask.any():
        return []
    tile = df[mask].loc[df[mask][POWER].idxmax()]
    return [{"x": tile[TIME_START], "y": float(np.sqrt(tile[FREQ_LOW] * tile[FREQ_HIGH])), "label": label}]


high_band = df[FREQ_LOW] > f_hi / EVENT_SPLIT
low_band = df[FREQ_HIGH] < f_hi / (EVENT_SPLIT * 5)
t_frac = (df[TIME_START] - t_lo) / (t_hi - t_lo)
annotations = pd.DataFrame(
    loudest(~high_band & ~low_band & (t_frac < 1 / EVENT_SPLIT), "Harmonic Sweep")
    + loudest(high_band & (t_frac > 0.3) & (t_frac < 0.7), "Chirp Burst")
    + loudest(low_band & (t_frac < 0.2), "440 Hz Tone"),
    columns=["x", "y", "label"],
)

spectrogram = (
    alt.Chart(df)
    .mark_rect()
    .encode(
        x=alt.X(
            TIME_START.translate(ESCAPE),
            type="quantitative",
            title="Time (s)",
            scale=alt.Scale(domain=[t_lo, t_hi], nice=False),
            axis=alt.Axis(tickCount=8, tickSize=5, labelColor=INK_SOFT, titleColor=INK),
        ),
        x2=TIME_END.translate(ESCAPE),
        y=alt.Y(
            FREQ_LOW.translate(ESCAPE),
            type="quantitative",
            title="Frequency (Hz)",
            scale=alt.Scale(type="log", domain=[f_lo, f_hi], nice=False),
            axis=alt.Axis(
                values=[50, 100, 200, 500, 1000, 2000, 5000, 10000],
                tickSize=5,
                labelColor=INK_SOFT,
                titleColor=INK,
                labelExpr="datum.value >= 1000 ? format(datum.value / 1000, '.0f') + 'k' : format(datum.value, '.0f')",
            ),
        ),
        y2=FREQ_HIGH.translate(ESCAPE),
        color=alt.Color(
            POWER.translate(ESCAPE),
            type="quantitative",
            scale=alt.Scale(domain=ramp_domain, range=[c for _, c in SEQ_FIELDS], interpolate="rgb", clamp=True),
            legend=alt.Legend(
                title=POWER,
                labelColor=INK_SOFT,
                titleColor=INK,
                gradientLength=180,
                gradientThickness=14,
                titlePadding=8,
                offset=10,
            ),
        ),
        tooltip=[
            alt.Tooltip(TIME_START.translate(ESCAPE), type="quantitative", title="Time (s)", format=".2f"),
            alt.Tooltip(FREQ_LOW.translate(ESCAPE), type="quantitative", title="Band low (Hz)", format=".0f"),
            alt.Tooltip(FREQ_HIGH.translate(ESCAPE), type="quantitative", title="Band high (Hz)", format=".0f"),
            alt.Tooltip(POWER.translate(ESCAPE), type="quantitative", title=POWER, format=".1f"),
        ],
    )
)

annotation_labels = (
    alt.Chart(annotations)
    .mark_text(fontSize=11, fontWeight="bold", color=INK, strokeWidth=0.8, stroke=PAGE_BG, align="left", dx=9, dy=-6)
    .encode(x=alt.X("x:Q"), y=alt.Y("y:Q"), text="label:N")
)

annotation_marks = (
    alt.Chart(annotations)
    .mark_point(shape="triangle-right", size=70, color=INK, strokeWidth=1.5, stroke=PAGE_BG, filled=True)
    .encode(x=alt.X("x:Q"), y=alt.Y("y:Q"))
)

chart = (
    alt.layer(spectrogram, annotation_marks, annotation_labels)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            "spectrogram-mel · python · altair · anyplot.ai",
            subtitle="Synthesized signal: frequency sweep with harmonics, pulsed 440 Hz tone, and chirp burst",
            fontSize=16,
            subtitleFontSize=11,
            subtitleColor=INK_SOFT,
            anchor="start",
            offset=10,
            color=INK,
        ),
    )
    .configure_axis(
        labelFontSize=10,
        titleFontSize=12,
        grid=False,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelPadding=4,
        titlePadding=8,
    )
    .configure_view(strokeWidth=0, fill=PAGE_BG)
    .configure_title(color=INK)
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=11,
        padding=8,
    )
    .configure(font="Helvetica Neue, Helvetica, Arial, sans-serif", background=PAGE_BG)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

# Fit-to-canvas block: only a chart that misses 3200 x 1800 lands here
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
