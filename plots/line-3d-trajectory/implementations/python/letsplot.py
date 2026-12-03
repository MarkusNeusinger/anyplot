""" anyplot.ai
line-3d-trajectory: 3D Line Plot for Trajectory Visualization
Library: letsplot 4.11.0 | Python 3.14.10
Quality: 83/100 | Updated: 2026-12-03
"""

import math
import os
from itertools import pairwise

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
    geom_segment,
    geom_text,
    gggrid,
    ggplot,
    ggsave,
    ggsize,
    labs,
    scale_color_gradientn,
    scale_x_continuous,
    theme,
)


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette (position 1 is the brand green)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks (lines on the page), as (position, hex) stops
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
AZIMUTH = math.radians(-35)  # rotation of the scene about the vertical axis
ELEVATION = math.radians(25)  # tilt of the view above the x-y plane

# Columns: set these to your table's column names
X = "x (convection)"  # role: x
Y = "y (temperature difference)"  # role: y
Z = "z (heat flow)"  # role: z
TIME = "Time (model units)"  # role: color

# Data: replace this block with your own table, for example df = pd.read_csv("trajectory.csv")
sigma, rho, beta, dt, n_points = 10.0, 28.0, 8.0 / 3.0, 0.01, 2000
state = np.array([0.1, 0.1, 0.1])
rows = []
for step in range(n_points):
    dx = sigma * (state[1] - state[0])
    dy = state[0] * (rho - state[2]) - state[1]
    dz = state[0] * state[1] - beta * state[2]
    state = state + dt * np.array([dx, dy, dz])
    rows.append((*state, step * dt))
df = pd.DataFrame(rows, columns=[X, Y, Z, TIME])


# Plot
def project(p):
    """Oblique projection of unit-box coordinates (n, 3) to screen (u, v)."""
    c, s = math.cos(AZIMUTH), math.sin(AZIMUTH)
    u = p[:, 0] * c - p[:, 1] * s
    depth = p[:, 0] * s + p[:, 1] * c
    return u, depth * math.sin(ELEVATION) + p[:, 2] * math.cos(ELEVATION)


cols = [X, Y, Z]
lo = df[cols].min().to_numpy()
span = np.where(df[cols].nunique() > 1, df[cols].max() - df[cols].min(), 1.0)  # a constant axis keeps unit width
unit = (df[cols].to_numpy() - lo) / span - 0.5  # every axis scaled to the same box side

u, v = project(unit)
path = pd.DataFrame({"u": u, "v": v, "t": df[TIME].to_numpy()})

# Wireframe box: 8 corners, 12 edges
corners = np.array([[i, j, k] for k in (-0.5, 0.5) for j in (-0.5, 0.5) for i in (-0.5, 0.5)])
cu, cv = project(corners)
edges = [(a, b) for a in range(8) for b in range(a + 1, 8) if np.sum(corners[a] != corners[b]) == 1]
box = pd.DataFrame(
    {
        "u": [cu[a] for a, b in edges],
        "v": [cv[a] for a, b in edges],
        "ue": [cu[b] for a, b in edges],
        "ve": [cv[b] for a, b in edges],
    }
)

# The three axes run along the bottom edges that meet at the near-left corner
bottom = [i for i in range(8) if corners[i, 2] < 0]
left = min(bottom, key=lambda i: cu[i])
front = min(bottom, key=lambda i: cv[i])
axis_ends = []
for axis, start in ((0, front), (1, front), (2, left)):
    a = corners[start].copy()
    b = a.copy()
    a[axis], b[axis] = -0.5, 0.5
    axis_ends.append((a, b))

centre_u, centre_v = project(np.zeros((1, 3)))
labels = []
ticks = []
for axis, (a, b) in enumerate(axis_ends):
    # Axis title: centred on the edge, pushed away from the box centre
    mid_u, mid_v = project(((a + b) / 2)[None, :])
    du, dv = mid_u[0] - centre_u[0], mid_v[0] - centre_v[0]
    norm = math.hypot(du, dv) or 1.0
    push = 0.2 if axis < 2 else 0.12
    text = cols[axis].replace(" (", "\n(")
    labels.append({"u": mid_u[0] + du / norm * push, "v": mid_v[0] + dv / norm * push, "text": text, "big": True})

    # Round interior ticks: short marks leaving the axis edge outward, with their value beyond the mark
    outward = np.zeros(3)
    for other in range(3):
        if other != axis:
            outward[other] = np.sign(a[other])
    outward /= np.linalg.norm(outward)
    raw_step = span[axis] / 4
    magnitude = 10 ** math.floor(math.log10(raw_step))
    step = min((m for m in (1, 2, 5, 10) if m * magnitude >= raw_step)) * magnitude
    for value in np.arange(math.ceil(lo[axis] / step), math.floor((lo[axis] + span[axis]) / step) + 1) * step:
        point = a.copy()
        point[axis] = (value - lo[axis]) / span[axis] - 0.5
        (tu,), (tv,) = project(point[None, :])
        (eu,), (ev,) = project((point + 0.03 * outward)[None, :])
        (lu,), (lv,) = project((point + 0.075 * outward)[None, :])
        ticks.append({"u": tu, "v": tv, "ue": eu, "ve": ev})
        labels.append({"u": lu, "v": lv, "text": f"{value:.0f}", "big": False})
labels = pd.DataFrame(labels)
ticks = pd.DataFrame(ticks)
axes = pd.DataFrame(
    {
        "u": [project(a[None, :])[0][0] for a, b in axis_ends],
        "v": [project(a[None, :])[1][0] for a, b in axis_ends],
        "ue": [project(b[None, :])[0][0] for a, b in axis_ends],
        "ve": [project(b[None, :])[1][0] for a, b in axis_ends],
    }
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


plot = (
    ggplot()
    + geom_segment(aes(x="u", y="v", xend="ue", yend="ve"), data=box, color=GRID, size=0.6)
    + geom_segment(aes(x="u", y="v", xend="ue", yend="ve"), data=axes, color=INK_SOFT, size=1.0)
    + geom_segment(aes(x="u", y="v", xend="ue", yend="ve"), data=ticks, color=INK_SOFT, size=0.8)
    + geom_path(aes(x="u", y="v", color="t"), data=path, size=1.1, alpha=0.9)
    + geom_text(aes(x="u", y="v", label="text"), data=labels[labels["big"]], color=INK, size=5.5, family="sans-serif")
    + geom_text(
        aes(x="u", y="v", label="text"), data=labels[~labels["big"]], color=INK_SOFT, size=4.5, family="sans-serif"
    )
    + scale_color_gradientn(colors=[ramp_color(SEQ_MARKS, k / 255) for k in range(256)], name=TIME)
    + scale_x_continuous(expand=[0.1, 0])
    + coord_fixed()
    + labs(title="line-3d-trajectory · python · letsplot · anyplot.ai")
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid=element_blank(),
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        plot_title=element_text(color=INK, size=16),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_text=element_text(color=INK_SOFT, size=11),
        legend_title=element_text(color=INK, size=12),
        legend_position="bottom",
    )
)
plot = gggrid([plot]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save
ggsave(plot, f"plot-{THEME}.png", scale=4, path=".")
ggsave(plot, f"plot-{THEME}.html", path=".")
