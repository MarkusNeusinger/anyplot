"""anyplot.ai
stereonet-equal-area: Structural Geology Stereonet (Equal-Area Projection)
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_fixed,
    element_blank,
    element_rect,
    element_text,
    geom_path,
    geom_point,
    geom_segment,
    geom_text,
    geom_tile,
    ggplot,
    labs,
    scale_alpha_continuous,
    scale_color_manual,
    scale_shape_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: first group is brand green
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
SHAPES = ["o", "D", "s", "^", "v", "P", "X", "*"]

# Constants
R_PRIM = 1.0  # primitive circle radius; a horizontal line projects to sqrt(2) * sin(45 deg) = 1
VIEW_LIMIT = R_PRIM * 1.13  # half-width of the panel, leaves room for the perimeter labels
KAMB_LEVELS = [2, 3, 4, 5, 6, 8, 10, 12]  # contour levels in multiples of sigma above the expected count
GC_STEP = 10  # every 10th measurement of a feature type gets its great circle

# Columns: set these to your table's column names
STRIKE = "strike"  # role: strike
DIP = "dip"  # role: dip
DIP_DIRECTION = "dip_direction"  # role: dip_direction
FEATURE_TYPE = "feature_type"  # role: feature_type
X = "x"  # role: extra
Y = "y"  # role: extra
X_END = "x_end"  # role: extra
Y_END = "y_end"  # role: extra
LABEL = "label"  # role: extra
PATH_ID = "path_id"  # role: extra
SIGMA = "sigma"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("field_measurements.csv")
# Geological field measurements: strike/dip for bedding, faults and joints
np.random.seed(42)
strike = np.concatenate(
    [np.random.normal(45, 12, 40)] + [np.random.normal(150, 15, 25)] + [np.random.normal(280, 20, 35)]
)
dip = np.concatenate(
    [
        np.clip(np.random.normal(30, 8, 40), 5, 85),
        np.clip(np.random.normal(65, 10, 25), 10, 88),
        np.clip(np.random.normal(75, 8, 35), 15, 89),
    ]
)
df = pd.DataFrame(
    {
        STRIKE: strike % 360,
        DIP: dip,
        DIP_DIRECTION: (strike + 90) % 360,
        FEATURE_TYPE: ["Bedding"] * 40 + ["Fault"] * 25 + ["Joint"] * 35,
    }
)

# Plot: reads only df and the constants above
types = df[FEATURE_TYPE].unique().tolist()


def project(trend, plunge):
    """Schmidt equal-area projection of a lower-hemisphere line (angles in radians)."""
    r = R_PRIM * np.sqrt(2) * np.sin((np.pi / 2 - plunge) / 2)
    return r * np.sin(trend), r * np.cos(trend)


# Poles to planes: they plot opposite the dip direction
pole_x, pole_y = project(np.radians((df[DIP_DIRECTION] + 180) % 360), np.radians(90 - df[DIP]))
poles_df = pd.DataFrame({X: pole_x, Y: pole_y, FEATURE_TYPE: df[FEATURE_TYPE]})

# Great circles for a sample of planes per feature type
gc_rows = []
gc_id = 0
for ftype in types:
    for strike_deg, dip_deg in df.loc[df[FEATURE_TYPE] == ftype, [STRIKE, DIP]].to_numpy()[::GC_STEP]:
        strike_rad, dip_rad = np.radians(strike_deg), np.radians(dip_deg)
        strike_vec = np.array([np.sin(strike_rad), np.cos(strike_rad), 0.0])
        dip_dir_rad = strike_rad + np.pi / 2
        dip_vec = np.array(
            [np.sin(dip_dir_rad) * np.cos(dip_rad), np.cos(dip_dir_rad) * np.cos(dip_rad), -np.sin(dip_rad)]
        )
        for a in np.linspace(-np.pi / 2, np.pi / 2, 181):
            pt = np.cos(a) * dip_vec + np.sin(a) * strike_vec
            if pt[2] > 0:
                pt = -pt
            plunge = np.arctan2(-pt[2], np.hypot(pt[0], pt[1]))
            x, y = project(np.arctan2(pt[0], pt[1]), plunge)
            if x**2 + y**2 <= R_PRIM**2 * 1.01:
                gc_rows.append({X: x, Y: y, FEATURE_TYPE: ftype, PATH_ID: f"{ftype}_{gc_id}"})
        gc_id += 1
gc_df = pd.DataFrame(gc_rows)

# Kamb density: count the poles inside a counting circle at every grid node, in multiples of sigma
pole_r = np.hypot(poles_df[X], poles_df[Y]) / R_PRIM
pole_theta = 2 * np.arcsin(np.clip(pole_r / np.sqrt(2), 0, 1))
pole_vec = np.column_stack(
    [
        np.sin(pole_theta) * poles_df[X] / (pole_r * R_PRIM + 1e-12),
        np.sin(pole_theta) * poles_df[Y] / (pole_r * R_PRIM + 1e-12),
        np.cos(pole_theta),
    ]
)
n_poles = len(poles_df)
kamb_area = 9 / (n_poles + 9)  # Kamb counting circle as a fraction of the hemisphere
kamb_sigma = np.sqrt(n_poles * kamb_area * (1 - kamb_area))
node = np.linspace(-R_PRIM, R_PRIM, 161)
node_x, node_y = np.meshgrid(node, node)
node_r = np.hypot(node_x, node_y) / R_PRIM
node_theta = 2 * np.arcsin(np.clip(node_r / np.sqrt(2), 0, 1))
node_vec = np.stack(
    [
        np.sin(node_theta) * node_x / (node_r * R_PRIM + 1e-12),
        np.sin(node_theta) * node_y / (node_r * R_PRIM + 1e-12),
        np.cos(node_theta),
    ],
    axis=-1,
).reshape(-1, 3)
# Axial data: a pole and its antipode count alike, so clusters at the rim continue across the net
inside_circle = np.abs(node_vec @ pole_vec.T) >= 1 - kamb_area
kamb_sigmas = np.where(node_r.ravel() <= 1, (inside_circle.sum(axis=1) - n_poles * kamb_area) / kamb_sigma, 0.0)
# Contour bands: the number of sigma levels each node reaches; nodes below the first level stay empty
kamb_df = pd.DataFrame(
    {X: node_x.ravel(), Y: node_y.ravel(), SIGMA: np.searchsorted(KAMB_LEVELS, kamb_sigmas, "right")}
)
kamb_df = kamb_df[kamb_df[SIGMA] > 0]

# Primitive circle
circle_angles = np.linspace(0, 2 * np.pi, 361)
prim_df = pd.DataFrame({X: R_PRIM * np.cos(circle_angles), Y: R_PRIM * np.sin(circle_angles)})

# Equal-area net grid: small circles every 30 deg of dip, radial lines every 30 deg of azimuth
grid_rows = []
for dip_interval in range(30, 90, 30):
    r_circle = R_PRIM * np.sqrt(2) * np.sin(np.radians(dip_interval) / 2)
    for angle in np.linspace(0, 2 * np.pi, 181):
        grid_rows.append({X: r_circle * np.cos(angle), Y: r_circle * np.sin(angle), PATH_ID: f"dip_{dip_interval}"})
for az in range(0, 360, 30):
    az_rad = np.radians(az)
    for t in np.linspace(0, R_PRIM, 50):
        grid_rows.append({X: t * np.sin(az_rad), Y: t * np.cos(az_rad), PATH_ID: f"az_{az}"})
grid_df = pd.DataFrame(grid_rows)

# Degree tick marks every 10 degrees around the perimeter
tick_rad = np.radians(np.arange(0, 360, 10))
tick_df = pd.DataFrame(
    {
        X: R_PRIM * 0.97 * np.sin(tick_rad),
        Y: R_PRIM * 0.97 * np.cos(tick_rad),
        X_END: R_PRIM * np.sin(tick_rad),
        Y_END: R_PRIM * np.cos(tick_rad),
    }
)

# Cardinal direction labels and degree labels every 30 degrees
card_deg = np.array([0, 90, 180, 270])
card_df = pd.DataFrame(
    {
        X: R_PRIM * 1.09 * np.sin(np.radians(card_deg)),
        Y: R_PRIM * 1.09 * np.cos(np.radians(card_deg)),
        LABEL: ["N", "E", "S", "W"],
    }
)
deg_values = np.array([d for d in range(0, 360, 30) if d not in card_deg])
deg_label_df = pd.DataFrame(
    {
        X: R_PRIM * 1.07 * np.sin(np.radians(deg_values)),
        Y: R_PRIM * 1.07 * np.cos(np.radians(deg_values)),
        LABEL: [f"{d}°" for d in deg_values],
    }
)

plot = (
    ggplot()
    # Equal-area net grid (subtle, theme-adaptive)
    + geom_path(aes(x=X, y=Y, group=PATH_ID), data=grid_df, color=INK, size=0.3, alpha=0.15)
    # Primitive circle (projection boundary)
    + geom_path(aes(x=X, y=Y), data=prim_df, color=INK, size=1.2)
    # Perimeter degree ticks
    + geom_segment(aes(x=X, y=Y, xend=X_END, yend=Y_END), data=tick_df, color=INK_SOFT, size=0.6)
    # Kamb density contours of the poles
    + geom_tile(aes(x=X, y=Y, alpha=SIGMA), data=kamb_df, fill=INK_MUTED, show_legend=False)
    + scale_alpha_continuous(range=(0.1, 0.55))
    # Great circles for representative planes
    + geom_path(aes(x=X, y=Y, color=FEATURE_TYPE, group=PATH_ID), data=gc_df, size=0.9, alpha=0.65)
    # Poles to planes
    + geom_point(aes(x=X, y=Y, color=FEATURE_TYPE, shape=FEATURE_TYPE), data=poles_df, size=3.5, alpha=0.9, stroke=0.5)
    # Cardinal direction labels
    + geom_text(aes(x=X, y=Y, label=LABEL), data=card_df, size=7, fontweight="bold", color=INK)
    # Perimeter degree labels
    + geom_text(aes(x=X, y=Y, label=LABEL), data=deg_label_df, size=5, color=INK_SOFT)
    + scale_color_manual(
        name="Feature type", values=[IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(len(types))], limits=types
    )
    + scale_shape_manual(name="Feature type", values=[SHAPES[i % len(SHAPES)] for i in range(len(types))], limits=types)
    + coord_fixed(ratio=1)
    + scale_x_continuous(limits=(-VIEW_LIMIT, VIEW_LIMIT))
    + scale_y_continuous(limits=(-VIEW_LIMIT, VIEW_LIMIT))
    + labs(title="stereonet-equal-area · python · plotnine · anyplot.ai")
    + theme(
        figure_size=(6, 6),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_key=element_rect(fill=ELEVATED_BG, color=ELEVATED_BG),
        plot_title=element_text(size=13, ha="center", color=INK),
        legend_title=element_text(size=11, weight="bold", color=INK),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_position="bottom",
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
        panel_border=element_blank(),
    )
)

# Save (2400 x 2400 px square at dpi=400)
plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in")
