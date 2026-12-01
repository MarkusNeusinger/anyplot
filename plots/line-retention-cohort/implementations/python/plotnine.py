""" anyplot.ai
line-retention-cohort: User Retention Curve by Cohort
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-01
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    annotate,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_hline,
    geom_line,
    geom_point,
    geom_ribbon,
    geom_text,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_alpha_identity,
    scale_color_manual,
    scale_size_identity,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme tokens (Imprint palette — theme-adaptive chrome)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
THRESHOLD = 20  # retention level (%) the dashed benchmark line marks
ENDPOINT_GAP = 5  # endpoint labels closer than this (% points) are staggered apart
STAGGER = 3.0  # vertical shift (% points) applied to such a pair

# Columns: set these to your table's column names
WEEK = "Weeks Since Signup"  # role: time_period
RETENTION = "Retained Users (%)"  # role: retention_rate
COHORT = "Cohort"  # role: cohort
COHORT_SIZE = "Cohort size"  # role: cohort_size
ENTRY = "Legend entry"  # role: extra
ALPHA = "Line alpha"  # role: extra
WIDTH = "Line width"  # role: extra
YMIN = "Oldest cohort"  # role: extra
YMAX = "Newest cohort"  # role: extra
LABEL_Y = "Label y"  # role: extra
LABEL = "Label"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("retention.csv")
np.random.seed(42)

cohorts = {
    "Jan 2025": {"size": 1245, "decay": 0.22, "plateau": 8},
    "Feb 2025": {"size": 1102, "decay": 0.17, "plateau": 12},
    "Mar 2025": {"size": 1380, "decay": 0.13, "plateau": 18},
    "Apr 2025": {"size": 1290, "decay": 0.11, "plateau": 22},
    "May 2025": {"size": 1455, "decay": 0.08, "plateau": 30},
}

weeks = np.arange(0, 13)
frames = []
for cohort_name, info in cohorts.items():
    base = (100 - info["plateau"]) * np.exp(-info["decay"] * weeks) + info["plateau"]
    noise = np.concatenate(([0], np.cumsum(np.random.normal(0, 0.6, len(weeks) - 1))))
    retention = np.clip(base + noise, 0, 100)
    retention[0] = 100.0
    frames.append(pd.DataFrame({WEEK: weeks, RETENTION: retention, COHORT: cohort_name, COHORT_SIZE: info["size"]}))
df = pd.concat(frames, ignore_index=True)

# Plot
title = "line-retention-cohort · python · plotnine · anyplot.ai"

# Cohorts in the data's order: oldest first, so the newest gets the boldest line
cohort_names = df[COHORT].unique().tolist()
df[ENTRY] = [f"{c} (n={n:,})" for c, n in zip(df[COHORT], df[COHORT_SIZE], strict=True)]
entries = df[ENTRY].dropna().unique().tolist()
df[ENTRY] = pd.Categorical(df[ENTRY], categories=entries, ordered=True)

# Older cohorts fainter and thinner, the newest cohort at full opacity
rank = df[COHORT].map({name: i for i, name in enumerate(cohort_names)}).astype(float)
last = max(len(cohort_names) - 1, 1)
df[ALPHA] = 0.6 + 0.4 * rank / last
df[WIDTH] = 1.0 + 1.0 * rank / last

# Ribbon between the oldest and the newest cohort shows the improvement gap
wide = df.pivot(index=WEEK, columns=COHORT, values=RETENTION)
df_ribbon = pd.DataFrame(
    {WEEK: wide.index, YMIN: wide[cohort_names[0]].to_numpy(), YMAX: wide[cohort_names[-1]].to_numpy()}
)
mid_row = df_ribbon.iloc[(df_ribbon[WEEK] - df[WEEK].max() * 0.75).abs().argmin()]
gap_x, gap_y = mid_row[WEEK], mid_row[YMIN] + 0.3 * (mid_row[YMAX] - mid_row[YMIN])

# Endpoint labels; stagger the two closest ones to prevent overlap
df_endpoints = df[df[WEEK] == df[WEEK].max()].copy()
df_endpoints[LABEL] = [f"{v:.0f}%" for v in df_endpoints[RETENTION]]
df_endpoints[LABEL_Y] = df_endpoints[RETENTION]
lowest_two = df_endpoints[RETENTION].nsmallest(2)
if lowest_two.diff().iloc[-1] < ENDPOINT_GAP:
    df_endpoints.loc[lowest_two.index[0], LABEL_Y] -= STAGGER
    df_endpoints.loc[lowest_two.index[1], LABEL_Y] += STAGGER

week_ticks = sorted(df[WEEK].unique().tolist())

plot = (
    ggplot(df, aes(x=WEEK, y=RETENTION, color=ENTRY, group=ENTRY))
    + geom_ribbon(
        aes(x=WEEK, ymin=YMIN, ymax=YMAX), data=df_ribbon, inherit_aes=False, fill=IMPRINT_PALETTE[0], alpha=0.12
    )
    + geom_hline(yintercept=THRESHOLD, linetype="dashed", color=INK_SOFT, size=0.7)
    + geom_line(aes(alpha=ALPHA, size=WIDTH))
    + scale_alpha_identity()
    + scale_size_identity()
    + geom_point(aes(alpha=ALPHA), size=2.5, show_legend=False)
    + geom_text(
        aes(y=LABEL_Y, label=LABEL),
        data=df_endpoints,
        nudge_x=0.45,
        size=3.6,
        ha="left",
        show_legend=False,
        color=INK_SOFT,
    )
    + scale_color_manual(values=IMPRINT_PALETTE, limits=entries)
    + scale_x_continuous(breaks=week_ticks, labels=[str(w) for w in week_ticks], expand=(0.02, 0.8))
    + scale_y_continuous(
        limits=(0, df[RETENTION].max() * 1.08),
        breaks=[0, 20, 40, 60, 80, 100],
        labels=["0%", "20%", "40%", "60%", "80%", "100%"],
    )
    + annotate(
        "text",
        x=df[WEEK].max() * 2 / 3,
        y=THRESHOLD + 2.5,
        label=f"{THRESHOLD}% threshold",
        size=3.4,
        color=INK_MUTED,
        ha="right",
        fontstyle="italic",
    )
    + annotate(
        "label",
        x=gap_x,
        y=gap_y,
        label="Improvement\ngap",
        size=3.8,
        color=INK_SOFT,
        fill=ELEVATED_BG,
        alpha=0.85,
        ha="center",
        label_size=0,
    )
    + labs(x=WEEK, y=RETENTION, color=COHORT, title=title)
    + guides(color=guide_legend(override_aes={"size": 3, "alpha": 1}))
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        text=element_text(family="sans-serif", size=7, color=INK_SOFT),
        plot_title=element_text(size=12, weight="bold", color=INK),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        legend_title=element_text(size=8, weight="bold", color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_position="right",
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill="none", color="none"),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        panel_grid_major_y=element_line(color=INK, size=0.3, alpha=0.15),
        axis_line_x=element_line(color=INK_SOFT, size=0.5),
        axis_line_y=element_line(color=INK_SOFT, size=0.5),
        plot_margin=0.04,
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
