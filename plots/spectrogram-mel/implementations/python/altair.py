""" anyplot.ai
spectrogram-mel: Mel-Spectrogram for Audio Analysis
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-05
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

# Imprint palette (the continuous plot below uses the imprint_seq field stops)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

TW, TH = 3200, 1800  # landscape canvas target

# Constants
N_FFT = 2048  # STFT window length in samples
HOP_LENGTH = 512  # samples between frames
DYNAMIC_RANGE_DB = 60  # dB below the peak that still gets a color
HZ_TICKS = [100, 250, 500, 1000, 2000, 4000, 8000]  # Hz labels placed on the mel axis
TONE_HZ = 440  # concert pitch A4, the steady tone the example mixes in
MEL_OF_HZ = 2595.0  # mel(f) = MEL_OF_HZ * log10(1 + f / MEL_CORNER_HZ)
MEL_CORNER_HZ = 700.0

# Columns: set these to your table's column names; the sample rate and the band count repeat on every row
AUDIO_SIGNAL = "Amplitude"  # role: audio_signal
SAMPLE_RATE = "Sample rate (Hz)"  # role: sample_rate
N_MELS = "Mel bands"  # role: n_mels

# Data: replace this block with your own table, for example df = pd.read_csv("audio.csv")
np.random.seed(42)
_rate = 22050
_t = np.linspace(0, 4.0, int(_rate * 4.0), endpoint=False)
# Descending frequency sweep from 1200 Hz with two harmonics
_sweep = np.cumsum(1200 * np.exp(-0.35 * _t)) / _rate
_wave = 0.6 * np.sin(2 * np.pi * _sweep) + 0.3 * np.sin(4 * np.pi * _sweep) + 0.15 * np.sin(6 * np.pi * _sweep)
# Pulsed 440 Hz tone with amplitude modulation
_wave += 0.4 * 0.5 * (1 + np.sin(2 * np.pi * 2.5 * _t)) * np.sin(2 * np.pi * 440 * _t)
# High-frequency chirp burst between 1.5 and 2.5 s
_burst = (_t > 1.5) & (_t < 2.5)
_chirp = np.cumsum(_burst * (2000 + 3000 * (_t - 1.5))) / _rate
_wave += 0.35 * _burst * np.sin(2 * np.pi * _chirp)
# Subtle noise floor
_wave += 0.05 * np.random.randn(_t.size)
df = pd.DataFrame({AUDIO_SIGNAL: _wave, SAMPLE_RATE: _rate, N_MELS: 128})

# Plot: reads only df and the constants above
signal = df[AUDIO_SIGNAL].to_numpy()
# Parameters of the recording and the filter bank: one value repeated on every row, so the first one counts
sample_rate = float(df[SAMPLE_RATE].dropna().iloc[0])
n_mels = int(df[N_MELS].dropna().iloc[0])

# STFT power, one column per frame
window = np.hanning(N_FFT)
n_frames = 1 + (signal.size - N_FFT) // HOP_LENGTH
frames = np.stack([signal[i * HOP_LENGTH : i * HOP_LENGTH + N_FFT] * window for i in range(n_frames)], axis=1)
stft_power = np.abs(np.fft.rfft(frames, axis=0)) ** 2
fft_freqs = np.linspace(0, sample_rate / 2.0, stft_power.shape[0])


# Short helpers: the mel scale and its inverse
def hz_to_mel(f):
    return MEL_OF_HZ * np.log10(1.0 + np.asarray(f) / MEL_CORNER_HZ)


def mel_to_hz(m):
    return MEL_CORNER_HZ * (10.0 ** (np.asarray(m) / MEL_OF_HZ) - 1.0)


# Triangular mel filter bank
mel_points = np.linspace(0, hz_to_mel(sample_rate / 2.0), n_mels + 2)
hz_points = mel_to_hz(mel_points)
filterbank = np.zeros((n_mels, fft_freqs.size))
for i in range(n_mels):
    lo, mid, hi = hz_points[i : i + 3]
    filterbank[i] = np.clip(np.minimum((fft_freqs - lo) / (mid - lo), (hi - fft_freqs) / (hi - mid)), 0, None)

mel_db = 10.0 * np.log10(np.maximum(filterbank @ stft_power, 1e-10))
mel_db -= mel_db.max()
mel_db = np.maximum(mel_db, -DYNAMIC_RANGE_DB)

# One tile per band and frame, tiling the image: bands span half a mel step either side of their center
mel_step = mel_points[1] - mel_points[0]
band_lo_hz = mel_to_hz(mel_points[1:-1] - mel_step / 2)
band_hi_hz = mel_to_hz(mel_points[1:-1] + mel_step / 2)
frame_centers = (np.arange(n_frames) * HOP_LENGTH + N_FFT / 2) / sample_rate
half_hop = HOP_LENGTH / sample_rate / 2
band_idx, frame_idx = np.meshgrid(np.arange(n_mels), np.arange(n_frames), indexing="ij")
T0, T1, F0, F1, DB = "t0", "t1", "f0", "f1", "db"
tiles = pd.DataFrame(
    {
        T0: (frame_centers[frame_idx] - half_hop).ravel().round(4),
        T1: (frame_centers[frame_idx] + half_hop).ravel().round(4),
        F0: band_lo_hz[band_idx].ravel().round(1),
        F1: band_hi_hz[band_idx].ravel().round(1),
        DB: mel_db[band_idx, frame_idx].ravel().round(1),
    }
)

# Event labels chosen by rules over the spectrogram
band_centers_hz = mel_to_hz(mel_points[1:-1])
upper = band_centers_hz > mel_to_hz(mel_points[-1] * 2 / 3)
chirp_band, chirp_frame = np.unravel_index(np.argmax(np.where(upper[:, None], mel_db, -np.inf)), mel_db.shape)
early = frame_centers < frame_centers[-1] / 8
sweep_band, sweep_frame = np.unravel_index(np.argmax(np.where(early[None, :], mel_db, -np.inf)), mel_db.shape)
tone_band = int(np.argmin(np.abs(band_centers_hz - TONE_HZ)))
late = frame_centers > frame_centers[-1] * 0.85
tone_frame = int(np.argmax(np.where(late, mel_db[tone_band], -np.inf)))
events = pd.DataFrame(
    {
        "x": frame_centers[[sweep_frame, chirp_frame, tone_frame]],
        "y": band_centers_hz[[sweep_band, chirp_band, tone_band]],
        "label": ["Harmonic sweep", "Chirp burst", f"{TONE_HZ} Hz tone"],
    }
)

# Chart layers
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
db_hi = tiles[DB].max()
db_lo = db_hi - DYNAMIC_RANGE_DB
y_lo, y_hi = tiles[F0].min(), tiles[F1].max()
ticks = [hz for hz in HZ_TICKS if y_lo <= hz <= y_hi]

spectrogram = (
    alt.Chart(tiles)
    .mark_rect()
    .encode(
        x=alt.X(
            T0,
            type="quantitative",
            title="Time (s)",
            scale=alt.Scale(domain=[tiles[T0].min(), tiles[T1].max()], nice=False),
        ),
        x2=T1,
        y=alt.Y(
            F0,
            type="quantitative",
            title="Frequency (Hz, mel scale)",
            scale=alt.Scale(type="symlog", constant=MEL_CORNER_HZ, domain=[y_lo, y_hi], nice=False),
            axis=alt.Axis(
                values=ticks,
                labelExpr="datum.value >= 1000 ? format(datum.value / 1000, 'd') + 'k' : format(datum.value, 'd')",
            ),
        ),
        y2=F1,
        color=alt.Color(
            DB,
            type="quantitative",
            title="Power (dB)",
            scale=alt.Scale(
                domain=[db_lo + p * (db_hi - db_lo) for p, _ in SEQ_FIELDS],
                range=[c for _, c in SEQ_FIELDS],
                interpolate="rgb",
                clamp=True,
            ),
            legend=alt.Legend(gradientLength=220, gradientThickness=16, offset=12),
        ),
        tooltip=[
            alt.Tooltip(T0, type="quantitative", title="Time (s)", format=".2f"),
            alt.Tooltip(F0, type="quantitative", title="Band from (Hz)", format=".0f"),
            alt.Tooltip(F1, type="quantitative", title="Band to (Hz)", format=".0f"),
            alt.Tooltip(DB, type="quantitative", title="Power (dB)", format=".1f"),
        ],
    )
)

event_points = (
    alt.Chart(events)
    .mark_point(shape="circle", size=90, filled=False, color=INK, strokeWidth=2)
    .encode(x=alt.X("x", type="quantitative"), y=alt.Y("y", type="quantitative"))
)
text_style = {"fontSize": 13, "fontWeight": "bold", "align": "left", "dx": 9, "dy": -9}
event_halo = (
    alt.Chart(events)
    .mark_text(color=PAGE_BG, stroke=PAGE_BG, strokeWidth=4, strokeJoin="round", **text_style)
    .encode(
        x=alt.X("x", type="quantitative"), y=alt.Y("y", type="quantitative"), text=alt.Text("label", type="nominal")
    )
)
event_labels = (
    alt.Chart(events)
    .mark_text(color=INK, **text_style)
    .encode(
        x=alt.X("x", type="quantitative"), y=alt.Y("y", type="quantitative"), text=alt.Text("label", type="nominal")
    )
)

chart = (
    alt.layer(spectrogram, event_points, event_halo, event_labels)
    .properties(
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title("spectrogram-mel · python · altair · anyplot.ai", fontSize=16, anchor="start", offset=10),
    )
    .configure_view(strokeWidth=0, fill=PAGE_BG)
    .configure_axis(
        labelFontSize=11,
        titleFontSize=13,
        grid=False,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
    )
    .configure_title(color=INK)
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=11,
        titleFontSize=12,
        padding=8,
    )
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
