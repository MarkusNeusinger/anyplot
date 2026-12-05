"""anyplot.ai
line-3d-trajectory: 3D Line Plot for Trajectory Visualization
Library: altair 6.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-05-16
"""

import os

import altair as alt
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (first position is the brand green)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for marks: (position, hex) stops, low to high
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
AZIMUTH_DEG = 135  # viewing direction around the vertical axis
ELEVATION_DEG = 20  # tilt above the horizon

# Columns: set these to your table's column names
X = "X"  # role: x
Y = "Y"  # role: y
Z = "Z"  # role: z
TIME = "Time step"  # role: color

# Data: replace this block with your own table, for example df = pd.read_csv("trajectory.csv")
# Lorenz attractor integrated with Euler steps
sigma, rho, beta, dt, n_points = 10.0, 28.0, 8.0 / 3.0, 0.01, 1500
path = np.zeros((n_points, 3))
path[0] = (1.0, 1.0, 1.0)
for i in range(1, n_points):
    px, py, pz = path[i - 1]
    path[i] = (px + sigma * (py - px) * dt, py + (px * (rho - pz) - py) * dt, pz + (px * py - beta * pz) * dt)
df = pd.DataFrame({X: path[:, 0], Y: path[:, 1], Z: path[:, 2], TIME: np.arange(n_points)})


# Plot: reads only df and the constants above
def project(points):
    """Oblique projection of (n, 3) points to screen coordinates (horizontal, vertical)."""
    az, el = np.radians(AZIMUTH_DEG), np.radians(ELEVATION_DEG)
    horizontal = points[:, 0] * np.cos(az) - points[:, 1] * np.sin(az)
    depth = points[:, 0] * np.sin(az) + points[:, 1] * np.cos(az)
    return np.column_stack([horizontal, depth * np.sin(el) + points[:, 2] * np.cos(el)])


def tick_values(low, high, target=4):
    """Round tick values inside [low, high]."""
    raw = (high - low) / target
    if not raw > 0:
        return np.array([low])
    base = 10 ** np.floor(np.log10(raw))
    step = next(m * base for m in (1, 2, 5, 10) if m * base >= raw)
    return np.arange(np.ceil(low / step) * step, high + step / 2, step)


coords = df[[X, Y, Z]].to_numpy(dtype=float)
screen = project(coords)
low, high = np.nanmin(coords, axis=0), np.nanmax(coords, axis=0)
centre = np.nanmean(screen, axis=0)

# Trajectory segments: one rule per step, colored by time
segments = pd.DataFrame(
    {
        "sx": screen[:-1, 0],
        "sy": screen[:-1, 1],
        "sx2": screen[1:, 0],
        "sy2": screen[1:, 1],
        TIME: df[TIME].to_numpy()[:-1],
        X: coords[:-1, 0],
        Y: coords[:-1, 1],
        Z: coords[:-1, 2],
    }
)

# Projected axes, drawn from the box corner that lies lowest on screen along each data range
corner = low.copy()
corner[0] = high[0]
axis_rows, tick_rows, label_rows = [], [], []
for k, name in enumerate([X, Y, Z]):
    end = corner.copy()
    end[k] = low[k] if k == 0 else high[k]
    (a0, a1) = project(np.array([corner, end]))
    direction = (a1 - a0) / np.hypot(*(a1 - a0))
    normal = np.array([-direction[1], direction[0]])
    if np.dot(normal, a0 - centre) < 0:
        normal = -normal
    axis_rows.append({"sx": a0[0], "sy": a0[1], "sx2": a1[0], "sy2": a1[1], "axis": name})
    for value in tick_values(low[k], high[k]) + 0.0:
        point = corner.copy()
        point[k] = value
        (p,) = project(point[None, :])
        tick_rows.append(
            {
                "sx": p[0],
                "sy": p[1],
                "sx2": p[0] + normal[0] * 0.9,
                "sy2": p[1] + normal[1] * 0.9,
                "tx": p[0] + normal[0] * 2.6,
                "ty": p[1] + normal[1] * 2.6,
                "text": f"{value + 0.0:g}",
            }
        )
    label_rows.append({"sx": a1[0] + direction[0] * 3.2, "sy": a1[1] + direction[1] * 3.2, "text": name})
