"""anyplot.ai
heatmap-risk-matrix: Risk Assessment Matrix (Probability vs Impact)
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os
import sys


# Remove script's own directory from sys.path so 'plotnine' resolves to the library, not this file
_here = os.path.dirname(os.path.realpath(__file__))
sys.path = [p for p in sys.path if p and os.path.realpath(p) != _here]

import pandas as pd
from plotnine import (
    aes,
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

# Imprint palette: green and ochre anchor the risk ramp, matte red marks the critical zone (traffic-light semantics)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
RAMP_LOW, RAMP_MID, RAMP_HIGH = IMPRINT_PALETTE[0], IMPRINT_PALETTE[3], IMPRINT_PALETTE[4]

# Constants
LIKELIHOOD_TERMS = ["Rare", "Unlikely", "Possible", "Likely", "Almost\nCertain"]  # rating 1 to 5
IMPACT_TERMS = ["Negligible", "Minor", "Moderate", "Major", "Catastrophic"]  # rating 1 to 5
ZONE_UPPER_BOUNDS = {"Low": 4, "Medium": 9, "High": 16, "Critical": 25}  # highest score of each risk level

# Columns: set these to your table's column names
RISK = "Risk"  # role: risk_name
LIKELIHOOD = "Likelihood"  # role: likelihood
IMPACT = "Impact"  # role: impact

# Data: replace this block with your own table, for example df = pd.read_csv("risks.csv")
df = pd.DataFrame(
    {
        RISK: [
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

# Plot
SCORE, ZONE = "Risk score", "Zone"
SCORE_X, SCORE_Y = "score_x", "score_y"
LABEL_X, LABEL_Y = "label_x", "label_y"

# Background grid: every likelihood x impact combination with its score and zone
grid = pd.MultiIndex.from_product(
    [range(1, len(LIKELIHOOD_TERMS) + 1), range(1, len(IMPACT_TERMS) + 1)], names=[LIKELIHOOD, IMPACT]
).to_frame(index=False)
grid[SCORE] = grid[LIKELIHOOD] * grid[IMPACT]
grid[ZONE] = pd.cut(grid[SCORE], [0, *ZONE_UPPER_BOUNDS.values()], labels=list(ZONE_UPPER_BOUNDS))

# Critical-zone cells for the emphasis outline
critical = grid[grid[ZONE] == "Critical"]

# Score number position: top-left corner of each cell
grid[SCORE_X] = grid[IMPACT] - 0.38
grid[SCORE_Y] = grid[LIKELIHOOD] + 0.42

# Risk items sharing a cell sit slightly above and below its centre, never leaving it
cell = df.groupby([LIKELIHOOD, IMPACT])[RISK]
shared = cell.transform("count") > 1
slot = cell.cumcount()
offset = pd.Series(-0.05, index=df.index).mask(shared & (slot == 0), 0.16).mask(shared & (slot > 0), -0.16)
items = df.copy()
items[LABEL_X] = df[IMPACT].astype(float)
items[LABEL_Y] = df[LIKELIHOOD] + offset

# Zone legend line from the score range each risk level covers in the grid
zone_ranges = grid.groupby(ZONE, observed=True)[SCORE].agg(["min", "max"])
zone_line = "Zones:  " + "  ·  ".join(f"{z} ({r['min']}–{r['max']})" for z, r in zone_ranges.iterrows())

title = "heatmap-risk-matrix · python · plotnine · anyplot.ai"

plot = (
    ggplot()
    # Background heatmap tiles with an Imprint green→ochre→red gradient
    + geom_tile(data=grid, mapping=aes(x=IMPACT, y=LIKELIHOOD, fill=SCORE), color=INK_SOFT, size=0.8)
    + scale_fill_gradient2(
        low=RAMP_LOW,
        mid=RAMP_MID,
        high=RAMP_HIGH,
        midpoint=0.48 * grid[SCORE].max(),
        limits=(grid[SCORE].min(), grid[SCORE].max()),
        name="Risk Score",
        breaks=[grid[SCORE].min(), *range(5, grid[SCORE].max() + 1, 5)],
    )
    # Critical-zone emphasis: thicker matte-red border on the highest-risk cells
    + geom_tile(data=critical, mapping=aes(x=IMPACT, y=LIKELIHOOD), fill="none", color=RAMP_HIGH, size=1.8)
    # Risk score numbers in top-left corners (near-opaque so they read on every cell color)
    + geom_text(
        data=grid,
        mapping=aes(x=SCORE_X, y=SCORE_Y, label=SCORE),
        color=INK,
        alpha=0.9,
        size=7,
        fontweight="bold",
        ha="left",
        va="top",
    )
    # Risk item labels: theme-adaptive fill and text
    + geom_label(
        data=items,
        mapping=aes(x=LABEL_X, y=LABEL_Y, label=RISK),
        color=INK,
        fill=ELEVATED_BG,
        size=8,
        alpha=0.92,
        label_padding=0.08,
        label_size=0.3,
        label_r=0.08,
    )
    + scale_x_continuous(breaks=range(1, len(IMPACT_TERMS) + 1), labels=IMPACT_TERMS, expand=(0, 0.05))
    + scale_y_continuous(breaks=range(1, len(LIKELIHOOD_TERMS) + 1), labels=LIKELIHOOD_TERMS, expand=(0, 0.05))
    + labs(x=f"{IMPACT} →", y=f"{LIKELIHOOD} →", title=title, subtitle=zone_line)
    + theme_minimal()
    + theme(
        figure_size=(6, 6),
        plot_title=element_text(size=12, ha="center", weight="bold", margin={"b": 4}, color=INK),
        plot_subtitle=element_text(size=8, ha="center", style="italic", margin={"b": 8}, color=INK_MUTED),
        axis_title_x=element_text(size=10, weight="bold", margin={"t": 8}, color=INK),
        axis_title_y=element_text(size=10, weight="bold", margin={"r": 8}, color=INK),
        axis_text_x=element_text(size=8, color=INK_SOFT),
        axis_text_y=element_text(size=8, color=INK_SOFT),
        legend_title=element_text(size=8, weight="bold", color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_position="bottom",
        legend_key_width=120,
        legend_key_height=14,
        legend_direction="horizontal",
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
