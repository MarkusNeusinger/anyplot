""" anyplot.ai
edge-bundling-hierarchical: Hierarchical Edge Bundling Diagram
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-24
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    coord_fixed,
    element_blank,
    element_rect,
    element_text,
    geom_path,
    geom_point,
    geom_text,
    gggrid,
    ggplot,
    ggsave,
    ggsize,
    guide_legend,
    guides,
    labs,
    scale_color_manual,
    scale_size,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_void,
)
from scipy.interpolate import BSpline


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
BUNDLING = 0.85  # 0 draws straight chords, 1 follows the hierarchy fully
GROUP_RADIUS = 0.62  # radius of the group control points (leaves sit on radius 1)
GAP_SLOTS = 1.5  # empty leaf slots left between two groups
CURVE_SAMPLES = 60  # points evaluated along each B-spline


def bundled_curve(control, beta, samples):
    """Holten's straightened control polygon, drawn as a clamped B-spline."""
    n = len(control)
    straight = control[0] + np.linspace(0, 1, n)[:, None] * (control[-1] - control[0])
    pts = beta * control + (1 - beta) * straight
    degree = min(3, n - 1)
    knots = np.concatenate([np.zeros(degree), np.linspace(0, 1, n - degree + 1), np.ones(degree)])
    return BSpline(knots, pts, degree)(np.linspace(0, 1, samples))


# Columns: set these to your table's column names
SOURCE = "Origin terminal"  # role: source
SOURCE_GROUP = "Origin country"  # role: source_group
TARGET = "Destination terminal"  # role: target
TARGET_GROUP = "Destination country"  # role: target_group
WEIGHT = "Weekly trailers"  # role: weight

# Data: replace this block with your own table, for example df = pd.read_csv("freight_lanes.csv")
np.random.seed(42)
terminals = {
    "Germany": ["Hamburg", "Bremen", "Hannover", "Dortmund", "Cologne", "Frankfurt", "Nuremberg", "Munich", "Leipzig"],
    "Netherlands": ["Rotterdam", "Amsterdam", "Venlo", "Eindhoven", "Utrecht", "Tilburg"],
    "France": ["Lille", "Paris", "Le Havre", "Lyon", "Marseille", "Bordeaux", "Strasbourg", "Nantes"],
    "Spain": ["Barcelona", "Valencia", "Madrid", "Zaragoza", "Bilbao", "Seville", "Algeciras"],
    "Italy": ["Milan", "Turin", "Genoa", "Verona", "Bologna", "La Spezia", "Naples"],
    "Poland": ["Gdansk", "Poznan", "Warsaw", "Lodz", "Wroclaw", "Katowice"],
}
# relative lane intensity between countries: freight corridors are strong, others are thin
corridor = pd.DataFrame(
    [
        [5, 6, 3, 1, 3, 4],
        [6, 4, 3, 1, 1, 2],
        [3, 3, 5, 4, 2, 1],
        [1, 1, 4, 5, 2, 0],
        [3, 1, 2, 2, 4, 1],
        [4, 2, 1, 0, 1, 4],
    ],
    index=list(terminals),
    columns=list(terminals),
)
country_of = {city: country for country, cities in terminals.items() for city in cities}
cities = list(country_of)
lanes = {}
while len(lanes) < 200:
    origin, destination = np.random.choice(cities, 2, replace=False)
    if np.random.rand() < corridor.loc[country_of[origin], country_of[destination]] / 6:
        lanes[(origin, destination)] = (
            int(np.random.randint(1, 4) * corridor.loc[country_of[origin], country_of[destination]] / 2) + 1
        )
df = pd.DataFrame(
    {
        SOURCE: [o for o, _ in lanes],
        SOURCE_GROUP: [country_of[o] for o, _ in lanes],
        TARGET: [d for _, d in lanes],
        TARGET_GROUP: [country_of[d] for _, d in lanes],
        WEIGHT: list(lanes.values()),
    }
)

# Plot: reads only df and the constants above
# Leaves in group order, each group's leaves side by side with a gap before the next group
leaves = pd.concat(
    [
        df[[SOURCE, SOURCE_GROUP]].set_axis(["leaf", "group"], axis=1),
        df[[TARGET, TARGET_GROUP]].set_axis(["leaf", "group"], axis=1),
    ]
).drop_duplicates("leaf")
groups = list(dict.fromkeys(leaves["group"]))
leaves["group_rank"] = leaves["group"].map({g: i for i, g in enumerate(groups)})
leaves = leaves.sort_values(["group_rank"], kind="stable").reset_index(drop=True)
slot = np.arange(len(leaves)) + leaves["group_rank"].to_numpy() * GAP_SLOTS
leaves["theta"] = np.pi / 2 - 2 * np.pi * slot / (len(leaves) + len(groups) * GAP_SLOTS)
leaves["x"] = np.cos(leaves["theta"])
leaves["y"] = np.sin(leaves["theta"])
leaf_info = leaves.set_index("leaf")

