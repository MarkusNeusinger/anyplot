""" anyplot.ai
bar-stacked-grouped: Grouped Stacked Bar Chart (Clustered Stacked Bars)
Library: plotly 7.1.0 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-23
"""

import os

import pandas as pd
import plotly.graph_objects as go


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: all eight positions, one per component in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
CLUSTER_GAP = 0.9  # extra empty slots between clusters, in stack widths
BAR_WIDTH = 0.92  # stack width as a share of one slot, so stacks of a cluster nearly touch

# Columns: set these to your table's column names
YEAR = "Year"  # role: category
PLAN_STATUS = "Plan or actual"  # role: group
MODE = "Transport mode"  # role: component
FREIGHT = "Freight volume (million tonne-km)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("freight.csv")
modes = ["Road", "Rail", "Inland waterway", "Short-sea", "Air"]
volumes = {
    ("2022", "Plan"): [860, 300, 150, 0, 28],
    ("2022", "Actual"): [905, 262, 128, 0, 31],
    ("2023", "Plan"): [840, 330, 155, 40, 30],
    ("2023", "Actual"): [870, 318, 141, 22, 26],
    ("2024", "Plan"): [810, 365, 160, 75, 32],
    ("2024", "Actual"): [828, 371, 149, 68, 29],
    ("2025", "Plan"): [780, 400, 170, 110, 34],
    ("2025", "Actual"): [796, 412, 163, 118, 33],
}
df = pd.DataFrame(
    [
        {YEAR: year, PLAN_STATUS: status, MODE: mode, FREIGHT: value}
        for (year, status), values in volumes.items()
        for mode, value in zip(modes, values, strict=True)
    ]
)

# Plot: reads only df and the constants above
years = list(pd.unique(df[YEAR]))
statuses = list(pd.unique(df[PLAN_STATUS]))
components = list(pd.unique(df[MODE]))
slots_per_cluster = len(statuses) + CLUSTER_GAP
slot = {(year, status): i * slots_per_cluster + j for i, year in enumerate(years) for j, status in enumerate(statuses)}
x_pos = pd.Series([slot[key] for key in zip(df[YEAR], df[PLAN_STATUS], strict=True)], index=df.index)

fig = go.Figure()
for i, component in enumerate(components):
    rows = df[(df[MODE] == component) & (df[FREIGHT] > 0)]
    fig.add_trace(
        go.Bar(
            x=x_pos[rows.index],
            y=rows[FREIGHT],
            name=str(component),
            width=BAR_WIDTH,
            marker={"color": IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)], "line": {"color": PAGE_BG, "width": 1}},
            customdata=rows[[YEAR, PLAN_STATUS]].astype(str).to_numpy(),
            hovertemplate=(f"%{{customdata[0]}} · %{{customdata[1]}}<br>{component}: %{{y:,.0f}}<extra></extra>"),
        )
    )

# Stack totals: computed from the segments, drawn just above each stack
totals = df.groupby([YEAR, PLAN_STATUS], sort=False)[FREIGHT].sum(min_count=1).dropna().reset_index()
total_x = [slot[key] for key in zip(totals[YEAR], totals[PLAN_STATUS], strict=True)]
fig.add_trace(
    go.Scatter(
        x=total_x,
        y=totals[FREIGHT],
        mode="text",
        text=[f"{v:,.0f}" for v in totals[FREIGHT]],
        textposition="top center",
        textfont={"size": 10, "color": INK_SOFT},
        showlegend=False,
        hoverinfo="skip",
    )
)

# Second axis tier: one category label centred under each cluster
for i, year in enumerate(years):
    fig.add_annotation(
        x=i * slots_per_cluster + (len(statuses) - 1) / 2,
        y=0,
        xref="x",
        yref="paper",
        yshift=-24,
        yanchor="top",
        text=f"<b>{year}</b>",
        showarrow=False,
        font={"size": 13, "color": INK},
    )

# Style
title = "Freight Plan vs Actual by Mode · bar-stacked-grouped · python · plotly · anyplot.ai"
title_size = max(11, round(16 * min(1.0, 67 / len(title))))
top = df.groupby([YEAR, PLAN_STATUS], sort=False)[FREIGHT].sum(min_count=1).max()
fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    margin={"l": 80, "r": 40, "t": 60, "b": 80},
    barmode="stack",
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    title={"text": title, "font": {"size": title_size, "color": INK}, "x": 0.5, "xanchor": "center"},
    xaxis={
        "title": {"text": f"{PLAN_STATUS} by {YEAR}", "font": {"size": 12, "color": INK}, "standoff": 30},
        "tickmode": "array",
        "tickvals": list(slot.values()),
        "ticktext": [status for (_, status) in slot],
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": False,
        "showline": False,
        "ticks": "",
        "range": [-0.5 - CLUSTER_GAP / 2, max(slot.values()) + 0.5 + CLUSTER_GAP / 2],
    },
    yaxis={
        "title": {"text": FREIGHT, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "tickformat": ",",
        "gridcolor": GRID,
        "zeroline": True,
        "zerolinecolor": INK_SOFT,
        "zerolinewidth": 1.5,
        "showline": False,
        "range": [0, top * 1.08],
    },
    legend={
        "title": {"text": MODE, "font": {"size": 11, "color": INK}},
        "traceorder": "reversed",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "font": {"size": 10, "color": INK_SOFT},
        "x": 1.01,
        "xanchor": "left",
        "y": 0.5,
        "yanchor": "middle",
    },
    hoverlabel={"bgcolor": ELEVATED_BG, "font": {"color": INK}},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
