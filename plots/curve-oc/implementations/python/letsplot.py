""" anyplot.ai
curve-oc: Operating Characteristic (OC) Curve
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 86/100 | Updated: 2027-01-01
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

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
AQL = 0.02  # acceptable quality level: the lot quality the producer wants accepted
LTPD = 0.10  # lot tolerance percent defective: the lot quality the consumer wants rejected
RISK_COLOR = "#AE3030"  # Imprint red for the risk marks
RISK_TEXT = "#AE3030" if THEME == "light" else "#E07A7A"  # risk labels: lighter red on the dark page for contrast

# Columns: set these to your table's column names
FRACTION_DEFECTIVE = "Fraction defective (p)"  # role: fraction_defective
PROBABILITY_ACCEPTANCE = "Probability of acceptance P(a)"  # role: probability_acceptance
SAMPLE_PLAN = "Sampling Plan"  # role: sample_plan

# Data: replace this block with your own table, for example df = pd.read_csv("oc_curves.csv")
# (the first plan listed is the one the risk points are read from)
plans = [(50, 1), (100, 2), (80, 1), (150, 3)]
grid = np.union1d(np.linspace(0, 0.20, 200), [AQL, LTPD])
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
x_max = df[FRACTION_DEFECTIVE].max()
y_top = df[PROBABILITY_ACCEPTANCE].max() * 1.16

# Risk points read off the first plan's curve at AQL and LTPD
first_plan = df[df[SAMPLE_PLAN] == df[SAMPLE_PLAN].iloc[0]]
first_plan = first_plan.sort_values(FRACTION_DEFECTIVE)
pa_aql = float(np.interp(AQL, first_plan[FRACTION_DEFECTIVE], first_plan[PROBABILITY_ACCEPTANCE]))
pa_ltpd = float(np.interp(LTPD, first_plan[FRACTION_DEFECTIVE], first_plan[PROBABILITY_ACCEPTANCE]))
alpha_risk = df[PROBABILITY_ACCEPTANCE].max() - pa_aql
beta_risk = pa_ltpd
plan_label = first_plan[SAMPLE_PLAN].iloc[0]
df_risk = pd.DataFrame({FRACTION_DEFECTIVE: [AQL, LTPD], PROBABILITY_ACCEPTANCE: [pa_aql, pa_ltpd]})

# Quality zones: acceptable, indifference, rejectable
zone_edges = [0.0, AQL, LTPD, x_max]
zone_alpha = 0.08 if THEME == "light" else 0.14
df_zones = pd.DataFrame(
    {
        "xmin": zone_edges[:-1],
        "xmax": zone_edges[1:],
        "fill": ["#009E73", "#BD8233", "#AE3030"],
        "zone": ["Acceptable\nQuality", "Indifference\nZone", "Rejectable\nQuality"],
        "xmid": [(lo + hi) / 2 for lo, hi in zip(zone_edges[:-1], zone_edges[1:])],
    }
)

title = "curve-oc · python · letsplot · anyplot.ai"
subtitle = f"Acceptance sampling plans: producer's and consumer's risk at AQL = {AQL}, LTPD = {LTPD}"

plot = (
    ggplot()
    # Quality zone shading
    + geom_rect(
        data=df_zones,
        mapping=aes(xmin="xmin", xmax="xmax", fill="fill"),
        ymin=0,
        ymax=y_top,
        alpha=zone_alpha,
        color="rgba(0,0,0,0)",
    )
    + scale_fill_identity()
    # Zone names in the empty band above the curves
    + geom_text(
        data=df_zones, mapping=aes(x="xmid", label="zone"), y=y_top * 0.93, size=4.2, color=INK_MUTED, fontface="italic"
    )
    # AQL and LTPD reference lines and risk levels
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
        .line(f"@{{{SAMPLE_PLAN}}}")
        .line(f"p = @{{{FRACTION_DEFECTIVE}}}")
        .line(f"P(accept) = @{{{PROBABILITY_ACCEPTANCE}}}"),
    )
    # Risk points at AQL and LTPD
    + geom_point(
        data=df_risk,
        mapping=aes(x=FRACTION_DEFECTIVE, y=PROBABILITY_ACCEPTANCE),
        size=7,
        shape=21,
        fill=RISK_COLOR,
        color=PAGE_BG,
        stroke=2.5,
    )
    # Risk labels right beside their own points, in the free space above every curve
    + geom_text(
        x=AQL + 0.003,
        y=pa_aql + 0.035,
        label=f"α = {alpha_risk:.3f} ({plan_label})",
        size=4.2,
        color=RISK_TEXT,
        fontface="bold",
        hjust=0,
    )
    + geom_text(
        x=LTPD + 0.003,
        y=beta_risk + 0.04,
        label=f"β = {beta_risk:.3f} ({plan_label})",
        size=4.2,
        color=RISK_TEXT,
        fontface="bold",
        hjust=0,
    )
    # AQL and LTPD names beside their lines
    + geom_text(x=AQL - 0.0012, y=0.12, label="AQL", size=4.2, color=INK, fontface="bold", hjust=1)
    + geom_text(x=LTPD + 0.003, y=0.30, label="LTPD", size=4.2, color=INK, fontface="bold", hjust=0)
    + scale_color_manual(values=IMPRINT_PALETTE)
    + scale_x_continuous(limits=[0, x_max], expand=[0, 0], format=".2f")
    + scale_y_continuous(limits=[0, y_top], breaks=[0.0, 0.2, 0.4, 0.6, 0.8, 1.0], expand=[0, 0], format=".3g")
    + labs(title=title, subtitle=subtitle, x=FRACTION_DEFECTIVE, y=PROBABILITY_ACCEPTANCE, color=SAMPLE_PLAN)
    + theme(
        axis_title=element_text(size=14, color=INK),
        axis_text=element_text(size=12, color=INK_SOFT),
        plot_title=element_text(size=16, color=INK, face="bold"),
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
        legend_position=[0.82, 0.62],
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT, size=0.5),
        plot_margin=[30, 30, 30, 20],
    )
    + ggsize(800, 450)
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