# Group control points sit at the mean direction of their leaves
group_dir = leaves.groupby("group", sort=False)[["x", "y"]].mean()
group_xy = group_dir.div(np.hypot(group_dir["x"], group_dir["y"]), axis=0) * GROUP_RADIUS

# One bundled B-spline per link: leaf → group → centre → group → leaf (inside one group: leaf → group → leaf)
curves = []
for link, row in df.reset_index(drop=True).iterrows():
    start, end = leaf_info.loc[row[SOURCE]], leaf_info.loc[row[TARGET]]
    via_start = group_xy.loc[start["group"]].to_numpy()
    via_end = group_xy.loc[end["group"]].to_numpy()
    if start["group"] == end["group"]:
        control = np.array([start[["x", "y"]], via_start, end[["x", "y"]]], dtype=float)
    else:
        control = np.array([start[["x", "y"]], via_start, [0.0, 0.0], via_end, end[["x", "y"]]], dtype=float)
    path = bundled_curve(control * 0.985, BUNDLING, CURVE_SAMPLES)
    curves.append(
        pd.DataFrame(
            {"x": path[:, 0], "y": path[:, 1], "link": link, SOURCE_GROUP: row[SOURCE_GROUP], WEIGHT: row[WEIGHT]}
        )
    )
curves = pd.concat(curves, ignore_index=True)

# Leaf names outside the circle, rotated along the radius and flipped on the left half
degrees = np.degrees(leaves["theta"])
right = leaves["x"] >= -1e-9
leaves["label_angle"] = np.where(right, degrees, degrees + 180)
leaves["lx"] = leaves["x"] * 1.04
leaves["ly"] = leaves["y"] * 1.04
leaves[SOURCE_GROUP] = leaves["group"]

# Colors follow the source groups; groups past the eighth fall back to the muted "other" anchor, never a reused hue
source_groups = [g for g in groups if g in set(df[SOURCE_GROUP])][: len(IMPRINT_PALETTE)]
group_colors = {g: IMPRINT_PALETTE[i] for i, g in enumerate(source_groups)}
title = "Freight Lanes · edge-bundling-hierarchical · python · letsplot · anyplot.ai"
title_size = max(11, round(16 * 67 / len(title))) if len(title) > 67 else 16
extent = 1.04 + 0.03 * leaves["leaf"].str.len().max() + 0.02

plot = (
    ggplot()
    + geom_path(
        aes(x="x", y="y", group="link", color=SOURCE_GROUP, size=WEIGHT), data=curves, alpha=0.35, tooltips="none"
    )
    + geom_point(aes(x="x", y="y", color=SOURCE_GROUP), data=leaves, size=2.2, tooltips="none")
    + geom_text(
        aes(x="lx", y="ly", label="leaf", angle="label_angle"), data=leaves[right], hjust=0, size=4.8, color=INK_SOFT
    )
    + geom_text(
        aes(x="lx", y="ly", label="leaf", angle="label_angle"), data=leaves[~right], hjust=1, size=4.8, color=INK_SOFT
    )
    + scale_color_manual(values=group_colors, breaks=source_groups, na_value=INK_MUTED, name=SOURCE_GROUP)
    + scale_size(range=[0.35, 1.6], name=WEIGHT)
    + guides(
        color=guide_legend(nrow=1, override_aes={"alpha": 1, "size": 3}),
        size=guide_legend(nrow=1, override_aes={"color": INK_SOFT, "alpha": 1}),
    )
    + scale_x_continuous(limits=[-extent, extent], expand=[0, 0])
    + scale_y_continuous(limits=[-extent, extent], expand=[0, 0])
    + coord_fixed()
    + labs(title=title)
    + theme_void()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        plot_title=element_text(color=INK, size=title_size, hjust=0.5),
        legend_position="bottom",
        legend_box="vertical",
        legend_background=element_blank(),
        legend_title=element_text(color=INK, size=11),
        legend_text=element_text(color=INK_SOFT, size=10),
    )
)
plot = gggrid([plot]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
