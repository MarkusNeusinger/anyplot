"""anyplot.ai
heatmap-chromagram: Music Chromagram (Pitch Class Distribution over Time)
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Updated: 2026-12-31
"""

import math
import os
import re
import sys
from itertools import pairwise

import numpy as np
import pandas as pd


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for fields (colored cells that fill the plot), per theme
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Pop cwd from path so this file (pygal.py) doesn't shadow the pygal package
_p0 = sys.path.pop(0) if sys.path else ""
import cairosvg  # noqa: E402
import pygal  # noqa: E402
from pygal.style import Style  # noqa: E402


sys.path.insert(0, _p0)

# Constants
ENERGY_RANGE = (0.0, 1.0)  # chroma energy is normalised to 0..1


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    if not math.isfinite(t):
        return "none"
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Columns: set these to your table's column names
TIME = "Time (seconds)"  # role: time
PITCH = "Pitch Class"  # role: pitch_class
ENERGY = "Energy"  # role: energy
CHORD = "Chord"  # role: extra
NUMERAL = "Roman numeral"  # role: extra

# Data: C major → G major → A minor → F major chord progression
# Replace this block with your own long table, for example df = pd.read_csv("chromagram.csv")
np.random.seed(42)
pitch_classes = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
n_frames = 80
chroma = np.random.uniform(0.02, 0.12, (len(pitch_classes), n_frames))
for f in range(0, 20):
    chroma[0, f] += np.random.uniform(0.7, 0.95)
    chroma[4, f] += np.random.uniform(0.5, 0.75)
    chroma[7, f] += np.random.uniform(0.55, 0.8)
for f in range(20, 40):
    chroma[7, f] += np.random.uniform(0.7, 0.95)
    chroma[11, f] += np.random.uniform(0.5, 0.75)
    chroma[2, f] += np.random.uniform(0.55, 0.8)
for f in range(40, 60):
    chroma[9, f] += np.random.uniform(0.7, 0.95)
    chroma[0, f] += np.random.uniform(0.5, 0.75)
    chroma[4, f] += np.random.uniform(0.55, 0.8)
for f in range(60, 80):
    chroma[5, f] += np.random.uniform(0.7, 0.95)
    chroma[9, f] += np.random.uniform(0.5, 0.75)
    chroma[0, f] += np.random.uniform(0.55, 0.8)
for f in range(n_frames - 1):
    chroma[:, f + 1] = 0.3 * chroma[:, f] + 0.7 * chroma[:, f + 1]
chroma = np.clip(chroma, 0, 1)

