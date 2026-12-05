""" anyplot.ai
network-transport-static: Static Transport Network Diagram
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-05
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import rcParams
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath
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
    "Ashby North": (0.50, 0.95),
    "Brenton South": (0.50, 0.05),
    "Eastvale": (0.86, 0.50),
    "Westmere": (0.20, 0.50),
    "Fairhaven": (0.74, 0.88),
    "Glenross": (0.24, 0.88),
    "Holm Cross": (0.88, 0.03),
    "Kelby Heath": (0.14, 0.03),
    "Irwell Airport": (1.00, 0.80),
    "Kestrel Univ.": (0.33, 0.20),
    "Thornby Works": (0.76, 0.23),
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

edges["text"] = edges[ROUTE] + "\n" + edges[DEPARTURE] + "→" + edges[ARRIVAL]

STATION_PT = 8
ROUTE_PT = 7
STATION_PAD = 0.3  # box padding, in multiples of the font size
x_pad = (nodes["x"].max() - nodes["x"].min()) * 0.09
y_pad = (nodes["y"].max() - nodes["y"].min()) * 0.05

station_layer = geom_label(
    data=nodes,
    mapping=aes(x="x", y="y", label="name"),
    size=STATION_PT,
    fontweight="bold",
    color=INK,
    fill=ELEVATED_BG,
    label_size=0.5,
    label_padding=STATION_PAD,
    show_legend=False,
)
chrome = [
    scale_color_manual(values=IMPRINT_PALETTE, limits=route_types, labels=[TYPE_NAMES.get(t, t) for t in route_types]),
    scale_x_continuous(limits=(nodes["x"].min() - x_pad, nodes["x"].max() + x_pad)),
    scale_y_continuous(limits=(nodes["y"].min() - y_pad, nodes["y"].max() + y_pad)),
    guides(color=guide_legend(nrow=1)),
    labs(title="network-transport-static · python · plotnine · anyplot.ai", color=ROUTE_TYPE),
    theme_void(),
    theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        plot_title=element_text(size=12, ha="center", weight="bold", color=INK, margin={"t": 10, "b": 4}),
        legend_position="bottom",
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_title=element_text(size=9, weight="bold", color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
    ),
]

# Measure the drawn panel once, so the edge geometry below works in printed points:
# station boxes, parallel-edge gaps and label offsets then match the rendered text
probe = (
    ggplot(edges)
    + geom_segment(aes(x=SOURCE_X, y=SOURCE_Y, xend=TARGET_X, yend=TARGET_Y, color=ROUTE_TYPE))
    + station_layer
    + chrome
)
probe_fig = probe.draw()
probe_fig.draw_without_rendering()  # run the layout so the panel has its final position
panel = probe_fig.axes[0].get_position()
plt.close(probe_fig)
x_lo, x_hi = probe_fig.axes[0].get_xlim()
y_lo, y_hi = probe_fig.axes[0].get_ylim()
PT_X = panel.width * 8 * 72 / (x_hi - x_lo)  # points per data unit
PT_Y = panel.height * 4.5 * 72 / (y_hi - y_lo)

# Station box half sizes in points, from the bold label text itself
bold = FontProperties(family=rcParams["font.family"], weight="bold", size=STATION_PT)
half_w = pd.Series(nodes["name"].to_numpy(), index=nodes["name"]).map(
    lambda s: TextPath((0, 0), str(s), prop=bold).get_extents().width / 2
)
half_w = half_w + STATION_PAD * STATION_PT + 1.5
HALF_H = STATION_PT * 0.6 + STATION_PAD * STATION_PT + 1.5

# One slot per service on a station pair, spread across the pair's line so every
# service (both directions included) gets its own offset edge
pair_key = edges.apply(lambda r: tuple(sorted((r[SOURCE], r[TARGET]))), axis=1)
slot = edges.groupby(pair_key).cumcount()
count = edges.groupby(pair_key)[ROUTE].transform("size")
GAP = 12.0  # points between parallel edges
canon_forward = np.where(edges[SOURCE] < edges[TARGET], 1.0, -1.0)

sx, sy = edges[SOURCE_X] * PT_X, edges[SOURCE_Y] * PT_Y
tx, ty = edges[TARGET_X] * PT_X, edges[TARGET_Y] * PT_Y
length = np.hypot(tx - sx, ty - sy)
ux, uy = (tx - sx) / length, (ty - sy) / length
# The perpendicular is taken on the canonical direction, so opposite services separate
nx, ny = -uy * canon_forward, ux * canon_forward
shift = (slot - (count - 1) / 2) * GAP


def box_exit(names, ux, uy):
    """Distance from a station's centre to its box border along the edge direction."""
    hw = names.map(half_w).to_numpy()
    return np.minimum(hw / np.maximum(np.abs(ux), 1e-9), HALF_H / np.maximum(np.abs(uy), 1e-9))


d_start = box_exit(edges[SOURCE], ux, uy) + 2
d_end = box_exit(edges[TARGET], ux, uy) + 2
edges["x0"] = (sx + nx * shift + ux * d_start) / PT_X
edges["y0"] = (sy + ny * shift + uy * d_start) / PT_Y
edges["x1"] = (tx + nx * shift - ux * d_end) / PT_X
edges["y1"] = (ty + ny * shift - uy * d_end) / PT_Y

