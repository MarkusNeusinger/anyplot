"""anyplot.ai
line-training-load-pmc: Training Load Performance Management Chart
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-05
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
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette (semantic roles for training metrics): fitness green, fatigue red, TSS blue
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
FITNESS_GREEN = IMPRINT_PALETTE[0]  # CTL / positive form
TSS_BLUE = IMPRINT_PALETTE[2]  # daily TSS input
FATIGUE_RED = IMPRINT_PALETTE[4]  # ATL / negative form

# Columns: set these to your table's column names
DATE = "Date"  # role: date
TSS = "Daily TSS"  # role: tss
CTL = "Fitness (CTL)"  # role: ctl
ATL = "Fatigue (ATL)"  # role: atl
TSB = "Form (TSB)"  # role: tsb

# Data: replace this block with your own table, for example df = pd.read_csv("training.csv", parse_dates=[DATE])
np.random.seed(42)
n_days = 180
tss = np.zeros(n_days)
for i in range(n_days):
    day_of_week = i % 7
    week_phase = (i // 7) % 4  # 0,1 = base build; 2 = peak build; 3 = recovery
    if day_of_week == 6:  # Sunday rest
        tss[i] = 0.0
    elif i >= 160:  # Taper for peak event at day 180
        tss[i] = np.random.uniform(20, 60) * max(0.3, 1 - (i - 160) / 25)
    elif week_phase == 3:  # Recovery week
        tss[i] = np.random.uniform(25, 60)
    elif week_phase == 2:  # Peak build week
        tss[i] = np.random.uniform(90, 155)
    else:  # Base build
        tss[i] = np.random.uniform(55, 115)

# Standard PMC formulas: EWMA with 42-day (CTL) and 7-day (ATL) time constants
ctl_alpha = 1 - np.exp(-1 / 42)
atl_alpha = 1 - np.exp(-1 / 7)
ctl = np.zeros(n_days)
atl = np.zeros(n_days)
tsb = np.zeros(n_days)
ctl[0] = tss[0] * 0.5
atl[0] = tss[0] * 0.7
for i in range(1, n_days):
    tsb[i] = ctl[i - 1] - atl[i - 1]  # Form = yesterday's fitness - yesterday's fatigue
    ctl[i] = ctl[i - 1] + (tss[i] - ctl[i - 1]) * ctl_alpha
    atl[i] = atl[i - 1] + (tss[i] - atl[i - 1]) * atl_alpha

df = pd.DataFrame({DATE: pd.date_range("2025-01-01", periods=n_days, freq="D"), TSS: tss, CTL: ctl, ATL: atl, TSB: tsb})

# Plot: Form (TSB) sits on the lower layer (y, right axis), load series on the overlay (y2, left axis)
# so that the TSB fills never tint the CTL / ATL lines.
day_ms = df[DATE].diff().median().total_seconds() * 1000
form_pos = df[TSB].clip(lower=0)
form_neg = df[TSB].clip(upper=0)

fig = go.Figure()

# TSB fills: fresh (positive) and fatigued (negative) relative to zero
fig.add_trace(
    go.Scatter(
        x=df[DATE],
        y=form_pos,
        name="Form > 0 (fresh)",
        legendrank=5,
        fill="tozeroy",
        fillcolor="rgba(0,158,115,0.32)",
        line={"width": 0},
        mode="lines",
        hoverinfo="skip",
        yaxis="y",
    )
)
fig.add_trace(
    go.Scatter(
        x=df[DATE],
        y=form_neg,
        name="Form < 0 (fatigued)",
        legendrank=6,
        fill="tozeroy",
        fillcolor="rgba(174,48,48,0.32)",
        line={"width": 0},
        mode="lines",
        hoverinfo="skip",
        yaxis="y",
    )
)

# TSB = 0 reference line
fig.add_trace(
    go.Scatter(
        x=[df[DATE].min(), df[DATE].max()],
        y=[0, 0],
        mode="lines",
        line={"color": INK_SOFT, "width": 1.0, "dash": "dot"},
        showlegend=False,
        hoverinfo="skip",
        yaxis="y",
    )
)

# TSB line
fig.add_trace(
    go.Scatter(
        x=df[DATE],
        y=df[TSB],
        name=TSB,
        legendrank=4,
        line={"color": INK_SOFT, "width": 2.0},
        mode="lines",
        hovertemplate="%{x|%b %d}: TSB %{y:.1f}<extra></extra>",
        yaxis="y",
    )
)

# Daily TSS: thin, translucent bars (the rgba color keeps the legend swatch identical to the bars)
fig.add_trace(
    go.Bar(
        x=df[DATE],
        y=df[TSS],
        name=TSS,
        legendrank=1,
        width=day_ms * 0.55,
        marker={"color": "rgba(68,103,163,0.40)", "line": {"width": 0}},
        hovertemplate="%{x|%b %d}: TSS %{y:.0f}<extra></extra>",
        yaxis="y2",
    )
)

# ATL: dotted so it does not rely on hue alone
fig.add_trace(
    go.Scatter(
        x=df[DATE],
        y=df[ATL],
        name=ATL,
        legendrank=3,
        line={"color": FATIGUE_RED, "width": 2.5, "dash": "dot"},
        mode="lines",
        hovertemplate="%{x|%b %d}: ATL %{y:.1f}<extra></extra>",
        yaxis="y3",
    )
)

# CTL: smooth, drawn last so it sits on top
fig.add_trace(
    go.Scatter(
        x=df[DATE],
        y=df[CTL],
        name=CTL,
        legendrank=2,
        line={"color": FITNESS_GREEN, "width": 3.0},
        mode="lines",
        hovertemplate="%{x|%b %d}: CTL %{y:.1f}<extra></extra>",
        yaxis="y3",
    )
)

# Style
title = "Training Load PMC · line-training-load-pmc · python · plotly · anyplot.ai"
n = len(title)
title_fontsize = max(11, round(16 * 67 / n)) if n > 67 else 16

fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    title={"text": title, "font": {"size": title_fontsize, "color": INK}, "x": 0.02, "xanchor": "left"},
    margin={"l": 80, "r": 80, "t": 60, "b": 85},
    legend={
        "orientation": "h",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "font": {"color": INK_SOFT, "size": 11},
        "x": 0.5,
        "y": -0.09,
        "xanchor": "center",
        "yanchor": "top",
    },
    barmode="overlay",
    xaxis={
        "tickfont": {"color": INK_SOFT, "size": 11},
        "showline": True,
        "linecolor": INK_SOFT,
        "showgrid": False,
        "dtick": "M1",
        "tickformat": "%b '%y",
    },
    yaxis={
        "title": {"text": TSB, "font": {"color": INK, "size": 12}},
        "tickfont": {"color": INK_SOFT, "size": 11},
        "side": "right",
        "showgrid": False,
        "zeroline": False,
        "showline": True,
        "linecolor": INK_SOFT,
    },
    yaxis3={
        "title": {"text": "Training load (TSS · CTL · ATL)", "font": {"color": INK, "size": 12}},
        "tickfont": {"color": INK_SOFT, "size": 11},
        "overlaying": "y",
        "side": "left",
        "gridcolor": GRID,
        "showline": True,
        "linecolor": INK_SOFT,
        "zeroline": False,
        "range": [0, df[[TSS, CTL, ATL]].to_numpy().max() * 1.05],
        "tickmode": "linear",
        "tick0": 0,
        "dtick": 20,
    },
    # Hidden axis for the TSS bars: scales them into the lower third so they stay raw input near the bottom
    yaxis2={"overlaying": "y", "side": "left", "visible": False, "range": [0, df[TSS].max() * 3]},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
