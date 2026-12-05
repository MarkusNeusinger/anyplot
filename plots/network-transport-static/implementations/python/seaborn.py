""" anyplot.ai
network-transport-static: Static Transport Network Diagram
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 82/100 | Updated: 2026-12-05
"""

import os

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

sns.set_theme(
    style="white",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "grid.color": INK_SOFT,
        "grid.alpha": 0.10,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants
ROUTE_TYPE_NAMES = {"regional": "Regional Express (RE)", "local": "Local Service (S)", "express": "Express (EX)"}
# Station-name sides tried in order of preference: above, below, right, left
NAME_SIDES = [(0.0, 1.0), (0.0, -1.0), (1.0, 0.0), (-1.0, 0.0)]


def overlap(a, b):
    """Overlap area of two boxes given as (cx, cy, half width, half height)."""
    ox = min(a[0] + a[2], b[0] + b[2]) - max(a[0] - a[2], b[0] - b[2])
    oy = min(a[1] + a[3], b[1] + b[3]) - max(a[1] - a[3], b[1] - b[3])
    return max(ox, 0) * max(oy, 0)


# Columns: set these to your table's column names
SOURCE = "source_id"  # role: source
TARGET = "target_id"  # role: target
ROUTE_ID = "route_id"  # role: route_id
DEPARTURE = "departure_time"  # role: departure_time
ARRIVAL = "arrival_time"  # role: arrival_time
ROUTE_TYPE = "route_type"  # role: route_type
SOURCE_LABEL = "source_label"  # role: extra
SOURCE_X = "source_x"  # role: source_x
SOURCE_Y = "source_y"  # role: source_y
TARGET_LABEL = "target_label"  # role: extra
TARGET_X = "target_x"  # role: target_x
TARGET_Y = "target_y"  # role: target_y
STATION_ID = "id"  # role: extra
STATION_LABEL = "label"  # role: extra
STATION_X = "x"  # role: extra
STATION_Y = "y"  # role: extra

# Data: replace this block with your own table, one row per route with its stations' label and x/y
# coordinates, for example df = pd.read_csv("routes.csv")
nodes = pd.DataFrame(
    {
        STATION_ID: list("ABCDEFGHIJ"),
        STATION_LABEL: [
            "Central Station",
            "North Terminal",
            "East Hub",
            "West Junction",
            "Park Station",
            "Market Square",
            "Airport",
            "Industrial Zone",
            "University",
            "Harbor",
        ],
        STATION_X: [0.5, 0.2, 0.8, 0.1, 0.4, 0.6, 0.9, 0.15, 0.5, 0.85],
        STATION_Y: [0.9, 0.7, 0.7, 0.45, 0.55, 0.55, 0.45, 0.2, 0.25, 0.15],
    }
).set_index(STATION_ID)
routes = pd.DataFrame(
    {
        SOURCE: list("AABCDGBEFDEFAHI"),
        TARGET: list("BCDGHJEFCEIIGIJ"),
        ROUTE_ID: ["RE 01", "RE 02", "RE 01", "RE 02", "RE 01", "RE 02"]
        + ["S 10", "S 10", "S 10", "S 20", "S 20", "S 10", "EX 99", "S 30", "S 30"],
        DEPARTURE: ["06:00", "06:15", "06:22", "06:40", "06:50", "07:10"]
        + ["07:00", "07:15", "07:28", "07:30", "07:52", "08:00", "08:00", "08:15", "08:45"],
        ARRIVAL: ["06:18", "06:35", "06:45", "07:05", "07:15", "07:40"]
        + ["07:12", "07:25", "07:42", "07:48", "08:10", "08:18", "08:35", "08:40", "09:15"],
        ROUTE_TYPE: ["regional"] * 6 + ["local"] * 5 + ["local", "express", "local", "local"],
    }
)
df = routes.join(nodes.add_prefix("source_"), on=SOURCE).join(nodes.add_prefix("target_"), on=TARGET)

# Plot: reads only df and the constants above
# One row per station, derived from the route table
station_cols = [STATION_ID, STATION_LABEL, STATION_X, STATION_Y]
ends = [
    df[[SOURCE, SOURCE_LABEL, SOURCE_X, SOURCE_Y]].set_axis(station_cols, axis=1),
    df[[TARGET, TARGET_LABEL, TARGET_X, TARGET_Y]].set_axis(station_cols, axis=1),
]
stations = pd.concat(ends).drop_duplicates(STATION_ID).reset_index(drop=True)
station_pos = stations.set_index(STATION_ID)[[STATION_X, STATION_Y]]
route_types = list(dict.fromkeys(df[ROUTE_TYPE]))
type_colors = {kind: IMPRINT_PALETTE[i] for i, kind in enumerate(route_types)}
x_span = station_pos[STATION_X].max() - station_pos[STATION_X].min()
y_span = station_pos[STATION_Y].max() - station_pos[STATION_Y].min()

# Layout first, so every label can be placed in display points where text, nodes and arrows share one unit
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
# Margins leave room for a station name beside or below a node on the outer rim
ax.set_xlim(station_pos[STATION_X].min() - 0.2 * x_span, station_pos[STATION_X].max() + 0.2 * x_span)
ax.set_ylim(station_pos[STATION_Y].min() - 0.14 * y_span, station_pos[STATION_Y].max() + 0.14 * y_span)
ax.axis("off")
ax.set_title("network-transport-static · python · seaborn · anyplot.ai", fontsize=12, color=INK)
plt.tight_layout()
pt_per_px = 72 / fig.dpi
station_pt = {sid: ax.transData.transform(xy) * pt_per_px for sid, xy in station_pos.iterrows()}

# Edge geometry in points; parallel routes between one pair are offset sideways
edges = []
pair_count = {}
for _, route in df.iterrows():
    p1, p2 = station_pt[route[SOURCE]], station_pt[route[TARGET]]
    # A route with a missing station coordinate has no edge to draw; matplotlib's shrunk arrow
    # raises on a NaN endpoint instead of skipping it, so the route is skipped here
    if np.isnan([*p1, *p2]).any():
        continue
    pair = frozenset((route[SOURCE], route[TARGET]))
    pair_count[pair] = pair_count.get(pair, 0) + 1
    unit = (p2 - p1) / max(np.hypot(*(p2 - p1)), 1e-9)
    shift = np.array([-unit[1], unit[0]]) * (pair_count[pair] - 1) * 9
    edges.append((route, p1 + shift, p2 + shift, unit))

# Obstacles in points (cx, cy, half width, half height): nodes and arrowheads at each destination border
obstacles = [(*p, 13, 13) for p in station_pt.values() if not np.isnan(p).any()]
obstacles += [(*(p2 - unit * 19), 8, 8) for _, _, p2, unit in edges]

# Station names go to the side of the node farthest from every edge that touches it
name_boxes = []
for _, station in stations.iterrows():
    sid, p = station[STATION_ID], station_pt[station[STATION_ID]]
    if np.isnan(p).any():
        continue
    away = [b - a for _, a, b, _ in edges if (a == p).all()] + [a - b for _, a, b, _ in edges if (b == p).all()]
    away = [v / np.hypot(*v) for v in away if np.hypot(*v) > 0]
    side = max(
        NAME_SIDES,
        key=lambda d: (
            min([np.arccos(np.clip(np.dot(d, v), -1, 1)) for v in away] or [np.pi]) - 0.05 * NAME_SIDES.index(d)
        ),
    )
    half_w, half_h = 2.4 * len(str(station[STATION_LABEL])) + 3.5, 7
    center = p + np.array(side) * (np.array([half_w, half_h]) + 15)
    name_boxes.append((station[STATION_LABEL], center))
    obstacles.append((*center, half_w, half_h))

# Routes first so nodes sit on top; each label slides along its own edge to the least crowded spot
for route, p1, p2, _ in edges:
    color = type_colors[route[ROUTE_TYPE]]
    ax.annotate(
        "",
        xy=ax.transData.inverted().transform(p2 / pt_per_px),
        xytext=ax.transData.inverted().transform(p1 / pt_per_px),
        arrowprops={"arrowstyle": "-|>", "color": color, "lw": 1.4, "shrinkA": 13, "shrinkB": 13, "mutation_scale": 11},
    )
    label_text = f"{route[ROUTE_ID]}\n{route[DEPARTURE]}→{route[ARRIVAL]}"
    half_w = 2.0 * max(len(line) for line in label_text.split("\n")) + 4
    candidates = []
    for t in np.linspace(0.2, 0.8, 25):
        box = (*(p1 + t * (p2 - p1)), half_w, 12)
        candidates.append((sum(overlap(box, other) for other in obstacles), abs(t - 0.5), box))
    box = min(candidates, key=lambda c: c[:2])[2]
    obstacles.append(box)
    ax.text(
        *ax.transData.inverted().transform(np.array(box[:2]) / pt_per_px),
        label_text,
        fontsize=6.5,
        ha="center",
        va="center",
        color=INK,
        zorder=5,
        bbox={"boxstyle": "round,pad=0.25", "facecolor": ELEVATED_BG, "edgecolor": color, "alpha": 0.92, "lw": 0.9},
    )

# Station nodes
sns.scatterplot(
    data=stations,
    x=STATION_X,
    y=STATION_Y,
    s=420,
    color=IMPRINT_PALETTE[0],
    edgecolor=INK_SOFT,
    linewidth=1.3,
    ax=ax,
    zorder=10,
    legend=False,
)

for label, center in name_boxes:
    ax.text(
        *ax.transData.inverted().transform(center / pt_per_px),
        label,
        fontsize=7.5,
        fontweight="bold",
        ha="center",
        va="center",
        color=INK,
        bbox={"boxstyle": "round,pad=0.3", "facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "alpha": 0.94, "lw": 0.6},
        zorder=11,
    )
for _, station in stations.iterrows():
    ax.text(
        station[STATION_X],
        station[STATION_Y],
        station[STATION_ID],
        fontsize=9,
        fontweight="bold",
        color=PAGE_BG,
        ha="center",
        va="center",
        zorder=11,
    )

legend_handles = [
    mpatches.Patch(color=type_colors[kind], label=ROUTE_TYPE_NAMES.get(kind, kind)) for kind in route_types
]
ax.legend(handles=legend_handles, loc="upper left", fontsize=8, framealpha=0.92, edgecolor=INK_SOFT)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
