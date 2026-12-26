""" anyplot.ai
stereonet-equal-area: Structural Geology Stereonet (Equal-Area Projection)
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 83/100 | Updated: 2026-12-26
"""

import os

import numpy as np
import pandas as pd
from contourpy import contour_generator
from plotnine import (
    aes,
    coord_fixed,
    element_blank,
    element_rect,
    element_text,
    geom_label,
    geom_path,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_alpha_continuous,
    scale_color_manual,
    scale_shape_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)
from scipy.stats import gaussian_kde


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
R_PRIM = 1.0  # radius R of the primitive circle; a line of plunge p lies at R * sqrt(2) * sin((90 deg - p) / 2)
VIEW_LIMIT = R_PRIM * 1.13  # half-width of the panel, leaves room for the perimeter labels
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
DENSITY = "density"  # role: extra
HALIGN = "halign"  # role: extra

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
types = df[FEATURE_TYPE].dropna().unique().tolist()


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
            if x**2 + y**2 <= R_PRIM**2 * 1.0001:
                gc_rows.append({X: x, Y: y, FEATURE_TYPE: ftype, PATH_ID: f"{ftype}_{gc_id}"})
        gc_id += 1
gc_df = pd.DataFrame(gc_rows)

# Kernel density of all poles together on a grid; zero outside the primitive so the contours end at the rim
grid_axis = np.linspace(-R_PRIM, R_PRIM, 220)
grid_x, grid_y = np.meshgrid(grid_axis, grid_axis)
kde = gaussian_kde(poles_df[[X, Y]].dropna().to_numpy().T, bw_method=0.22)
grid_z = kde(np.vstack([grid_x.ravel(), grid_y.ravel()])).reshape(grid_x.shape)
grid_z[grid_x**2 + grid_y**2 > R_PRIM**2] = 0.0
density_rows = []
for level_no, level_frac in enumerate([0.12, 0.3, 0.5, 0.7]):
    for line_no, line in enumerate(contour_generator(grid_x, grid_y, grid_z).lines(grid_z.max() * level_frac)):
        for px, py in line:
            density_rows.append({X: px, Y: py, DENSITY: level_frac, PATH_ID: f"kde_{level_no}_{line_no}"})
density_df = pd.DataFrame(density_rows)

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
        X: R_PRIM * 1.065 * np.sin(np.radians(deg_values)),
        Y: R_PRIM * 1.065 * np.cos(np.radians(deg_values)),
        LABEL: [f"{d}°" for d in deg_values],
    }
)

# Mean strike/dip per cluster, placed to the left of the cluster's points;
# the cluster nearest the rim has no room there, so its label sits above it
mean_radius = np.hypot(poles_df[X], poles_df[Y]).groupby(poles_df[FEATURE_TYPE]).mean()
rim_type = mean_radius.idxmax()
annot_rows = []
for ftype in types:
    sub = poles_df[poles_df[FEATURE_TYPE] == ftype]
    meas = df[df[FEATURE_TYPE] == ftype]
    at_rim = ftype == rim_type
    annot_rows.append(
        {
            X: sub[X].mean() if at_rim else sub[X].min() - 0.03,
            Y: sub[Y].max() + 0.07 if at_rim else sub[Y].mean(),
            HALIGN: "center" if at_rim else "right",
            FEATURE_TYPE: ftype,
            LABEL: f"{meas[STRIKE].mean():.0f}°/{meas[DIP].mean():.0f}°",
        }
    )
annot_df = pd.DataFrame(annot_rows)

plot = (
    ggplot()
    # Equal-area net grid (subtle, theme-adaptive)
    + geom_path(aes(x=X, y=Y, group=PATH_ID), data=grid_df, color=INK, size=0.3, alpha=0.15)
    # Primitive circle (projection boundary)
    + geom_path(aes(x=X, y=Y), data=prim_df, color=INK, size=1.2)
    # Perimeter degree ticks
    + geom_segment(aes(x=X, y=Y, xend=X_END, yend=Y_END), data=tick_df, color=INK_SOFT, size=0.6)
    # Pole concentration density contours
    + geom_path(
        aes(x=X, y=Y, group=PATH_ID, alpha=DENSITY),
        data=density_df,
        color=INK_MUTED,
        size=0.6,
        linetype="dashed",
        show_legend=False,
    )
    + scale_alpha_continuous(range=(0.25, 0.7))
    # Great circles for representative planes
    + geom_path(aes(x=X, y=Y, color=FEATURE_TYPE, group=PATH_ID), data=gc_df, size=0.9, alpha=0.65)
    # Poles to planes
    + geom_point(aes(x=X, y=Y, color=FEATURE_TYPE, shape=FEATURE_TYPE), data=poles_df, size=3.5, alpha=0.9, stroke=0.5)
    # Cardinal direction labels
    + geom_text(aes(x=X, y=Y, label=LABEL), data=card_df, size=7, fontweight="bold", color=INK)
    # Perimeter degree labels
    + geom_text(aes(x=X, y=Y, label=LABEL), data=deg_label_df, size=8, color=INK_SOFT)
    # Mean strike/dip per cluster
    + geom_label(
        aes(x=X, y=Y, label=LABEL, color=FEATURE_TYPE, ha=HALIGN),
        data=annot_df,
        size=8,
        fill=PAGE_BG,
        label_size=0,
        fontstyle="italic",
        fontweight="bold",
        show_legend=False,
    )
    + scale_color_manual(
        name="Feature type", values=[IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(len(types))], limits=types
    )
    + scale_shape_manual(name="Feature type", values=[SHAPES[i % len(SHAPES)] for i in range(len(types))], limits=types)
    + coord_fixed(ratio=1)
    + scale_x_continuous(limits=(-VIEW_LIMIT, VIEW_LIMIT))
    + scale_y_continuous(limits=(-VIEW_LIMIT, VIEW_LIMIT))
    + labs(
        title="stereonet-equal-area · python · plotnine · anyplot.ai",
        subtitle="Great circles: every 10th plane · dashed: kernel density of all poles",
    )
    + theme(
        figure_size=(6, 6),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_key=element_rect(fill=ELEVATED_BG, color=ELEVATED_BG),
        plot_title=element_text(size=13, ha="center", color=INK),
        plot_subtitle=element_text(size=10, ha="center", color=INK_SOFT),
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
