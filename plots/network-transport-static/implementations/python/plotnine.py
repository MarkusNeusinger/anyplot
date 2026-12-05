"""anyplot.ai
network-transport-static: Static Transport Network Diagram
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    arrow,
    element_rect,
    element_text,
    geom_label,
    geom_segment,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_color_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_void,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per route type in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
TYPE_NAMES = {"RE": "RE (Express)", "RB": "RB (Regional)", "AE": "AE (Airport)", "S": "S (Local)"}

# Columns: set these to your table's column names
SOURCE = "Source station"  # role: source
TARGET = "Target station"  # role: target
ROUTE = "Route"  # role: route_id
DEPARTURE = "Departure"  # role: departure_time
ARRIVAL = "Arrival"  # role: arrival_time
SOURCE_X = "Source x"  # role: source_x
SOURCE_Y = "Source y"  # role: source_y
TARGET_X = "Target x"  # role: target_x
TARGET_Y = "Target y"  # role: target_y

# Data: replace this block with your own edge list, for example df = pd.read_csv("routes.csv")
# Fictional regional rail network: station name -> (x, y) schematic position
stations = {
    "Marlow Central": (0.50, 0.50),
    "Ashby North": (0.50, 0.85),
    "Brenton South": (0.50, 0.15),
    "Eastvale": (0.85, 0.50),
    "Westmere": (0.15, 0.50),
    "Fairhaven": (0.68, 0.75),
    "Glenross": (0.25, 0.75),
    "Holm Cross": (0.86, 0.22),
    "Kelby Heath": (0.22, 0.18),
    "Irwell Airport": (0.97, 0.80),
    "Kestrel Univ.": (0.05, 0.30),
    "Thornby Works": (0.64, 0.00),
}
services = [
    ("Marlow Central", "Ashby North", "RE1", "06:00", "06:25"),
    ("Ashby North", "Marlow Central", "RE1", "06:30", "06:55"),
    ("Marlow Central", "Brenton South", "RE2", "06:15", "06:40"),
    ("Brenton South", "Marlow Central", "RE2", "06:45", "07:10"),
    ("Marlow Central", "Eastvale", "RE3", "07:00", "07:20"),
    ("Eastvale", "Marlow Central", "RE3", "07:30", "07:50"),
    ("Marlow Central", "Westmere", "RE4", "07:15", "07:35"),
    ("Westmere", "Marlow Central", "RE4", "07:45", "08:05"),
    ("Ashby North", "Fairhaven", "RB1", "08:00", "08:15"),
    ("Fairhaven", "Irwell Airport", "RB1", "08:20", "08:40"),
    ("Ashby North", "Glenross", "RB2", "08:00", "08:15"),
    ("Glenross", "Westmere", "RB2", "08:20", "08:40"),
    ("Brenton South", "Holm Cross", "RB3", "08:00", "08:15"),
    ("Holm Cross", "Eastvale", "RB3", "08:20", "08:40"),
    ("Brenton South", "Kelby Heath", "RB4", "08:00", "08:15"),
    ("Kelby Heath", "Westmere", "RB4", "08:20", "08:40"),
    ("Marlow Central", "Eastvale", "AE1", "09:00", "09:15"),
    ("Eastvale", "Irwell Airport", "AE1", "09:20", "09:35"),
    ("Irwell Airport", "Eastvale", "AE1", "10:00", "10:15"),
    ("Eastvale", "Marlow Central", "AE1", "10:20", "10:35"),
    ("Marlow Central", "Kestrel Univ.", "S1", "08:30", "08:50"),
    ("Kestrel Univ.", "Kelby Heath", "S1", "08:55", "09:10"),
    ("Marlow Central", "Thornby Works", "S2", "09:00", "09:25"),
    ("Thornby Works", "Brenton South", "S2", "09:30", "09:45"),
]
df = pd.DataFrame(
    [(s, t, r, dep, arr, *stations[s], *stations[t]) for s, t, r, dep, arr in services],
    columns=[SOURCE, TARGET, ROUTE, DEPARTURE, ARRIVAL, SOURCE_X, SOURCE_Y, TARGET_X, TARGET_Y],
)

# Plot: reads only df and the constants above
edges = df.copy()
ROUTE_TYPE = "Route type"
edges[ROUTE_TYPE] = edges[ROUTE].str.extract(r"([A-Z]+)")[0]
route_types = edges[ROUTE_TYPE].unique().tolist()

# Station table derived from the edge list
nodes = pd.concat(
    [
        edges[[SOURCE, SOURCE_X, SOURCE_Y]].set_axis(["name", "x", "y"], axis=1),
        edges[[TARGET, TARGET_X, TARGET_Y]].set_axis(["name", "x", "y"], axis=1),
    ]
).drop_duplicates("name")

# One slot per service on a station pair, spread across the pair's line so every
# service (both directions included) gets its own offset edge
pair_key = edges.apply(lambda r: tuple(sorted((r[SOURCE], r[TARGET]))), axis=1)
slot = edges.groupby(pair_key).cumcount()
count = edges.groupby(pair_key)[ROUTE].transform("size")
GAP = 0.035
canon_forward = (edges[SOURCE] < edges[TARGET]).map({True: 1.0, False: -1.0})

dx = (edges[TARGET_X] - edges[SOURCE_X]).astype(float)
dy = (edges[TARGET_Y] - edges[SOURCE_Y]).astype(float)
length = np.hypot(dx, dy)
# The perpendicular is taken on the canonical direction, so opposite services separate
nx = -dy / length * canon_forward
ny = dx / length * canon_forward
shift = (slot - (count - 1) / 2) * GAP
x0 = edges[SOURCE_X] + nx * shift
y0 = edges[SOURCE_Y] + ny * shift
x1 = edges[TARGET_X] + nx * shift
y1 = edges[TARGET_Y] + ny * shift

# Trim both ends at the border of the station boxes so arrowheads stay visible
half_w = nodes.set_index("name").index.to_series().str.len() * 0.0046 + 0.010
half_h = 0.034


def trim(names, ux, uy):
    """Fraction of the edge that lies inside the station box of each end."""
    hw = names.map(half_w).to_numpy()
    return np.minimum(hw / np.maximum(np.abs(ux), 1e-9), half_h / np.maximum(np.abs(uy), 1e-9)) + 0.004


ex = (x1 - x0).to_numpy()
ey = (y1 - y0).to_numpy()
t_start = trim(edges[SOURCE], ex, ey)
t_end = trim(edges[TARGET], ex, ey)
edges["x0"] = x0 + ex * t_start
edges["y0"] = y0 + ey * t_start
edges["x1"] = x1 - ex * t_end
edges["y1"] = y1 - ey * t_end

# Outer services of a pair (and lone services) carry their label beside the line,
# on the side away from the pair's other lines; inner services label on the line
side = np.sign(shift).replace(0, 1.0)
ox = nx * side
oy = ny * side
lone = count == 1
outer = lone | (shift.abs() >= shift.abs().groupby(pair_key).transform("max") - 1e-9)
LABEL_GAP = 0.012
LONE_LABEL_T = 0.5
# A lone service labels on its right or upper side
flip = (ox < -1e-9) | ((ox.abs() < 1e-9) & (oy < 0))
ox = ox.where(~(lone & flip), -ox)
oy = oy.where(~(lone & flip), -oy)
# Lone services carry their label nearer the departure end, which keeps labels of
# edges that cross in the same region apart
along = pd.Series(np.where(lone, LONE_LABEL_T, 0.5), index=edges.index)
edges["lx"] = edges["x0"] + (edges["x1"] - edges["x0"]) * along + np.where(outer, ox * LABEL_GAP, 0)
edges["ly"] = edges["y0"] + (edges["y1"] - edges["y0"]) * along + np.where(outer, oy * LABEL_GAP, 0)
edges["outer"] = outer
edges["ha"] = np.select(
    [(ox > 0.3).to_numpy(dtype=bool), (ox < -0.3).to_numpy(dtype=bool)], ["left", "right"], "center"
)
edges["va"] = np.select(
    [(oy > 0.3).to_numpy(dtype=bool), (oy < -0.3).to_numpy(dtype=bool)], ["bottom", "top"], "center"
)
edges["text"] = edges[ROUTE] + " | " + edges[DEPARTURE] + "→" + edges[ARRIVAL]

x_pad = (nodes["x"].max() - nodes["x"].min()) * 0.09
y_pad = (nodes["y"].max() - nodes["y"].min()) * 0.05

plot = (
    ggplot()
    + geom_segment(
        data=edges,
        mapping=aes(x="x0", y="y0", xend="x1", yend="y1", color=ROUTE_TYPE),
        size=1.0,
        arrow=arrow(length=0.07, type="closed", angle=22),
    )
    + geom_label(
        data=edges[~edges["outer"]],
        mapping=aes(x="lx", y="ly", label="text"),
        size=6.2,
        color=INK,
        fill=PAGE_BG,
        label_size=0,
        label_padding=0.12,
        show_legend=False,
    )
    + geom_label(
        data=nodes,
        mapping=aes(x="x", y="y", label="name"),
        size=6.4,
        fontweight="bold",
        color=INK,
        fill=ELEVATED_BG,
        label_size=0.5,
        label_padding=0.3,
        show_legend=False,
    )
    + scale_color_manual(values=IMPRINT_PALETTE, limits=route_types, labels=[TYPE_NAMES.get(t, t) for t in route_types])
    + scale_x_continuous(limits=(nodes["x"].min() - x_pad, nodes["x"].max() + x_pad))
    + scale_y_continuous(limits=(nodes["y"].min() - y_pad, nodes["y"].max() + y_pad))
    + guides(color=guide_legend(nrow=1))
    + labs(title="network-transport-static · python · plotnine · anyplot.ai", color=ROUTE_TYPE)
    + theme_void()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        plot_title=element_text(size=12, ha="center", weight="bold", color=INK, margin={"t": 10, "b": 4}),
        legend_position="bottom",
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_title=element_text(size=9, weight="bold", color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
    )
)

for (ha, va), group in edges[edges["outer"]].groupby(["ha", "va"]):
    plot += geom_label(
        data=group,
        mapping=aes(x="lx", y="ly", label="text"),
        size=6.2,
        color=INK,
        fill=PAGE_BG,
        label_size=0,
        label_padding=0.12,
        ha=ha,
        va=va,
        show_legend=False,
    )

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
