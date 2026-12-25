""" anyplot.ai
pie-breakout-bar: Bar of Pie Chart with the Small Slices Broken Out into a Stacked Bar
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-25
"""

import colorsys
import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import to_hex, to_rgb
from matplotlib.patches import ConnectionPatch


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
DARK_INK = "#1A1A17"
LIGHT_INK = "#F0EFE8"

# Imprint palette: all eight positions, the largest pie slice first, the merged slice next
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

sns.set_theme(style="white", rc={"figure.facecolor": PAGE_BG, "axes.facecolor": PAGE_BG, "text.color": INK})

# Constants
N_BAR = 5  # how many of the smallest categories move to the bar (ties with the last one move too)
OTHER_LABEL = "Other"


def luminance(color):
    """WCAG relative luminance of a colour."""
    channels = np.array(to_rgb(color))
    channels = np.where(channels <= 0.03928, channels / 12.92, ((channels + 0.055) / 1.055) ** 2.4)
    return float(channels @ [0.2126, 0.7152, 0.0722])


def label_ink(fill):
    """The theme ink that contrasts more with the fill."""
    lum = luminance(fill)
    return (
        LIGHT_INK
        if (luminance(LIGHT_INK) + 0.05) / (lum + 0.05) > (lum + 0.05) / (luminance(DARK_INK) + 0.05)
        else DARK_INK
    )


# Columns: set these to your table's column names
CROP = "Crop"  # role: category
AREA = "Area (ha)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("cropland.csv")
df = pd.DataFrame(
    {
        CROP: [
            "Winter wheat",
            "Grain maize",
            "Spring barley",
            "Sugar beet",
            "Rapeseed",
            "Sunflower",
            "Field peas",
            "Buckwheat",
        ],
        AREA: [412, 268, 175, 64, 38, 22, 15, 9],
    }
)

# Plot: reads only df and the constants above
ranked = df.dropna(subset=[AREA]).sort_values(AREA, ascending=False, kind="stable").reset_index(drop=True)
total = ranked[AREA].sum()
# The bar takes N_BAR categories, more when the pie would outrun the palette (one hue stays for the merged slice)
n_bar = min(max(N_BAR, len(ranked) - len(IMPRINT_PALETTE) + 1), len(ranked) - 1)
cut = ranked[AREA].iloc[-n_bar]
in_bar = ranked[AREA] <= cut
pie_part = ranked[~in_bar]
bar_part = ranked[in_bar].copy()
other_value = bar_part[AREA].sum()

pie_values = np.r_[other_value, pie_part[AREA].to_numpy()]
pie_names = [OTHER_LABEL, *pie_part[CROP]]
other_color = IMPRINT_PALETTE[len(pie_part)]
pie_colors = [other_color, *IMPRINT_PALETTE[: len(pie_part)]]

# Segment shades: lighter and darker steps of the merged slice's own hue, darkest on top
hue, base_light, sat = colorsys.rgb_to_hls(*to_rgb(other_color))
shade_lightness = np.linspace(0.30, 0.68, len(bar_part)) if len(bar_part) > 1 else [base_light]
bar_part["shade"] = [to_hex(colorsys.hls_to_rgb(hue, lt, sat)) for lt in shade_lightness]
shades = dict(zip(bar_part[CROP], bar_part["shade"], strict=True))

# Layout in inches on the 8 × 4.5 in canvas: a square pie box, the bar to its right
fig = plt.figure(figsize=(8, 4.5), dpi=400)
pie_box, pie_left, pie_bottom = 3.95, 0.7, 0.1
pie_lim = 1.22
radius_in = pie_box / (2 * pie_lim)
center_y = pie_bottom + pie_box / 2
bar_h = 1.62 * radius_in
bar_w, bar_x = 0.95, pie_left + pie_box + 0.55

pie_ax = fig.add_axes((pie_left / 8, pie_bottom / 4.5, pie_box / 8, pie_box / 4.5))
bar_ax = fig.add_axes((bar_x / 8, (center_y - bar_h / 2) / 4.5, bar_w / 8, bar_h / 4.5))

