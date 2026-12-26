""" anyplot.ai
scatter-3d: 3D Scatter Plot
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 88/100 | Updated: 2026-12-26
"""

import math
import os
from itertools import pairwise

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    coord_cartesian,
    element_blank,
    element_rect,
    element_text,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    ggsize,
    guide_colorbar,
    guides,
    labs,
    layer_tooltips,
    scale_fill_gradientn,
    scale_size_identity,
    theme,
    theme_void,
)
from lets_plot.export import ggsave


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: height is continuous, so the points take the imprint_seq marks ramp
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


def nice_ticks(low, high, bins):
    """Round tick values (steps of 1, 2 or 5 times a power of ten) covering low..high in at most `bins` steps."""
    raw = (high - low) / bins if high > low else 1.0
    magnitude = 10 ** math.floor(math.log10(raw))
    step = next(m * magnitude for m in (1, 2, 5, 10) if m * magnitude >= raw)
    return np.arange(math.floor(low / step), math.ceil(high / step) + 1) * step


LetsPlot.setup_html()

# Constants: the fixed viewpoint of the 3D frame and the spacing of its text
ELEVATION = np.radians(22)
AZIMUTH = np.radians(-55)
PANEL_ASPECT = 0.95  # width / height of the panel left beside the title and color bar
TICK_PAD = 0.045  # tick labels sit this far outside the front edges (box units)
Z_TICK_EXTRA = 0.03  # height labels sit further out than the floor labels, clear of their corner
TITLE_PAD = 0.15  # axis titles sit this far outside the front edges
MARKER_SIZE = (2.2, 5.0)  # farthest and nearest marker size

# Columns: set these to your table's column names
X_POS = "East (m)"  # role: x
Y_POS = "North (m)"  # role: y
Z_POS = "Height (m)"  # role: z

# Data: replace this block with your own table, for example df = pd.read_csv("scan.csv")
# Terrestrial laser scan of a single tree: 60 returns on a thin trunk and 340 on the
# outside of a hollow crown (an ellipsoidal shell from 4 to 14 m)
rng = np.random.default_rng(42)
trunk_height = rng.uniform(0.0, 6.0, 60)
trunk_angle = rng.uniform(0.0, 2 * np.pi, 60)
trunk_radius = 0.15 + 0.03 * rng.standard_normal(60)
crown_direction = rng.standard_normal((340, 3))
crown_direction /= np.linalg.norm(crown_direction, axis=1, keepdims=True)
crown_reach = rng.uniform(0.93, 1.0, 340)  # leaf clumps leave the shell slightly uneven
crown_east = 3.9 * crown_reach * crown_direction[:, 0]
crown_north = 3.9 * crown_reach * crown_direction[:, 1]
crown_height = 9.0 + 5.0 * crown_reach * crown_direction[:, 2]
df = pd.DataFrame(
    {
        X_POS: np.concatenate([trunk_radius * np.cos(trunk_angle), crown_east]),
        Y_POS: np.concatenate([trunk_radius * np.sin(trunk_angle), crown_north]),
        Z_POS: np.concatenate([trunk_height, crown_height]),
    }
)

# Plot: reads only df and the constants above
# One scale for all three axes: each is centered and divided by the longest span, so the
# box keeps its true shape (half-extents in units of that span), then rotated and projected
columns = [X_POS, Y_POS, Z_POS]
tick_text = [
    nice_ticks(df[column].min(), df[column].max(), bins) for column, bins in zip(columns, (4, 4, 7), strict=True)
]
lows = np.array([t[0] for t in tick_text])
highs = np.array([t[-1] for t in tick_text])
spans = highs - lows
scale = spans.max()
middles = (lows + highs) / 2
half = spans / (2 * scale)
ticks = [(t - mid) / scale for t, mid in zip(tick_text, middles, strict=True)]

projection = np.array(
    [
        [np.cos(AZIMUTH), -np.sin(AZIMUTH), 0.0],
        [np.sin(AZIMUTH) * np.sin(ELEVATION), np.cos(AZIMUTH) * np.sin(ELEVATION), np.cos(ELEVATION)],
    ]
)
toward_viewer = np.array(
    [-np.sin(AZIMUTH) * np.cos(ELEVATION), -np.cos(AZIMUTH) * np.cos(ELEVATION), np.sin(ELEVATION)]
)

cube = (df[columns].to_numpy(dtype=float) - middles) / scale
points = df.copy()
points["sx"], points["sy"] = (cube @ projection.T).T
nearness = pd.Series(cube @ toward_viewer, index=df.index)
near_share = (nearness - nearness.min()) / max(nearness.max() - nearness.min(), 1e-9)
points["size"] = MARKER_SIZE[0] + (MARKER_SIZE[1] - MARKER_SIZE[0]) * near_share
points = points.iloc[np.argsort(nearness.to_numpy())]  # painter's order: far points first

# The three back panes (floor and two walls) face away from the viewer
sign_u, sign_v = np.sign(np.sin(AZIMUTH)), np.sign(np.cos(AZIMUTH))
hu, hv, hw = half
u_back, v_back = hu * sign_u, hv * sign_v

grid = []
for t in ticks[0]:
    grid += [(t, -hv, -hw, t, hv, -hw), (t, v_back, -hw, t, v_back, hw)]
