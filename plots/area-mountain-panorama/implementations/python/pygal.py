""" anyplot.ai
area-mountain-panorama: Mountain Panorama Profile with Labeled Peaks
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-05
"""

import functools
import os
import re

import cairosvg
import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (Imprint palette, theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
SKY_TOP = "#BDD8EC" if THEME == "light" else "#1B2A3D"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "#D9D6CC" if THEME == "light" else "#3A3A35"

# Imprint palette: position 1 is the ridgeline, position 2 marks the summits
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Semantic rock tones: a dark solid silhouette in front of a lighter, hazier range that fades toward the sky
SILHOUETTE = "#2E3B37" if THEME == "light" else "#3F514B"
DEPTH_RANGE = "#A9B5B0" if THEME == "light" else "#2A3430"

# Constants
COMPASS = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
LABEL_TIERS = 3  # staggered label heights for the non-anchor summits; the anchor gets a tier of its own
TIER_STEP = 190  # meters between label tiers
LABEL_GAP = 24  # minimum horizontal gap between two labels on one tier, in pixels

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
peaks = [  # Bernese Oberland seen from Bern, looking south-east: true bearing (°) and elevation (m)
    ("Schreckhorn", 127.9, 4078),
    ("Finsteraarhorn", 131.4, 4274),
    ("Eiger", 134.1, 3967),
    ("Mönch", 135.9, 4107),
    ("Jungfrau", 139.3, 4158),
    ("Silberhorn", 140.5, 3695),
    ("Grosshorn", 146.9, 3754),
    ("Gspaltenhorn", 151.0, 3437),
    ("Blüemlisalp", 153.8, 3660),
    ("Doldenhorn", 157.5, 3638),
    ("Balmhorn", 162.1, 3698),
    ("Altels", 164.6, 3629),
    ("Wildstrubel", 174.3, 3244),
]
# Asymmetric tent functions: a distinct right/left slope ratio per summit
asym = [0.60, 0.80, 0.55, 0.75, 0.65, 0.85, 0.50, 0.70, 0.60, 0.90, 0.65, 0.75, 0.80]
view = (123.0, 179.0)
unit = (view[1] - view[0]) / 280.0  # flank widths are scaled to the width of the view
base = np.linspace(*view, 1025)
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


ridge = np.clip(midpoint_displacement(3100.0, 3000.0, 310.0), 2750.0, 3350.0)
# Each stretch of ridge between two summits sinks, shape kept, until it stays 250 m below the lower of them
# (the background range 100 m below), so a low summit still rises clear of the skyline around it
positions = np.array([pos for _, pos, _ in peaks])
elevations = np.array([elev for _, _, elev in peaks], dtype=float)
saddle_tops = np.minimum(np.r_[elevations[0], elevations], np.r_[elevations, elevations[-1]]) - 250.0
stretch = np.searchsorted(positions, angle)
for k, top in enumerate(saddle_tops):
    ridge[stretch == k] -= max(0.0, ridge[stretch == k].max(initial=-np.inf) - top)
for (_, pos, elev), ratio in zip(peaks, asym, strict=False):
    left_w = unit * (5.0 + (elev - 3000) / 220.0)
    width = np.where(angle <= pos, left_w, left_w * ratio)
    ridge = np.maximum(ridge, 2600.0 + (elev - 2600.0) * np.maximum(0.0, 1.0 - np.abs(angle - pos) / width))
ridge += rng.normal(size=len(angle)) * 18.0
for _, pos, elev in peaks:  # keep each summit the local apex despite the noise
    near = np.abs(angle - pos) < 1.2 * unit
    ridge[near] = np.minimum(ridge[near], elev - 2.0)
depth = np.clip(midpoint_displacement(3300.0, 3200.0, 240.0), 3050.0, 3650.0) + rng.normal(size=len(angle)) * 10.0
for k, top in enumerate(saddle_tops):
    depth[stretch == k] -= max(0.0, depth[stretch == k].max(initial=-np.inf) - (top + 150.0))

df = pd.DataFrame({ANGLE: angle, ELEVATION: ridge, DEPTH: depth, PEAK: None, SUMMIT: np.nan, FOCAL: False})
for name, pos, elev in peaks:
    df.loc[df[ANGLE] == pos, [ELEVATION, PEAK, SUMMIT]] = [float(elev), name, float(elev)]
df.loc[df[PEAK] == "Jungfrau", FOCAL] = True

# Plot: reads only df and the constants above
summits = df.dropna(subset=[SUMMIT]).sort_values(ANGLE)
x_min, x_max = df[ANGLE].min(), df[ANGLE].max()
tallest = summits[ELEVATION].max()
y_floor = int(np.floor((min(df[ELEVATION].min(), df[DEPTH].min()) - 300) / 100) * 100)
y_ceil = tallest + TIER_STEP * (LABEL_TIERS + 1) + 120
y_ticks = list(range(int(np.ceil(y_floor / 500) * 500), int(y_ceil) + 1, 500))

# Compass bearings every 22.5° that fall inside the view, as native pygal x labels
compass_ticks = [
    {"value": k * 22.5, "label": COMPASS[k % len(COMPASS)]}
    for k in range(int(np.ceil(x_min / 22.5)), int(np.floor(x_max / 22.5)) + 1)
]

title = "Bernese Oberland · area-mountain-panorama · python · pygal · anyplot.ai"
subtitle = f"{len(summits)} peaks seen from Bern, looking south-east"
focal = summits[summits[FOCAL]]
if len(focal):
    subtitle += f" · anchor: {focal[PEAK].iloc[0]} ({focal[ELEVATION].iloc[0]:,.0f} m)"

CANVAS_W, CANVAS_H = 3200, 1800
font = "DejaVu Sans, Helvetica, Arial, sans-serif"
custom_style = Style(
    background=PAGE_BG,
    plot_background="url(#skyGrad)",
    foreground=INK_SOFT,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=GRID,
    major_guide_stroke_color=GRID,
    colors=(DEPTH_RANGE, SILHOUETTE, IMPRINT_PALETTE[0], IMPRINT_PALETTE[1]),
    font_family=font,
    title_font_family=font,
    label_font_family=font,
    major_label_font_family=font,
    tooltip_font_family=font,
    title_font_size=54,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    tooltip_font_size=30,
    stroke_width=2,
    opacity="1",
    opacity_hover=".85",
    transition="200ms ease-in",
)

chart = pygal.XY(
    width=CANVAS_W,
    height=CANVAS_H,
    style=custom_style,
    title=f"{title}\n{subtitle}",
    y_title=ELEVATION,
    y_labels=y_ticks,
    x_labels=compass_ticks,
    show_legend=False,
    show_x_guides=False,
    show_y_guides=True,
    value_formatter=lambda v: f"{v:,.0f}",
    margin_left=60,
    margin_right=80,
    margin_top=40,
    margin_bottom=50,
    xrange=(x_min, x_max),
    range=(y_floor, y_ceil),
    zero=y_floor,
    fill=True,
    show_dots=False,
    stroke_style={"width": 2},
    truncate_label=-1,
)

samples = df[[ANGLE, ELEVATION, DEPTH]].to_numpy(dtype=float)
chart.add("Background range", [{"value": (a, d)} for a, _, d in samples])
chart.add("Silhouette", [{"value": (a, e)} for a, e, _ in samples])
chart.add("Ridgeline", [{"value": (a, e)} for a, e, _ in samples], fill=False, stroke_style={"width": 3})
chart.add(
    "Peaks",
    [
        {"value": (row[ANGLE], row[ELEVATION]), "label": f"{row[PEAK]} · {row[ELEVATION]:,.0f} m"}
        for _, row in summits.iterrows()
    ],
    show_dots=True,
    dots_size=9,
    stroke=False,
    fill=False,
)
base_svg = chart.render(is_unicode=True)

# Leader lines and peak labels: positioned in pygal's plot coordinates, read back from the summit dots
dots = [
    (float(cx), float(cy)) for cx, cy in re.findall(r'<circle cx="([-\d.]+)" cy="([-\d.]+)"[^>]*class="dot', base_svg)
]
(p1x, p1y), (p2x, p2y) = dots[0], dots[-1]
first, last = summits.iloc[0], summits.iloc[-1]
x_scale = (p2x - p1x) / (last[ANGLE] - first[ANGLE]) if last[ANGLE] != first[ANGLE] else 1.0
y_scale = (p2y - p1y) / (last[ELEVATION] - first[ELEVATION]) if last[ELEVATION] != first[ELEVATION] else -1.0
if last[ELEVATION] == first[ELEVATION]:  # equal summits: read the y scale from the plot height instead
    plot_h = float(re.search(r'<rect[^>]*height="([\d.]+)"[^>]*class="background"', base_svg).group(1))
    y_scale = -plot_h / (y_ceil - y_floor)
x_off = p1x - first[ANGLE] * x_scale
y_off = p1y - first[ELEVATION] * y_scale

# Label tiers, left to right: each label takes the lowest tier (centered, else shifted to one side of its
# leader) where it clears the labels already placed and no leader rising to a higher tier crosses it. When a
# summit finds no such place, the search moves the labels before it; only when no layout clears every label
# does a label fall back to the emptiest tier
focal_xs = (summits.loc[summits[FOCAL], ANGLE] * x_scale + x_off).tolist()
xs = (summits[ANGLE] * x_scale + x_off).tolist()
focal_flags = summits[FOCAL].astype(bool).tolist()
spans = []
for sx, is_focal, peak_name in zip(xs, focal_flags, summits[PEAK], strict=True):
    width = 0.66 * (48 if is_focal else 38) * len(str(peak_name))
    spans.append(
        {"middle": (sx - width / 2, sx + width / 2), "start": (sx - 12, sx + width), "end": (sx - width, sx + 12)}
    )


def fits(i, tier, anchor, ends):
    """Whether label i clears the labels on its tier and no leader to a higher tier crosses a lower label."""
    left, right = spans[i][anchor]
    return focal_flags[i] or (
        ends[tier] + LABEL_GAP <= left
        and all(ends[t] + LABEL_GAP / 2 <= xs[i] for t in range(tier))
        and not any(left - LABEL_GAP < fx < right + LABEL_GAP for fx in focal_xs)
    )


@functools.cache
def place(i, ends, strict=True):
    """(tier, anchor) per label from summit i on; ends holds the right end of the last label or leader per tier."""
    if i == len(xs):
        return ()
    tiers = [LABEL_TIERS] if focal_flags[i] else range(LABEL_TIERS)
    options = [(tier, anchor) for tier in tiers for anchor in ("middle", "start", "end") if fits(i, tier, anchor, ends)]
    for tier, anchor in options if strict else [*options, (int(np.argmin(ends[:LABEL_TIERS])), "middle")]:
        right = spans[i][anchor][1]
        after = tuple(max(end, right if t == tier else xs[i]) if t <= tier else end for t, end in enumerate(ends))
        rest = place(i + 1, after, strict)
        if rest is not None:
            return ((tier, anchor), *rest)
    return None


no_labels = (-np.inf,) * (LABEL_TIERS + 1)
layout = place(0, no_labels) or place(0, no_labels, strict=False)

label_parts = []
for (_, row), sx, (tier, anchor) in zip(summits.iterrows(), xs, layout, strict=True):
    is_focal = bool(row[FOCAL])
    name_fs, elev_fs = (48, 40) if is_focal else (38, 36)
    name = str(row[PEAK]).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")  # SVG-safe text
    sy_summit = row[ELEVATION] * y_scale + y_off
    sy_label = (tallest + TIER_STEP * (tier + 1)) * y_scale + y_off
    tx = {"middle": sx, "start": sx - 12, "end": sx + 12}[anchor]
    label_parts.append(
        f'<line x1="{sx:.2f}" y1="{sy_summit - 10:.2f}" x2="{sx:.2f}" y2="{sy_label + name_fs + elev_fs + 4:.2f}" '
        f'stroke="{INK if is_focal else INK_SOFT}" stroke-opacity="{0.85 if is_focal else 0.45}" '
        f'stroke-width="{2.4 if is_focal else 1.4}"/>'
    )
    label_parts.append(
        f'<text x="{tx:.2f}" y="{sy_label:.2f}" text-anchor="{anchor}" fill="{INK if is_focal else INK_SOFT}" '
        f'style="font-size:{name_fs}px;font-weight:{700 if is_focal else 600};font-family:{font}">{name}</text>'
    )
    label_parts.append(
        f'<text x="{tx:.2f}" y="{sy_label + elev_fs + 4:.2f}" text-anchor="{anchor}" '
        f'fill="{INK_SOFT if is_focal else INK_MUTED}" style="font-size:{elev_fs}px;font-family:{font}">'
        f"{row[ELEVATION]:,.0f} m</text>"
    )

# The sky gradient fills pygal's plot background; the labels sit right above it, under the silhouette
sky = (
    f'<defs><linearGradient id="skyGrad" x1="0" y1="0" x2="0" y2="1">'
    f'<stop offset="0%" stop-color="{SKY_TOP}"/><stop offset="100%" stop-color="{PAGE_BG}"/>'
    f"</linearGradient></defs>"
)
output_svg = re.sub(r"(<svg[^>]*>)", lambda m: m.group(1) + sky, base_svg, count=1)
background = re.search(r'<rect[^>]*class="background" ?/>', output_svg[output_svg.find('class="plot"') :])
insert_at = output_svg.find('class="plot"') + background.end()
output_svg = output_svg[:insert_at] + "\n".join(label_parts) + output_svg[insert_at:]

cairosvg.svg2png(bytestring=output_svg.encode("utf-8"), write_to=f"plot-{THEME}.png", output_width=CANVAS_W)

html_content = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>area-mountain-panorama · python · pygal · anyplot.ai</title>
    <style>
        body {{ margin: 0; background: {PAGE_BG}; display: flex;
                justify-content: center; align-items: center; min-height: 100vh; }}
        .chart {{ max-width: 100%; height: auto; }}
    </style>
</head>
<body>
    <figure class="chart">
        {output_svg}
    </figure>
</body>
</html>
"""
with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(html_content)
