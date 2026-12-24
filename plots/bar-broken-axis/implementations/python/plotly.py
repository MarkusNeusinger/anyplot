""" anyplot.ai
bar-broken-axis: Broken-Axis Bar Chart for Values with an Extreme Outlier
Library: plotly 7.1.0 | Python 3.14.11
Quality: 89/100 | Created: 2026-12-24
"""

import math
import os
import textwrap

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"
BRAND = "#009E73"  # Imprint palette position 1 — a single-series plot uses it alone

# Constants
GAP = 0.06  # share of the plot height left empty between the two parts of the axis
NICE_STEPS = (1, 2, 2.5, 5, 10)


def nice_step(raw):
    """Smallest 1-2-2.5-5 step times a power of ten that is at least raw."""
    power = 10 ** math.floor(math.log10(raw))
    return next(s * power for s in NICE_STEPS if s * power >= raw)


def fmt(value):
    """Whole numbers without decimals, others with one."""
    return f"{value:,.0f}" if float(value).is_integer() else f"{value:,.1f}"


# Columns: set these to your table's column names
COATING = "Coating"  # role: category
MASS_LOSS = "Mass loss (mg per 1000 cycles)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("abrasion.csv")
df = pd.DataFrame(
    {
        COATING: [
            "Diamond-like carbon",
            "Thermal-spray WC-Co",
            "Hard chrome",
            "Plasma nitrided steel",
            "Electroless nickel",
            "Hard anodized aluminium",
            "Powder epoxy",
            "PTFE dry-film lubricant",
        ],
        MASS_LOSS: [3, 7, 12, 16, 21, 28, 37, 645],
    }
)

# Plot: reads only df and the constants above
values = df[MASS_LOSS].to_numpy(dtype=float)
ordered = np.sort(values[~np.isnan(values)])
widest = int(np.argmax(np.diff(ordered)))
below_gap, above_gap = ordered[widest], ordered[widest + 1]

# One tick step for both parts; limits rounded to whole ticks clearly inside the skipped range
step = nice_step(below_gap / 5)
lower_top = math.ceil(below_gap * 1.15 / step) * step
upper_bottom = math.floor((above_gap - 0.5 * lower_top) / step) * step
upper_top = math.ceil((ordered[-1] + 0.3 * lower_top) / step) * step
lower_top = max(lower_top, math.ceil((upper_top - upper_bottom) / step) * step)

# Same length per unit on both parts: split the plot height by their unit spans
lower_share = (1 - GAP) * lower_top / (lower_top + upper_top - upper_bottom)
lower_domain = [0, lower_share]
upper_domain = [lower_share + GAP, 1]

positions = np.arange(len(df))
names = ["<br>".join(textwrap.wrap(str(name), 14)) for name in df[COATING]]
is_cut = values >= upper_bottom
bar_width = 0.62

fig = go.Figure()
for axis in ("y", "y2"):
    fig.add_trace(
        go.Bar(
            x=positions,
            y=values,
            width=bar_width,
            marker=dict(color=BRAND, line=dict(color=PAGE_BG, width=1)),
            yaxis=axis,
            hovertemplate="%{customdata}: %{y:,.4~g}<extra></extra>",
            customdata=df[COATING],
            showlegend=False,
        )
    )

# Value labels: on the lower part for whole bars, above the upper piece for cut bars
labels = [fmt(v) if not np.isnan(v) else "" for v in values]
for axis, rows in (("y", ~is_cut), ("y2", is_cut)):
    fig.add_trace(
        go.Scatter(
            x=positions[rows],
            y=values[rows],
            text=np.array(labels)[rows],
            mode="text",
            textposition="top center",
            textfont=dict(size=11, color=INK),
            yaxis=axis,
            hoverinfo="skip",
            showlegend=False,
            cliponaxis=False,
        )
    )

# Break marks: two parallel slashes on the axis line and on every cut bar, one at each cut end
for cut_end in (lower_domain[1], upper_domain[0]):
    fig.add_shape(
        type="line",
        xref="paper",
        yref="paper",
        xsizemode="pixel",
        ysizemode="pixel",
        xanchor=0,
        yanchor=cut_end,
        x0=-7,
        x1=7,
        y0=-5,
        y1=5,
        line=dict(color=INK, width=2),
    )
    for pos in positions[is_cut]:
        fig.add_shape(
            type="line",
            xref="x",
            yref="paper",
            ysizemode="pixel",
            yanchor=cut_end,
            x0=pos - bar_width / 2 - 0.06,
            x1=pos + bar_width / 2 + 0.06,
            y0=-5,
            y1=5,
            line=dict(color=INK, width=2),
        )

# Style
title = "Coating Wear in an Abrasion Test · bar-broken-axis · python · plotly · anyplot.ai"
title_size = max(11, round(16 * min(1, 67 / len(title))))
axis_style = dict(
    tickfont=dict(size=10, color=INK_SOFT),
    gridcolor=GRID,
    showline=True,
    linecolor=INK_SOFT,
    linewidth=1.5,
    ticks="",
    ticklabelstandoff=10,
    dtick=step,
    zeroline=False,
)
fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    margin=dict(l=90, r=30, t=72, b=62),
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font=dict(color=INK),
    title=dict(
        text=title,
        font=dict(size=title_size, color=INK),
        x=0.5,
        xanchor="center",
        subtitle=dict(
            text=f"Value axis skips {fmt(lower_top)} to {fmt(upper_bottom)}; cut bars are drawn shorter than their value",
            font=dict(size=11, color=INK_MUTED),
        ),
    ),
    xaxis=dict(
        tickmode="array",
        tickvals=positions,
        ticktext=names,
        tickfont=dict(size=10, color=INK_SOFT),
        showline=True,
        linecolor=INK_SOFT,
        linewidth=1.5,
        showgrid=False,
        ticks="",
        range=[-0.6, len(df) - 0.4],
    ),
    yaxis=dict(domain=lower_domain, range=[0, lower_top], tick0=0, **axis_style),
    yaxis2=dict(domain=upper_domain, range=[upper_bottom, upper_top], tick0=upper_bottom, anchor="x", **axis_style),
    bargap=0.3,
    annotations=[
        dict(
            text=MASS_LOSS,
            textangle=-90,
            xref="paper",
            yref="paper",
            x=0,
            y=0.5,
            xanchor="right",
            yanchor="middle",
            xshift=-44,
            showarrow=False,
            font=dict(size=12, color=INK),
        )
    ],
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
