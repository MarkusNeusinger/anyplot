"""anyplot.ai
area-cumulative-flow: Cumulative Flow Diagram for Workflow Analytics
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os
import sys


sys.path.pop(0)  # remove script dir so 'import altair' finds the installed package

import altair as alt
import numpy as np
import pandas as pd


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per stage in order (bottom stage first)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
DATE = "Date"  # role: date
STAGE = "Workflow stage"  # role: stage
ITEMS = "Cumulative items"  # role: count

# Data: replace this block with your own table, for example df = pd.read_csv("flow.csv")
# Rows are the items currently in each stage, one row per date and stage, bottom stage first.
np.random.seed(42)
n_days = 90
dates = pd.date_range("2024-01-02", periods=n_days, freq="D")

# Cumulative items that have reached each stage (monotonically non-decreasing)
# Workflow order: Backlog → Analysis → Development → Testing → Done
done = np.cumsum(np.random.poisson(0.75, n_days))

testing_cum = done + np.round(np.linspace(4, 8, n_days) + np.random.normal(0, 0.8, n_days))
testing_cum = np.maximum.accumulate(testing_cum.clip(0).astype(int))
testing_cum = np.maximum(testing_cum, done)

# Development is the bottleneck — band widens over time
dev_cum = testing_cum + np.round(np.linspace(8, 18, n_days) + np.random.normal(0, 1.2, n_days))
dev_cum = np.maximum.accumulate(dev_cum.clip(0).astype(int))
dev_cum = np.maximum(dev_cum, testing_cum)

analysis_cum = dev_cum + np.round(np.linspace(4, 7, n_days) + np.random.normal(0, 0.8, n_days))
analysis_cum = np.maximum.accumulate(analysis_cum.clip(0).astype(int))
analysis_cum = np.maximum(analysis_cum, dev_cum)

backlog_cum = analysis_cum + np.round(np.linspace(12, 16, n_days) + np.random.normal(0, 1.0, n_days))
backlog_cum = np.maximum.accumulate(backlog_cum.clip(0).astype(int))
backlog_cum = np.maximum(backlog_cum, analysis_cum)

wide = pd.DataFrame(
    {
        "Done": done,
        "Testing": testing_cum - done,
        "Development": dev_cum - testing_cum,
        "Analysis": analysis_cum - dev_cum,
        "Backlog": backlog_cum - analysis_cum,
    },
    index=pd.Index(dates, name=DATE),
)
df = wide.reset_index().melt(id_vars=DATE, var_name=STAGE, value_name=ITEMS)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
stages = list(df[STAGE].unique())  # bottom → top
stack_pos = {stage: i for i, stage in enumerate(stages)}
plot_df = df.assign(stack_order=df[STAGE].map(stack_pos))

chart = (
    alt.Chart(plot_df)
    .mark_area(interpolate="monotone")
    .encode(
        x=alt.X(
            DATE.translate(ESCAPE),
            type="temporal",
            title=DATE,
            axis=alt.Axis(format="%b %d", tickCount={"interval": "week", "step": 2}),
        ),
        y=alt.Y(ITEMS.translate(ESCAPE), type="quantitative", stack="zero", title=ITEMS),
        color=alt.Color(
            STAGE.translate(ESCAPE),
            type="nominal",
            title=STAGE,
            scale=alt.Scale(domain=stages[::-1], range=IMPRINT_PALETTE[: len(stages)][::-1]),
            legend=alt.Legend(orient="top-left"),
        ),
        order=alt.Order("stack_order", type="quantitative"),
    )
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        title=alt.Title("area-cumulative-flow · python · altair · anyplot.ai", fontSize=16),
        background=PAGE_BG,
    )
)

chart = (
    chart.configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.10,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=12,
        titleFontSize=14,
    )
    .configure_title(color=INK)
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        padding=8,
        labelColor=INK_SOFT,
        titleColor=INK,
        titleFontSize=12,
        labelFontSize=12,
    )
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")
