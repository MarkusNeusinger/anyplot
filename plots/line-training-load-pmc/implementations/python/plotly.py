"""anyplot.ai
line-training-load-pmc: Training Load Performance Management Chart
Library: plotly 6.8.0 | Python 3.13.13
Quality: pending | Created: 2026-06-13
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

# Imprint palette, canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
FITNESS_GREEN = IMPRINT_PALETTE[0]  # CTL / fresh form (growth, fitness)
TSS_BLUE = IMPRINT_PALETTE[2]  # daily TSS (neutral raw input)
FATIGUE_RED = IMPRINT_PALETTE[4]  # ATL / fatigued form (stress)

# Constants
CTL_DAYS = 42  # chronic load time constant of the PMC
ATL_DAYS = 7  # acute load time constant of the PMC
TSS_AXIS_SHARE = 3.0  # daily TSS bars use the bottom third of the plot body
DAY_MS = 86400000

# Columns: set these to your table's column names
DATE = "Date"  # role: date
TSS = "Daily TSS"  # role: tss
CTL = "Fitness (CTL)"  # role: ctl
ATL = "Fatigue (ATL)"  # role: atl
TSB = "Form (TSB)"  # role: tsb

# Data: replace this block with your own table, for example df = pd.read_csv("training.csv")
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
ctl_alpha = 1 - np.exp(-1 / CTL_DAYS)
atl_alpha = 1 - np.exp(-1 / ATL_DAYS)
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

# Plot: reads only df and the constants above
form_fresh = df[TSB].clip(lower=0)
form_fatigued = df[TSB].clip(upper=0)

fig = go.Figure()

# Daily TSS: thin translucent bars on their own hidden axis (bottom third), raw input behind the lines
fig.add_trace(
    go.Bar(
        x=df[DATE],
        y=df[TSS],
        name=f"{TSS} (own scale)",
        width=0.7 * DAY_MS,
        marker={"color": "rgba(68,103,163,0.45)", "line": {"width": 0}},
        yaxis="y",
        hovertemplate="%{x|%b %d}: TSS %{y:.0f}<extra></extra>",
    )
)

# TSB fills on the form axis: fresh above zero, fatigued below zero, each keyed in the legend
fig.add_trace(
    go.Scatter(
        x=df[DATE],
        y=form_fresh,
        name=f"{TSB} > 0 (fresh)",
        fill="tozeroy",
        fillcolor="rgba(0,158,115,0.30)",
        line={"width": 0},
        mode="lines",
        yaxis="y3",
        hoverinfo="skip",
    )
)
fig.add_trace(
    go.Scatter(
        x=df[DATE],
        y=form_fatigued,
        name=f"{TSB} < 0 (fatigued)",
        fill="tozeroy",
        fillcolor="rgba(174,48,48,0.30)",
        line={"width": 0},
        mode="lines",
        yaxis="y3",
        hoverinfo="skip",
    )
)

# TSB = 0 reference line
fig.add_trace(
    go.Scatter(
        x=[df[DATE].min(), df[DATE].max()],
        y=[0, 0],
        mode="lines",
        line={"color": INK_SOFT, "width": 1.2, "dash": "dash"},
        showlegend=False,
        yaxis="y3",
        hoverinfo="skip",
    )
)

# ATL (dotted, so fatigue does not rely on hue alone) and CTL on the load axis
fig.add_trace(
    go.Scatter(
        x=df[DATE],
        y=df[ATL],
        name=ATL,
        line={"color": FATIGUE_RED, "width": 2.5, "dash": "dot"},
        mode="lines",
        yaxis="y2",
        hovertemplate="%{x|%b %d}: ATL %{y:.1f}<extra></extra>",
    )
)
fig.add_trace(
    go.Scatter(
        x=df[DATE],
        y=df[CTL],
        name=CTL,
        line={"color": FITNESS_GREEN, "width": 3.0},
        mode="lines",
        yaxis="y2",
        hovertemplate="%{x|%b %d}: CTL %{y:.1f}<extra></extra>",
    )
)

# TSB line on the form axis
fig.add_trace(
    go.Scatter(
        x=df[DATE],
        y=df[TSB],
        name=TSB,
        line={"color": INK_SOFT, "width": 2.0},
        mode="lines",
        yaxis="y3",
        hovertemplate="%{x|%b %d}: TSB %{y:.1f}<extra></extra>",
    )
)

# Style: title (long mandated string, font scaled to fit)
title = "Training Load PMC · line-training-load-pmc · python · plotly · anyplot.ai"
n = len(title)
title_fontsize = max(11, round(16 * 67 / n)) if n > 67 else 16

axis_line = {"showline": True, "linecolor": INK_SOFT, "mirror": False, "zeroline": False}
fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    title={
        "text": title,
        "font": {"size": title_fontsize, "color": INK},
        "x": 0.02,
        "xanchor": "left",
        "y": 0.97,
        "yanchor": "top",
    },
    margin={"l": 80, "r": 80, "t": 100, "b": 50},
    legend={
        "orientation": "h",
        "x": 0,
        "y": 1.01,
        "xanchor": "left",
        "yanchor": "bottom",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "font": {"color": INK_SOFT, "size": 10},
    },
    barmode="overlay",
    xaxis={
        "tickfont": {"color": INK_SOFT, "size": 10},
        "showgrid": False,
        "dtick": "M1",
        "tickformat": "%b '%y",
        **axis_line,
    },
    # TSS bars: hidden axis, range three times the largest TSS so the bars stay near the bottom
    yaxis={"visible": False, "range": [0, df[TSS].max() * TSS_AXIS_SHARE]},
    # Load axis (CTL, ATL), left
    yaxis2={
        "overlaying": "y",
        "side": "left",
        "title": {"text": f"Training load ({CTL} · {ATL})", "font": {"color": INK, "size": 12}},
        "tickfont": {"color": INK_SOFT, "size": 10},
        "gridcolor": GRID,
        "rangemode": "tozero",
        "tickmode": "auto",
        **axis_line,
    },
    # Form axis (TSB), right
    yaxis3={
        "overlaying": "y",
        "side": "right",
        "title": {"text": TSB, "font": {"color": INK, "size": 12}},
        "tickfont": {"color": INK_SOFT, "size": 10},
        "showgrid": False,
        "tickmode": "auto",
        **axis_line,
    },
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
