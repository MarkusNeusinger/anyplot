"""anyplot.ai
line-3d-trajectory: 3D Line Plot for Trajectory Visualization
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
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
    geom_point,
    geom_polygon,
    geom_segment,
    geom_text,
    gggrid,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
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
FLOOR_FILL = "rgba(26,26,23,0.05)" if THEME == "light" else "rgba(240,239,232,0.05)"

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
X = "East (m)"  # role: x
Y = "North (m)"  # role: y
Z = "Height (m)"  # role: z
TIME = "Flight time (min)"  # role: color

# Data: replace this block with your own table, for example df = pd.read_csv("flight_log.csv")
# A drone inspects a 100 m cooling tower: it climbs from its launch pad to the lowest circle,
# spirals up the tower (20 m per circle, radius 54 m shrinking to 38 m), then flies straight back
speed, minutes, n_points = 4.0, 6.0, 1600  # m/s, flight duration, logged positions
tower_east, tower_north, pad_east, pad_north = 0.0, 0.0, -79.0, 5.0
turns, pitch, top, r_low, r_high, start_angle = 4.51, 20.0, 104.0, 54.0, 38.0, -2.2
angle = np.linspace(0, 2 * np.pi * turns, 13000)
radius = r_low + (r_high - r_low) * angle / angle[-1]
spiral = np.column_stack(
    [
        tower_east + radius * np.cos(start_angle + angle),
        tower_north + radius * np.sin(start_angle + angle),
        top - pitch * turns + pitch * angle / (2 * np.pi),
    ]
)
pad = np.array([pad_east, pad_north, 0.0])
legs = [
    pad + (spiral[0] - pad) * np.linspace(0, 1, 1500)[:, None],
    spiral,
    spiral[-1] + (pad - spiral[-1]) * np.linspace(0, 1, 1500)[:, None],
]
route = np.vstack(legs)
kernel = np.exp(
    -0.5 * (np.arange(-640, 641) / 160) ** 2
)  # a Gaussian rounds the two bends, odd reflection pins both ends on the pad
route = np.column_stack(
    [
        np.convolve(np.pad(c, 640, mode="reflect", reflect_type="odd"), kernel / kernel.sum(), mode="valid")
        for c in route.T
    ]
)
route[0] = pad
length = np.r_[0, np.cumsum(np.linalg.norm(np.diff(route, axis=0), axis=1))]
metres = np.linspace(0, speed * minutes * 60, n_points)  # equal time steps at a steady speed
df = pd.DataFrame(
    {
        X: np.interp(metres, length, route[:, 0]),
        Y: np.interp(metres, length, route[:, 1]),
        Z: np.interp(metres, length, route[:, 2]),
        TIME: metres / speed / 60,
    }
)


# Plot
def project(p):
    """Oblique projection of unit-scale coordinates (n, 3) to screen (u, v)."""
    c, s = math.cos(AZIMUTH), math.sin(AZIMUTH)
    u = p[:, 0] * c - p[:, 1] * s
    depth = p[:, 0] * s + p[:, 1] * c
    return u, depth * math.sin(ELEVATION) + p[:, 2] * math.cos(ELEVATION)


cols = [X, Y, Z]
lo, hi = df[cols].min().to_numpy(), df[cols].max().to_numpy()
mid = (lo + hi) / 2
span = np.where(hi > lo, hi - lo, 1.0)  # a constant axis keeps unit width
side = span.max()  # all three axes share one metre scale
half = span / side / 2  # the box keeps the true proportions of the flight
unit = (df[cols].to_numpy() - mid) / side

u, v = project(unit)
path = pd.DataFrame({"u": u, "v": v, "t": df[TIME].to_numpy()})
path["east"], path["north"], path["height"] = (df[c].round() for c in cols)
path["minutes"] = df[TIME].round(1)

# Box: 8 corners; the floor and the two far walls carry the depth
corners = np.array([[i, j, k] for k in (-1, 1) for j in (-1, 1) for i in (-1, 1)]) * half
cu, cv = project(corners)
bottom = [i for i in range(8) if corners[i, 2] < 0]
left = min(bottom, key=lambda i: cu[i])
front = min(bottom, key=lambda i: cv[i])
back = max(bottom, key=lambda i: cv[i])

# Round ticks per axis (about four steps, 1, 2 or 5 times a power of ten)
tick_values = []
for axis in range(3):
    raw_step = span[axis] / 4
    magnitude = 10 ** math.floor(math.log10(raw_step))
    step = min((m * magnitude for m in (1, 2, 5, 10)), key=lambda s: abs(s - raw_step))
    tick_values.append(np.arange(math.ceil(lo[axis] / step), math.floor(hi[axis] / step) + 1) * step)

planes, wall_lines = [], []
for fixed, value in ((2, -half[2]), (0, corners[back, 0]), (1, corners[back, 1])):
    free = [i for i in range(3) if i != fixed]
    quad = []
    for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        point = np.zeros(3)
        point[fixed], point[free[0]], point[free[1]] = value, a * half[free[0]], b * half[free[1]]
        quad.append(point)
    qu, qv = project(np.array(quad))
    planes += [{"u": pu, "v": pv, "plane": fixed} for pu, pv in zip(qu, qv, strict=True)]
    for along, across in (free, free[::-1]):
        for tick in tick_values[along]:
            a, b = np.zeros(3), np.zeros(3)
            a[fixed] = b[fixed] = value
            a[along] = b[along] = (tick - mid[along]) / side
            a[across], b[across] = -half[across], half[across]
            (au, bu), (av, bv) = project(np.array([a, b]))
            wall_lines.append({"u": au, "v": av, "ue": bu, "ve": bv})
planes = pd.DataFrame(planes)
wall_lines = pd.DataFrame(wall_lines)

# The three axes run along the bottom edges that meet at the near corners
axis_ends = []
for axis, start in ((0, front), (1, front), (2, left)):
    a = corners[start].copy()
    b = a.copy()
    a[axis], b[axis] = -half[axis], half[axis]
    axis_ends.append((a, b))

centre_u, centre_v = project(np.zeros((1, 3)))
labels = []
ticks = []
for axis, (a, b) in enumerate(axis_ends):
    # Axis title: centred on the edge, pushed away from the box centre
    mid_u, mid_v = project(((a + b) / 2)[None, :])
    du, dv = mid_u[0] - centre_u[0], mid_v[0] - centre_v[0]
    norm = math.hypot(du, dv) or 1.0
    push = 0.2 if axis < 2 else 0.16
    labels.append({"u": mid_u[0] + du / norm * push, "v": mid_v[0] + dv / norm * push, "text": cols[axis], "big": True})

    # Round ticks: short marks leaving the axis edge outward, with their value beyond the mark
    outward = np.zeros(3)
    for other in range(3):
        if other != axis:
            outward[other] = np.sign(a[other])
    outward /= np.linalg.norm(outward)
    for value in tick_values[axis]:
        point = a.copy()
        point[axis] = (value - mid[axis]) / side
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

# Launch pad: the first logged position, with its name set below the mark
pad_u, pad_v = project(unit[:1])
launch = pd.DataFrame({"u": pad_u, "v": pad_v, "text": "Launch pad"})


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


hover = (
    layer_tooltips().title("Drone").line(f"{X}|@east").line(f"{Y}|@north").line(f"{Z}|@height").line(f"{TIME}|@minutes")
)

plot = (
    ggplot()
    + geom_polygon(
        aes(x="u", y="v", group="plane"), data=planes, fill=FLOOR_FILL, color=GRID, size=0.6, tooltips="none"
    )
    + geom_segment(aes(x="u", y="v", xend="ue", yend="ve"), data=wall_lines, color=GRID, size=0.4)
    + geom_segment(aes(x="u", y="v", xend="ue", yend="ve"), data=axes, color=INK_SOFT, size=1.0)
    + geom_segment(aes(x="u", y="v", xend="ue", yend="ve"), data=ticks, color=INK_SOFT, size=0.8)
    + geom_path(aes(x="u", y="v", color="t"), data=path, size=1.1, alpha=1.0, tooltips=hover)
    + geom_point(
        aes(x="u", y="v"),
        data=launch,
        shape=21,
        size=3,
        fill=INK,
        color=PAGE_BG,
        tooltips=layer_tooltips().line("Launch pad"),
    )
    + geom_text(
        aes(x="u", y="v", label="text"),
        data=launch,
        color=INK,
        size=5,
        hjust=1,
        nudge_x=-0.02,
        nudge_y=-0.05,
        family="sans-serif",
    )
    + geom_text(aes(x="u", y="v", label="text"), data=labels[labels["big"]], color=INK, size=5.5, family="sans-serif")
    + geom_text(
        aes(x="u", y="v", label="text"), data=labels[~labels["big"]], color=INK_SOFT, size=4.5, family="sans-serif"
    )
    + scale_color_gradientn(
        colors=[ramp_color(SEQ_MARKS, k / 255) for k in range(256)],
        name=TIME,
        breaks=list(range(0, math.ceil(df[TIME].max()) + 1, max(1, math.ceil(df[TIME].max() / 6)))),
    )
    + scale_x_continuous(expand=[0.1, 0])
    + coord_fixed()
    + labs(title="Drone around a Cooling Tower · line-3d-trajectory · python · letsplot · anyplot.ai")
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid=element_blank(),
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        axis_tooltip=element_blank(),
        plot_title=element_text(color=INK, size=14),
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
