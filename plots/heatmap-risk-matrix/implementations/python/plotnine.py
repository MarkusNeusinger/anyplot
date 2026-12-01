"""anyplot.ai
heatmap-risk-matrix: Risk Assessment Matrix (Probability vs Impact)
Library: plotnine 0.15.7 | Python 3.13.14
Quality: pending | Updated: 2026-06-20
"""

import os
import sys


# Remove script's own directory from sys.path so 'plotnine' resolves to the library, not this file
_here = os.path.dirname(os.path.realpath(__file__))
sys.path = [p for p in sys.path if p and os.path.realpath(p) != _here]

import pandas as pd
from plotnine import (
    aes,
    annotate,
    element_blank,
    element_rect,
    element_text,
    geom_label,
    geom_text,
    geom_tile,
    ggplot,
    labs,
    scale_fill_gradient2,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Constants
LIKELIHOOD_LEVELS = ["Rare", "Unlikely", "Possible", "Likely", "Almost\nCertain"]  # rating 1 to 5
IMPACT_LEVELS = ["Negligible", "Minor", "Moderate", "Major", "Catastrophic"]  # rating 1 to 5
ZONES = [("Low", 4), ("Medium", 9), ("High", 16), ("Critical", 25)]  # zone name, highest score in it
RISK_RAMP = ("#009E73", "#BD8233", "#AE3030")  # Imprint green, ochre, red: low, mid, high score

# Columns: set these to your table's column names
RISK_NAME = "Risk"  # role: risk_name
LIKELIHOOD = "Likelihood"  # role: likelihood
IMPACT = "Impact"  # role: impact
SCORE = "Risk score"  # role: extra
ZONE = "Zone"  # role: extra
SCORE_X = "Score x"  # role: extra
SCORE_Y = "Score y"  # role: extra
LABEL_Y = "Label y"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("risks.csv")
df = pd.DataFrame(
    {
        RISK_NAME: [
            "Supply Delay",
            "Budget Overrun",
            "Key Staff Loss",
            "Scope Creep",
            "Vendor Failure",
            "Reg Change",
            "Data Breach",
            "Tech Debt",
            "Market Shift",
            "Integration Bug",
            "Power Outage",
            "Compliance Gap",
        ],
        LIKELIHOOD: [3, 4, 2, 5, 2, 3, 1, 4, 3, 4, 1, 3],
        IMPACT: [3, 4, 5, 3, 4, 2, 5, 2, 4, 3, 4, 4],
    }
)

# Plot: reads only df and the constants above
n_likelihood = len(LIKELIHOOD_LEVELS)
n_impact = len(IMPACT_LEVELS)
levels = [(li, imp) for li in range(1, n_likelihood + 1) for imp in range(1, n_impact + 1)]
grid_df = pd.DataFrame(levels, columns=[LIKELIHOOD, IMPACT])
grid_df[SCORE] = grid_df[LIKELIHOOD] * grid_df[IMPACT]
grid_df[ZONE] = grid_df[SCORE].map(lambda s: next(name for name, top in ZONES if s <= top))

# Critical-zone cells for emphasis overlay
critical_df = grid_df[grid_df[ZONE] == ZONES[-1][0]]

# Score number position: top-left corner of each cell
grid_df[SCORE_X] = grid_df[IMPACT] - 0.38
grid_df[SCORE_Y] = grid_df[LIKELIHOOD] + 0.35

# Risk labels sit at the cell center; items sharing a cell are stacked apart inside it
by_cell = df.groupby([LIKELIHOOD, IMPACT])[RISK_NAME]
shared = by_cell.transform("count") > 1
first_in_cell = by_cell.cumcount() == 0
offset = pd.Series(-0.05, index=df.index).mask(shared & first_in_cell, 0.18).mask(shared & ~first_in_cell, -0.18)
risks = df.copy()
risks[LABEL_Y] = df[LIKELIHOOD] + offset

# Zone legend text: each zone with the range of scores it holds
zone_ranges = grid_df.groupby(ZONE, sort=False)[SCORE].agg(["min", "max"])
zone_text = "Zones:  " + "  ·  ".join(
    f"{name} ({zone_ranges.loc[name, 'min']}–{zone_ranges.loc[name, 'max']})" for name, _ in ZONES
)

title = "heatmap-risk-matrix · python · plotnine · anyplot.ai"

plot = (
    ggplot()
    # Background heatmap tiles with Imprint-derived green→ochre→red gradient
    + geom_tile(data=grid_df, mapping=aes(x=IMPACT, y=LIKELIHOOD, fill=SCORE), color=INK_SOFT, size=0.8)
    + scale_fill_gradient2(
        low=RISK_RAMP[0],
        mid=RISK_RAMP[1],
        high=RISK_RAMP[2],
        midpoint=grid_df[SCORE].median(),
        limits=(grid_df[SCORE].min(), grid_df[SCORE].max()),
        name="Risk\nScore",
        breaks=[1, 5, 10, 15, 20, 25],
    )
    # Critical-zone emphasis: thicker matte-red border on highest-risk cells
    + geom_tile(data=critical_df, mapping=aes(x=IMPACT, y=LIKELIHOOD), fill="none", color=RISK_RAMP[2], size=1.8)
    # Risk score numbers in top-left corners (semi-transparent to stay secondary)
    + geom_text(
        data=grid_df,
        mapping=aes(x=SCORE_X, y=SCORE_Y, label=SCORE),
        color=INK,
        alpha=0.45,
        size=3.2,
        fontweight="bold",
        ha="left",
        va="top",
    )
    # Risk item labels — theme-adaptive fill and text
    + geom_label(
        data=risks,
        mapping=aes(x=IMPACT, y=LABEL_Y, label=RISK_NAME),
        color=INK,
        fill=ELEVATED_BG,
        size=3.8,
        alpha=0.92,
        label_padding=0.22,
        label_size=0.3,
        label_r=0.08,
    )
    # Zone annotation above the matrix
    + annotate(
        "text",
        x=(n_impact + 1) / 2,
        y=n_likelihood + 0.58,
        label=zone_text,
        size=4.2,
        color=INK_MUTED,
        fontstyle="italic",
    )
    + scale_x_continuous(breaks=range(1, n_impact + 1), labels=IMPACT_LEVELS, expand=(0, 0.55))
    + scale_y_continuous(breaks=range(1, n_likelihood + 1), labels=LIKELIHOOD_LEVELS, expand=(0, 0.65))
    + labs(x=f"{IMPACT} →", y=f"{LIKELIHOOD} →", title=title)
    + theme_minimal()
    + theme(
        figure_size=(6, 6),
        plot_title=element_text(size=12, ha="center", weight="bold", margin={"b": 8}, color=INK),
        axis_title_x=element_text(size=10, weight="bold", margin={"t": 8}, color=INK),
        axis_title_y=element_text(size=10, weight="bold", margin={"r": 8}, color=INK),
        axis_text_x=element_text(size=8, color=INK_SOFT),
        axis_text_y=element_text(size=8, color=INK_SOFT),
        legend_title=element_text(size=8, weight="bold", color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_key_height=40,
        panel_grid_major=element_blank(),
        panel_grid_minor=element_blank(),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_border=element_rect(color=INK_SOFT, fill=None),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in")
