""" anyplot.ai
line-3d-trajectory: 3D Line Plot for Trajectory Visualization
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 87/100 | Updated: 2026-12-26
"""

import os

import numpy as np
import pandas as pd
from mizani.breaks import breaks_extended
from plotnine import (
    aes,
    coord_fixed,
    element_blank,
    element_rect,
    element_text,
    geom_path,
    geom_segment,
    geom_text,
    ggplot,
    guide_colorbar,
    labs,
    scale_color_gradientn,
    theme,
    theme_void,
)
from scipy.integrate import solve_ivp


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint sequential ramp for marks (a line colored by a value)
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
AZIMUTH = np.radians(-50)  # camera turn around the vertical axis
ELEVATION = np.radians(22)  # camera tilt above the floor plane
Z_STRETCH = 1.3  # taller box so the square canvas is used top to bottom


def project(xn, yn, zn):
    """Oblique projection of box-normalised coordinates to screen x, screen y."""
    u = xn * np.cos(AZIMUTH) - yn * np.sin(AZIMUTH)
    depth = xn * np.sin(AZIMUTH) + yn * np.cos(AZIMUTH)
    return u, zn * Z_STRETCH * np.cos(ELEVATION) + depth * np.sin(ELEVATION)


# Columns: set these to your table's column names
X_POS = "Convection rate x"  # role: x
Y_POS = "Temperature difference y"  # role: y
Z_POS = "Vertical temperature variation z"  # role: z
TIME = "Model time"  # role: color

# Data: replace this block with your own table, for example df = pd.read_csv("trajectory.csv")
sigma, rho, beta = 10.0, 28.0, 8.0 / 3.0
solution = solve_ivp(
    lambda t, s: [sigma * (s[1] - s[0]), s[0] * (rho - s[2]) - s[1], s[0] * s[1] - beta * s[2]],
    (0, 20),
    [1.0, 1.0, 1.0],
    dense_output=True,
    rtol=1e-9,
    atol=1e-9,
)
# Sample 2000 points at equal arc length, so fast outer loops get as many points as slow inner spirals
fine_t = np.linspace(0, 20, 40000)
arc = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(solution.sol(fine_t), axis=1), axis=0))])
t_eval = np.interp(np.linspace(0, arc[-1], 2000), arc, fine_t)
states = solution.sol(t_eval)
df = pd.DataFrame({X_POS: states[0], Y_POS: states[1], Z_POS: states[2], TIME: t_eval})

# Plot: reads only df and the constants above
axes_cols = [X_POS, Y_POS, Z_POS]
lo = {c: np.nanmin(df[c]) for c in axes_cols}
hi = {c: np.nanmax(df[c]) for c in axes_cols}
span = {c: (hi[c] - lo[c]) or 1.0 for c in axes_cols}


def to_box(values, col):
    """Rescale a column's values into the unit box centred on 0."""
    return (np.asarray(values, dtype=float) - lo[col]) / span[col] - 0.5


path = df.copy()
path["sx"], path["sy"] = project(to_box(df[X_POS], X_POS), to_box(df[Y_POS], Y_POS), to_box(df[Z_POS], Z_POS))

# Box frame: floor grid on z = min, back walls, and the three labelled axis edges
ticks = {c: [b for b in breaks_extended(n=5)((lo[c], hi[c])) if lo[c] <= b <= hi[c]] for c in axes_cols}
grid_rows, axis_rows, label_rows = [], [], []
for v in ticks[X_POS]:
    xv = to_box(v, X_POS)
    grid_rows.append((xv, -0.5, -0.5, xv, 0.5, -0.5))
    grid_rows.append((xv, 0.5, -0.5, xv, 0.5, 0.5))
    label_rows.append((xv, -0.5 - 0.09, -0.5, f"{v:g}", "tick"))
