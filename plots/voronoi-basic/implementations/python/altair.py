""" anyplot.ai
voronoi-basic: Voronoi Diagram for Spatial Partitioning
Library: altair 6.3.0 | Python 3.14.11
Quality: 86/100 | Updated: 2027-01-01
"""

import os
import sys


# Remove current directory from path to avoid shadowing altair library
_current_dir = os.path.dirname(os.path.abspath(__file__))
_sys_path_backup = sys.path.copy()
sys.path = [p for p in sys.path if os.path.abspath(p) != _current_dir]

try:
    import altair as alt
finally:
    sys.path = _sys_path_backup

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from PIL import Image  # noqa: E402
from scipy.spatial import Voronoi  # noqa: E402


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
BOX_PAD = 0.08  # margin around the seeds, as a share of their span, that makes the clipping box
VIEW = 519  # side of the square plot area in chart px (x4 scale factor = 2076 px)
CHROME_W, CHROME_H = 60, 81  # px the y axis (left) and title plus x axis (top, bottom) take from a fitted chart
LABEL_SIZE = 11  # seed label font size
MARKER_GAP = 11  # px between a seed and its label box
EDGE_GAP = 6  # px between a label box and the nearest cell edge

# Columns: set these to your table's column names
X = "Easting (km)"  # role: x
Y = "Northing (km)"  # role: y
STATION = "Weather station"  # role: label

# Data: replace this block with your own table, for example df = pd.read_csv("seeds.csv")
np.random.seed(42)
n_points = 15
df = pd.DataFrame(
    {
        X: np.random.uniform(5, 95, n_points),
        Y: np.random.uniform(5, 95, n_points),
        STATION: [
            "Hillcrest",
            "Riverside",
            "Oakfield",
            "Harbor",
            "Westmoor",
            "Pinegate",
            "Lakeview",
            "Stonebridge",
            "Fairhaven",
            "Cedar Point",
            "Marshall",
            "Eastwick",
            "Ashford",
            "Brookside",
            "Northgate",
        ],
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
df = df.dropna(subset=[X, Y]).reset_index(drop=True)
points = df[[X, Y]].to_numpy()
low, high = points.min(axis=0), points.max(axis=0)
# Square clipping box around the seeds: one unit is equally long on both axes
half_side = (high - low).max() / 2 * (1 + 2 * BOX_PAD)
box_min, box_max = (low + high) / 2 - half_side, (low + high) / 2 + half_side
n = len(points)
names = df[STATION].astype(object).where(df[STATION].notna(), "").astype(str).to_numpy()

# Mirror every seed across the four box edges: the cells of the real seeds are then
# bounded exactly by the box, corners included, and need no clipping afterwards.
mirrors = np.vstack(
    [
        np.column_stack([2 * box_min[0] - points[:, 0], points[:, 1]]),
        np.column_stack([2 * box_max[0] - points[:, 0], points[:, 1]]),
        np.column_stack([points[:, 0], 2 * box_min[1] - points[:, 1]]),
        np.column_stack([points[:, 0], 2 * box_max[1] - points[:, 1]]),
    ]
)
vor = Voronoi(np.vstack([points, mirrors]))

# Neighbouring cells get different Imprint colors (greedy coloring over shared edges)
neighbours = [set() for _ in range(n)]
for a, b in vor.ridge_points:
    if a < n and b < n:
        neighbours[a].add(b)
        neighbours[b].add(a)
cell_color = []
for i in range(n):
    used = {cell_color[j] for j in neighbours[i] if j < i}
    cell_color.append(next(c for c in range(len(IMPRINT_PALETTE)) if c not in used))

rows = []
rings = []
for i in range(n):
    verts = vor.vertices[vor.regions[vor.point_region[i]]]
    center = verts.mean(axis=0)
    ring = verts[np.argsort(np.arctan2(verts[:, 1] - center[1], verts[:, 0] - center[0]))]
    rings.append(ring)
    for k, (vx, vy) in enumerate(ring):
        rows.append({"vx": vx, "vy": vy, "order": k, "cell": i, "fill": IMPRINT_PALETTE[cell_color[i]]})
cells = pd.DataFrame(rows)

# Label placement: the text box sits right beside its seed, whole inside its own (convex) cell,
# clear of every edge line and of the seed marker. Work in chart pixels (equal units on both axes).
px = VIEW / (box_max[0] - box_min[0])
angles = np.deg2rad(np.arange(0, 360, 10))
directions = np.column_stack([np.cos(angles), np.sin(angles)])
label_xy = np.zeros((n, 2))
for i in range(n):
    half = np.array([0.5 * 0.64 * LABEL_SIZE * max(len(names[i]), 1), 0.6 * LABEL_SIZE])
    seed = points[i] * px
    ring = rings[i] * px
    edge = np.roll(ring, -1, axis=0) - ring
    t = np.arange(0, 120, 0.5)
    best = None
    for u in directions:
        centers = seed + t[:, None] * u
        gap = np.hypot(*np.maximum(np.abs(centers - seed) - half, 0).T)
        center = centers[np.argmax(gap >= MARKER_GAP)]
        corners = center + half * np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]])
        rel = corners[:, None, :] - ring[None, :, :]
        clearance = ((edge[:, 0] * rel[..., 1] - edge[:, 1] * rel[..., 0]) / np.hypot(*edge.T)).min()
        key = (clearance < EDGE_GAP, np.hypot(*(center - seed)) if clearance >= EDGE_GAP else -clearance)
        if best is None or key < best[0]:
            best = (key, center)
    label_xy[i] = best[1] / px
