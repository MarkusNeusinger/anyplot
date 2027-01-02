""" anyplot.ai
slope-basic: Basic Slope Chart (Slopegraph)
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 82/100 | Updated: 2027-01-02
"""

import os

import pandas as pd
from plotnine import (
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_line,
    geom_point,
    geom_text,
    ggplot,
    labs,
    scale_color_manual,
    scale_x_continuous,
    theme,
    theme_minimal,
)


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Increase -> Imprint position 1 (also the semantic "gain" green);
# Decrease -> Imprint position 5 (the semantic "loss" red).
COLOR_INCREASE = "#009E73"
COLOR_DECREASE = "#AE3030"

ENTITY = "Country"  # role: entity
VALUE_START = "2014"  # role: value_start
VALUE_END = "2024"  # role: value_end

# Data: national coal share of electricity generation (%), 2014 vs 2024
# (published figures, Ember yearly electricity data).
# Replace this block with your own table, for example df = pd.read_csv("shares.csv")
df = pd.DataFrame(
    {
        ENTITY: [
            "Germany",
            "United Kingdom",
            "Poland",
            "South Africa",
            "United States",
            "Australia",
            "India",
            "China",
            "Vietnam",
            "Turkey",
        ],
        VALUE_START: [44, 30, 82, 90, 39, 63, 75, 73, 25, 30],
        VALUE_END: [22, 1, 54, 84, 15, 45, 74, 58, 49, 36],
    }
)


# Plot
def spread(values, gap):
    """Return label heights at least `gap` apart, kept as close to `values` as possible."""
    order = sorted(range(len(values)), key=lambda i: values[i])
    pos = [float(values[i]) for i in order]
    for _ in range(200):
        moved = False
        for a in range(len(pos) - 1):
            short = gap - (pos[a + 1] - pos[a])
            if short > 1e-9:
                pos[a] -= short / 2
                pos[a + 1] += short / 2
                moved = True
        if not moved:
            break
    out = [0.0] * len(values)
    for rank, i in enumerate(order):
        out[i] = pos[rank]
    return out


label_gap = (df[[VALUE_START, VALUE_END]].max().max() - df[[VALUE_START, VALUE_END]].min().min()) * 0.05
n = len(df)
change = ["Increase" if end >= start else "Decrease" for start, end in zip(df[VALUE_START], df[VALUE_END], strict=True)]
df_long = pd.DataFrame(
    {
        "entity": list(df[ENTITY]) * 2,
        "x": [1] * n + [2] * n,
        "value": list(df[VALUE_START]) + list(df[VALUE_END]),
        "change": change * 2,
    }
)
df_labels_left = pd.DataFrame(
    {
        "entity": df[ENTITY],
        "x": [1] * n,
        "value": spread(list(df[VALUE_START]), label_gap),
        "change": change,
        "label": [f"{e} ({v})" for e, v in zip(df[ENTITY], df[VALUE_START], strict=True)],
    }
)
df_labels_right = pd.DataFrame(
    {
        "entity": df[ENTITY],
        "x": [2] * n,
        "value": spread(list(df[VALUE_END]), label_gap),
        "change": change,
        "label": [f"{e} ({v})" for e, v in zip(df[ENTITY], df[VALUE_END], strict=True)],
    }
)

plot = (
    ggplot(df_long, aes(x="x", y="value", group="entity", color="change"))
    + geom_line(size=1.4, alpha=0.85)
    + geom_point(size=3.2)
    # Left labels: entity name + starting value
    + geom_text(aes(label="label"), data=df_labels_left, ha="right", nudge_x=-0.04, size=8, color=INK)
    # Right labels: entity name + ending value
    + geom_text(aes(label="label"), data=df_labels_right, ha="left", nudge_x=0.04, size=8, color=INK)
    + scale_color_manual(values={"Increase": COLOR_INCREASE, "Decrease": COLOR_DECREASE})
    + scale_x_continuous(breaks=[1, 2], labels=[VALUE_START, VALUE_END], limits=(0.4, 2.6))
    + labs(
        x="",
        y="Coal Share of Electricity Generation (%)",
        title="National Coal Power Share · slope-basic · python · plotnine · anyplot.ai",
        color="Change",
        caption="Source: Ember, yearly electricity data (CC BY 4.0)",
    )
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        text=element_text(size=7, color=INK_SOFT),
        plot_title=element_text(size=11, color=INK),
        plot_caption=element_text(size=8, color=INK_SOFT),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        axis_text_x=element_text(size=8, color=INK_SOFT),
        axis_text_y=element_blank(),
        axis_ticks=element_blank(),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_title=element_text(size=9, color=INK),
        legend_position="right",
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_box_spacing=0.015,
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_border=element_blank(),
        panel_grid_major_x=element_blank(),
        panel_grid_minor_x=element_blank(),
        panel_grid_major_y=element_line(color=INK, size=0.3, alpha=0.15),
        panel_grid_minor_y=element_blank(),
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
