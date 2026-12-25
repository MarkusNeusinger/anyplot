""" anyplot.ai
pie-breakout-bar: Bar of Pie Chart with the Small Slices Broken Out into a Stacked Bar
Library: altair 6.3.0 | Python 3.14.11
Quality: 89/100 | Created: 2026-12-25
"""

import colorsys
import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
DARK_INK, LIGHT_INK = "#1A1A17", "#F0EFE8"

# Imprint palette: all eight positions, the largest slice first, the merged slice next
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
N_BAR = 4  # how many of the smallest categories move into the bar
OTHER_NAME = "Other"
EXPLODE = 0.07  # pull-out of the merged slice, in pie radii


def luminance(hex_color):
    """WCAG relative luminance of a #RRGGBB colour."""
    rgb = np.array([int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5)])
    lin = np.where(rgb <= 0.03928, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    return float(lin @ [0.2126, 0.7152, 0.0722])


def label_ink(fill):
    """The theme ink that contrasts more with a fill."""
    lum = luminance(fill)
    return (
        DARK_INK
        if (lum + 0.05) / (luminance(DARK_INK) + 0.05) > (luminance(LIGHT_INK) + 0.05) / (lum + 0.05)
        else LIGHT_INK
    )


# Columns: set these to your table's column names
SOURCE = "Revenue source"  # role: category
REVENUE = "Revenue (thousand USD)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("label_revenue.csv")
df = pd.DataFrame(
    {
        SOURCE: [
            "Streaming",
            "Vinyl & CD sales",
            "Sync licensing",
            "Merchandise",
            "Publishing",
            "Neighbouring rights",
            "Downloads",
        ],
        REVENUE: [384, 221, 147, 66, 52, 37, 24],
    }
)

# Plot: reads only df and the constants above
parts = df.dropna(subset=[REVENUE]).sort_values(REVENUE, ascending=False, kind="stable").reset_index(drop=True)
total = parts[REVENUE].sum()
parts["share"] = parts[REVENUE] / total
# The pie keeps one palette colour free for the merged slice; longer tables move more into the bar
n_bar = min(max(N_BAR, len(parts) - len(IMPRINT_PALETTE) + 1), len(parts) - 1)
cut = parts[REVENUE].iloc[len(parts) - n_bar]  # a tie with the last moved category moves too
in_bar = parts[REVENUE] <= cut
pie_parts, bar_parts = parts[~in_bar], parts[in_bar].reset_index(drop=True)
merged = bar_parts["share"].sum()
merged_color = IMPRINT_PALETTE[len(pie_parts)]

# Pie geometry in data units (radius 1); the merged slice is centred on the direction to the bar.
# Vega arcs measure theta clockwise from 12 o'clock, so "pointing right" is theta = pi / 2.
half = np.pi * merged
spans = 2 * np.pi * pie_parts["share"].to_numpy()
starts = np.pi / 2 + half + np.concatenate([[0], np.cumsum(spans)[:-1]])
pie = pd.DataFrame(
    {
        "name": list(pie_parts[SOURCE]) + [OTHER_NAME],
        "value": list(pie_parts[REVENUE]) + [bar_parts[REVENUE].sum()],
        "share": list(pie_parts["share"]) + [merged],
        "theta": list(starts) + [np.pi / 2 - half],
        "theta2": list(starts + spans) + [np.pi / 2 + half],
        "cx": [0.0] * len(pie_parts) + [EXPLODE],
        "color": IMPRINT_PALETTE[: len(pie_parts)] + [merged_color],
    }
)
mid = np.pi / 2 - (pie["theta"] + pie["theta2"]) / 2  # back to counter-clockwise angles
pie["lx"] = pie["cx"] + 0.66 * np.cos(mid)
pie["ly"] = 0.66 * np.sin(mid)
pie["label"] = pie["name"] + "\n" + pie["share"].map(lambda s: f"{s:.1%}")
pie["ink"] = pie["color"].map(label_ink)

# Bar: upright, centred on the pie's middle height, taller than the slice it magnifies
corner_x, corner_y = EXPLODE + np.cos(half), np.sin(half)
bar_height = min(2.0, max(1.7, 2.3 * corner_y))
bar_x0, bar_x1 = 1.85, 2.4
heights = bar_height * bar_parts["share"].to_numpy() / merged
tops = bar_height / 2 - np.concatenate([[0], np.cumsum(heights)[:-1]])
hue, light, sat = colorsys.rgb_to_hls(*(int(merged_color[i : i + 2], 16) / 255 for i in (1, 3, 5)))
shades = [
    "#" + "".join(f"{round(c * 255):02X}" for c in colorsys.hls_to_rgb(hue, lev, sat))
    for lev in np.linspace(0.74, 0.30, len(bar_parts))
]
bar = pd.DataFrame(
    {
        "name": bar_parts[SOURCE],
        "value": bar_parts[REVENUE],
        "share": bar_parts["share"],
        "x0": bar_x0,
        "x1": bar_x1,
        "y0": tops - heights,
        "y1": tops,
        "color": shades,
    }
)
bar["ymid"] = tops - heights / 2
bar["label"] = bar["name"] + "  " + bar["share"].map(lambda s: f"{s:.1%}")

# Segment labels sit right of the bar at their segment's height; a crowded label moves down
# and gets a short leader line back to its segment.
label_gap = 0.13
label_y = bar["ymid"].to_numpy().copy()
for i in range(1, len(label_y)):
    label_y[i] = min(label_y[i], label_y[i - 1] - label_gap)
bar["ly"] = label_y
bar["lx"] = bar_x1 + 0.12
bar["leader_x"] = bar_x1
bar["leader_x2"] = bar_x1 + 0.09
leaders = bar[np.abs(bar["ly"] - bar["ymid"]) > 1e-9]

connectors = pd.DataFrame(
    {
        "x": [corner_x, corner_x],
        "y": [corner_y, -corner_y],
        "x2": [bar_x0, bar_x0],
        "y2": [bar_height / 2, -bar_height / 2],
    }
)

# One view in data units with an equal aspect: the y domain follows the fitted view's shape
x_lo, x_hi = -1.18, bar_x1 + 1.45
x_span = x_hi - x_lo
x_scale = alt.Scale(domain=[x_lo, x_hi], nice=False, zero=False)
y_scale = alt.Scale(domain=alt.ExprRef(f"[-{x_span} * height / width / 2, {x_span} * height / width / 2]"), nice=False)
no_axis = {"axis": None}

tooltip = [
    alt.Tooltip("name:N", title=SOURCE),
    alt.Tooltip("value:Q", title=REVENUE, format=",.1f"),
    alt.Tooltip("share:Q", title="Share of total", format=".1%"),
]

slices = (
    alt.Chart(pie)
    .mark_arc(radius=alt.ExprRef(f"width / {x_span}"), stroke=PAGE_BG, strokeWidth=1.5)
    .encode(
        x=alt.X("cx:Q", scale=x_scale, **no_axis),
        y=alt.Y("zero:Q", scale=y_scale, **no_axis),
        theta=alt.Theta("theta:Q", scale=None),
        theta2=alt.Theta2("theta2:Q"),
        color=alt.Color("color:N", scale=None),
        tooltip=tooltip,
    )
    .transform_calculate(zero="0")
)

slice_labels = (
    alt.Chart(pie)
    .mark_text(fontSize=13, fontWeight="bold", lineBreak="\n", lineHeight=17)
    .encode(
        x=alt.X("lx:Q", scale=x_scale, **no_axis),
        y=alt.Y("ly:Q", scale=y_scale, **no_axis),
        text="label:N",
        color=alt.Color("ink:N", scale=None),
    )
)

links = (
    alt.Chart(connectors)
    .mark_rule(color=INK_MUTED, strokeWidth=1.4)
    .encode(x=alt.X("x:Q", scale=x_scale, **no_axis), y=alt.Y("y:Q", scale=y_scale, **no_axis), x2="x2:Q", y2="y2:Q")
)

segments = (
    alt.Chart(bar)
    .mark_rect(stroke=PAGE_BG, strokeWidth=1.2)
    .encode(
        x=alt.X("x0:Q", scale=x_scale, **no_axis),
        x2="x1:Q",
        y=alt.Y("y0:Q", scale=y_scale, **no_axis),
        y2="y1:Q",
        color=alt.Color("color:N", scale=None),
        tooltip=tooltip,
    )
)

segment_labels = (
    alt.Chart(bar)
    .mark_text(align="left", baseline="middle", fontSize=13, color=INK)
    .encode(x=alt.X("lx:Q", scale=x_scale, **no_axis), y=alt.Y("ly:Q", scale=y_scale, **no_axis), text="label:N")
)

leader_lines = (
    alt.Chart(leaders)
    .mark_rule(color=INK_SOFT, strokeWidth=1)
    .encode(
        x=alt.X("leader_x:Q", scale=x_scale, **no_axis),
        y=alt.Y("ymid:Q", scale=y_scale, **no_axis),
        x2="leader_x2:Q",
        y2="ly:Q",
    )
)

title_text = "Indie Label Revenue by Source · pie-breakout-bar · python · altair · anyplot.ai"
title_size = round(16 * min(1.0, 67 / len(title_text)))

chart = (
    alt.layer(slices, slice_labels, links, segments, segment_labels, leader_lines)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            title_text,
            subtitle=f"{REVENUE}: {total:,.0f} in total · the {len(bar_parts)} smallest broken out into the bar",
            fontSize=title_size,
            subtitleFontSize=12,
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_title(color=INK, subtitleColor=INK_SOFT, anchor="middle")
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
