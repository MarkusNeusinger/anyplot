""" anyplot.ai
pie-breakout-bar: Bar of Pie Chart with the Small Slices Broken Out into a Stacked Bar
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-25
"""

import colorsys
import os
import textwrap

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import to_hex, to_rgb


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
DARK_INK, LIGHT_INK = "#1A1A17", "#F0EFE8"

# Imprint palette: pie slices largest first, the merged slice takes the next position
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
N_BAR = 4  # how many of the smallest categories move into the bar (ties with the last one move too)
OTHER_LABEL = "Other reasons"
MIN_INSIDE_DEG = 30  # slices narrower than this carry their label just outside the rim
EXPLODE = 0.06  # the merged slice is pulled out by this share of the radius
SHADE_LIGHTNESS = (0.68, 0.40)  # HLS lightness range of the bar's shades, top to bottom


def luminance(hex_color):
    rgb = np.array(to_rgb(hex_color))
    lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def label_ink(fill):
    """Of the two inks, the one that contrasts more with the fill."""
    fill_l = luminance(fill)
    dark = (fill_l + 0.05) / (luminance(DARK_INK) + 0.05)
    light = (luminance(LIGHT_INK) + 0.05) / (fill_l + 0.05)
    return DARK_INK if dark >= light else LIGHT_INK


# Columns: set these to your table's column names
REASON = "Request reason"  # role: category
REQUESTS = "Service requests per year"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("service_requests.csv")
df = pd.DataFrame(
    {
        REASON: [
            "Waste pickup",
            "Noise",
            "Potholes",
            "Parking",
            "Streetlight outage",
            "Graffiti removal",
            "Tree maintenance",
            "Abandoned vehicle",
        ],
        REQUESTS: [15200, 11800, 8900, 6100, 2300, 1700, 1150, 750],
    }
)

# Plot: reads only df and the constants above
ranked = df.dropna(subset=[REQUESTS]).sort_values(REQUESTS, ascending=False, kind="stable")
n_bar = max(N_BAR, len(ranked) - (len(IMPRINT_PALETTE) - 1))  # the pie keeps a palette color for the merged slice
cutoff = ranked[REQUESTS].nsmallest(n_bar).max()
pie_rows = ranked[ranked[REQUESTS] > cutoff]
bar_rows = ranked[ranked[REQUESTS] <= cutoff]
total = ranked[REQUESTS].sum()
other = bar_rows[REQUESTS].sum()

# Pie: the merged slice first, centred on 0° (pointing at the bar), the rest clockwise, largest first
other_deg = 360 * other / total
pie_values = [other, *pie_rows[REQUESTS]]
pie_names = [OTHER_LABEL, *pie_rows[REASON]]
pie_colors = [IMPRINT_PALETTE[len(pie_rows)], *IMPRINT_PALETTE[: len(pie_rows)]]

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
wedges, _ = ax.pie(
    pie_values,
    colors=pie_colors,
    startangle=other_deg / 2,
    counterclock=False,
    explode=[EXPLODE] + [0] * len(pie_rows),
    radius=1,
    center=(0, 0),
    wedgeprops={"edgecolor": PAGE_BG, "linewidth": 1.5},
)

for wedge, name, value, color in zip(wedges, pie_names, pie_values, pie_colors, strict=True):
    span = wedge.theta2 - wedge.theta1
    mid = np.deg2rad((wedge.theta1 + wedge.theta2) / 2)
    cx, cy = wedge.center
    text = f"{textwrap.fill(name, 12)}\n{100 * value / total:.1f}%"
    if span >= MIN_INSIDE_DEG:
        ax.text(
            cx + 0.6 * np.cos(mid),
            cy + 0.6 * np.sin(mid),
            text,
            ha="center",
            va="center",
            fontsize=9,
            color=label_ink(color),
            linespacing=1.3,
        )
    else:
        ax.text(
            cx + 1.08 * np.cos(mid),
            cy + 1.08 * np.sin(mid),
            text,
            ha="left" if np.cos(mid) >= 0 else "right",
            va="center",
            fontsize=9,
            color=INK,
            linespacing=1.3,
        )

# Bar: upright beside the pie, centred on its middle height, magnifying the merged slice
bar_x, bar_width, bar_height = 1.75, 0.5, 1.7
h, light, s = colorsys.rgb_to_hls(*to_rgb(pie_colors[0]))
shades = [to_hex(colorsys.hls_to_rgb(h, lv, s)) for lv in np.linspace(*SHADE_LIGHTNESS, len(bar_rows))]
heights = bar_height * bar_rows[REQUESTS].to_numpy() / other
tops = bar_height / 2 - np.cumsum(heights)  # largest on top
ax.bar(
    np.full(len(bar_rows), bar_x),
    heights,
    bottom=tops,
    width=bar_width,
    align="edge",
    color=shades,
    edgecolor=PAGE_BG,
    linewidth=1.2,
)
for name, value, height, bottom in zip(bar_rows[REASON], bar_rows[REQUESTS], heights, tops, strict=True):
    ax.text(
        bar_x + bar_width + 0.08,
        bottom + height / 2,
        f"{name}  {100 * value / total:.1f}%",
        ha="left",
        va="center",
        fontsize=9,
        color=INK,
    )

# Connectors: from the merged slice's rim corners to the near side of the bar
merged = wedges[0]
for edge, bar_y in ((merged.theta1, -bar_height / 2), (merged.theta2, bar_height / 2)):
    corner = np.array(merged.center) + np.array([np.cos(np.deg2rad(edge)), np.sin(np.deg2rad(edge))])
    ax.plot([corner[0], bar_x], [corner[1], bar_y], color=INK_MUTED, linewidth=1.2, solid_capstyle="round")

# Style
title = "311 Requests by Reason · pie-breakout-bar · python · matplotlib · anyplot.ai"
ax.set_title(title, fontsize=max(8, round(12 * 67 / len(title))), fontweight="medium", color=INK, pad=12)
ax.set_aspect("equal")
ax.set_xlim(-1.2, 3.75)
ax.set_ylim(-1.12, 1.12)
ax.axis("off")
fig.subplots_adjust(left=0.03, right=0.97, top=0.9, bottom=0.04)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
