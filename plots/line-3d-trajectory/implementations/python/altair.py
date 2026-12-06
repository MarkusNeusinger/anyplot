""" anyplot.ai
line-3d-trajectory: 3D Line Plot for Trajectory Visualization
Library: altair 6.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-05-16
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# imprint_seq, marks ramp: the path is a line on the page, so every color keeps 3:1 against it
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# The path is one rule per segment, so a longer table than Altair's 5000-row default must still embed
alt.data_transformers.disable_max_rows()

# Constants
AZIMUTH = np.radians(135)  # view angle around the vertical axis: both Lorenz wings side by side
ELEVATION = np.radians(20)  # view angle above the floor
BOX_PAD = 0.06  # share of each axis range between the data and the box, so no tick sits on a corner
LABEL_GAP = 0.035  # tick-label distance from its axis, as a share of the projected box size


def project(x, y, z):
    """Orthographic view from AZIMUTH and ELEVATION: screen across, screen up, and depth (larger is farther)."""
    across = x * np.cos(AZIMUTH) - y * np.sin(AZIMUTH)
    depth = x * np.sin(AZIMUTH) + y * np.cos(AZIMUTH)
    return across, depth * np.sin(ELEVATION) + z * np.cos(ELEVATION), depth


def nice_ticks(low, high, count=5):
    """About `count` round values on a 1-2-5 step between low and high."""
    raw = max(high - low, 1e-12) / count
    magnitude = 10 ** np.floor(np.log10(raw))
    step = next(m * magnitude for m in (1, 2, 5, 10) if m * magnitude >= raw)
    return np.arange(np.ceil(low / step) * step, high + step * 1e-9, step)


# Columns: set these to your table's column names
X = "X"  # role: x
Y = "Y"  # role: y
Z = "Z"  # role: z
TIME = "Time"  # role: color

# Data: replace this block with your own table, for example df = pd.read_csv("trajectory.csv")
# Lorenz attractor (sigma 10, rho 28, beta 8/3) from (1, 1, 1), fourth-order Runge-Kutta. The first
# 14 time units leave the origin and settle onto the attractor; the 2000 points after them switch
# wings six times, and the small step keeps every loop smooth
sigma, rho, beta = 10.0, 28.0, 8.0 / 3.0
dt = 0.005
burn_in, n_points = 2800, 2000


def lorenz(state):
    x, y, z = state
    return np.array([sigma * (y - x), x * (rho - z) - y, x * y - beta * z])


state = np.array([1.0, 1.0, 1.0])
path = np.empty((burn_in + n_points, 3))
for i in range(burn_in + n_points):
    path[i] = state
    k1 = lorenz(state)
    k2 = lorenz(state + dt / 2 * k1)
    k3 = lorenz(state + dt / 2 * k2)
    k4 = lorenz(state + dt * k3)
    state = state + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)

df = pd.DataFrame(
    {
        X: path[burn_in:, 0],
        Y: path[burn_in:, 1],
        Z: path[burn_in:, 2],
        TIME: np.arange(burn_in, burn_in + n_points) * dt,
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
coords = df[[X, Y, Z]].astype(float)

# Path: one rule per pair of neighbouring rows, colored by the time at its start
across, up, _ = project(coords[X].to_numpy(), coords[Y].to_numpy(), coords[Z].to_numpy())
segments = df.iloc[:-1].reset_index(drop=True)
segments["across"], segments["up"] = across[:-1], up[:-1]
segments["across_end"], segments["up_end"] = across[1:], up[1:]

# Box: each axis padded beyond the data; the axes run along its front floor edges and one side edge
low, high = coords.min(), coords.max()
lo = low - (high - low) * BOX_PAD
hi = high + (high - low) * BOX_PAD
ticks = {axis: nice_ticks(low[axis], high[axis]) for axis in (X, Y, Z)}
far_x, near_x = (hi[X], lo[X]) if np.sin(AZIMUTH) > 0 else (lo[X], hi[X])
far_y, near_y = (hi[Y], lo[Y]) if np.cos(AZIMUTH) > 0 else (lo[Y], hi[Y])
side = min([(near_x, far_y), (far_x, near_y)], key=lambda corner: project(*corner, 0.0)[0])

axis_ends = {
    X: ((lo[X], near_y, lo[Z]), (hi[X], near_y, lo[Z])),
    Y: ((near_x, lo[Y], lo[Z]), (near_x, hi[Y], lo[Z])),
    Z: ((*side, lo[Z]), (*side, hi[Z])),
}
# Faint panes behind the path: the floor and the two far walls, outlined and gridded at the ticks
panes = [
    ((lo[X], lo[Y], lo[Z]), (hi[X], lo[Y], lo[Z])),
    ((lo[X], hi[Y], lo[Z]), (hi[X], hi[Y], lo[Z])),
    ((lo[X], lo[Y], lo[Z]), (lo[X], hi[Y], lo[Z])),
    ((hi[X], lo[Y], lo[Z]), (hi[X], hi[Y], lo[Z])),
    ((far_x, lo[Y], lo[Z]), (far_x, lo[Y], hi[Z])),
    ((far_x, hi[Y], lo[Z]), (far_x, hi[Y], hi[Z])),
    ((lo[X], far_y, lo[Z]), (lo[X], far_y, hi[Z])),
    ((hi[X], far_y, lo[Z]), (hi[X], far_y, hi[Z])),
    ((far_x, lo[Y], hi[Z]), (far_x, hi[Y], hi[Z])),
    ((lo[X], far_y, hi[Z]), (hi[X], far_y, hi[Z])),
]
panes += [((t, lo[Y], lo[Z]), (t, hi[Y], lo[Z])) for t in ticks[X]]
panes += [((t, far_y, lo[Z]), (t, far_y, hi[Z])) for t in ticks[X]]
panes += [((lo[X], t, lo[Z]), (hi[X], t, lo[Z])) for t in ticks[Y]]
panes += [((far_x, t, lo[Z]), (far_x, t, hi[Z])) for t in ticks[Y]]
panes += [((lo[X], far_y, t), (hi[X], far_y, t)) for t in ticks[Z]]
panes += [((far_x, lo[Y], t), (far_x, hi[Y], t)) for t in ticks[Z]]

# Labels sit outside the box, pushed along each axis' screen normal away from the box centre
corners = np.array([(cx, cy, cz) for cx in (lo[X], hi[X]) for cy in (lo[Y], hi[Y]) for cz in (lo[Z], hi[Z])])
box_across, box_up, _ = project(*corners.T)
centre = np.array([box_across.mean(), box_up.mean()])
gap = LABEL_GAP * max(np.ptp(box_across), np.ptp(box_up))
axis_rules, labels, titles = [], [], []
for position, (axis, (start, end)) in enumerate(axis_ends.items()):
    a0, a1 = np.array(project(*start)[:2]), np.array(project(*end)[:2])
    normal = np.array([a0[1] - a1[1], a1[0] - a0[0]]) / np.hypot(*(a1 - a0))
    normal = normal if normal @ ((a0 + a1) / 2 - centre) > 0 else -normal
    axis_rules.append((*a0, *a1))
    for t in ticks[axis]:
        point = np.array(start, dtype=float)
        point[position] = t
        tick = np.array(project(*point)[:2])
        axis_rules.append((*tick, *(tick + normal * gap * 0.4)))
        labels.append((*(tick + normal * gap * 1.5), f"{t + 0.0:g}"))
    titles.append((*((a0 + a1) / 2 + normal * gap * 3.6), axis))
pane_rules = [(*project(*start)[:2], *project(*end)[:2]) for start, end in panes]

rule_columns = ["across", "up", "across_end", "up_end"]
axis_rules = pd.DataFrame(axis_rules, columns=rule_columns)
pane_rules = pd.DataFrame(pane_rules, columns=rule_columns)
labels = pd.DataFrame(labels, columns=["across", "up", "text"])
titles = pd.DataFrame(titles, columns=["across", "up", "text"])

# One screen scale for every layer, wide enough for the labels outside the box
span_across = np.concatenate([box_across, labels["across"], titles["across"], across])
span_up = np.concatenate([box_up, labels["up"], titles["up"], up])
margin = gap * 1.2
x_scale = alt.Scale(domain=[np.nanmin(span_across) - margin, np.nanmax(span_across) + margin], nice=False, zero=False)
y_scale = alt.Scale(domain=[np.nanmin(span_up) - margin, np.nanmax(span_up) + margin], nice=False, zero=False)
x_enc = alt.X("across", type="quantitative", scale=x_scale, axis=None)
y_enc = alt.Y("up", type="quantitative", scale=y_scale, axis=None)

t_lo, t_hi = df[TIME].min(), df[TIME].max()
pan_zoom = alt.selection_interval(bind="scales", encodings=["x", "y"])

pane_layer = (
    alt.Chart(pane_rules)
    .mark_rule(color=INK, opacity=0.14, strokeWidth=0.6)
    .encode(x=x_enc, y=y_enc, x2="across_end", y2="up_end")
)
axis_layer = (
    alt.Chart(axis_rules)
    .mark_rule(color=INK_SOFT, strokeWidth=1.1, strokeCap="round")
    .encode(x=x_enc, y=y_enc, x2="across_end", y2="up_end")
)
trajectory = (
    alt.Chart(segments)
    .mark_rule(strokeWidth=1.3, strokeCap="round")
    .encode(
        x=x_enc,
        y=y_enc,
        x2="across_end",
        y2="up_end",
        color=alt.Color(
            TIME.translate(ESCAPE),
            type="quantitative",
            title=TIME,
            scale=alt.Scale(
                domain=[t_lo + p * (t_hi - t_lo) for p, _ in SEQ_MARKS],
                range=[c for _, c in SEQ_MARKS],
                interpolate="rgb",
            ),
            legend=alt.Legend(orient="right", gradientLength=260, gradientThickness=14),
        ),
        tooltip=[
            alt.Tooltip(X.translate(ESCAPE), type="quantitative", title=X, format=".2f"),
            alt.Tooltip(Y.translate(ESCAPE), type="quantitative", title=Y, format=".2f"),
            alt.Tooltip(Z.translate(ESCAPE), type="quantitative", title=Z, format=".2f"),
            alt.Tooltip(TIME.translate(ESCAPE), type="quantitative", title=TIME, format=".3f"),
        ],
    )
    .add_params(pan_zoom)
)
tick_labels = (
    alt.Chart(labels)
    .mark_text(fontSize=10, color=INK_SOFT, align="center", baseline="middle")
    .encode(x=x_enc, y=y_enc, text="text")
)
axis_titles = (
    alt.Chart(titles)
    .mark_text(fontSize=12, fontWeight="bold", color=INK, align="center", baseline="middle")
    .encode(x=x_enc, y=y_enc, text="text")
)

chart = (
    alt.layer(pane_layer, axis_layer, trajectory, tick_labels, axis_titles)
    .properties(
        width=600,
        height=600,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title("line-3d-trajectory · python · altair · anyplot.ai", fontSize=16, color=INK),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_legend(titleColor=INK, labelColor=INK_SOFT, titleFontSize=12, labelFontSize=10, padding=0)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
TW, TH = 2400, 2400
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
