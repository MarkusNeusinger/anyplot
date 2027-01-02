""" anyplot.ai
bar-tornado-sensitivity: Tornado Diagram for Sensitivity Analysis
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 88/100 | Updated: 2027-01-02
"""

import os

import pandas as pd
from plotnine import (
    aes,
    annotate,
    coord_flip,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_col,
    geom_hline,
    geom_text,
    ggplot,
    labs,
    scale_alpha_identity,
    scale_fill_manual,
    scale_x_discrete,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — semantic exception applies:
# High Scenario (positive/gain) → brand green; Low Scenario (negative/loss) → matte red
CLR_HIGH = "#009E73"  # Imprint position 1 — brand green, gain
CLR_LOW = "#AE3030"  # Imprint semantic anchor — matte red, loss

# Constants
LOW_NAME = "Low Scenario"
HIGH_NAME = "High Scenario"
TOP_N = 3  # the most influential parameters drawn at full opacity
MUTED_ALPHA = 0.55  # opacity of the remaining parameters

# Columns: set these to your table's column names
PARAMETER = "Parameter"  # role: parameter
LOW_VALUE = "Low-scenario NPV ($M)"  # role: low_value
HIGH_VALUE = "High-scenario NPV ($M)"  # role: high_value
BASE_VALUE = "Base-case NPV ($M)"  # role: base_value

# Columns derived below the Data block
SCENARIO = "Scenario"
DEVIATION = "Deviation from base case ($M)"
RESULT_LABEL = "Result label"
BAR_ALPHA = "Bar opacity"

# Data: replace this block with your own table, for example df = pd.read_csv("sensitivity.csv")
df = pd.DataFrame(
    {
        PARAMETER: [
            "Discount Rate",
            "Revenue Growth",
            "Material Cost",
            "Labor Cost",
            "Tax Rate",
            "Inflation Rate",
            "Market Share",
            "Capex",
            "Operating Margin",
            "Terminal Value",
        ],
        # A low discount rate, material cost, labor cost, tax rate or capex raises the NPV, so those low cases lie right
        LOW_VALUE: [148.0, 98.0, 140.0, 137.0, 134.0, 110.0, 112.0, 127.0, 115.0, 116.0],
        HIGH_VALUE: [95.0, 145.0, 102.0, 105.0, 108.0, 131.0, 129.0, 113.0, 126.0, 124.5],
        BASE_VALUE: [120.0] * 10,
    }
)

# Plot: reads only df and the constants above
base_npv = df[BASE_VALUE].iloc[0]
total_range = (df[HIGH_VALUE] - df[LOW_VALUE]).abs()

# Sort by total range: ascending so the widest bar sits at the top after coord_flip
sort_order = df.assign(_range=total_range).sort_values("_range", kind="stable")[PARAMETER].tolist()
top_range = total_range.max()
top3 = set(sort_order[-TOP_N:])

# One row per bar end: deviation from the base case, its result label and the emphasis opacity
bar_ends = []
for scenario, column in ((LOW_NAME, LOW_VALUE), (HIGH_NAME, HIGH_VALUE)):
    ends = pd.DataFrame(
        {
            PARAMETER: df[PARAMETER],
            SCENARIO: scenario,
            DEVIATION: df[column] - df[BASE_VALUE],
            RESULT_LABEL: df[column].map(lambda v: f"${v:g}M"),
        }
    )
    bar_ends.append(ends)
bars = pd.concat(bar_ends, ignore_index=True)
bars[PARAMETER] = pd.Categorical(bars[PARAMETER], categories=sort_order, ordered=True)
bars[BAR_ALPHA] = bars[PARAMETER].map(lambda p: 1.0 if p in top3 else MUTED_ALPHA).astype(float)

# End labels sit outward of their bar, whichever side of the base case the bar falls on
bars_left = bars[bars[DEVIATION] < 0]
bars_right = bars[bars[DEVIATION] >= 0]

# Title — scale fontsize if title exceeds 67-char baseline
title = "bar-tornado-sensitivity · python · plotnine · anyplot.ai"
title_fontsize = max(round(12 * 67 / len(title)) if len(title) > 67 else 12, 8)

plot = (
    ggplot(bars, aes(x=PARAMETER, y=DEVIATION, fill=SCENARIO))
    + geom_col(aes(alpha=BAR_ALPHA), position="identity", width=0.7)
    + geom_hline(yintercept=0, linetype="dashed", color=INK_SOFT, size=0.8)
    + geom_text(aes(label=RESULT_LABEL, y=DEVIATION), data=bars_left, ha="right", nudge_y=-1.2, size=8, color=INK_MUTED)
    + geom_text(aes(label=RESULT_LABEL, y=DEVIATION), data=bars_right, ha="left", nudge_y=1.2, size=8, color=INK_MUTED)
    + annotate(
        "text",
        x=len(sort_order) + 0.8,
        y=bars[DEVIATION].min() * 0.5,
        label=f"Primary driver: ${top_range:.0f}M NPV range",
        size=8,
        color=INK_MUTED,
        ha="right",
        va="center",
    )
    + coord_flip()
    + scale_x_discrete(expand=(0, 0.6, 0, 1.1))
    + scale_fill_manual(values={LOW_NAME: CLR_LOW, HIGH_NAME: CLR_HIGH})
    + scale_alpha_identity(guide=None)
    + scale_y_continuous(labels=lambda vals: [f"${base_npv + v:.0f}M" for v in vals], expand=(0.15, 0.15))
    + labs(
        x="", y="Net Present Value ($M)", title=title, fill="", caption=f"Dashed line: base case NPV ${base_npv:.0f}M"
    )
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        text=element_text(size=7, color=INK_SOFT),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        axis_text_y=element_text(size=8, weight="bold", color=INK),
        plot_title=element_text(size=title_fontsize, weight="bold", color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_position="top",
        legend_background=element_rect(fill=ELEVATED_BG, color=ELEVATED_BG),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        panel_grid_major_x=element_line(color=INK, size=0.3, alpha=0.15),
        panel_grid_major_y=element_blank(),
        panel_grid_minor=element_blank(),
        axis_line_x=element_line(size=0.5, color=INK_SOFT),
        plot_caption=element_text(size=6, color=INK_MUTED, ha="right"),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
