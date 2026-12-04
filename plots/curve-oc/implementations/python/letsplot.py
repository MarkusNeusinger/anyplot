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

# Imprint palette, canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
AQL = 0.02  # acceptable quality level: the fraction defective a lot should stay below
LTPD = 0.10  # lot tolerance percent defective: the fraction defective a lot is rejected at
RISK_RED = IMPRINT_PALETTE[4]  # semantic: risk marks
ZONE_FILLS = [IMPRINT_PALETTE[0], IMPRINT_PALETTE[3], IMPRINT_PALETTE[4]]  # acceptable / indifference / rejectable
ZONE_NAMES = ["Acceptable", "Indifference", "Rejectable"]

# Columns: set these to your table's column names
FRACTION_DEFECTIVE = "Fraction defective (p)"  # role: fraction_defective
PROBABILITY_ACCEPTANCE = "Probability of acceptance P(a)"  # role: probability_acceptance
SAMPLE_PLAN = "Sampling plan"  # role: sample_plan

# Data: replace this block with your own table, for example df = pd.read_csv("oc_curves.csv")
plans = [(50, 1), (100, 2), (80, 1), (150, 3)]  # (sample size n, acceptance number c)
grid = np.union1d(np.linspace(0, 0.20, 200), [AQL, LTPD])  # AQL and LTPD sit exactly on the grid
df = pd.concat(
    [
        pd.DataFrame(
            {FRACTION_DEFECTIVE: grid, PROBABILITY_ACCEPTANCE: binom.cdf(c, n, grid), SAMPLE_PLAN: f"n={n}, c={c}"}
        )
        for n, c in plans
    ],
    ignore_index=True,
)

# Plot: reads only df and the constants above
plan_names = list(dict.fromkeys(df[SAMPLE_PLAN]))
x_max = df[FRACTION_DEFECTIVE].max()

# Risk points sit on the first plan's curve at AQL and LTPD
primary = df[df[SAMPLE_PLAN] == plan_names[0]].dropna().sort_values(FRACTION_DEFECTIVE)
pa_aql, pa_ltpd = np.interp([AQL, LTPD], primary[FRACTION_DEFECTIVE], primary[PROBABILITY_ACCEPTANCE])
pa_aql, pa_ltpd = float(pa_aql), float(pa_ltpd)
df_risk = pd.DataFrame(
    {"x": [AQL, LTPD], "y": [pa_aql, pa_ltpd], "label": [f"α = {1 - pa_aql:.3f}", f"β = {pa_ltpd:.3f}"]}
)

# Quality zones: acceptable below AQL, indifference between, rejectable above LTPD
zone_edges = [0.0, AQL, LTPD, x_max]
zone_alpha = 0.08 if THEME == "light" else 0.14
df_zones = pd.DataFrame(
    {
        "xmin": zone_edges[:-1],
        "xmax": zone_edges[1:],
        "fill": ZONE_FILLS,
        "zone": ZONE_NAMES,
        "lx": [(a + b) / 2 for a, b in zip(zone_edges[:-1], zone_edges[1:])],
        "ly": [0.2, 0.93, 0.93],  # first zone: below every curve; others: above every curve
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
        mapping=aes(xmin="xmin", xmax="xmax", fill="fill"),
        ymin=0.0,
        ymax=1.0,
        alpha=zone_alpha,
        color="rgba(0,0,0,0)",
    )
    + scale_fill_identity()
    # Zone labels
    + geom_text(data=df_zones, mapping=aes(x="lx", y="ly", label="zone"), size=4, color=INK_MUTED, fontface="italic")
    # Vertical reference lines at AQL and LTPD, horizontal risk levels
    + geom_vline(xintercept=AQL, linetype="dotted", color=INK_SOFT, size=0.7)
    + geom_vline(xintercept=LTPD, linetype="dotted", color=INK_SOFT, size=0.7)
    + geom_hline(yintercept=pa_aql, linetype="dashed", color=INK_SOFT, size=0.5)
    + geom_hline(yintercept=pa_ltpd, linetype="dashed", color=INK_SOFT, size=0.5)
    # OC curves with formatted tooltips
    + geom_line(
        data=df,
        mapping=aes(x=FRACTION_DEFECTIVE, y=PROBABILITY_ACCEPTANCE, color=SAMPLE_PLAN),
        size=2.2,
        tooltips=layer_tooltips()
        .format(FRACTION_DEFECTIVE, ".3f")
        .format(PROBABILITY_ACCEPTANCE, ".3f")
        .line(f"@{{{SAMPLE_PLAN}}}")
        .line(f"p = @{{{FRACTION_DEFECTIVE}}}")
        .line(f"P(accept) = @{{{PROBABILITY_ACCEPTANCE}}}"),
    )
    # Risk point markers: semantic red for the risk role
    + geom_point(data=df_risk, mapping=aes(x="x", y="y"), size=6, shape=21, fill=RISK_RED, color=PAGE_BG, stroke=2)
    # Alpha (producer's risk) label, up-right of the point in the empty area above the curves
    + geom_text(
        data=df_risk.iloc[:1],
        mapping=aes(x="x", y="y", label="label"),
        size=4.5,
        color=RISK_RED,
        fontface="bold",
        hjust="left",
        nudge_x=0.004,
        nudge_y=0.09,
    )
    # Beta (consumer's risk) label, above the point in the empty area over the tails
    + geom_text(
        data=df_risk.iloc[1:2],
        mapping=aes(x="x", y="y", label="label"),
        size=4.5,
        color=RISK_RED,
        fontface="bold",
        hjust="left",
        nudge_x=0.004,
        nudge_y=0.07,
    )
    # AQL and LTPD labels at the top of their lines
    + geom_text(
        data=pd.DataFrame({"x": [AQL, LTPD], "label": ["AQL", "LTPD"]}),
        mapping=aes(x="x", label="label"),
        y=1.03,
        hjust="left",
        nudge_x=0.002,
        size=5,
        color=INK,
        fontface="bold",
    )
    + scale_color_manual(values=IMPRINT_PALETTE)
    + scale_x_continuous(breaks=[round(v, 2) for v in np.linspace(0, x_max, 11)], limits=[0.0, x_max])
    + scale_y_continuous(limits=[0.0, 1.08], breaks=[0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    + labs(
        x=FRACTION_DEFECTIVE,
        y=PROBABILITY_ACCEPTANCE,
        title=title,
        subtitle=f"Comparing acceptance sampling plans: producer's and consumer's risk at AQL={AQL}, LTPD={LTPD}",
        color=SAMPLE_PLAN,
    )
    + theme(
        axis_title=element_text(size=14, color=INK),
        axis_text=element_text(size=12, color=INK_SOFT),
        plot_title=element_text(size=title_size, color=INK, face="bold"),
        plot_subtitle=element_text(size=13, color=INK_SOFT, face="italic"),
        legend_text=element_text(size=12, color=INK_SOFT),
        legend_title=element_text(size=13, face="bold", color=INK),
        panel_grid_major_x=element_blank(),
        panel_grid_minor_x=element_blank(),
        panel_grid_major_y=element_line(color=INK_SOFT, size=0.3),
        panel_grid_minor_y=element_blank(),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        axis_line_x=element_line(color=INK_SOFT, size=0.8),
        axis_line_y=element_line(color=INK_SOFT, size=0.8),
        axis_ticks=element_line(color=INK_SOFT, size=0.4),
        legend_position=[0.86, 0.45],
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT, size=0.5),
        plot_margin=[30, 30, 30, 20],
    )
    + ggsize(800, 450)
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
