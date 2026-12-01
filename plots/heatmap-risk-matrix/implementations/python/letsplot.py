"""anyplot.ai
heatmap-risk-matrix: Risk Assessment Matrix (Probability vs Impact)
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
SCORE_TEXT_DARK, SCORE_TEXT_LIGHT = "#1A1A17", "#FAF8F1"  # digit colors on light and on the red zone fills

# Imprint palette: all eight positions, one per category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
LIKELIHOOD_LEVELS = ["Rare", "Unlikely", "Possible", "Likely", "Almost\nCertain"]  # ratings 1..5
IMPACT_LEVELS = ["Negligible", "Minor", "Moderate", "Major", "Catastrophic"]  # ratings 1..5
# Risk zones (ISO 31000 style): name, highest score in the zone, legend label, Imprint semantic color
ZONES = [
    ("Low", 4, "Low (1–4)", "#009E73"),  # green: safe
    ("Medium", 9, "Medium (5–9)", "#DDCC77"),  # amber: caution
    ("High", 16, "High (10–16)", "#BD8233"),  # ochre: elevated
    ("Critical", 25, "Critical (20–25)", "#AE3030"),  # red: critical alert
]
JITTER_PATTERN = [(0, 0), (0.20, 0.17), (-0.20, 0.17), (0.20, -0.17)]  # slots for risks that share a cell

# Columns: set these to your table's column names
RISK_NAME = "Risk"  # role: risk_name
LIKELIHOOD = "Likelihood"  # role: likelihood
IMPACT = "Impact"  # role: impact
CATEGORY = "Category"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("risks.csv")
# Risk register, IT project management scenario
df = pd.DataFrame(
    {
        RISK_NAME: [
            "Server Outage",
            "Data Breach",
            "Budget Overrun",
            "Staff Loss",
            "Vendor Fail",
            "Scope Creep",
            "Reg. Change",
            "Tech Debt",
            "Integ. Bug",
            "Supply Delay",
            "Currency Risk",
            "PR Crisis",
            "Patent Issue",
            "Power Outage",
            "Cyber Attack",
        ],
        LIKELIHOOD: [4, 3, 4, 2, 2, 5, 3, 4, 3, 1, 3, 1, 1, 2, 5],
        IMPACT: [5, 5, 3, 4, 3, 2, 3, 2, 4, 3, 2, 5, 4, 1, 5],
        CATEGORY: [
            "Technical",
            "Technical",
            "Financial",
            "Operational",
            "Operational",
            "Operational",
            "Financial",
            "Technical",
            "Technical",
            "Operational",
            "Financial",
            "Operational",
            "Financial",
            "Technical",
            "Technical",
        ],
    }
)

# Plot
n_likelihood, n_impact = len(LIKELIHOOD_LEVELS), len(IMPACT_LEVELS)
SCORE, ZONE, SCORE_LABEL = "score", "zone", "score_label"
X_JITTER, Y_JITTER, LABEL_Y = "x_jitter", "y_jitter", "label_y"
CORNER_X, CORNER_Y = "corner_x", "corner_y"

zone_names = [z[0] for z in ZONES]


def zone_of(score):
    return next(name for name, upper, _, _ in ZONES if score <= upper)


# 5x5 background grid, one tile per likelihood x impact with its zone
grid = pd.DataFrame(
    [(li, im) for li in range(1, n_likelihood + 1) for im in range(1, n_impact + 1)], columns=[LIKELIHOOD, IMPACT]
)
grid[SCORE] = grid[LIKELIHOOD] * grid[IMPACT]
grid[ZONE] = pd.Categorical(grid[SCORE].map(zone_of), categories=zone_names, ordered=True)
grid[SCORE_LABEL] = grid[SCORE].astype(str)
grid[CORNER_X], grid[CORNER_Y] = grid[LIKELIHOOD] - 0.38, grid[IMPACT] + 0.40  # digits sit in the top-left corner

# Risk items: score and a per-cell jitter that keeps co-located risks inside their cell
risks = df.copy()
risks[SCORE] = risks[LIKELIHOOD] * risks[IMPACT]
slot = risks.groupby([LIKELIHOOD, IMPACT]).cumcount() % len(JITTER_PATTERN)
risks[X_JITTER] = risks[LIKELIHOOD] + slot.map(lambda s: JITTER_PATTERN[s][0])
risks[Y_JITTER] = risks[IMPACT] + slot.map(lambda s: JITTER_PATTERN[s][1])

# Per-impact-row alternating label nudge (sorted by likelihood) to reduce horizontal overlap:
# even rank within each impact row nudges below the point, odd rank above it
rank = risks.groupby(IMPACT)[LIKELIHOOD].rank(method="first").astype(int) - 1
nudge = np.where(rank % 2 == 0, -0.27, 0.27)
risks[LABEL_Y] = np.minimum(risks[Y_JITTER] + nudge, n_impact + 0.35)

# Rich tooltips for interactive HTML
risk_tooltips = (
    layer_tooltips()
    .line(f"@{RISK_NAME}")
    .line(f"{CATEGORY}: @{CATEGORY}")
    .line(f"Score: @{SCORE}  (likelihood × impact)")
)

zone_colors = {name: color for name, _, _, color in ZONES}
category_colors = dict(zip(risks[CATEGORY].unique(), IMPRINT_PALETTE))

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_grid=element_blank(),
    axis_title=element_text(color=INK, size=12, face="bold"),
    axis_text=element_text(color=INK_SOFT, size=10),
    axis_line=element_line(color=INK_SOFT, size=0.5),
    axis_ticks=element_blank(),
    plot_title=element_text(color=INK, size=16, face="bold"),
    plot_subtitle=element_text(color=INK_MUTED, size=10),
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    legend_text=element_text(color=INK_SOFT, size=10),
    legend_title=element_text(color=INK, size=11, face="bold"),
)

title = "heatmap-risk-matrix · python · letsplot · anyplot.ai"

plot = (
    ggplot()
    + geom_tile(aes(x=LIKELIHOOD, y=IMPACT, fill=ZONE), data=grid, color=PAGE_BG, size=1.5, tooltips="none")
    + geom_text(
        aes(x=CORNER_X, y=CORNER_Y, label=SCORE_LABEL),
        data=grid[grid[ZONE] != "Critical"],
        size=5,
        color=SCORE_TEXT_DARK,
        fontface="bold",
        tooltips="none",
    )
    + geom_text(
        aes(x=CORNER_X, y=CORNER_Y, label=SCORE_LABEL),
        data=grid[grid[ZONE] == "Critical"],
        size=5,
        color=SCORE_TEXT_LIGHT,
        fontface="bold",
        tooltips="none",
    )
    + geom_point(
        aes(x=X_JITTER, y=Y_JITTER, size=SCORE), data=risks, shape=21, fill=INK, color=INK, stroke=1, tooltips="none"
    )
    + geom_point(aes(x=X_JITTER, y=Y_JITTER, color=CATEGORY, size=SCORE), data=risks, stroke=0, tooltips=risk_tooltips)
    + geom_label(
        aes(x=X_JITTER, y=LABEL_Y, label=RISK_NAME),
        data=risks,
        size=6,
        fontface="bold",
        color=INK,
        fill=ELEVATED_BG,
        alpha=0.9,
        label_size=0,
        label_padding=0.25,
        tooltips="none",
    )
    + scale_size(range=[4, 12], name="Risk Score", guide="none")
    + scale_fill_manual(values=zone_colors, name="Risk Level", breaks=zone_names, labels=[z[2] for z in ZONES])
    + scale_color_manual(values=category_colors, name=CATEGORY)
    + scale_x_continuous(
        breaks=list(range(1, n_likelihood + 1)), labels=LIKELIHOOD_LEVELS, limits=[0.4, n_likelihood + 0.6]
    )
    + scale_y_continuous(breaks=list(range(1, n_impact + 1)), labels=IMPACT_LEVELS, limits=[0.4, n_impact + 0.6])
    + labs(
        x=LIKELIHOOD,
        y=IMPACT,
        title=title,
        subtitle="Marker size scales with risk score  |  Risk Score = Likelihood × Impact",
    )
    + anyplot_theme
    + ggsize(600, 600)
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
