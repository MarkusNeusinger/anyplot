""" anyplot.ai
area-cumulative-flow: Cumulative Flow Diagram for Workflow Analytics
Library: plotly 7.1.0 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-04
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26, 26, 23, 0.10)" if THEME == "light" else "rgba(240, 239, 232, 0.10)"

# Imprint palette — first series is always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
FILL_ALPHA = 0.80

# Columns: set these to your table's column names
DATE = "Date"  # role: date
STAGE = "Stage"  # role: stage
COUNT = "Cumulative Items"  # role: count

# Data: Kanban board for a software team over 90 days; replace this block with your own table
np.random.seed(42)
n_days = 90
dates = pd.date_range("2024-01-15", periods=n_days, freq="D")
t = np.arange(n_days)

# Cumulative counts per stage (monotonically non-decreasing)
# Backlog: total items entered the system (~1.5 new items/day)
backlog = np.maximum.accumulate((20 + 1.5 * t + np.cumsum(np.random.normal(0, 0.8, n_days))).astype(int))

# Each downstream stage lags the prior stage and has a slightly lower count
backlog_s = pd.Series(backlog.astype(float))
analysis_noise = np.random.normal(0, 0.9, n_days)
analysis = np.minimum(
    np.maximum.accumulate((backlog_s.shift(3, fill_value=0) * 0.94 + analysis_noise).astype(int).values), backlog
)

dev_noise = np.random.normal(0, 0.8, n_days)
analysis_s = pd.Series(analysis.astype(float))
development = np.minimum(
    np.maximum.accumulate((analysis_s.shift(5, fill_value=0) * 0.91 + dev_noise).astype(int).values), analysis
)

test_noise = np.random.normal(0, 0.7, n_days)
dev_s = pd.Series(development.astype(float))
testing = np.minimum(
    np.maximum.accumulate((dev_s.shift(7, fill_value=0) * 0.88 + test_noise).astype(int).values), development
)

# QA/release capacity constrained mid-project (ramps down into days 35-64): completion
# rate drops, widening the Testing WIP band. A ramped, above-baseline catch-up burst
# (days 65-84) then drains the backlog and narrows the band again — the bottleneck
# dynamic a CFD exists to reveal.
done_rate = np.full(n_days, 0.85)
done_rate[30:35] = np.linspace(0.85, 0.55, 5)
done_rate[35:65] = 0.55
done_rate[65:75] = np.linspace(0.55, 0.95, 10)
done_rate[75:85] = 0.95
done_rate[85:90] = np.linspace(0.95, 0.85, 5)

done_noise = np.random.normal(0, 0.6, n_days)
test_s = pd.Series(testing.astype(float))
done = np.minimum(
    np.maximum.accumulate((test_s.shift(5, fill_value=0) * done_rate + done_noise).astype(int).values), testing
)

# Long table, stages in workflow order (earliest first), one row per stage and date
stage_counts = {"Backlog": backlog, "Analysis": analysis, "Development": development, "Testing": testing, "Done": done}
df = pd.DataFrame(
    {
        DATE: np.tile(dates, len(stage_counts)),
        STAGE: np.repeat(list(stage_counts), n_days),
        COUNT: np.concatenate(list(stage_counts.values())),
    }
)

# Plot
table = df.pivot_table(index=DATE, columns=STAGE, values=COUNT, sort=False)
dates = table.index
stages = list(table.columns)

# WIP per stage = difference between adjacent cumulative bounds (the last stage rises from zero)
wip = table - table.shift(-1, axis=1).fillna(0)
wip = wip.clip(lower=0)

fig = go.Figure()

# Stack from the latest stage (bottom) to the earliest (top)
for i, name in enumerate(reversed(stages)):
    fig.add_trace(
        go.Scatter(
            x=dates,
            y=wip[name],
            name=name,
            stackgroup="one",
            mode="none",
            fillcolor=IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)],
            opacity=FILL_ALPHA,
            hovertemplate=f"<b>{name}</b><br>%{{x|%b %d, %Y}}<br>WIP: %{{y:,.0f}} items<extra></extra>",
        )
    )

# Bi-weekly tick marks
tick_dates = pd.date_range(dates.min(), dates.max(), freq="14D")

fig.update_layout(
    autosize=False,
    title={
        "text": "area-cumulative-flow · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.02,
        "xanchor": "left",
        "y": 0.97,
        "yanchor": "top",
    },
    xaxis={
        "title": {"text": DATE, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "linecolor": INK_SOFT,
        "showgrid": False,
        "tickvals": tick_dates,
        "ticktext": [d.strftime("%b %d") for d in tick_dates],
        "tickangle": 0,
    },
    yaxis={
        "title": {"text": COUNT, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "gridcolor": GRID,
        "linecolor": INK_SOFT,
        "showgrid": True,
        "zeroline": False,
    },
    legend={
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "font": {"size": 10, "color": INK_SOFT},
        "traceorder": "reversed",
        "x": 0.02,
        "y": 0.88,
        "xanchor": "left",
        "yanchor": "top",
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    hovermode="x unified",
    margin={"l": 80, "r": 40, "t": 60, "b": 60},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