# Pie: the merged slice centred on 0°, the others clockwise from its lower edge, largest first
other_span = 360 * other_value / total
explode = 0.07
wedges, _ = pie_ax.pie(
    pie_values,
    colors=pie_colors,
    startangle=other_span / 2,
    counterclock=False,
    explode=[explode] + [0] * len(pie_part),
    wedgeprops={"edgecolor": PAGE_BG, "linewidth": 1.6},
)
pie_ax.set(xlim=(-pie_lim, pie_lim), ylim=(-pie_lim, pie_lim), aspect="equal")
pie_ax.axis("off")

for wedge, name, value, color in zip(wedges, pie_names, pie_values, pie_colors, strict=True):
    mid = np.deg2rad((wedge.theta1 + wedge.theta2) / 2)
    cx, cy = wedge.center
    pie_ax.text(
        cx + 0.62 * np.cos(mid),
        cy + 0.62 * np.sin(mid),
        f"{name}\n{100 * value / total:.1f}%",
        ha="center",
        va="center",
        fontsize=9,
        fontweight="bold" if name == OTHER_LABEL else "normal",
        color=label_ink(color),
        linespacing=1.25,
    )

# Stacked bar: seaborn stacks the weighted segments, largest on top
sns.histplot(
    data=bar_part,
    x=np.zeros(len(bar_part)),
    weights=AREA,
    hue=CROP,
    hue_order=list(bar_part[CROP]),
    palette=shades,
    multiple="stack",
    discrete=True,
    shrink=1,
    alpha=1,
    edgecolor=PAGE_BG,
    linewidth=1.4,
    legend=False,
    ax=bar_ax,
)
bar_ax.set(xlim=(-0.5, 0.5), ylim=(0, other_value))
bar_ax.axis("off")

# Segment labels: inside when the text fits, otherwise right of the bar with a leader line
renderer = fig.canvas.get_renderer()
bar_box = bar_ax.get_window_extent(renderer)
data_per_in = other_value / bar_h
tops = other_value - bar_part[AREA].cumsum().to_numpy()
mids = tops + bar_part[AREA].to_numpy() / 2
outside = []
for name, value, mid, shade in zip(bar_part[CROP], bar_part[AREA], mids, bar_part["shade"], strict=True):
    text = bar_ax.text(
        0,
        mid,
        f"{name}\n{100 * value / total:.1f}%",
        ha="center",
        va="center",
        fontsize=8.5,
        color=label_ink(shade),
        linespacing=1.2,
    )
    extent = text.get_window_extent(renderer)
    seg_px = value / other_value * bar_box.height
    if extent.width > 0.92 * bar_box.width or extent.height > 0.9 * seg_px:
        text.remove()
        outside.append((name, value, mid))

label_gap = 0.2 * data_per_in
label_y = [mid for _, _, mid in outside]
for i in range(len(label_y) - 2, -1, -1):  # outside labels run bottom-up in the list order
    label_y[i] = max(label_y[i], label_y[i + 1] + label_gap)
for (name, value, mid), y in zip(outside, label_y, strict=True):
    bar_ax.annotate(
        f"{name} {100 * value / total:.1f}%",
        xy=(0.5, mid),
        xytext=(0.78, y),
        ha="left",
        va="center",
        fontsize=8.5,
        color=INK_SOFT,
        annotation_clip=False,
        arrowprops={"arrowstyle": "-", "color": INK_MUTED, "linewidth": 0.8, "shrinkA": 0, "shrinkB": 2},
    )

# Connector lines from the merged slice's rim corners to the bar's near-side corners
for angle, bar_y in ((other_span / 2, other_value), (-other_span / 2, 0)):
    corner = (explode + np.cos(np.deg2rad(angle)), np.sin(np.deg2rad(angle)))
    fig.add_artist(
        ConnectionPatch(
            xyA=corner,
            coordsA=pie_ax.transData,
            xyB=(-0.5, bar_y),
            coordsB=bar_ax.transData,
            color=INK_MUTED,
            linewidth=1.1,
        )
    )

# Style
title = f"Cropland of a Grain Cooperative, {total:,.0f} ha · pie-breakout-bar · python · seaborn · anyplot.ai"
fig.suptitle(title, fontsize=max(8, round(12 * min(1, 67 / len(title)))), color=INK, y=0.96)

# Save — the axes are placed by hand, so no tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
