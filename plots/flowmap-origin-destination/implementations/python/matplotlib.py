""" anyplot.ai
flowmap-origin-destination: Origin-Destination Flow Map
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-10
"""

import os

import matplotlib.lines as mlines
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
LAND_COLOR = "#D4E5D4" if THEME == "light" else "#222A22"
OCEAN_COLOR = "#C8DFF0" if THEME == "light" else "#1A2D3A"
BORDER_COLOR = "#888888" if THEME == "light" else "#555555"

# Imprint palette: position 1 is the brand green used for the ports
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks (arcs sit on the basemap)
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)

# Constants
HEIGHT_FACTOR = 0.28  # arc bulge as a share of the origin-destination distance
MIN_WIDTH, MAX_WIDTH = 1.5, 8.0  # line width range for the smallest and largest flow
LOW_ALPHA, HIGH_ALPHA = 1.0, 0.65  # opacity falls from 1 at the low end to translucent at the high end
LABEL_GAP = 7  # distance of a port label from its marker, in points

# Simplified continent outlines (lon, lat) as a quiet basemap
CONTINENTS = [
    [(-170, 60), (-170, 25), (-130, 25), (-100, 20), (-80, 25), (-60, 45), (-55, 50), (-70, 70), (-170, 70)],
    [(-80, 10), (-60, 5), (-35, -5), (-35, -25), (-55, -55), (-75, -55), (-80, -20)],
    [(-10, 35), (0, 35), (30, 35), (40, 45), (30, 60), (30, 70), (10, 70), (-10, 60)],
    [(-20, 35), (35, 35), (50, 15), (50, -5), (35, -35), (20, -35), (10, -5), (-20, 5)],
    [
        (30, 35),
        (60, 25),
        (70, 25),
        (100, 20),
        (120, 25),
        (145, 45),
        (145, 55),
        (180, 65),
        (180, 75),
        (60, 75),
        (30, 50),
    ],
    [(110, -10), (155, -10), (155, -40), (130, -40), (110, -25)],
]

# Columns: set these to your table's column names
ORIGIN = "Origin port"  # role: origin_name
ORIGIN_LON = "Origin longitude"  # role: origin_lon
ORIGIN_LAT = "Origin latitude"  # role: origin_lat
DEST = "Destination port"  # role: dest_name
DEST_LON = "Destination longitude"  # role: dest_lon
DEST_LAT = "Destination latitude"  # role: dest_lat
FLOW = "Trade volume (million TEUs)"  # role: flow

# Data: replace this block with your own table, for example df = pd.read_csv("flows.csv")
ports = {
    "Shanghai": (121.47, 31.23),
    "Singapore": (103.82, 1.35),
    "Rotterdam": (4.48, 51.92),
    "Los Angeles": (-118.25, 33.75),
    "Dubai": (55.27, 25.20),
    "Hong Kong": (114.17, 22.32),
    "Busan": (129.03, 35.10),
    "Hamburg": (9.99, 53.55),
    "New York": (-74.00, 40.71),
    "Santos": (-46.33, -23.95),
}
flows = [
    ("Shanghai", "Los Angeles", 8.5),
    ("Shanghai", "Rotterdam", 6.2),
    ("Shanghai", "Singapore", 5.8),
    ("Singapore", "Rotterdam", 4.5),
    ("Hong Kong", "Los Angeles", 3.9),
    ("Busan", "Los Angeles", 3.2),
    ("Dubai", "Rotterdam", 2.8),
    ("Hamburg", "New York", 2.5),
    ("Rotterdam", "New York", 2.3),
    ("Santos", "Rotterdam", 1.9),
    ("Shanghai", "Dubai", 3.5),
    ("Singapore", "Dubai", 2.7),
    ("Hong Kong", "Singapore", 2.4),
    ("Shanghai", "Hamburg", 4.1),
    ("Busan", "Shanghai", 1.8),
]
df = pd.DataFrame(
    {
        ORIGIN: [o for o, _, _ in flows],
        ORIGIN_LON: [ports[o][0] for o, _, _ in flows],
        ORIGIN_LAT: [ports[o][1] for o, _, _ in flows],
        DEST: [d for _, d, _ in flows],
        DEST_LON: [ports[d][0] for _, d, _ in flows],
        DEST_LAT: [ports[d][1] for _, d, _ in flows],
        FLOW: [f for _, _, f in flows],
    }
)

# Plot: reads only df and the constants above
lo, hi = df[FLOW].min(), df[FLOW].max()
share = ((df[FLOW] - lo) / (hi - lo) if hi > lo else pd.Series(0.5, index=df.index)).to_numpy()

# Unique ports with the direction in which their arcs leave, so labels go to the opposite side
nodes = pd.concat(
    [
        df[[ORIGIN, ORIGIN_LON, ORIGIN_LAT]].set_axis(["name", "lon", "lat"], axis=1),
        df[[DEST, DEST_LON, DEST_LAT]].set_axis(["name", "lon", "lat"], axis=1),
    ]
).drop_duplicates("name", ignore_index=True)

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(OCEAN_COLOR)
ax.set_xlim(-180, 180)
ax.set_ylim(-60, 80)
for outline in CONTINENTS:
    ax.fill(*zip(*outline, strict=True), color=LAND_COLOR, edgecolor=BORDER_COLOR, linewidth=0.5, zorder=1)

