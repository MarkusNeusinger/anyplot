""" anyplot.ai
line-growth-percentile: Pediatric Growth Chart with Percentile Curves
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-01
"""

import os
import sys


# Remove this file's directory from sys.path to prevent self-import
# (file is named plotnine.py — same name as the library).
_this_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _this_dir]

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_label,
    geom_line,
    geom_point,
    geom_ribbon,
    geom_text,
    ggplot,
    labs,
    scale_alpha_manual,
    scale_x_continuous,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — semantic exception: blue for boys (domain convention)
BOYS_BLUE = "#4467A3"  # Imprint position 3
PATIENT_COLOR = "#009E73"  # Imprint position 1 — always first categorical series

# Constants
# z-scores of the reference percentiles (normal approximation of the weight spread)
PCT_Z = [-1.881, -1.282, -0.674, 0.0, 0.674, 1.282, 1.881]  # one per percentile column, median in the middle

# Columns: set these to your table's column names
AGE = "Age (months)"  # role: age_months
WEIGHT = "Weight (kg)"  # role: measurement
PATIENT_AGE = "Visit age (months)"  # role: patient_age
PATIENT = "Patient weight (kg)"  # role: patient_value
PCT_COLS = ["P3", "P10", "P25", "P50", "P75", "P90", "P97"]  # role: percentile_

# Data: replace this block with your own table, for example df = pd.read_csv("growth.csv")
# WHO-style weight-for-age reference for boys, 0-36 months, plus one patient tracking near the 70th percentile
age_months = np.arange(0, 37)
median_weight = 3.256 + 3.672 * (1 - np.exp(-age_months / 2.833)) + 0.2421 * age_months - 0.001019 * age_months**2
spread = 0.145 - 0.0008 * age_months  # relative spread narrows slowly with age
df = pd.DataFrame({AGE: age_months})
for col, z in zip(PCT_COLS, PCT_Z, strict=True):
    df[col] = median_weight * np.exp(z * spread)
visits = {0: 3.5, 1: 4.6, 2: 5.8, 4: 7.2, 6: 8.3, 9: 9.5, 12: 10.4, 15: 11.2, 18: 11.9, 24: 13.1, 30: 14.5, 36: 15.6}
df[PATIENT] = df[AGE].map(visits)  # NaN where the patient has no visit
df[PATIENT_AGE] = df[AGE].where(df[PATIENT].notna())

# Plot: reads only df and the constants above
# Bands between adjacent percentiles; alpha graduated from the median (lightest) to the extremes (darkest)
MEDIAN = PCT_COLS[len(PCT_COLS) // 2]
edge_cols = [c for c in PCT_COLS if c != MEDIAN]
n_bands = len(edge_cols) - 1
band_names = [f"{lo}–{hi}" for lo, hi in zip(edge_cols[:-1], edge_cols[1:], strict=True)]
band_alpha = {name: 0.14 + 0.26 * abs(k - (n_bands - 1) / 2) / ((n_bands - 1) / 2) for k, name in enumerate(band_names)}
df_bands = pd.concat(
    [
        pd.DataFrame({AGE: df[AGE], "ymin": df[lo], "ymax": df[hi], "band": name})
        for name, lo, hi in zip(band_names, edge_cols[:-1], edge_cols[1:], strict=True)
    ],
    ignore_index=True,
)
df_bands["band"] = pd.Categorical(df_bands["band"], categories=band_names, ordered=True)

# Long format: one line per percentile edge, the median drawn separately and thicker
df_edges = df.melt(id_vars=AGE, value_vars=edge_cols, var_name="percentile", value_name=WEIGHT)

df_median = df.melt(id_vars=AGE, value_vars=[MEDIAN], value_name=WEIGHT)

# Right-margin labels at the last age, patient visits as their own table
last = df.iloc[[-1]]
df_labels = pd.DataFrame({AGE: last[AGE].iloc[0], WEIGHT: last[PCT_COLS].iloc[0].to_numpy(), "label": PCT_COLS})
df_patient = df.dropna(subset=[PATIENT])
df_end = df_patient.iloc[[-1]]

age_min, age_max = df[AGE].min(), df[AGE].max()
age_step = (age_max - age_min) / 12  # twelve tick intervals; the same step is the room kept for the right-margin labels
title = "line-growth-percentile · python · plotnine · anyplot.ai"
plot = (
    ggplot()
    + geom_ribbon(df_bands, aes(x=AGE, ymin="ymin", ymax="ymax", alpha="band"), fill=BOYS_BLUE)
    + scale_alpha_manual(values=band_alpha)
    + geom_line(df_edges, aes(x=AGE, y=WEIGHT, group="percentile"), color=BOYS_BLUE, size=0.5, alpha=0.5)
    + geom_line(df_median, aes(x=AGE, y=WEIGHT), color=BOYS_BLUE, size=2.5)
    + geom_text(df_labels, aes(x=AGE, y=WEIGHT, label="label"), ha="left", size=5.5, color=INK_SOFT, nudge_x=0.6)
    + geom_line(df_patient, aes(x=PATIENT_AGE, y=PATIENT), color=PATIENT_COLOR, size=1.5)
    + geom_point(df_patient, aes(x=PATIENT_AGE, y=PATIENT), color=PATIENT_COLOR, fill=PAGE_BG, size=4, stroke=1.0)
    + geom_label(
        df_end,
        aes(x=PATIENT_AGE, y=PATIENT),
        label="Patient",
        color=PATIENT_COLOR,
        fill=PAGE_BG,
        label_size=0,
        size=5.5,
        ha="right",
        nudge_x=-0.8,
        nudge_y=0.9,
    )
    + labs(x=AGE, y=WEIGHT, title=title)
    + scale_x_continuous(
        breaks=np.arange(age_min, age_max + age_step / 2, age_step), limits=(age_min, age_max + age_step)
    )
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_border=element_blank(),
        panel_grid_major_x=element_blank(),
        panel_grid_major_y=element_line(color=INK, size=0.3, alpha=0.15),
        panel_grid_minor=element_blank(),
        plot_title=element_text(size=12, color=INK),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        legend_position="none",
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