axes_df, ticks_df, labels_df = pd.DataFrame(axis_rows), pd.DataFrame(tick_rows), pd.DataFrame(label_rows)

# Equal scale on both screen axes so the projection keeps its geometry
extent = np.vstack(
    [screen, axes_df[["sx", "sy"]].to_numpy(), labels_df[["sx", "sy"]].to_numpy(), ticks_df[["tx", "ty"]].to_numpy()]
)
lo_e, hi_e = np.nanmin(extent, axis=0), np.nanmax(extent, axis=0)
span = (hi_e - lo_e).max() * 1.06 or 1.0
mid = (hi_e + lo_e) / 2
x_scale = alt.Scale(domain=[mid[0] - span / 2, mid[0] + span / 2], nice=False)
y_scale = alt.Scale(domain=[mid[1] - span / 2, mid[1] + span / 2], nice=False)

t_lo, t_hi = df[TIME].min(), df[TIME].max()
pan_zoom = alt.selection_interval(bind="scales", encodings=["x", "y"])

trajectory = (
    alt.Chart(segments)
    .mark_rule(strokeWidth=1.8, strokeCap="round", opacity=0.9)
    .encode(
        x=alt.X("sx:Q", scale=x_scale, axis=None),
        y=alt.Y("sy:Q", scale=y_scale, axis=None),
        x2="sx2:Q",
        y2="sy2:Q",
        color=alt.Color(
            TIME,
            type="quantitative",
            title=TIME,
            scale=alt.Scale(
                domain=[t_lo + p * (t_hi - t_lo) for p, _ in SEQ_MARKS],
                range=[c for _, c in SEQ_MARKS],
                interpolate="rgb",
            ),
            legend=alt.Legend(
                titleFontSize=13, labelFontSize=11, gradientLength=220, gradientThickness=14, orient="right"
            ),
        ),
        tooltip=[alt.Tooltip(c, type="quantitative", format=".2f", title=c) for c in (X, Y, Z)]
        + [alt.Tooltip(TIME, type="quantitative", title=TIME)],
    )
    .add_params(pan_zoom)
)

axis_lines = (
    alt.Chart(axes_df)
    .mark_rule(strokeWidth=1.6, color=INK_SOFT)
    .encode(
        x=alt.X("sx:Q", scale=x_scale, axis=None), y=alt.Y("sy:Q", scale=y_scale, axis=None), x2="sx2:Q", y2="sy2:Q"
    )
)
tick_marks = (
    alt.Chart(ticks_df)
    .mark_rule(strokeWidth=1.2, color=INK_SOFT)
    .encode(
        x=alt.X("sx:Q", scale=x_scale, axis=None), y=alt.Y("sy:Q", scale=y_scale, axis=None), x2="sx2:Q", y2="sy2:Q"
    )
)
tick_labels = (
    alt.Chart(ticks_df)
    .mark_text(fontSize=10, color=INK_SOFT)
    .encode(x=alt.X("tx:Q", scale=x_scale, axis=None), y=alt.Y("ty:Q", scale=y_scale, axis=None), text="text:N")
)
axis_titles = (
    alt.Chart(labels_df)
    .mark_text(fontSize=15, fontWeight="bold", color=INK)
    .encode(x=alt.X("sx:Q", scale=x_scale, axis=None), y=alt.Y("sy:Q", scale=y_scale, axis=None), text="text:N")
)

chart = (
    alt.layer(axis_lines, tick_marks, tick_labels, trajectory, axis_titles)
    .properties(
        width=600,
        height=600,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title("line-3d-trajectory · python · altair · anyplot.ai", fontSize=17, color=INK),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK, padding=8)
)

# Save outputs
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")