for t in ticks[1]:
    grid += [(-hu, t, -hw, hu, t, -hw), (u_back, t, -hw, u_back, t, hw)]
for t in ticks[2]:
    grid += [(u_back, -hv, t, u_back, hv, t), (-hu, v_back, t, hu, v_back, t)]
edges = [
    (-hu, -v_back, -hw, hu, -v_back, -hw),
    (-u_back, -hv, -hw, -u_back, hv, -hw),
    (u_back, -v_back, -hw, u_back, -v_back, hw),
    (-hu, v_back, hw, hu, v_back, hw),
    (u_back, -hv, hw, u_back, hv, hw),
    (-u_back, v_back, -hw, -u_back, v_back, hw),
]
grid, edges = (pd.DataFrame(s, columns=["u0", "v0", "w0", "u1", "v1", "w1"]) for s in (grid, edges))
for frame in (grid, edges):
    frame["x"], frame["y"] = (frame[["u0", "v0", "w0"]].to_numpy() @ projection.T).T
    frame["xend"], frame["yend"] = (frame[["u1", "v1", "w1"]].to_numpy() @ projection.T).T

# Tick labels sit just outside the front edges; axis titles a little further out
front_u, front_v = -sign_u * (hu + TICK_PAD), -sign_v * (hv + TICK_PAD)
tick_labels = pd.DataFrame(
    [(t, front_v, -hw, f"{s:g}") for t, s in zip(ticks[0], tick_text[0], strict=True)]
    + [(front_u, t, -hw, f"{s:g}") for t, s in zip(ticks[1], tick_text[1], strict=True)]
    + [(-front_u + sign_u * Z_TICK_EXTRA, front_v, t, f"{s:g}") for t, s in zip(ticks[2], tick_text[2], strict=True)],
    columns=["u", "v", "w", "label"],
)
axis_titles = pd.DataFrame(
    [
        (0.0, -sign_v * (hv + TITLE_PAD), -hw, X_POS),
        (-sign_u * (hu + TITLE_PAD), 0.0, -hw, Y_POS),
        (u_back, -v_back, hw + 0.08, Z_POS),
    ],
    columns=["u", "v", "w", "label"],
)
for frame in (tick_labels, axis_titles):
    frame["x"], frame["y"] = (frame[["u", "v", "w"]].to_numpy(dtype=float) @ projection.T).T

# Widen the window to the panel's aspect so the box keeps equal page units on both axes
x_all = pd.concat([tick_labels["x"], axis_titles["x"], edges["x"], edges["xend"]])
y_all = pd.concat([tick_labels["y"], axis_titles["y"], edges["y"], edges["yend"]])
width, height = x_all.max() - x_all.min() + 0.16, y_all.max() - y_all.min() + 0.10
window = max(width / PANEL_ASPECT, height)  # the limiting side sets the window, so a wide, flat box fits too
x_center, y_center = (x_all.max() + x_all.min()) / 2, (y_all.max() + y_all.min()) / 2
x_limits = [x_center - window * PANEL_ASPECT / 2, x_center + window * PANEL_ASPECT / 2]
y_limits = [y_center - window / 2, y_center + window / 2]

# Hover shows the three original quantities rounded to 0.1 m, not the projected page coordinates
for column, tip in zip(columns, ("tip_x", "tip_y", "tip_z"), strict=True):
    points[tip] = [f"{value:.1f}" for value in points[column]]
tooltips = layer_tooltips().line(f"{X_POS}|@tip_x").line(f"{Y_POS}|@tip_y").line(f"{Z_POS}|@tip_z")

plot = (
    ggplot()
    + geom_segment(
        data=grid, mapping=aes(x="x", y="y", xend="xend", yend="yend"), color=INK, alpha=0.15, size=0.4, tooltips="none"
    )
    + geom_segment(
        data=edges,
        mapping=aes(x="x", y="y", xend="xend", yend="yend"),
        color=INK_SOFT,
        alpha=0.7,
        size=0.6,
        tooltips="none",
    )
    + geom_point(
        data=points,
        mapping=aes(x="sx", y="sy", fill=Z_POS, size="size"),
        color=PAGE_BG,
        stroke=0.3,
        shape=21,
        tooltips=tooltips,
    )
    + geom_text(data=tick_labels, mapping=aes(x="x", y="y", label="label"), color=INK_SOFT, size=5.5, tooltips="none")
    + geom_text(data=axis_titles, mapping=aes(x="x", y="y", label="label"), color=INK, size=6.2, tooltips="none")
    + scale_fill_gradientn(
        colors=[ramp_color(SEQ_MARKS, k / 255) for k in range(256)],
        limits=[lows[2], highs[2]],
        breaks=tick_text[2],
        name=Z_POS,
    )
    + guides(fill=guide_colorbar(barheight=300, barwidth=18))
    + scale_size_identity()
    + coord_cartesian(xlim=x_limits, ylim=y_limits)
    + labs(
        title="Laser Scan of a Tree · scatter-3d · python · letsplot · anyplot.ai",
        subtitle="Nearer points are drawn larger",
    )
    + theme_void()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(size=12, color=INK, face="bold"),
        plot_subtitle=element_text(size=11, color=INK_SOFT),
        legend_title=element_text(size=12, color=INK),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_background=element_blank(),
        legend_position="right",
        axis_tooltip=element_blank(),
    )
    + ggsize(600, 600)
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
