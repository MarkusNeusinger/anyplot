""" anyplot.ai
heatmap-chromagram: Music Chromagram (Pitch Class Distribution over Time)
Library: pygal 3.1.3 | Python 3.14.11
Quality: 87/100 | Updated: 2026-12-31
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
table = df.pivot_table(index=PITCH, columns=TIME, values=ENERGY, sort=False, dropna=False)
pitch_rows = table.index.tolist()  # first pitch class is the first series, so it sits at the bottom
frames = df.drop_duplicates(TIME).reset_index(drop=True)
runs = (frames[CHORD] != frames[CHORD].shift()).cumsum()
chord_regions = [
    {"start": int(g.index[0]), "label": f"{g[CHORD].iloc[0]} ({g[NUMERAL].iloc[0]})"}
    for _, g in frames.groupby(runs, sort=False)
]
frame_step = float(frames[TIME].diff().median())
duration = len(frames) * frame_step
lo, hi = ENERGY_RANGE

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=IMPRINT_PALETTE,
    opacity="1",
    opacity_hover="0.8",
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
    show_x_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    x_labels=[f"{t:.1f} s" for t in table.columns],
    y_labels=[{"value": i + 0.5, "label": row} for i, row in enumerate(pitch_rows)],
    range=(0, len(pitch_rows)),
    margin=60,
    margin_top=100,
    margin_right=420,
    spacing=40,
)
chart._series_margin = 0  # frames tile the time axis without a gap
chart._serie_margin = 0

# One series per pitch class, one unit tall per frame, colored by its energy
for pitch in pitch_rows:
    chart.add(
        pitch,
        [
            {
                "value": 1,
                "color": ramp_color(SEQ_FIELDS, (v - lo) / (hi - lo)),
                "formatter": lambda _, v=v: f"{ENERGY} {v:.2f}",
            }
            for v in table.loc[pitch]
        ],
    )

svg = chart.render(is_unicode=True)

# Geometry of the drawn cells, read back from pygal's SVG, so every extra below stands on a cell edge
plot_x, plot_y = (float(n) for n in re.search(r'translate\((\S+), (\S+)\)" class="plot"', svg).groups())
cells = [
    tuple(float(n) for n in m)
    for m in re.findall(r'<rect x="(\S+)" y="(\S+)" rx="0" ry="0" width="(\S+)" height="(\S+)" class="rect', svg)
]
n_cols = table.shape[1]
cell_w = cells[0][2]
col_x = [plot_x + c[0] for c in cells[:n_cols]]
grid_left, grid_right = col_x[0], col_x[-1] + cell_w
grid_top = plot_y + cells[-n_cols][1]
grid_bottom = plot_y + cells[0][1] + cells[0][3]
grid_h = grid_bottom - grid_top

extras = ['<g pointer-events="none" font-family="sans-serif">']
# Chord headers and dashed dividers on the first cell of each new chord
for reg in chord_regions:
    x_start = col_x[reg["start"]]
    x_end = grid_right if reg is chord_regions[-1] else col_x[chord_regions[chord_regions.index(reg) + 1]["start"]]
    extras.append(
        f'<text x="{(x_start + x_end) / 2:.2f}" y="{grid_top - 28:.2f}" text-anchor="middle" fill="{INK_MUTED}" '
        f'font-size="44" font-weight="bold" font-style="italic">{reg["label"]}</text>'
    )
    if reg["start"] > 0:
        extras.append(
            f'<line x1="{x_start:.2f}" y1="{grid_top - 8:.2f}" x2="{x_start:.2f}" y2="{grid_bottom + 8:.2f}" '
            f'stroke="{INK_MUTED}" stroke-width="3" stroke-dasharray="10,8"/>'
        )
# Time ticks at whole seconds, on the cell edges
for sec in range(int(duration) + 1):
    x_tick = grid_left + sec / frame_step * cell_w
    extras.append(
        f'<line x1="{x_tick:.2f}" y1="{grid_bottom:.2f}" x2="{x_tick:.2f}" y2="{grid_bottom + 14:.2f}" '
        f'stroke="{INK_MUTED}" stroke-width="3"/>'
        f'<text x="{x_tick:.2f}" y="{grid_bottom + 62:.2f}" text-anchor="middle" fill="{INK}" font-size="44">{sec}</text>'
    )
# Color bar for the energy scale, high at the top
cb_w, cb_h, n_seg = 54, grid_h * 0.8, 80
cb_x, cb_y = grid_right + 70, grid_top + (grid_h - grid_h * 0.8) / 2
for s in range(n_seg):
    extras.append(
        f'<rect x="{cb_x:.2f}" y="{cb_y + s * cb_h / n_seg:.2f}" width="{cb_w}" height="{cb_h / n_seg + 1:.2f}" '
        f'fill="{ramp_color(SEQ_FIELDS, 1 - s / (n_seg - 1))}"/>'
    )
extras.append(
    f'<rect x="{cb_x:.2f}" y="{cb_y:.2f}" width="{cb_w}" height="{cb_h:.2f}" fill="none" stroke="{INK_MUTED}" '
    f'stroke-width="2"/>'
)
for frac in (0.0, 0.5, 1.0):
    extras.append(
        f'<text x="{cb_x + cb_w + 16:.2f}" y="{cb_y + frac * cb_h + 15:.2f}" fill="{INK}" font-size="44">'
        f"{hi - frac * (hi - lo):.1f}</text>"
    )
extras.append(
    f'<text x="{cb_x + cb_w / 2:.2f}" y="{cb_y - 62:.2f}" text-anchor="middle" fill="{INK}" font-size="44" '
    f'font-weight="bold">{ENERGY}</text></g>'
)
overlay_at = svg.rindex("<g", 0, svg.index('class="plot overlay"'))
svg = svg[:overlay_at] + "".join(extras) + svg[overlay_at:]

# Save
with open(f"plot-{THEME}.svg", "w", encoding="utf-8") as f:
    f.write(svg)
cairosvg.svg2png(bytestring=svg.encode("utf-8"), write_to=f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(
        "<!DOCTYPE html>\n<html>\n<head>\n"
        '    <meta charset="utf-8">\n'
        "    <title>heatmap-chromagram - python - pygal - anyplot.ai</title>\n"
        f"    <style>body {{ margin: 0; background: {PAGE_BG}; }} figure {{ margin: 0; width: 100%; }}</style>\n"
        "</head>\n<body>\n"
        "    <figure>\n" + svg + "\n    </figure>\n</body>\n</html>\n"
    )
