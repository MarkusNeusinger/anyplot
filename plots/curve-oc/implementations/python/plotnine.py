"""anyplot.ai
curve-oc: Operating Characteristic (OC) Curve
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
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
    geom_line,
    geom_point,
    geom_ribbon,
    geom_vline,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_color_manual,
    scale_linetype_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)
from scipy.stats import binom


# Theme tokens — Imprint palette
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
LINETYPES = ["solid", "dashed", "dashdot"]
ZONE_ALPHA = 0.09 if THEME == "light" else 0.15

# Constants
AQL = 0.01  # acceptable quality level: the producer's risk is read here
LTPD = 0.08  # lot tolerance percent defective: the consumer's risk is read here

# Columns: set these to your table's column names
FRACTION = "Fraction Defective (p)"  # role: fraction_defective
ACCEPT = "Probability of Acceptance P(a)"  # role: probability_acceptance
PLAN = "Sampling Plan"  # role: sample_plan

# Data: replace this block with your own table, for example df = pd.read_csv("oc_curves.csv")
grid = np.union1d(np.linspace(0, 0.15, 200), [AQL, LTPD])
plans = [(75, 2), (120, 1), (200, 2)]  # (sample size n, acceptance number c)
df = pd.concat(
    [pd.DataFrame({FRACTION: grid, ACCEPT: binom.cdf(c, n, grid), PLAN: f"n={n}, c={c}"}) for n, c in plans],
    ignore_index=True,
)

# Plot: reads only df and the constants above
plan_order = df[PLAN].unique().tolist()
df[PLAN] = pd.Categorical(df[PLAN], categories=plan_order, ordered=True)
x_max = df[FRACTION].max()
colors = dict(zip(plan_order, IMPRINT_PALETTE, strict=False))
linetypes = {plan: LINETYPES[i % len(LINETYPES)] for i, plan in enumerate(plan_order)}

# Discrimination envelope between the first (most lenient) and last (strictest) plan
ENV_LOW, ENV_HIGH = "Envelope low", "Envelope high"
curves = df.pivot_table(index=FRACTION, columns=PLAN, values=ACCEPT, observed=True)
envelope = pd.DataFrame(
    {FRACTION: curves.index, ENV_LOW: curves[plan_order[-1]].to_numpy(), ENV_HIGH: curves[plan_order[0]].to_numpy()}
)

# Risks of the reference plan (the first one), read off its curve at AQL and LTPD
ref = df[df[PLAN] == plan_order[0]].sort_values(FRACTION)
accept_at = np.interp([AQL, LTPD], ref[FRACTION], ref[ACCEPT])
risk_points = pd.DataFrame({FRACTION: [AQL, LTPD], ACCEPT: accept_at})
alpha_risk = 1 - accept_at[0]
beta_risk = accept_at[1]

plot = (
    ggplot(df, aes(x=FRACTION, y=ACCEPT, color=PLAN, linetype=PLAN))
    # Shaded quality zones
    + annotate("rect", xmin=0, xmax=AQL, ymin=0, ymax=1.05, fill=IMPRINT_PALETTE[0], alpha=ZONE_ALPHA)
    + annotate("rect", xmin=LTPD, xmax=x_max, ymin=0, ymax=1.05, fill=IMPRINT_PALETTE[4], alpha=ZONE_ALPHA)
    # Discrimination envelope ribbon — shows range of plan discrimination power
    + geom_ribbon(
        aes(x=FRACTION, ymin=ENV_LOW, ymax=ENV_HIGH), data=envelope, inherit_aes=False, fill=INK_MUTED, alpha=0.06
    )
    # AQL / LTPD reference lines
    + geom_vline(xintercept=AQL, linetype="dashed", color=INK_SOFT, size=0.5, alpha=0.8)
    + geom_vline(xintercept=LTPD, linetype="dashed", color=INK_SOFT, size=0.5, alpha=0.8)
    # OC curves
    + geom_line(size=1.0, alpha=0.9)
    # Producer's and consumer's risk markers on the reference plan
    + geom_point(
        aes(x=FRACTION, y=ACCEPT),
        data=risk_points,
        inherit_aes=False,
        size=3,
        color=IMPRINT_PALETTE[0],
        fill=PAGE_BG,
        stroke=1,
        shape="o",
    )
    # AQL / LTPD axis labels
    + annotate("text", x=AQL + 0.002, y=0.05, label="AQL", size=8, color=INK_MUTED, fontstyle="italic", ha="left")
    + annotate("text", x=LTPD + 0.002, y=0.30, label="LTPD", size=8, color=INK_MUTED, fontstyle="italic", ha="left")
    # Risk annotations
    + annotate(
        "text",
        x=AQL + 0.004,
        y=1.03,
        label=f"α = {alpha_risk:.2f}",
        size=8,
        color=IMPRINT_PALETTE[0],
        fontweight="bold",
        ha="left",
    )
    + annotate(
        "text",
        x=LTPD + 0.004,
        y=beta_risk + 0.07,
        label=f"β = {beta_risk:.2f}",
        size=8,
        color=IMPRINT_PALETTE[0],
        fontweight="bold",
        ha="left",
    )
    + scale_color_manual(values=colors, limits=plan_order)
    + scale_linetype_manual(values=linetypes, limits=plan_order)
    + scale_x_continuous(
        breaks=np.arange(0, x_max * 1.001, x_max / 7.5), labels=lambda lst: [f"{v:.0%}" for v in lst], limits=(0, x_max)
    )
    + scale_y_continuous(breaks=np.arange(0, 1.1, 0.2), limits=(0, 1.05))
    + labs(title="curve-oc · python · plotnine · anyplot.ai")
    + guides(color=guide_legend(override_aes={"alpha": 1}))
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        text=element_text(size=7, color=INK_SOFT),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        plot_title=element_text(size=12, color=INK),
        legend_title=element_text(size=8, color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_position=(0.78, 0.78),
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        panel_grid_major_y=element_line(color=INK, size=0.3, alpha=0.15),
        axis_line=element_line(color=INK_SOFT, size=0.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
