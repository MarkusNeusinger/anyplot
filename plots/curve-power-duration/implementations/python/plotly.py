"""anyplot.ai
curve-power-duration: Mean-Maximal Power Duration Curve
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
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette, first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
REFERENCES = {"5 s": 5, "1 min": 60, "5 min": 300, "20 min": 1200}  # reference durations the spec names, in seconds
TICK_TEXT = {1: "1s", 10: "10s", 60: "1min", 300: "5min", 1200: "20min", 3600: "1h", 18000: "5h"}

# Columns: set these to your table's column names
DURATION = "Duration"  # role: duration_s
POWER = "Power (W)"  # role: power_w
MODEL_POWER = "CP model power (W)"  # role: model_power_w

# Data: replace this block with your own table, for example df = pd.read_csv("power_curve.csv")
np.random.seed(42)
cp_true = 280  # critical power in watts (aerobic asymptote)
w_prime_true = 22000  # anaerobic work capacity in joules
p_1sec = 1100  # neuromuscular peak power at 1 s

# Log-spaced test durations: 1 s to 5 hours (50 points)
durations = np.logspace(0, np.log10(18000), 50)
model_power = cp_true + w_prime_true / durations  # CP model: P(t) = CP + W'/t

# Empirical curve bounded by neuromuscular capacity at short durations
empirical_raw = np.minimum(model_power, p_1sec * durations**-0.15) + np.random.normal(0, 8, len(durations))
# Monotonically non-increasing, kept above the CP floor
empirical_power = np.minimum.accumulate(np.maximum(empirical_raw, cp_true + 1))

df = pd.DataFrame({DURATION: durations, POWER: empirical_power, MODEL_POWER: model_power})

# Plot: reads only df and the constants above
# Critical power model P = CP + W'/t is linear in 1/t: the intercept is CP, the slope W'
known = df[[DURATION, MODEL_POWER]].dropna()
w_prime, cp = np.polyfit(1 / known[DURATION], known[MODEL_POWER], 1)
cp, w_prime = round(cp), round(w_prime)
t_min, t_max = df[DURATION].min(), df[DURATION].max()
model_t = np.logspace(np.log10(t_min), np.log10(t_max), 300)
model_display = cp + w_prime / model_t

# Title: shrink only when longer than the 67-char baseline
title = "curve-power-duration · python · plotly · anyplot.ai"
title_fontsize = round(16 * min(1.0, 67 / len(title)))

fig = go.Figure()

# Subtle aerobic zone fill: area between the empirical curve and the CP floor
fig.add_trace(
    go.Scatter(
        x=np.concatenate([df[DURATION], df[DURATION][::-1]]),
        y=np.concatenate([df[POWER], np.full(len(df), cp)]),
        fill="toself",
        fillcolor="rgba(0,158,115,0.12)",
        line={"width": 0},
        showlegend=False,
        hoverinfo="skip",
    )
)

# Empirical mean-maximal power curve (primary series, Imprint position 1)
fig.add_trace(
    go.Scatter(
        x=df[DURATION],
        y=df[POWER],
        mode="lines+markers",
        name="Mean-Maximal Power",
        line={"color": IMPRINT_PALETTE[0], "width": 3},
        marker={"size": 10, "color": IMPRINT_PALETTE[0], "opacity": 0.85, "line": {"color": PAGE_BG, "width": 1.5}},
    )
)

# CP model fit, dashed (Imprint position 2)
fig.add_trace(
    go.Scatter(
        x=model_t,
        y=model_display,
        mode="lines",
        name=f"CP Model  (CP = {cp} W, W′ = {w_prime / 1000:.0f} kJ)",
        line={"color": IMPRINT_PALETTE[1], "width": 2.5, "dash": "dash"},
    )
)

# CP asymptote horizontal dotted line with its label near the right end
fig.add_hline(y=cp, line={"color": INK_MUTED, "width": 1.5, "dash": "dot"})
fig.add_annotation(
    x=0.86,
    y=cp,
    xref="paper",
    yref="y",
    text=f"CP = {cp} W",
    showarrow=False,
    font={"size": 10, "color": INK_MUTED},
    bgcolor=ELEVATED_BG,
    borderpad=3,
    xanchor="left",
    yanchor="bottom",
    yshift=3,
)

# Reference durations: dotted vertical line plus a labeled box at the top (log axis: x in log10 units)
for label, dur in REFERENCES.items():
    ref_power = int(np.interp(dur, df[DURATION], df[POWER]))
    fig.add_vline(x=dur, line={"color": INK_MUTED, "width": 1.2, "dash": "dot"})
    fig.add_annotation(
        x=np.log10(dur),
        y=0.97,
        xref="x",
        yref="paper",
        text=f"<b>{label}</b><br>{ref_power} W",
        showarrow=False,
        font={"size": 11, "color": INK},
        bgcolor=ELEVATED_BG,
        bordercolor=INK_SOFT,
        borderwidth=1,
        borderpad=3,
        xanchor="center",
        yanchor="top",
    )

# Layout
fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    title={"text": title, "font": {"size": title_fontsize, "color": INK}, "x": 0.5, "xanchor": "center"},
    xaxis={
        "type": "log",
        "range": [np.log10(t_min), np.log10(t_max)],
        "title": {"text": DURATION, "font": {"size": 12, "color": INK}},
        "tickvals": list(TICK_TEXT),
        "ticktext": list(TICK_TEXT.values()),
        "tickfont": {"size": 10, "color": INK_SOFT},
        "tickangle": 0,
        "gridcolor": GRID,
        "showgrid": True,
        "showline": False,
        "zeroline": False,
    },
    yaxis={
        "range": [df[POWER].min() * 0.8, df[POWER].max() * 1.14],
        "title": {"text": POWER, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "gridcolor": GRID,
        "showgrid": True,
        "showline": False,
        "zeroline": False,
    },
    legend={
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "font": {"size": 10, "color": INK_SOFT},
        "x": 0.98,
        "xanchor": "right",
        "y": 0.50,
        "yanchor": "top",
    },
    margin={"l": 80, "r": 40, "t": 80, "b": 60},
)

# Save — landscape 3200 × 1800 (width=800, height=450, scale=4)
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