label_df = df.assign(label_x=label_xy[:, 0], label_y=label_xy[:, 1], label_text=names)

x_scale = alt.Scale(domain=[box_min[0], box_max[0]], nice=False)
y_scale = alt.Scale(domain=[box_min[1], box_max[1]], nice=False)
cell_layer = (
    alt.Chart(cells)
    .mark_line(filled=True, interpolate="linear-closed", opacity=0.55, stroke=INK_SOFT, strokeWidth=2)
    .encode(
        x=alt.X("vx:Q", scale=x_scale, title=X),
        y=alt.Y("vy:Q", scale=y_scale, title=Y),
        color=alt.Color("fill:N", scale=None, legend=None),
        detail="cell:N",
        order="order:O",
    )
)
seed_layer = (
    alt.Chart(df)
    .mark_circle(size=130, color=INK, opacity=1, stroke=PAGE_BG, strokeWidth=2.5)
    .encode(
        x=alt.X(X.translate(ESCAPE), type="quantitative", title=X),
        y=alt.Y(Y.translate(ESCAPE), type="quantitative", title=Y),
        tooltip=[
            alt.Tooltip(STATION.translate(ESCAPE), type="nominal", title=STATION),
            alt.Tooltip(X.translate(ESCAPE), type="quantitative", title=X, format=".1f"),
            alt.Tooltip(Y.translate(ESCAPE), type="quantitative", title=Y, format=".1f"),
        ],
    )
)
label_layer = (
    alt.Chart(label_df)
    .mark_text(fontSize=LABEL_SIZE, fontWeight="bold", color=INK, align="center", baseline="middle")
    .encode(
        x=alt.X("label_x", type="quantitative"),
        y=alt.Y("label_y", type="quantitative"),
        text=alt.Text("label_text", type="nominal"),
    )
)

chart = (
    (cell_layer + seed_layer + label_layer)
    .properties(
        width=VIEW + CHROME_W,
        height=VIEW + CHROME_H,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title("voronoi-basic · python · altair · anyplot.ai", fontSize=20, anchor="middle"),
    )
    .configure_view(fill=PAGE_BG, stroke=INK_SOFT)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        grid=False,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=12,
        titleFontSize=14,
    )
    .configure_title(color=INK)
)

# Save output, padded (never cropped) to the canonical square canvas
TARGET = (2400, 2400)
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
img = Image.open(f"plot-{THEME}.png").convert("RGB")
if img.width > TARGET[0] or img.height > TARGET[1]:
    # Long tick labels can push the chart past the canvas: scale it down as a whole, never crop
    scale = min(TARGET[0] / img.width, TARGET[1] / img.height)
    img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
canvas = Image.new("RGB", TARGET, PAGE_BG)
canvas.paste(img, ((TARGET[0] - img.width) // 2, (TARGET[1] - img.height) // 2))
canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
