"""anyplot.ai
area-mountain-panorama: Mountain Panorama Profile with Labeled Peaks
Library: plotnine 0.15.7 | Python 3.13.14
Quality: pending | Updated: 2026-06-30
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
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
MOUNTAIN = "#1A1A17" if THEME == "light" else "#242420"  # dark solid silhouette: ink on light, elevated surface on dark
RIDGE_ALPHA = 0.35 if THEME == "light" else 0.8

# Constants
LABEL_TIERS = 3  # label heights, cycled along the bearing so neighbouring peaks never share one
ANCHOR = "Matterhorn"  # the focal summit of the Zermatt view

# Columns: set these to your table's column names
ANGLE = "Bearing (°)"  # role: angle_deg
ELEVATION = "Elevation (m)"  # role: elevation_m
PEAK = "Peak"  # role: name
PEAKS = "Peak elevation (m)"  # role: peaks

# Data: replace this block with your own table, for example df = pd.read_csv("panorama.csv")
# One row per skyline sample; rows that carry a Peak name are the labeled summits.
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
base_level = 2500
n_samples = 1600
np.random.seed(42)
angles = np.linspace(-3, 152, n_samples)

# Undulating base ridge (valley floors and connecting ridges between peaks)
elevation = 2750 + 80 * np.sin(angles / 14) + 55 * np.sin(angles / 4.5 + 0.7)

# Piecewise-linear tent functions with asymmetric flanks (no Gaussian bumps)
for _name, (angle, height) in summits.items():
    rng = np.random.RandomState(angle * 17 + 3)  # per-peak seed: flank widths independent of order
    left_w = rng.uniform(6, 14)
    right_w = rng.uniform(5, 11)
    dist = angles - angle
    tent = np.where(dist < 0, np.maximum(0.0, 1.0 + dist / left_w), np.maximum(0.0, 1.0 - dist / right_w))
    elevation = np.maximum(elevation, base_level + (height - base_level) * tent)

# Small window keeps the rocky jaggedness while removing single-point spikes
elevation = elevation + np.random.normal(0, 28, n_samples)
elevation = pd.Series(elevation).rolling(window=3, center=True, min_periods=1).mean().to_numpy()
elevation = np.maximum(elevation, base_level)

skyline = pd.DataFrame({ANGLE: angles, ELEVATION: elevation, PEAK: None, PEAKS: np.nan})
summit_rows = pd.DataFrame(
    {
        ANGLE: [a for a, _ in summits.values()],
        ELEVATION: [h for _, h in summits.values()],
        PEAK: list(summits),
        PEAKS: [h for _, h in summits.values()],
    }
)
df = pd.concat([skyline, summit_rows], ignore_index=True).sort_values(ANGLE).reset_index(drop=True)

# Plot: reads only df and the constants above
peaks = df[df[PEAK].notna()].reset_index(drop=True)
top = df[ELEVATION].max()
floor = np.floor(df[ELEVATION].min() / 500) * 500
span = top - floor
peaks["tier"] = peaks.index % LABEL_TIERS
peaks["label_y"] = top + span * (0.19 + 0.095 * peaks["tier"])
peaks["leader_top"] = peaks["label_y"] - span * 0.04
peaks["label"] = peaks.apply(lambda r: f"{r[PEAK]}\n{int(r[PEAKS]):,} m", axis=1)
others = peaks[peaks[PEAK] != ANCHOR]
anchor = peaks[peaks[PEAK] == ANCHOR]
y_top = top + span * 0.5
df["floor"] = floor

plot = (
    ggplot()
    # Solid silhouette below the ridgeline
    + geom_ribbon(aes(x=ANGLE, ymin="floor", ymax=ELEVATION), data=df, fill=MOUNTAIN, alpha=1.0)
    # Ridgeline outline for crispness at the sky-mountain boundary
    + geom_line(aes(x=ANGLE, y=ELEVATION), data=df, color=INK_SOFT, size=0.4, alpha=RIDGE_ALPHA)
    # Leader lines from summit up to label tier
    + geom_segment(aes(x=ANGLE, xend=ANGLE, y=ELEVATION, yend="leader_top"), data=others, color=INK_MUTED, size=0.35)
    + geom_segment(aes(x=ANGLE, xend=ANGLE, y=ELEVATION, yend="leader_top"), data=anchor, color=INK, size=0.65)
    # Summit markers in the brand green
    + geom_point(
        aes(x=ANGLE, y=ELEVATION), data=others, size=2.0, color=PAGE_BG, fill=IMPRINT_PALETTE[0], stroke=0.5, shape="o"
    )
    + geom_point(
        aes(x=ANGLE, y=ELEVATION), data=anchor, size=3.2, color=PAGE_BG, fill=IMPRINT_PALETTE[0], stroke=0.9, shape="o"
    )
    # Peak labels: name on top, elevation below; the anchor summit in bold
    + geom_text(aes(x=ANGLE, y="label_y", label="label"), data=others, size=3.4, color=INK, ha="center", va="bottom")
    + geom_text(
        aes(x=ANGLE, y="label_y", label="label"),
        data=anchor,
        size=4.2,
        color=INK,
        ha="center",
        va="bottom",
        fontweight="bold",
    )
    + scale_x_continuous(expand=(0.005, 0))
    + scale_y_continuous(
        breaks=np.arange(floor, top + span * 0.15, 500), labels=lambda ticks: [f"{t:,.0f}" for t in ticks]
    )
    + coord_cartesian(xlim=(df[ANGLE].min(), df[ANGLE].max()), ylim=(floor, y_top))
    + labs(x="", y=ELEVATION, title="Wallis from Gornergrat · area-mountain-panorama · python · plotnine · anyplot.ai")
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        text=element_text(size=7, color=INK_SOFT),
        plot_title=element_text(size=10, color=INK, ha="left", margin={"b": 8}),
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
