""" anyplot.ai
area-mountain-panorama: Mountain Panorama Profile with Labeled Peaks
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-03
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_cartesian,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_line,
    geom_point,
    geom_ribbon,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Imprint palette / theme-adaptive chrome tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"  # Imprint palette position 1 — peak markers (data elements)
MOUNTAIN = "#263040" if THEME == "light" else "#3B4B66"  # slate silhouette, lifted on the dark page

# Constants
ANCHOR = "Matterhorn"  # the focal summit the spec emphasizes
N_TIERS = 3  # label tiers that stagger the labels of clustered peaks

# Columns: set these to your table's column names
ANGLE = "angle_deg"  # role: angle_deg
ELEVATION = "elevation_m"  # role: elevation_m
PEAK = "peak"  # role: peak

# Data: replace this block with your own table, for example df = pd.read_csv("panorama.csv")
# Wallis (Valais) panorama from Gornergrat: one row per skyline sample, summit name on its apex sample
summits = {
    "Weisshorn": (4, 4506),
    "Zinalrothorn": (12, 4221),
    "Ober Gabelhorn": (19, 4063),
    "Dent Blanche": (26, 4358),
    "Matterhorn": (38, 4478),
    "Liskamm": (60, 4527),
    "Castor": (67, 4223),
    "Pollux": (72, 4092),
    "Breithorn": (78, 4164),
    "Monte Rosa": (90, 4634),
    "Strahlhorn": (105, 4190),
    "Rimpfischhorn": (113, 4199),
    "Allalinhorn": (122, 4027),
    "Alphubel": (130, 4206),
    "Täschhorn": (137, 4491),
    "Dom": (144, 4545),
}
valley_floor = 2500
n_samples = 1600
angles = np.linspace(-3, 152, n_samples)

# Undulating base ridge (valley floors and connecting ridges between peaks)
base_ridge = 2750 + 80 * np.sin(angles / 14) + 55 * np.sin(angles / 4.5 + 0.7)
elevation = base_ridge.copy()

# Piecewise-linear tent functions with asymmetric flanks; the spec forbids Gaussian bumps
for peak_angle, peak_elev in summits.values():
    rng = np.random.RandomState(peak_angle * 17 + 3)  # per-peak seed, independent of iteration order
    left_w = rng.uniform(6, 14)  # degrees from apex to left base
    right_w = rng.uniform(5, 11)  # degrees from apex to right base
    dist = angles - peak_angle
    tent = np.where(dist < 0, np.maximum(0.0, 1.0 + dist / left_w), np.maximum(0.0, 1.0 - dist / right_w))
    elevation = np.maximum(elevation, valley_floor + (peak_elev - valley_floor) * tent)

# Light jaggedness, smoothed over 3 samples so single-point spikes vanish
elevation = elevation + np.random.RandomState(42).normal(0, 28, n_samples)
elevation = pd.Series(elevation).rolling(window=3, center=True, min_periods=1).mean().to_numpy()
elevation = np.maximum(elevation, valley_floor)

# Pin each named apex sample to its listed elevation and keep its neighbours below it
peak_names = np.full(n_samples, "", dtype=object)
for name, (peak_angle, peak_elev) in summits.items():
    i = int(np.abs(angles - peak_angle).argmin())
    elevation[max(i - 2, 0) : i + 3] = np.minimum(elevation[max(i - 2, 0) : i + 3], peak_elev - 8)
    elevation[i] = peak_elev
    peak_names[i] = name

df = pd.DataFrame({ANGLE: angles, ELEVATION: elevation, PEAK: peak_names})

# Plot
floor = np.floor(df[ELEVATION].min() / 500) * 500
summit_rows = df[df[PEAK] != ""].reset_index(drop=True)
summit_rows["tier"] = summit_rows.index % N_TIERS
tier_gap = (df[ELEVATION].max() - floor) * 0.125
label_base = df[ELEVATION].max() + tier_gap * 0.8
summit_rows["label_y"] = label_base + summit_rows["tier"] * tier_gap
summit_rows["leader_top"] = summit_rows["label_y"] - tier_gap * 0.06
summit_rows["label"] = [f"{n}\n{e:,.0f} m" for n, e in zip(summit_rows[PEAK], summit_rows[ELEVATION], strict=True)]
is_anchor = summit_rows[PEAK] == ANCHOR
others = summit_rows[~is_anchor]
anchor = summit_rows[is_anchor]
df["y_floor"] = floor
y_top = label_base + (N_TIERS - 1) * tier_gap + tier_gap * 1.15
y_breaks = np.arange(floor, df[ELEVATION].max() + 1, 500)

plot = (
    ggplot()
    # Dark silhouette fill, evening/dusk alpine feel
    + geom_ribbon(aes(x=ANGLE, ymin="y_floor", ymax=ELEVATION), data=df, fill=MOUNTAIN, alpha=1.0)
    # Ridgeline outline for crispness at the sky-mountain boundary
    + geom_line(aes(x=ANGLE, y=ELEVATION), data=df, color=INK_SOFT, size=0.4, alpha=0.35)
    # Leader lines from summit up to label tier
    + geom_segment(aes(x=ANGLE, xend=ANGLE, y=ELEVATION, yend="leader_top"), data=others, color=INK_MUTED, size=0.35)
    + geom_segment(aes(x=ANGLE, xend=ANGLE, y=ELEVATION, yend="leader_top"), data=anchor, color=INK, size=0.65)
    # Summit markers in brand green
    + geom_point(aes(x=ANGLE, y=ELEVATION), data=others, size=2.0, color=PAGE_BG, fill=BRAND, stroke=0.5, shape="o")
    + geom_point(aes(x=ANGLE, y=ELEVATION), data=anchor, size=3.2, color=PAGE_BG, fill=BRAND, stroke=0.9, shape="o")
    # Peak labels, anchor bold as the focal summit
    + geom_text(aes(x=ANGLE, y="label_y", label="label"), data=others, size=6.5, color=INK, ha="center", va="bottom")
    + geom_text(
        aes(x=ANGLE, y="label_y", label="label"),
        data=anchor,
        size=8,
        color=INK,
        ha="center",
        va="bottom",
        fontweight="bold",
    )
    + scale_x_continuous(expand=(0.005, 0))
    + scale_y_continuous(breaks=y_breaks, labels=[f"{b:,.0f}" for b in y_breaks])
    + coord_cartesian(xlim=(df[ANGLE].min() + 1, df[ANGLE].max() - 1), ylim=(floor, y_top))
    + labs(
        x="",
        y="Elevation (m)",
        title="Wallis from Gornergrat · area-mountain-panorama · python · plotnine · anyplot.ai",
    )
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        text=element_text(size=7, color=INK_SOFT),
        plot_title=element_text(size=11, color=INK, ha="left", margin={"b": 8}),
        axis_title_y=element_text(size=10, color=INK, margin={"r": 8}),
        axis_text_y=element_text(size=8, color=INK_SOFT),
        axis_text_x=element_blank(),
        axis_ticks=element_blank(),
        axis_line=element_blank(),
        panel_grid_major_x=element_blank(),
        panel_grid_major_y=element_line(color=INK_SOFT, size=0.25, alpha=0.12),
        panel_grid_minor=element_blank(),
        panel_border=element_blank(),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_margin=0.03,
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
