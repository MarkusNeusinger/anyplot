"""anyplot.ai
area-mountain-panorama: Mountain Panorama Profile with Labeled Peaks
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (Imprint palette, theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
SKY = "#D3E3EC" if THEME == "light" else "#1B2A3D"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: position 1 is the ridgeline, position 2 marks the summits
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Semantic rock tones: a dark solid silhouette in front of a lighter, hazier range that fades toward the sky
SILHOUETTE = "#2E3B37" if THEME == "light" else "#3F514B"
DEPTH_RANGE = "#A9B5B0" if THEME == "light" else "#2A3430"

# Constants
COMPASS = {135: "SE", 150: "SSE", 165: "SSW", 180: "S"}  # compass names at their bearings, shown as x tick labels
VIEW = (120.0, 182.0)  # bearing range of the panorama, looking south from the Gurten above Bern
ROW_SHARES = [
    0.89,
    0.925,
    0.96,
    0.995,
    1.03,
    1.065,
    1.10,
    1.147,
]  # label rows as shares of the tallest summit; the last is the anchor summit's
CHAR_DEG = 0.42  # label width per character in degrees at 32 px text
LABEL_H = (-0.019, 0.014)  # label block extent around its row, as shares of the tallest summit
LABEL_DX = 0.82  # degrees: pygal prints a label one font size right of its point, so the point sits left of the text
LABEL_DY = 0.0175  # share of the tallest summit: the same offset downwards, so the baseline lands on the label row

# Columns: set these to your table's column names
ANGLE = "Bearing (°)"  # role: angle_deg
ELEVATION = "Elevation (m)"  # role: elevation_m
PEAK = "Peak"  # role: peak
SUMMIT = "Summit elevation (m)"  # role: extra
DEPTH = "Background range (m)"  # role: extra
FOCAL = "Anchor summit"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("panorama.csv")
# One row per skyline sample; summit rows carry the peak name, the anchor summit is flagged.
rng = np.random.default_rng(42)
peaks = [  # Bernese Oberland (Switzerland): bearing from the Gurten above Bern, looking south, and elevation
    ("Schreckhorn", 126.4, 4078),
    ("Finsteraarhorn", 129.9, 4274),
    ("Eiger", 132.4, 3967),
    ("Mönch", 134.4, 4107),
    ("Jungfrau", 137.9, 4158),
    ("Silberhorn", 138.8, 3695),
    ("Grosshorn", 142.5, 3754),
    ("Gspaltenhorn", 145.2, 3437),
    ("Blümlisalp", 153.7, 3660),
    ("Doldenhorn", 158.4, 3638),
    ("Altels", 159.6, 3629),
    ("Balmhorn", 161.2, 3698),
    ("Wildstrubel", 176.2, 3244),
]
# Asymmetric tent functions: a distinct right/left slope ratio per summit
asym = [0.60, 0.80, 0.55, 0.75, 0.65, 0.85, 0.50, 0.70, 0.60, 0.90, 0.65, 0.75, 0.80]
base = np.linspace(*VIEW, 1025)
angle = np.union1d(base, [pos for _, pos, _ in peaks])


def midpoint_displacement(start, end, amp):
    """Fractal ridge on the 1025-point base grid, interpolated onto the sample angles."""
    line = np.zeros(len(base))
    line[0], line[-1] = start, end
    step = len(base) - 1
    while step > 1:
        half = step // 2
        for i in range(0, len(base) - step, step):
            line[i + half] = (line[i] + line[i + step]) / 2.0 + rng.normal() * amp
        amp *= 0.62
        step = half
    return np.interp(angle, base, line)


ridge = np.clip(midpoint_displacement(3100.0, 3000.0, 310.0), 2750.0, 3450.0)
for (_, pos, elev), ratio in zip(peaks, asym, strict=False):
    left_w = 0.9 + (elev - 3000) / 1000.0
    width = np.where(angle <= pos, left_w, left_w * ratio)
    ridge = np.maximum(ridge, 2600.0 + (elev - 2600.0) * np.maximum(0.0, 1.0 - np.abs(angle - pos) / width))
ridge += rng.normal(size=len(angle)) * 18.0
for _, pos, elev in peaks:  # keep each summit the local apex despite the noise
    near = np.abs(angle - pos) < 0.35
    ridge[near] = np.minimum(ridge[near], elev - 2.0)
depth = np.clip(midpoint_displacement(3300.0, 3200.0, 240.0), 3050.0, 3650.0) + rng.normal(size=len(angle)) * 10.0

df = pd.DataFrame({ANGLE: angle, ELEVATION: ridge, DEPTH: depth, PEAK: None, SUMMIT: np.nan, FOCAL: False})
for name, pos, elev in peaks:
    df.loc[df[ANGLE] == pos, [ELEVATION, PEAK, SUMMIT]] = [float(elev), name, float(elev)]
df.loc[df[PEAK] == "Jungfrau", FOCAL] = True

# Plot: reads only df and the constants above
summits = df.dropna(subset=[SUMMIT])
x_min, x_max = df[ANGLE].min(), df[ANGLE].max()
y_floor = np.floor((min(df[ELEVATION].min(), df[DEPTH].min()) - 300) / 100) * 100
tallest = df[ELEVATION].max()
ROW_LEVELS = [share * tallest for share in ROW_SHARES]
label_h = (LABEL_H[0] * tallest, LABEL_H[1] * tallest)
label_dy = LABEL_DY * tallest
y_ceil = ROW_LEVELS[-1] + 0.06 * tallest
title = "Bernese Oberland · area-mountain-panorama · python · pygal · anyplot.ai"

# Label layout: each label hangs right or left of a vertical leader at the summit. Every peak has a set of candidate
# (row, side) boxes; a few passes of min-conflicts search settle on one box per peak with no label or leader crossing


def crossings(a, b):
    """Count the label/label and leader/label overlaps between two boxes (x0, x1, y0, y1, leader_x, leader_y0)."""
    both = a[0] < b[1] and b[0] < a[1] and a[2] < b[3] and b[2] < a[3]
    a_leader = b[0] < a[4] < b[1] and a[5] < b[3] and b[2] < a[2]
    b_leader = a[0] < b[4] < a[1] and b[5] < a[3] and a[2] < b[2]
    return int(both) + int(a_leader) + int(b_leader)


candidates = []  # per peak: [(box, cost)], the preferred (low row, right side) first
for _, p in summits.iterrows():
    w = max(len(p[PEAK]), len(f"{p[ELEVATION]:,.0f} m")) * CHAR_DEG
    options = [(ROW_LEVELS[-1], 1)] if p[FOCAL] else [(r, side) for r in ROW_LEVELS[:-1] for side in (1, -1)]
    cands = []
    for row, side in options:
        x0, x1 = (p[ANGLE], p[ANGLE] + w) if side == 1 else (p[ANGLE] - w, p[ANGLE])
        y0, y1 = row + label_h[0], row + label_h[1]
        ridge_max = df.loc[df[ANGLE].between(x0 - 0.3, x1 + 0.3), ELEVATION].max()  # the label must clear the skyline
        cost = 9 * int(x0 < x_min or x1 > x_max or y0 < max(p[ELEVATION], ridge_max) + 0.014 * tallest)
        cands.append(((x0 - 0.3, x1 + 0.3, y0, y1, p[ANGLE], p[ELEVATION] + 0.01 * tallest, row, side), cost))
    candidates.append(cands)
choice = [0] * len(candidates)
for _ in range(30):
    for i, cands in enumerate(candidates):
        score = [
            cost * 100
            + 100 * sum(crossings(box, candidates[j][choice[j]][0]) for j in range(len(choice)) if j != i)
            + k
            for k, (box, cost) in enumerate(cands)
        ]
        choice[i] = score.index(min(score))
layout = {i: candidates[i][c][0][6:] for i, c in enumerate(choice)}  # peak -> (row, side)

CANVAS_W, CANVAS_H = 3200, 1800
font = "DejaVu Sans, Helvetica, Arial, sans-serif"
custom_style = Style(
    background=PAGE_BG,
    plot_background=SKY,
    foreground=INK_SOFT,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(DEPTH_RANGE, SILHOUETTE, IMPRINT_PALETTE[0], IMPRINT_PALETTE[1], INK_SOFT, INK, INK, INK, INK, INK),
    font_family=font,
    title_font_family=font,
    label_font_family=font,
    major_label_font_family=font,
    value_font_family=font,
    tooltip_font_family=font,
    title_font_size=62,
    label_font_size=44,
    major_label_font_size=44,
    value_font_size=36,
    value_label_font_family=font,
    value_label_font_size=32,
    value_colors=(INK,) * 10,
    legend_font_size=44,
    tooltip_font_size=30,
    stroke_width=2,
    opacity="1",
    opacity_hover=".85",
    transition="200ms ease-in",
)

tick = 5 * 10 ** np.floor(np.log10((y_ceil - y_floor) / 4))  # a round y tick step for any scale
chart = pygal.XY(
    width=CANVAS_W,
    height=CANVAS_H,
    style=custom_style,
    title=title,
    y_title=ELEVATION,
    x_title="Bearing from Bern, looking south (°)",
    show_legend=False,
    show_x_guides=False,
    show_y_guides=True,
    x_labels=list(COMPASS),
    x_value_formatter=lambda v: COMPASS.get(round(v), f"{v:.0f}°"),
    y_labels=list(np.arange(np.ceil(y_floor / tick) * tick, y_ceil, tick)),
    value_formatter=lambda v: f"{v:,.0f}",
    margin_left=60,
    margin_right=60,
    margin_top=40,
    margin_bottom=30,
    xrange=(x_min, x_max),
    range=(y_floor, y_ceil),
    fill=True,
    show_dots=False,
    stroke_style={"width": 2},
    truncate_label=-1,
    allow_interruptions=True,
    css=[
        "file://style.css",
        "file://graph.css",
        "inline:.text-overlay .serie-6 text, .text-overlay .serie-7 text { text-anchor: start; }",
        "inline:.text-overlay .serie-8 text, .text-overlay .serie-9 text { text-anchor: end; }",
    ],
    print_labels=True,
    print_values=False,
)

samples = df[[ANGLE, ELEVATION, DEPTH]].to_numpy(dtype=float)
chart.add("Background range", [{"value": (a, d)} for a, _, d in samples])
chart.add("Silhouette", [{"value": (a, e)} for a, e, _ in samples])
chart.add("Ridgeline", [{"value": (a, e)} for a, e, _ in samples], fill=False, stroke_style={"width": 3})
chart.add(
    "Peaks",
    [{"value": (row[ANGLE], row[ELEVATION])} for _, row in summits.iterrows()],
    show_dots=True,
    dots_size=9,
    stroke=False,
    fill=False,
)

# Leaders, names and elevations are series too: a polyline per summit (None breaks the line)
leaders, focal_leader = [], []
for i, (_, p) in enumerate(summits.iterrows()):
    seg = [(p[ANGLE], p[ELEVATION] + 0.01 * tallest), (p[ANGLE], layout[i][0] + label_h[0]), None]
    (focal_leader if p[FOCAL] else leaders).extend(seg)
chart.add("Leaders", leaders, fill=False, stroke_style={"width": 1.5})
chart.add("Anchor leader", focal_leader, fill=False, stroke_style={"width": 3})
for side in (1, -1):  # pygal anchors the text one font size right of the point: text start (right) or end (left)
    pad = 0.15 * side - LABEL_DX
    mine = [(i, p) for i, (_, p) in enumerate(summits.iterrows()) if layout[i][1] == side]
    chart.add(
        f"Names {side}",
        [{"value": (p[ANGLE] + pad, layout[i][0] + label_dy), "label": p[PEAK]} for i, p in mine],
        fill=False,
        stroke=False,
        show_dots=True,
        dots_size=0.5,
    )
    chart.add(
        f"Elevations {side}",
        [{"value": (p[ANGLE] + pad, layout[i][0]), "label": f"{p[ELEVATION]:,.0f} m"} for i, p in mine],
        fill=False,
        stroke=False,
        show_dots=True,
        dots_size=0.5,
    )

chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
