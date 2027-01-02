"""anyplot.ai
area-elevation-profile: Terrain Elevation Profile Along Transect
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_area,
    geom_point,
    geom_segment,
    geom_text,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


LetsPlot.setup_html()

# Theme tokens (Imprint palette — theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette (canonical order)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Slope steepness colors — semantic exception from Imprint palette:
# green=easy/flat, amber(warning anchor)=moderate, red=steep/strenuous
SLOPE_COLORS = [IMPRINT_PALETTE[0], "#DDCC77", IMPRINT_PALETTE[4]]
TERRAIN_FILL = IMPRINT_PALETTE[2]

# Constants
SLOPE_BINS = [0, 15, 40, np.inf]  # m of elevation per km: flat / moderate / steep
SLOPE_LABELS = ["Flat / Gentle", "Moderate", "Steep"]

# Columns: set these to your table's column names
DISTANCE = "Distance (km)"  # role: distance
ELEVATION = "Elevation (m)"  # role: elevation
START_NAME = "Start location"  # role: start_name
END_NAME = "End location"  # role: end_name
LANDMARK = "Landmark"  # role: landmark_name

# Data: replace this block with your own table, for example df = pd.read_csv("transect.csv")
# Alpine hiking trail elevation profile (120 km), landmarks named on the nearest sample row
np.random.seed(42)
n_points = 480
distance = np.linspace(0, 120, n_points)
broad_shape = 600 * np.sin(distance * np.pi / 120)
ridge1 = 400 * np.exp(-((distance - 35) ** 2) / 80)
ridge2 = 550 * np.exp(-((distance - 65) ** 2) / 120)
ridge3 = 350 * np.exp(-((distance - 95) ** 2) / 60)
valley = -300 * np.exp(-((distance - 50) ** 2) / 50)
noise = np.cumsum(np.random.randn(n_points) * 3)
elevation = np.clip(1200 + broad_shape + ridge1 + ridge2 + ridge3 + valley + noise, 800, None)

landmark_names = [
    "Talbach Village",
    "Steinberg Pass",
    "Hochwand Summit",
    "Grünsee Lake",
    "Felsentor Peak",
    "Alpenhof Hut",
    "Gipfelkreuz Peak",
    "Bergdorf Village",
]
landmark_distances = np.array([0, 20, 36, 50, 65, 80, 95, 120])
landmark_rows = np.abs(distance[:, None] - landmark_distances[None, :]).argmin(axis=0)

df = pd.DataFrame(
    {
        DISTANCE: distance,
        ELEVATION: elevation,
        START_NAME: landmark_names[0],
        END_NAME: landmark_names[-1],
        LANDMARK: pd.Series([None] * n_points, dtype="object"),
    }
)
df.loc[landmark_rows, LANDMARK] = landmark_names

# Plot
SLOPE = "Slope steepness"
profile = df.copy()
slope_smooth = (
    pd.Series(np.abs(np.gradient(df[ELEVATION], df[DISTANCE]))).rolling(window=25, center=True, min_periods=1).mean()
)
profile[SLOPE] = pd.cut(slope_smooth, bins=SLOPE_BINS, labels=SLOPE_LABELS)

# One segment per sample interval, colored by slope: a grouped geom_line would join
# distant points of the same class with straight chords across the terrain
steps = pd.DataFrame(
    {
        "x": profile[DISTANCE].iloc[:-1].to_numpy(),
        "y": profile[ELEVATION].iloc[:-1].to_numpy(),
        "xend": profile[DISTANCE].iloc[1:].to_numpy(),
        "yend": profile[ELEVATION].iloc[1:].to_numpy(),
        SLOPE: profile[SLOPE].iloc[:-1].to_numpy(),
    }
)

x_span = df[DISTANCE].max() - df[DISTANCE].min()
y_span = df[ELEVATION].max() - df[ELEVATION].min()
y_floor = df[ELEVATION].min() - 0.03 * y_span
y_top = df[ELEVATION].max() + 0.25 * y_span

# Landmark rows with label positions. Each name is centered above its ring (a few
# shifted sideways by LABEL_SHIFT_KM), and its baseline sits above the highest terrain
# under the name's own width, so the profile never runs through a label. The first and
# last labels are aligned inward (hjust 0 / 1) so they do not overflow the plot.
landmarks = df[df[LANDMARK].notna()].copy()
n_marks = len(landmarks)
elev = landmarks[ELEVATION].to_numpy()
is_dip = np.zeros(n_marks, dtype=bool)  # landmark far lower than both neighbours: the lake between two mountains
is_dip[1:-1] = (elev[1:-1] < elev[:-2] - 0.25 * y_span) & (elev[1:-1] < elev[2:] - 0.25 * y_span)
LABEL_SHIFT_KM = {1: -3.0}  # the second landmark (the pass) steps a little to the left
KM_PER_CHAR = 1.75  # width of one bold 14 pt character, in km of the x axis
LABEL_GAP = 0.055 * y_span  # clearance between terrain and the label's lower edge
landmarks["hjust"] = np.select([np.arange(n_marks) == 0, np.arange(n_marks) == n_marks - 1], [0.0, 1.0], 0.5)
label_x, label_y = [], []
for pos, (_, row) in enumerate(landmarks.iterrows()):
    x = row[DISTANCE] + LABEL_SHIFT_KM.get(pos, 0.0) - 4.0 * is_dip[pos]
    half = KM_PER_CHAR * max(len(line) for line in str(row[LANDMARK]).split("\n")) / 2
    lo, hi = {0.0: (x, x + 2 * half), 0.5: (x - half, x + half), 1.0: (x - 2 * half, x)}[row["hjust"]]
    under = df.loc[(df[DISTANCE] >= lo) & (df[DISTANCE] <= hi), ELEVATION].max()
    label_x.append(x)
    label_y.append(max(under, row[ELEVATION]) + LABEL_GAP)
landmarks["label_x"] = label_x
landmarks["label_y"] = label_y
# A name floats high between the two mountains that frame it
landmarks.loc[is_dip, "label_y"] += 0.10 * y_span
# Dotted connectors rise straight from the ring and stop just below the label
landmarks["line_end"] = landmarks["label_y"] - 0.012 * y_span
# Start and end labels carry their elevation; they sit at their own end of the profile
LABEL = "Label"
landmarks[LABEL] = landmarks[LANDMARK]
for pos in (0, n_marks - 1):
    landmarks.iloc[pos, landmarks.columns.get_loc(LABEL)] = (
        f"{landmarks[LANDMARK].iloc[pos]}\n{landmarks[ELEVATION].iloc[pos]:,.0f} m"
    )
landmarks["floor"] = y_floor

# Title scaled for the 91-char string: round(16 × 67/91) = 12
title = "Alpine Trail Elevation Profile · area-elevation-profile · python · letsplot · anyplot.ai"
# Vertical exaggeration = (pixels per metre vertically) / (pixels per metre horizontally),
# from the panel size in ggsize units (measured from the render) and the axis spans
PANEL_W, PANEL_H = 631, 323
exaggeration = (PANEL_H / (y_top - y_floor)) / (PANEL_W / (x_span * 1000))
subtitle = (
    f"{x_span:.0f} km Alpine hiking transect — {len(landmarks)} landmarks — vertical exaggeration ~{exaggeration:.0f}×"
)

plot = (
    ggplot(profile, aes(x=DISTANCE, y=ELEVATION))
    # Terrain silhouette fill
    + geom_area(fill=TERRAIN_FILL, alpha=0.35)
    # Profile line colored by slope steepness
    + geom_segment(
        data=steps,
        mapping=aes(x="x", y="y", xend="xend", yend="yend", color=SLOPE),
        size=1.5,
        inherit_aes=False,
        tooltips=layer_tooltips().line(f"Slope: @{{{SLOPE}}}"),
    )
    + scale_color_manual(values=SLOPE_COLORS, name=SLOPE)
    # Vertical dashed landmark lines from the profile down to the baseline
    + geom_segment(
        data=landmarks,
        mapping=aes(x=DISTANCE, y="floor", xend=DISTANCE, yend=ELEVATION),
        color=INK_MUTED,
        size=0.5,
        linetype="dashed",
        inherit_aes=False,
    )
    # Landmark points — circle outline with page-background fill
    + geom_point(
        data=landmarks,
        mapping=aes(x=DISTANCE, y=ELEVATION),
        size=5,
        color=IMPRINT_PALETTE[0],
        fill=PAGE_BG,
        shape=21,
        stroke=2.0,
        inherit_aes=False,
        tooltips=layer_tooltips().line(f"@{{{LANDMARK}}}").line(f"Elevation: @{{{ELEVATION}}} m"),
    )
    # Dotted connector lines from labels to points
    + geom_segment(
        data=landmarks,
        mapping=aes(x=DISTANCE, y=ELEVATION, xend=DISTANCE, yend="line_end"),
        color=INK_MUTED,
        size=0.35,
        linetype="dotted",
        inherit_aes=False,
    )
    # Landmark labels — size 5mm ≈ 14pt, upright
    + geom_text(
        data=landmarks,
        mapping=aes(x="label_x", y="label_y", label=LABEL, hjust="hjust"),
        size=5,
        vjust=0,
        color=INK,
        fontface="bold",
        inherit_aes=False,
    )
    + scale_x_continuous(
        name=DISTANCE,
        breaks=list(range(0, int(df[DISTANCE].max()) + 1, 20)),
        limits=[df[DISTANCE].min() - 0.025 * x_span, df[DISTANCE].max() + 0.05 * x_span],
    )
    + scale_y_continuous(
        name=ELEVATION,
        limits=[y_floor, y_top],
        breaks=list(range(int(np.ceil(y_floor / 200) * 200), int(y_top) + 1, 200)),
    )
    + labs(title=title, subtitle=subtitle)
    # Canvas — hard rule: ggsize(800, 450) + scale=4 → 3200 × 1800 px
    + ggsize(800, 450)
    + theme_minimal()
    + theme(
        axis_text=element_text(size=10, color=INK_SOFT),
        axis_title=element_text(size=12, color=INK),
        plot_title=element_text(size=12, color=INK, face="bold"),
        plot_subtitle=element_text(size=10, color=INK_SOFT),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_title=element_text(size=12, color=INK, face="bold"),
        legend_position="bottom",
        panel_grid_major_y=element_line(color=INK, size=0.15),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    )
)

# Save — scale=4 produces 3200 × 1800 px PNG; path="." saves to current directory
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
