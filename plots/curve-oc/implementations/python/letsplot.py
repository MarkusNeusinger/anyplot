"""anyplot.ai
curve-oc: Operating Characteristic (OC) Curve
Library: letsplot 4.10.1 | Python 3.13.14
Quality: pending | Updated: 2026-06-20
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *
from scipy.stats import binom


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — canonical order, first 4 positions for the 4 OC curves
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
AQL = 0.02  # acceptable quality level: the fraction defective a producer expects lots to have
LTPD = 0.10  # lot tolerance percent defective: the fraction a consumer will not accept

# Columns: set these to your table's column names
FRACTION = "Fraction Defective (p)"  # role: fraction_defective
PROB = "Probability of Acceptance P(a)"  # role: probability_acceptance
PLAN = "Sampling Plan"  # role: sample_plan

# Data: replace this block with your own table, for example df = pd.read_csv("oc_curves.csv")
p_grid = np.union1d(np.linspace(0, 0.20, 200), [AQL, LTPD])
plans = [(50, 1), (100, 2), (80, 1), (150, 3)]
df = pd.concat(
    [pd.DataFrame({FRACTION: p_grid, PROB: binom.cdf(c, n, p_grid), PLAN: f"n={n}, c={c}"}) for n, c in plans],
    ignore_index=True,
)

# Plot: reads only df and the constants above
x_max = df[FRACTION].max()

# Risk points on the first plan's curve, read off the plotted values
first = df[df[PLAN] == df[PLAN].iloc[0]].dropna().sort_values(FRACTION)
pa_aql = float(np.interp(AQL, first[FRACTION], first[PROB]))
pa_ltpd = float(np.interp(LTPD, first[FRACTION], first[PROB]))
df_risk = pd.DataFrame(
    {"x": [AQL, LTPD], "y": [pa_aql, pa_ltpd], "label": [f"α = {1 - pa_aql:.3f}", f"β = {pa_ltpd:.3f}"]}
)

# Quality zone backgrounds — Imprint semantic colors (green/ochre/red) at low alpha
zone_alpha = 0.08 if THEME == "light" else 0.14
x_edges = [df[FRACTION].min(), AQL, LTPD, x_max]
df_zones = pd.DataFrame(
    {
        "xmin": x_edges[:-1],
        "xmax": x_edges[1:],
        "ymin": 0.0,
        "ymax": 1.0,
        "fill": ["#009E73", "#BD8233", "#AE3030"],
        "zone": ["Acceptable\nQuality", "Indifference\nZone", "Rejectable\nQuality"],
        "lx": [(lo + hi) / 2 for lo, hi in zip(x_edges[:-1], x_edges[1:], strict=True)],
    }
)

# Title length-aware fontsize scaling
title = "curve-oc · python · letsplot · anyplot.ai"
n_chars = len(title)
ratio = 67 / n_chars if n_chars > 67 else 1.0
title_size = max(11, round(16 * ratio))

plot = (
    ggplot()
    # Quality zone shading
    + geom_rect(
        data=df_zones,
        mapping=aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", fill="fill"),
        alpha=zone_alpha,
        color="rgba(0,0,0,0)",
    )
    + scale_fill_identity()
    # Zone labels
    + geom_text(data=df_zones, mapping=aes(x="lx", label="zone"), y=0.5, size=5, color=INK_MUTED, fontface="italic")
    # Vertical reference lines (geom_vline — idiomatic)
    + geom_vline(xintercept=AQL, linetype="dotted", color=INK_SOFT, size=0.7)
    + geom_vline(xintercept=LTPD, linetype="dotted", color=INK_SOFT, size=0.7)
    # Horizontal risk reference lines (geom_hline — idiomatic)
    + geom_hline(yintercept=pa_aql, linetype="dashed", color=INK_SOFT, size=0.5)
    + geom_hline(yintercept=pa_ltpd, linetype="dashed", color=INK_SOFT, size=0.5)
    # OC curves with formatted tooltips
    + geom_line(
        data=df,
        mapping=aes(x=FRACTION, y=PROB, color=PLAN),
        size=2.2,
        tooltips=layer_tooltips().line(f"@{{{PLAN}}}").line(f"p = @{{{FRACTION}}}").line(f"P(accept) = @{{{PROB}}}"),
    )
    # Risk point markers — Imprint semantic red for risk/error role
    + geom_point(data=df_risk, mapping=aes(x="x", y="y"), size=7, shape=21, fill="#AE3030", color=PAGE_BG, stroke=2.5)
    # Alpha risk label
    + geom_text(
        data=df_risk.iloc[:1],
        mapping=aes(x="x", y="y", label="label"),
        size=6,
        color="#AE3030",
        fontface="bold",
        nudge_x=0.015,
        nudge_y=0.05,
    )
    # Beta risk label
    + geom_text(
        data=df_risk.iloc[1:2],
        mapping=aes(x="x", y="y", label="label"),
        size=6,
        color="#AE3030",
        fontface="bold",
        nudge_x=0.025,
        nudge_y=0.03,
    )
    # AQL label
    + geom_text(
        data=pd.DataFrame({"x": [AQL], "label": ["AQL"]}),
        mapping=aes(x="x", label="label"),
        y=0.08,
        size=6,
        color=INK,
        fontface="bold",
    )
    # LTPD label
    + geom_text(
        data=pd.DataFrame({"x": [LTPD], "label": ["LTPD"]}),
        mapping=aes(x="x", label="label"),
        y=0.12,
        size=6,
        color=INK,
        fontface="bold",
    )
    + scale_color_manual(values=IMPRINT_PALETTE)
    + scale_x_continuous(
        breaks=np.round(np.arange(0, x_max + 0.01, 0.02), 2).tolist(), limits=[df[FRACTION].min(), x_max]
    )
    + scale_y_continuous(limits=[0.0, 1.05], breaks=[0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    + labs(
        x=FRACTION,
        y=PROB,
        title=title,
        subtitle=f"Comparing acceptance sampling plans — producer's & consumer's risk at AQL={AQL}, LTPD={LTPD}",
        color=PLAN,
    )
    + theme(
        axis_title=element_text(size=14, color=INK),
        axis_text=element_text(size=12, color=INK_SOFT),
        plot_title=element_text(size=title_size, color=INK, face="bold"),
        plot_subtitle=element_text(size=13, color=INK_SOFT, face="italic"),
        legend_text=element_text(size=12, color=INK_SOFT),
        legend_title=element_text(size=14, face="bold", color=INK),
        panel_grid_major_x=element_blank(),
        panel_grid_minor_x=element_blank(),
        panel_grid_major_y=element_line(color=INK_SOFT, size=0.3),
        panel_grid_minor_y=element_blank(),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        axis_line_x=element_line(color=INK_SOFT, size=0.8),
        axis_line_y=element_line(color=INK_SOFT, size=0.8),
        axis_ticks=element_line(color=INK_SOFT, size=0.4),
        legend_position=[0.82, 0.72],
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT, size=0.5),
        plot_margin=[30, 30, 30, 20],
    )
    + ggsize(800, 450)
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
