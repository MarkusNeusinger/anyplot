""" anyplot.ai
pie-breakout-bar: Bar of Pie Chart with the Small Slices Broken Out into a Stacked Bar
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-25
"""

import colorsys
import os

import numpy as np
import pandas as pd
from matplotlib.colors import to_hex, to_rgb
from plotnine import (
    aes,
    coord_fixed,
    element_rect,
    element_text,
    geom_polygon,
    geom_rect,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_color_identity,
    scale_fill_identity,
    theme,
    theme_void,
)


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"  # muted anchor for the connector lines
LABEL_INKS = ["#1A1A17", "#F0EFE8"]  # the two theme inks a label on a fill chooses from

# Imprint palette: the pie slices in order, the merged slice takes the next position
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
N_BAR = 5  # how many of the smallest categories move into the bar
OTHER_NAME = "Other"
EXPLODE = 0.07  # the merged slice is pulled this far out of the pie (pie radius = 1)
BAR_LEFT = 1.62  # left edge of the bar, in pie radii
BAR_WIDTH = 0.6
BAR_HEIGHT = 1.7  # taller than the merged slice's corners, not taller than the diameter (2)
MIN_INSIDE = 0.24  # a segment lower than this gets its label right of the bar
LABEL_GAP = 0.13  # minimum vertical spacing between labels right of the bar


