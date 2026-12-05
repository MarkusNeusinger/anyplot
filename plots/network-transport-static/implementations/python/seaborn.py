"""anyplot.ai
network-transport-static: Static Transport Network Diagram
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-11-22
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
# A route without coordinates for both stations cannot be placed
df = df.dropna(subset=[SOURCE_X, SOURCE_Y, TARGET_X, TARGET_Y])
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

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Routes first so nodes sit on top; parallel routes between one pair are offset sideways
pair_count = {}

# Station names sit above or below their node, on the side facing away from the incident routes,
# so no name box covers an arrowhead
station_rows = stations.to_dict("records")
incident = {row[STATION_ID]: [] for row in station_rows}
for route in df.to_dict("records"):
    for here, there in ((route[SOURCE], route[TARGET]), (route[TARGET], route[SOURCE])):
        incident[here].append(
            np.arctan2(
                (station_pos.loc[there, STATION_Y] - station_pos.loc[here, STATION_Y]) / y_span * 4.5,
                (station_pos.loc[there, STATION_X] - station_pos.loc[here, STATION_X]) / x_span * 8,
            )
        )


def clearance(angles, direction):
    return min((abs((a - direction + np.pi) % (2 * np.pi) - np.pi) for a in angles), default=np.pi)


name_side = {
    sid: 1 if clearance(angles, np.pi / 2) >= clearance(angles, -np.pi / 2) else -1 for sid, angles in incident.items()
}

# Fix the view first, so text can be measured in pixels
ax.set_xlim(station_pos[STATION_X].min() - 0.05 * x_span, station_pos[STATION_X].max() + 0.05 * x_span)
ax.set_ylim(station_pos[STATION_Y].min() - 0.09 * y_span, station_pos[STATION_Y].max() + 0.17 * y_span)
ax.axis("off")
ax.set_title("network-transport-static · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)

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

name_artists = []
for row in station_rows:
    sx, sy = row[STATION_X], row[STATION_Y]
    side = name_side[row[STATION_ID]]
    name_artists.append(
        ax.annotate(
            row[STATION_LABEL],
            (sx, sy),
            xytext=(0, side * 15),
            textcoords="offset points",
            fontsize=8,
            fontweight="bold",
            ha="center",
            va="bottom" if side > 0 else "top",
            color=INK,
            bbox={
                "boxstyle": "round,pad=0.3",
                "facecolor": ELEVATED_BG,
                "edgecolor": INK_SOFT,
                "alpha": 0.94,
                "linewidth": 0.6,
            },
            zorder=11,
        )
    )
    ax.text(sx, sy, row[STATION_ID], fontsize=9, fontweight="bold", color=PAGE_BG, ha="center", va="center", zorder=11)

legend_handles = [
    mpatches.Patch(color=type_colors[kind], label=ROUTE_TYPE_NAMES.get(kind, kind)) for kind in route_types
]
legend = ax.legend(handles=legend_handles, loc="upper left", fontsize=8, framealpha=0.92, edgecolor=INK_SOFT)

# Draw the routes and keep each edge's endpoints for the label placement
edges = []
for route in df.to_dict("records"):
    src, tgt = route[SOURCE], route[TARGET]
    x1, y1 = station_pos.loc[src]
    x2, y2 = station_pos.loc[tgt]

    pair = frozenset((src, tgt))
    pair_count[pair] = pair_count.get(pair, 0) + 1
    offset = (pair_count[pair] - 1) * 0.025 * max(x_span, y_span)

    dx, dy = x2 - x1, y2 - y1
    length = np.hypot(dx, dy)
    perp_x, perp_y = (-dy / length * offset, dx / length * offset) if length > 0 else (0.0, 0.0)
    x1o, y1o, x2o, y2o = x1 + perp_x, y1 + perp_y, x2 + perp_x, y2 + perp_y

    color = type_colors[route[ROUTE_TYPE]]
    ax.annotate(
        "",
        xy=(x2o, y2o),
        xytext=(x1o, y1o),
        arrowprops={"arrowstyle": "-|>", "color": color, "lw": 1.4, "shrinkA": 13, "shrinkB": 13, "mutation_scale": 11},
    )
    text = ax.text(
        x1o,
        y1o,
        f"{route[ROUTE_ID]}\n{route[DEPARTURE]}→{route[ARRIVAL]}",
        fontsize=8,
        ha="center",
        va="center",
        color=INK,
        zorder=5,
        bbox={
            "boxstyle": "round,pad=0.2",
            "facecolor": ELEVATED_BG,
            "edgecolor": color,
            "alpha": 0.92,
            "linewidth": 0.9,
        },
    )
    edges.append((np.array([x1o, y1o]), np.array([x2o, y2o]), text))

# Measure everything in pixels: name boxes, the legend, a square around every node (arrowhead zone included)
fig.canvas.draw()
renderer = fig.canvas.get_renderer()


def pixel_box(artist):
    box = artist.get_window_extent(renderer)
    return (box.x0, box.y0, box.x1, box.y1)


def overlap(a, b):
    return max(min(a[2], b[2]) - max(a[0], b[0]), 0) * max(min(a[3], b[3]) - max(a[1], b[1]), 0)


node_reach = 85
obstacles = [pixel_box(name.get_bbox_patch()) for name in name_artists] + [pixel_box(legend)]
for row in station_rows:
    cx, cy = ax.transData.transform((row[STATION_X], row[STATION_Y]))
    obstacles.append((cx - node_reach, cy - node_reach, cx + node_reach, cy + node_reach))

# Slide each label along its own edge: repeated passes re-place every label against all the others
steps = np.linspace(0.12, 0.88, 39)
sizes = [pixel_box(edge[2].get_bbox_patch()) for edge in edges]
sizes = [(box[2] - box[0], box[3] - box[1]) for box in sizes]


def label_box(edge, size, t):
    cx, cy = ax.transData.transform(edge[0] + t * (edge[1] - edge[0]))
    return (cx - size[0] / 2, cy - size[1] / 2, cx + size[0] / 2, cy + size[1] / 2)


positions = [0.5] * len(edges)
for _ in range(4):
    for i, edge in enumerate(edges):
        others = [label_box(e, sizes[j], positions[j]) for j, e in enumerate(edges) if j != i]
        costs = [
            (
                4 * sum(overlap(label_box(edge, sizes[i], t), o) for o in obstacles)
                + sum(overlap(label_box(edge, sizes[i], t), o) for o in others),
                abs(t - 0.5),
                t,
            )
            for t in steps
        ]
        positions[i] = min(costs)[2]

for edge, t in zip(edges, positions, strict=True):
    edge[2].set_position(edge[0] + t * (edge[1] - edge[0]))

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