# Quadratic Bezier arcs whose end points sit exactly on the port coordinates
t = np.linspace(0, 1, 80)
leaving = {name: [] for name in nodes["name"]}
for i, row in df.iterrows():
    ox, oy, dx, dy = row[ORIGIN_LON], row[ORIGIN_LAT], row[DEST_LON], row[DEST_LAT]
    distance = np.hypot(dx - ox, dy - oy)
    px, py = (-(dy - oy) / distance, (dx - ox) / distance) if distance > 0 else (0.0, 1.0)
    cx = (ox + dx) / 2 + px * distance * HEIGHT_FACTOR
    cy = (oy + dy) / 2 + py * distance * HEIGHT_FACTOR
    x = (1 - t) ** 2 * ox + 2 * (1 - t) * t * cx + t**2 * dx
    y = (1 - t) ** 2 * oy + 2 * (1 - t) * t * cy + t**2 * dy
    leaving[row[ORIGIN]].append((x[6] - ox, y[6] - oy))
    leaving[row[DEST]].append((x[-7] - dx, y[-7] - dy))
    ax.plot(
        x,
        y,
        color=imprint_seq(share[i]),
        linewidth=MIN_WIDTH + share[i] * (MAX_WIDTH - MIN_WIDTH),
        alpha=LOW_ALPHA + share[i] * (HIGH_ALPHA - LOW_ALPHA),
        zorder=3,
        solid_capstyle="round",
    )

# Port markers in brand green, each label on the side away from its arcs
ax.scatter(nodes["lon"], nodes["lat"], s=60, c=IMPRINT_PALETTE[0], edgecolors=PAGE_BG, linewidths=1.2, zorder=4)
fig.canvas.draw()
renderer = fig.canvas.get_renderer()
marker_px = fig.dpi * 7 / 72  # half-width of a marker plus its rim, in pixels
points = ax.transData.transform(nodes[["lon", "lat"]].to_numpy())
placed = []
for _, node in nodes.iterrows():
    away = -np.mean([v / np.hypot(*v) for v in leaving[node["name"]]], axis=0)
    away = away / np.hypot(*away) if np.hypot(*away) > 0.2 else np.array([0.0, 1.0])
    # Eight directions, the one facing away from the arcs first
    angles = np.arange(8) * np.pi / 4
    directions = np.column_stack([np.cos(angles), np.sin(angles)])
    for direction in directions[np.argsort(-(directions @ away))]:
        label = ax.annotate(
            node["name"],
            (node["lon"], node["lat"]),
            xytext=tuple(direction * LABEL_GAP),
            textcoords="offset points",
            ha="left" if direction[0] > 0.3 else "right" if direction[0] < -0.3 else "center",
            va="bottom" if direction[1] > 0.3 else "top" if direction[1] < -0.3 else "center",
            fontsize=8,
            fontweight="bold",
            color=INK,
            zorder=5,
        )
        box = label.get_window_extent(renderer)
        clear_of_labels = all(not box.overlaps(other) for other in placed)
        clear_of_markers = all(
            not (box.x0 - marker_px < px < box.x1 + marker_px and box.y0 - marker_px < py < box.y1 + marker_px)
            for px, py in points
        )
        if clear_of_labels and clear_of_markers:
            break
        label.remove()
    else:
        label = ax.annotate(
            node["name"],
            (node["lon"], node["lat"]),
            xytext=tuple(away * LABEL_GAP),
            textcoords="offset points",
            fontsize=8,
            fontweight="bold",
            color=INK,
            zorder=5,
        )
        box = label.get_window_extent(renderer)
    placed.append(box)

# Legend: line samples reproduce the width and colour encoding at three flow levels
levels = [lo, (lo + hi) / 2, hi]
handles = [
    mlines.Line2D(
        [],
        [],
        color=imprint_seq((v - lo) / (hi - lo) if hi > lo else 0.5),
        linewidth=MIN_WIDTH + ((v - lo) / (hi - lo) if hi > lo else 0.5) * (MAX_WIDTH - MIN_WIDTH),
        alpha=LOW_ALPHA + ((v - lo) / (hi - lo) if hi > lo else 0.5) * (HIGH_ALPHA - LOW_ALPHA),
        label=f"{v:.1f}",
        solid_capstyle="round",
    )
    for v in levels
]
leg = ax.legend(
    handles=handles,
    loc="lower left",
    fontsize=8,
    title=FLOW,
    title_fontsize=8,
    framealpha=0.9,
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
)
plt.setp(leg.get_title(), color=INK)
plt.setp(leg.get_texts(), color=INK_SOFT)

# Style
title = "Global Port Trade Routes · flowmap-origin-destination · python · matplotlib · anyplot.ai"
ax.set_title(
    title, fontsize=max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12, fontweight="medium", color=INK
)
ax.set_xlabel("Longitude (°)", fontsize=10, color=INK)
ax.set_ylabel("Latitude (°)", fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
for s in ("left", "bottom"):
    ax.spines[s].set_color(INK_SOFT)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.grid(True, alpha=0.10, linewidth=0.5, color=INK, zorder=0)

fig.tight_layout()
fig.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