# Each label runs parallel to its own edge. Outer services of a pair (and lone
# services) sit just beside their line, on the side away from the pair's other
# lines; inner services sit on the line, knocking it out behind the text.
side = np.sign(shift).replace(0, 1.0)
ox, oy = nx * side, ny * side
lone = count == 1
outer = lone | (shift.abs() >= shift.abs().groupby(pair_key).transform("max") - 1e-9)
offset = np.where(outer, ROUTE_PT * 1.4 + 2, 0)  # half a two-line label plus a gap
# Inner labels alternate along the pair's canonical direction so neighbours never stack
along = np.where(slot % 2 == 0, 0.24, 0.76)
along = np.where(outer, 0.5, np.where(canon_forward > 0, along, 1 - along))
ax_, ay_ = (edges["x0"] * PT_X).to_numpy(), (edges["y0"] * PT_Y).to_numpy()
bx_, by_ = (edges["x1"] * PT_X).to_numpy(), (edges["y1"] * PT_Y).to_numpy()
mid_x = ax_ + (bx_ - ax_) * along
mid_y = ay_ + (by_ - ay_) * along
lx = mid_x + ox.to_numpy() * offset
ly = mid_y + oy.to_numpy() * offset

# Station box centres and half sizes in points
node_x, node_y = (nodes["x"] * PT_X).to_numpy(), (nodes["y"] * PT_Y).to_numpy()
node_hw = nodes["name"].map(half_w).to_numpy()


# A label's box as a grid of points, along and across its text
LABEL_HALF_LEN, LABEL_HALF_H = ROUTE_PT * 3.6, ROUTE_PT * 1.35
grid_a, grid_c = (g.ravel() for g in np.meshgrid(np.linspace(-1, 1, 9), np.linspace(-1, 1, 3)))


def box_points(cx, cy, ex, ey):
    """Sample points over label boxes centred at (cx, cy) running along (ex, ey)."""
    cx, cy, ex, ey = (np.atleast_1d(v)[:, None] for v in (cx, cy, ex, ey))
    px = cx + grid_a * LABEL_HALF_LEN * ex - grid_c * LABEL_HALF_H * ey
    py = cy + grid_a * LABEL_HALF_LEN * ey + grid_c * LABEL_HALF_H * ex
    return px.ravel(), py.ravel()


def clearance(cx, cy, own):
    """Score a label spot: fewest box points touching other edges, stations or labels, then the widest gap."""
    px, py = box_points(cx, cy, ux.iloc[own], uy.iloc[own])
    abx, aby = bx_ - ax_, by_ - ay_
    t = np.clip(((px[:, None] - ax_) * abx + (py[:, None] - ay_) * aby) / (abx**2 + aby**2), 0, 1)
    to_edges = np.hypot(px[:, None] - ax_ - t * abx, py[:, None] - ay_ - t * aby)
    to_edges[:, own] = np.inf
    gx = np.maximum(np.abs(px[:, None] - node_x) - node_hw, 0)
    gy = np.maximum(np.abs(py[:, None] - node_y) - HALF_H, 0)
    others = np.arange(len(lx)) != own
    qx, qy = box_points(lx[others], ly[others], ux.to_numpy()[others], uy.to_numpy()[others])
    to_labels = np.hypot(px[:, None] - qx, py[:, None] - qy) - 4  # grid spacing slack
    to_own_tip = np.hypot(px - bx_[own], py - by_[own]) - 8  # the label's own arrowhead
    gap = np.minimum.reduce([to_edges.min(axis=1), np.hypot(gx, gy).min(axis=1), to_labels.min(axis=1), to_own_tip])
    return -(gap < 3.5).sum(), gap.min()  # 3.5 pt: half the grid spacing


# Every outer label takes the spot along its line that leaves it the most room, and
# a lone service also picks its side; the label stays beside its own edge either way.
# Two passes let the first labels react to where the later ones went.
for i in np.tile(np.flatnonzero(outer.to_numpy()), 2):
    best = None
    for t in (0.5, 0.4, 0.6, 0.3, 0.7, 0.25, 0.75):
        for s in (1, -1) if lone.iloc[i] else (1,):
            cx = ax_[i] + (bx_[i] - ax_[i]) * t + s * ox.iloc[i] * offset[i]
            cy = ay_[i] + (by_[i] - ay_[i]) * t + s * oy.iloc[i] * offset[i]
            room = clearance(cx, cy, i)
            if best is None or room > best:
                best, lx[i], ly[i] = room, cx, cy
edges["lx"] = lx / PT_X
edges["ly"] = ly / PT_Y
angle = np.degrees(np.arctan2(uy, ux))
edges["angle"] = (angle + 90) % 180 - 90  # keep text upright

plot = (
    ggplot()
    + geom_segment(
        data=edges,
        mapping=aes(x="x0", y="y0", xend="x1", yend="y1", color=ROUTE_TYPE),
        size=1.0,
        arrow=arrow(length=0.07, type="closed", angle=22),
    )
    + geom_label(
        data=edges,
        mapping=aes(x="lx", y="ly", label="text", angle="angle"),
        size=ROUTE_PT,
        color=INK,
        fill=PAGE_BG,
        label_size=0,
        label_padding=0.12,
        show_legend=False,
    )
    + station_layer
    + chrome
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
