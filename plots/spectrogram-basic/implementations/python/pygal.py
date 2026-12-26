"""anyplot.ai
spectrogram-basic: Spectrogram Time-Frequency Heatmap
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-11-21
"""

import os
import re
from itertools import pairwise

import cairosvg
import numpy as np
import pandas as pd
import pygal
from pygal.style import Style
from scipy import signal


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# imprint_seq for fields (colored cells fill the plot): the strongest level is darkest on light, brightest on dark
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(float(t), 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Constants
WINDOW_S = 0.01  # analysis window in seconds, also the hop: windows do not overlap
DB_SPAN = 40  # the color scale runs from 0 dB (the strongest level) down to -DB_SPAN dB
DB_TICK = 10  # color bar tick spacing in dB
FREQ_TICK = 2000  # frequency tick spacing in Hz
TIME_TICK_S = 0.2  # time tick spacing in seconds

# Columns: set these to your table's column names
TIME = "Time (s)"  # role: extra
SIGNAL = "Amplitude"  # role: signal
SAMPLE_RATE = "Sample rate (Hz)"  # role: sample_rate

# Data: replace this block with your own table, for example df = pd.read_csv("recording.csv")
rng = np.random.default_rng(7)
rate = 20000  # Hz
duration = 1.5  # seconds
t = np.arange(int(rate * duration)) / rate
# A lightning whistler: a tone falling from 10 kHz to 1 kHz in 1.2 s, fast at first, starting at 0.15 s
onset, sweep = 0.15, 1.2
progress = np.clip((t - onset) / sweep, 0, 1)
freq_now = 1000 + 9000 * (1 - progress) ** 2
phase = 2 * np.pi * np.cumsum(freq_now) / rate
fade = np.clip(np.minimum(t - onset, onset + sweep - t) / 0.03, 0, 1)
wave = (0.35 + 0.65 * progress) * fade * np.sin(phase)
wave += 0.11 * rng.standard_normal(len(t))
df = pd.DataFrame({TIME: t, SIGNAL: wave, SAMPLE_RATE: rate})

# Plot: reads only df and the constants above
samples = df[SIGNAL].interpolate().bfill().ffill().to_numpy()
fs = float(df[SAMPLE_RATE].iloc[0])
nperseg = round(WINDOW_S * fs)
frequencies, times, spec = signal.stft(samples, fs=fs, nperseg=nperseg, noverlap=0, boundary="zeros", padded=False)
n_time = len(samples) // nperseg  # whole windows only; the window centers fall on 0, 10 ms, 20 ms ...
times = times[:n_time] + df[TIME].iloc[0]
power = np.abs(spec[:, :n_time]) ** 2
power_db = np.clip(10 * np.log10(power / power.max() + 1e-12), -DB_SPAN, 0)  # dB re peak
n_freq = len(frequencies)
freq_step = frequencies[1] - frequencies[0]

# Rows are frequency bins, stacked bottom to top; a row of value 1 sits at y = bin + 0.5 for its bin's frequency
tooltips = [
    [f"{times[j]:.2f} s, {frequencies[i] / 1000:.1f} kHz: {power_db[i, j]:.0f} dB" for j in range(n_time)]
    for i in range(n_freq)
]
colors = [[ramp_color(SEQ_FIELDS, 1 + power_db[i, j] / DB_SPAN) for j in range(n_time)] for i in range(n_freq)]
y_ticks = np.arange(0, frequencies[-1] + 1, FREQ_TICK)
time_every = round(TIME_TICK_S / (times[1] - times[0]))

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_SOFT,
    colors=tuple(IMPRINT_PALETTE),
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    font_family="sans-serif",
    opacity="1",
)

chart = pygal.StackedBar(
    width=3200,
    height=1800,
    style=custom_style,
    title="Lightning Whistler · spectrogram-basic · python · pygal · anyplot.ai",
    x_title=TIME,
    y_title="Frequency (kHz)",
    show_legend=False,
    margin=50,
    margin_top=130,
    margin_right=540,
    truncate_label=-1,
    spacing=40,
    show_x_guides=False,
    show_y_guides=False,
    show_minor_x_labels=False,
    x_labels=[f"{round(float(x), 2):g}" for x in times],
    x_labels_major_every=time_every,
    y_labels=[{"value": float(f) / freq_step + 0.5, "label": f"{f / 1000:g}"} for f in y_ticks],
    range=(0, n_freq),
    css=[
        "file://style.css",
        "file://graph.css",
        "inline:.axis.x text { transform: translate(0, 26px); }",
        "inline:.axis.y text { transform: translate(-14px, 0); }",
        "inline:.rect { stroke-width: 1px; }",
        "inline:.tooltip .x_label { display: none; }",
    ],
)
chart._series_margin = 0  # bars touch: one cell per window, no gaps between them
chart._serie_margin = 0
for i in range(n_freq):
    chart.add(
        f"{frequencies[i] / 1000:.1f} kHz",
        [{"value": 1, "color": colors[i][j], "formatter": lambda _, s=tooltips[i][j]: s} for j in range(n_time)],
    )

# Color bar: one gradient rectangle beside the field, inserted after the field's background rectangle
svg_text = chart.render(is_unicode=True)
background = re.search(r'class="plot"[^>]*>\s*(<rect[^>]*class="background"[^>]*/>)', svg_text)
field_w, field_h = (float(re.search(f'{k}="([\\d.]+)"', background.group(1)).group(1)) for k in ("width", "height"))
bar_x, bar_w = field_w + 60, 50
bar_y, bar_h = field_h * 0.14, field_h * 0.8
stops = "".join(
    f'<stop offset="{1 - pos:.3f}" style="stop-color:{hex_color}"/>' for pos, hex_color in reversed(SEQ_FIELDS)
)
colorbar = (
    f'<defs><linearGradient id="power-ramp" x1="0" y1="0" x2="0" y2="1">{stops}</linearGradient></defs>'
    f'<rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" style="fill:url(#power-ramp)"/>'
    f'<rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" fill="none" stroke="{INK}" stroke-width="2"/>'
)
for db in range(0, -DB_SPAN - 1, -DB_TICK):
    ty = bar_y + bar_h * (-db / DB_SPAN)
    colorbar += (
        f'<line x1="{bar_x + bar_w}" y1="{ty}" x2="{bar_x + bar_w + 12}" y2="{ty}" stroke="{INK}" stroke-width="2"/>'
        f'<text x="{bar_x + bar_w + 24}" y="{ty + 15}" fill="{INK}" style="font-size:40px;font-family:sans-serif">{db}</text>'
    )
colorbar += (
    f'<text x="{bar_x}" y="{bar_y - 40}" fill="{INK}" '
    'style="font-size:40px;font-weight:bold;font-family:sans-serif">Power (dB re peak)</text>'
)
svg_text = svg_text.replace(background.group(1), background.group(1) + colorbar, 1)

# Save
with open(f"plot-{THEME}.svg", "w", encoding="utf-8") as f:
    f.write(svg_text)
cairosvg.svg2png(bytestring=svg_text.encode("utf-8"), write_to=f"plot-{THEME}.png", dpi=72)

with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(
        f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>spectrogram-basic - pygal</title>
    <style>
        body {{ margin: 0; background: {PAGE_BG}; }}
        .chart {{ width: 100%; margin: 0; }}
        .chart svg {{ width: 100%; height: auto; display: block; }}
    </style>
</head>
<body>
    <figure class="chart">
        {svg_text}
    </figure>
</body>
</html>
"""
    )