def luminance(hex_color):
    """WCAG relative luminance of a hex color."""
    rgb = np.array(to_rgb(hex_color))
    lin = np.where(rgb <= 0.03928, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    return float(lin @ [0.2126, 0.7152, 0.0722])


def label_ink(fill):
    """The theme ink with the higher contrast against a fill."""
    lum = luminance(fill)
    return max(LABEL_INKS, key=lambda ink: (max(lum, luminance(ink)) + 0.05) / (min(lum, luminance(ink)) + 0.05))


# Columns: set these to your table's column names
ION = "Dissolved ion"  # role: category
MASS = "Mass in seawater (g/kg)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("seawater_ions.csv")
# Reference composition of standard seawater at salinity 35 (rounded)
df = pd.DataFrame(
    {
        ION: ["Chloride", "Sodium", "Sulfate", "Magnesium", "Calcium", "Potassium", "Bicarbonate", "Bromide"],
        MASS: [19.35, 10.78, 2.71, 1.28, 0.41, 0.40, 0.11, 0.07],
    }
)

# Plot: reads only df and the constants above
parts = df.dropna(subset=[MASS]).sort_values(MASS, ascending=False, kind="stable").reset_index(drop=True)
parts["share"] = parts[MASS] / parts[MASS].sum() * 100
# the pie keeps at most one slice per palette color, with one color left for the merged slice
n_bar = min(max(N_BAR, len(parts) - len(IMPRINT_PALETTE) + 1), len(parts) - 1)
cutoff = parts[MASS].iloc[len(parts) - n_bar]
in_bar = parts[MASS] <= cutoff  # a tie with the last moved category moves too
pie = parts[~in_bar].reset_index(drop=True)
bar = parts[in_bar].reset_index(drop=True)
other_share = bar["share"].sum()

# Pie: the merged slice points right (angle 0), the others follow clockwise from its lower edge
half = np.pi * other_share / 100
slices = pd.concat([pie[[ION, "share"]], pd.DataFrame({ION: [OTHER_NAME], "share": [other_share]})], ignore_index=True)
slices["fill"] = IMPRINT_PALETTE[: len(slices)]
spans = 2 * np.pi * slices["share"] / 100
ends = -half - np.cumsum(spans[:-1])
slices["start"] = np.append(-half - np.cumsum(np.append(0, spans[:-2])), half)
slices["end"] = np.append(ends, -half)
slices["dx"] = np.where(slices[ION] == OTHER_NAME, EXPLODE, 0.0)

polygons = []
for i, row in slices.iterrows():
    arc = np.linspace(row["start"], row["end"], max(int(abs(row["end"] - row["start"]) * 60), 8))
    polygons.append(
        pd.DataFrame(
            {
                "x": np.r_[row["dx"], row["dx"] + np.cos(arc)],
                "y": np.r_[0.0, np.sin(arc)],
                "slice": i,
                "fill": row["fill"],
            }
        )
    )
pie_polygons = pd.concat(polygons, ignore_index=True)

mid = (slices["start"] + slices["end"]) / 2
label_r = np.where(slices["share"] > 15, 0.6, 0.72)
slices["lx"] = slices["dx"] + label_r * np.cos(mid)
slices["ly"] = label_r * np.sin(mid)
slices["label"] = slices[ION] + "\n" + slices["share"].map(lambda s: f"{s:.1f}%")
slices["ink"] = slices["fill"].map(label_ink)

# Bar: largest segment on top, heights proportional, shades of the merged slice's hue
other_color = slices["fill"].iloc[-1]
hue, light, sat = colorsys.rgb_to_hls(*to_rgb(other_color))
bar["fill"] = [to_hex(colorsys.hls_to_rgb(hue, lev, sat)) for lev in np.linspace(0.28, 0.76, len(bar))]
bar["height"] = BAR_HEIGHT * bar[MASS] / bar[MASS].sum()
bar["ytop"] = BAR_HEIGHT / 2 - np.r_[0, np.cumsum(bar["height"])[:-1]]
bar["ybottom"] = bar["ytop"] - bar["height"]
bar["ymid"] = (bar["ytop"] + bar["ybottom"]) / 2
bar["xmin"] = BAR_LEFT
bar["xmax"] = BAR_LEFT + BAR_WIDTH
bar["share_label"] = bar["share"].map(lambda s: f"{s:.1f}%")
bar["inside"] = bar["height"] >= MIN_INSIDE
bar["ink"] = bar["fill"].map(label_ink)

inside = bar[bar["inside"]].copy()
inside["label"] = inside[ION] + "\n" + inside["share_label"]
inside["lx"] = BAR_LEFT + BAR_WIDTH / 2
outside = bar[~bar["inside"]].sort_values("ymid").copy()
outside["label"] = outside[ION] + " " + outside["share_label"]
steps = LABEL_GAP * np.arange(len(outside))
outside["ly"] = np.maximum.accumulate(outside["ymid"] - steps) + steps  # stacked upward, at least LABEL_GAP apart
outside["x0"] = BAR_LEFT + BAR_WIDTH
outside["x1"] = BAR_LEFT + BAR_WIDTH + 0.12
outside["lx"] = outside["x1"] + 0.04

# Connectors: from the merged slice's rim corners to the near corners of the bar
connectors = pd.DataFrame(
    {
        "x": EXPLODE + np.cos(half) * np.ones(2),
        "y": [np.sin(half), -np.sin(half)],
        "xend": [BAR_LEFT, BAR_LEFT],
        "yend": [BAR_HEIGHT / 2, -BAR_HEIGHT / 2],
    }
)

title = "Major Ions in Seawater · pie-breakout-bar · python · plotnine · anyplot.ai"
plot = (
    ggplot()
    + geom_polygon(pie_polygons, aes(x="x", y="y", group="slice", fill="fill"), color=PAGE_BG, size=0.8)
    + geom_segment(connectors, aes(x="x", y="y", xend="xend", yend="yend"), color=INK_MUTED, size=0.6)
    + geom_rect(bar, aes(xmin="xmin", xmax="xmax", ymin="ybottom", ymax="ytop", fill="fill"), color=PAGE_BG, size=0.5)
    + geom_text(slices, aes(x="lx", y="ly", label="label", color="ink"), size=9, fontweight="bold")
    + geom_text(inside, aes(x="lx", y="ymid", label="label", color="ink"), size=9)
    + geom_segment(outside, aes(x="x0", y="ymid", xend="x1", yend="ly"), color=INK_SOFT, size=0.4)
    + geom_text(outside, aes(x="lx", y="ly", label="label"), color=INK, size=9, ha="left")
    + scale_fill_identity()
    + scale_color_identity()
    + coord_fixed(ratio=1, xlim=(-1.05, BAR_LEFT + BAR_WIDTH + 0.95), ylim=(-1.03, 1.03))
    + labs(title=title)
    + theme_void()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(color=INK, size=round(12 * 67 / len(title)), ha="center", margin={"b": 8}),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