chords = [("C major", "I"), ("G major", "V"), ("A minor", "vi"), ("F major", "IV")]
frame_chord = [chords[f // 20] for f in range(n_frames)]
df = pd.DataFrame(
    {
        TIME: np.tile(np.arange(n_frames) * 0.1, len(pitch_classes)),
        PITCH: np.repeat(pitch_classes, n_frames),
        ENERGY: chroma.ravel(),
        CHORD: [frame_chord[f][0] for _ in pitch_classes for f in range(n_frames)],
        NUMERAL: [frame_chord[f][1] for _ in pitch_classes for f in range(n_frames)],
    }
)

# Plot
lo, hi = ENERGY_RANGE
table = df.pivot_table(index=PITCH, columns=TIME, values=ENERGY, sort=False, dropna=False)
n_rows, n_cols = table.shape
frames = df.drop_duplicates(TIME).reset_index(drop=True)
runs = (frames[CHORD] != frames[CHORD].shift()).cumsum()
chord_regions = [
    (int(g.index[0]), int(g.index[-1]) + 1, f"{g[CHORD].iloc[0]} ({g[NUMERAL].iloc[0]})")
    for _, g in frames.groupby(runs, sort=False)
]

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=IMPRINT_PALETTE,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    opacity="1",
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    font_family="sans-serif",
)

chart = pygal.StackedBar(
    width=3200,
    height=1800,
    style=custom_style,
    title="heatmap-chromagram · python · pygal · anyplot.ai",
    x_title=TIME,
    y_title=PITCH,
    show_legend=False,
    show_x_guides=False,
    show_y_guides=False,
    margin=60,
    margin_right=330,
    margin_top=230,
    spacing=30,
    truncate_label=-1,
    tooltip_border_radius=6,
)
# Frames tile the time axis without the default gaps between bars
chart._series_margin = 0
chart._serie_margin = 0

chart.x_labels = [f"{t:.1f}" if j % 10 == 0 else "" for j, t in enumerate(table.columns)]
chart.y_labels = [{"value": i + 0.5, "label": pitch} for i, pitch in enumerate(table.index)]
chart.y_labels_major = []
# One series per pitch class, first class at the bottom; each cell is one unit tall, colored by its energy
for pitch, row in table.iterrows():
    chart.add(
        pitch,
        [
            {
                "value": 1,
                "color": ramp_color(SEQ_FIELDS, (v - lo) / (hi - lo)),
                "formatter": lambda _, v=v, t=t: f"{t:.1f} s: energy {v:.2f}",
            }
            for t, v in row.items()
        ],
    )

svg = chart.render(is_unicode=True)

# Chord headers above the grid and a colorbar to its right, read from the geometry pygal laid out
plot_x, plot_y = map(float, re.search(r'translate\(([\d.]+), ([\d.]+)\)" class="plot"', svg).groups())
plot_w, plot_h = map(
    float, re.search(r'class="plot"[^>]*>\s*<rect x="0" y="0" width="([\d.]+)" height="([\d.]+)"', svg).groups()
)
cell_w = plot_w / (n_cols + 1.5)  # pygal leaves 1.5 column widths free left of the first bar
plot_x += 1.5 * cell_w
header = ""
for start, end, label in chord_regions:
    x_mid = plot_x + (start + end) / 2 * cell_w
    header += (
        f'<text x="{x_mid}" y="{plot_y - 30}" text-anchor="middle" fill="{INK_MUTED}" '
        f'style="font-size:42px;font-style:italic;font-family:sans-serif">{label}</text>'
    )
    if start > 0:
        x_line = plot_x + start * cell_w
        header += (
            f'<line x1="{x_line}" y1="{plot_y - 8}" x2="{x_line}" y2="{plot_y + plot_h}" stroke="{INK_MUTED}" '
            'stroke-width="2" stroke-dasharray="8,6"/>'
        )
bar_x, bar_w, bar_h = plot_x + n_cols * cell_w + 50, 50, plot_h * 0.85
bar_y = plot_y + (plot_h - bar_h) / 2
stops = "".join(
    f'<stop offset="{1 - p}" stop-color="{c}"/>' for p, c in sorted(SEQ_FIELDS, key=lambda s: s[0], reverse=True)
)
colorbar = (
    f'<defs><linearGradient id="energy-ramp" x1="0" y1="0" x2="0" y2="1">{stops}</linearGradient></defs>'
    f'<rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" fill="url(#energy-ramp)" '
    f'stroke="{INK_MUTED}" stroke-opacity="0.5"/>'
    f'<text x="{bar_x + bar_w / 2}" y="{bar_y - 25}" text-anchor="middle" fill="{INK}" '
    f'style="font-size:44px;font-weight:bold;font-family:sans-serif">{ENERGY}</text>'
)
for frac in (0.0, 0.5, 1.0):
    colorbar += (
        f'<text x="{bar_x + bar_w + 15}" y="{bar_y + frac * bar_h + 14}" fill="{INK}" '
        f'style="font-size:40px;font-family:sans-serif">{hi - frac * (hi - lo):.1f}</text>'
    )
svg = svg.replace("</svg>", f"{header}{colorbar}</svg>")

# Save
with open(f"plot-{THEME}.svg", "w", encoding="utf-8") as f:
    f.write(svg)
cairosvg.svg2png(bytestring=svg.encode("utf-8"), write_to=f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(
        "<!DOCTYPE html>\n<html>\n<head>\n"
        '    <meta charset="utf-8">\n'
        "    <title>heatmap-chromagram - python - pygal - anyplot.ai</title>\n"
        "    <style>\n"
        f"        body {{ margin: 0; display: flex; justify-content: center;"
        f" align-items: center; min-height: 100vh; background: {PAGE_BG}; }}\n"
        "        .chart { margin: 0; }\n"
        "    </style>\n"
        "</head>\n<body>\n"
        '    <figure class="chart" style="width: 100%">\n' + svg + "\n    </figure>\n</body>\n</html>\n"
    )