for v in ticks[Y_POS]:
    yv = to_box(v, Y_POS)
    grid_rows.append((-0.5, yv, -0.5, 0.5, yv, -0.5))
    grid_rows.append((-0.5, yv, -0.5, -0.5, yv, 0.5))
    label_rows.append((0.5 + 0.09, yv, -0.5, f"{v:g}", "tick"))
for v in ticks[Z_POS]:
    zv = to_box(v, Z_POS)
    grid_rows.append((-0.5, -0.5, zv, -0.5, 0.5, zv))
    grid_rows.append((-0.5, 0.5, zv, 0.5, 0.5, zv))
    label_rows.append((-0.5, -0.5 - 0.08, zv, f"{v:g}", "tick"))
axis_rows = [
    (-0.5, -0.5, -0.5, 0.5, -0.5, -0.5),
    (0.5, -0.5, -0.5, 0.5, 0.5, -0.5),
    (-0.5, -0.5, -0.5, -0.5, -0.5, 0.5),
]
label_rows += [
    (0.0, -0.5 - 0.27, -0.5, X_POS, "title"),
    (0.5 + 0.24, -0.07, -0.5, Y_POS, "title"),
    (-0.5, -0.5 - 0.24, 0.0, Z_POS, "title"),
]


def segments(rows):
    """Project 3D segment end points to screen coordinates."""
    seg = pd.DataFrame(rows, columns=["x0", "y0", "z0", "x1", "y1", "z1"])
    seg["sx0"], seg["sy0"] = project(seg["x0"], seg["y0"], seg["z0"])
    seg["sx1"], seg["sy1"] = project(seg["x1"], seg["y1"], seg["z1"])
    return seg


grid = segments(grid_rows)
edges = segments(axis_rows)
labels = pd.DataFrame(label_rows, columns=["bx", "by", "bz", "text", "kind"])
labels["sx"], labels["sy"] = project(labels["bx"], labels["by"], labels["bz"])
tick_labels = labels[labels["kind"] == "tick"]
axis_titles = labels[labels["kind"] == "title"].copy()
# Each axis name runs along its edge: angle of the projected edge, kept upright for reading
edge_dirs = [edges.iloc[i] for i in range(3)]
angles = [np.degrees(np.arctan2(e["sy1"] - e["sy0"], e["sx1"] - e["sx0"])) for e in edge_dirs]
axis_titles["angle"] = [a + 180 if a > 90 else a - 180 if a < -90 else a for a in angles]

plot = (
    ggplot()
    + geom_segment(
        grid, aes(x="sx0", y="sy0", xend="sx1", yend="sy1"), color=INK, alpha=0.13, size=0.35, inherit_aes=False
    )
    + geom_segment(edges, aes(x="sx0", y="sy0", xend="sx1", yend="sy1"), color=INK_SOFT, size=0.6, inherit_aes=False)
    + geom_path(path, aes(x="sx", y="sy", color=TIME), size=0.55, lineend="round")
    + geom_text(tick_labels, aes(x="sx", y="sy", label="text"), color=INK_SOFT, size=8, inherit_aes=False)
    + geom_text(
        axis_titles,
        aes(x="sx", y="sy", label="text", angle="angle"),
        color=INK,
        size=9,
        fontstyle="italic",
        inherit_aes=False,
    )
    + scale_color_gradientn(
        colors=[c for _, c in SEQ_MARKS], values=[p for p, _ in SEQ_MARKS], guide=guide_colorbar(nbin=200)
    )
    + coord_fixed(ratio=1)
    + labs(title="Lorenz Attractor · line-3d-trajectory · python · plotnine · anyplot.ai", color=TIME)
    + theme_void()
    + theme(
        figure_size=(6, 6),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(color=INK, size=9, weight="medium", ha="center"),
        legend_background=element_blank(),
        legend_title=element_text(color=INK, size=9),
        legend_text=element_text(color=INK_SOFT, size=8),
        legend_key_height=110,
        legend_key_width=10,
        plot_margin=0.02,
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in", verbose=False)
