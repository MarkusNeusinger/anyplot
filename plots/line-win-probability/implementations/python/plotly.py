"""anyplot.ai
line-win-probability: Win Probability Chart
Library: plotly 6.8.0 | Python 3.13.14
Quality: pending | Updated: 2026-06-21
"""

import os
import re

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme-adaptive chrome (Imprint palette)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"
GRID_RULE = "rgba(26,26,23,0.30)" if THEME == "light" else "rgba(240,239,232,0.30)"

# Team colors — semantic exception: football teams carry strong real-world color identity.
# Eagles (PHI) → Imprint brand green; Cowboys (DAL) → Imprint blue.
HOME_COLOR = "#009E73"  # Imprint position 1 — Eagles green
AWAY_COLOR = "#4467A3"  # Imprint position 3 — Cowboys blue
HOME_FILL = "rgba(0,158,115,0.22)"
AWAY_FILL = "rgba(68,103,163,0.22)"

# Constants
BASELINE = 50  # a win probability of 50 % separates the two teams' fills
HOME_TEAM = "Eagles"  # events whose label starts with this name belong to the home team
AWAY_TEAM = "Cowboys"
CALLOUT_SHIFT_X = [95, 0, 0, 0, 55, -55, 45, 0]  # horizontal callout offsets in px, cycled over the events

# Columns: set these to your table's column names
PLAY = "Play number"  # role: game_time
WIN_PROB = "Win probability"  # role: win_probability
EVENT = "Event"  # role: event

# Data: replace this block with your own table, for example df = pd.read_csv("game.csv")
# Simulated NFL game, Eagles vs Cowboys: win probability after each play, scoring events labelled
np.random.seed(42)
play_count = 120
events = {
    10: (0.15, "Eagles TD\n7-0"),
    25: (-0.10, "Cowboys FG\n7-3"),
    40: (0.16, "Eagles TD\n14-3"),
    55: (-0.18, "Cowboys TD\n14-10"),
    68: (0.12, "Eagles FG\n17-10"),
    80: (-0.22, "Cowboys TD\n17-17"),
    98: (0.20, "Eagles TD\n24-17"),
    112: (0.10, "Eagles FG\n27-17"),
}
win_prob = np.zeros(play_count)
win_prob[0] = 0.50
for i in range(1, play_count):
    drift = events[i][0] if i in events else np.random.normal(0, 0.012)
    win_prob[i] = np.clip(win_prob[i - 1] + drift, 0.03, 0.97)
win_prob[-3:] = [0.92, 0.96, 1.0]
df = pd.DataFrame(
    {
        PLAY: np.arange(play_count),
        WIN_PROB: win_prob,
        EVENT: [events[i][1] if i in events else None for i in range(play_count)],
    }
)

# Plot
plays = df[PLAY].to_numpy()
win_pct = df[WIN_PROB].to_numpy() * 100
ev = df[df[EVENT].notna()]
quarter_len = len(df) // 4
fig = go.Figure()

# Fill above the baseline (home team) and below it (away team)
for bound, fill in [(np.clip(win_pct, BASELINE, 100), HOME_FILL), (np.clip(win_pct, 0, BASELINE), AWAY_FILL)]:
    fig.add_trace(go.Scatter(x=plays, y=bound, mode="lines", line={"width": 0}, showlegend=False, hoverinfo="skip"))
    fig.add_trace(
        go.Scatter(
            x=plays,
            y=np.full(len(df), BASELINE),
            mode="lines",
            line={"width": 0},
            fill="tonexty",
            fillcolor=fill,
            showlegend=False,
            hoverinfo="skip",
        )
    )

# Main win probability line
fig.add_trace(
    go.Scatter(
        x=plays,
        y=win_pct,
        mode="lines",
        line={"width": 2.5, "color": INK, "shape": "spline", "smoothing": 0.8},
        name=WIN_PROB,
        hovertemplate="Play %{x}<br>Win Prob: %{y:.1f}%<extra></extra>",
    )
)

# Baseline reference line
fig.add_hline(y=BASELINE, line_dash="dash", line_color=INK_SOFT, line_width=1.5, opacity=0.6)

# Quarter dividers and labels (paper-anchored labels sit just above the plot)
for q in range(4):
    if q > 0:
        fig.add_vline(x=q * quarter_len, line_dash="dot", line_color=GRID_RULE, line_width=1.5)
    fig.add_annotation(
        x=q * quarter_len,
        y=1,
        yref="paper",
        text=f"<b>Q{q + 1}</b>",
        showarrow=False,
        font={"size": 10, "color": INK_MUTED},
        yshift=14,
    )

# Scoring event markers and callouts
for n, (play_idx, label, y_val) in enumerate(zip(ev[PLAY], ev[EVENT], win_pct[ev.index], strict=True)):
    label_clean = label.replace("\n", "<br>")
    marker_color = HOME_COLOR if label.startswith(HOME_TEAM) else AWAY_COLOR
    near_end = play_idx > plays.min() + 0.9 * (plays.max() - plays.min())

    fig.add_trace(
        go.Scatter(
            x=[play_idx],
            y=[y_val],
            mode="markers",
            marker={"size": 10, "color": marker_color, "line": {"color": PAGE_BG, "width": 2}},
            showlegend=False,
            hovertemplate=f"{label_clean}<br>Play {play_idx}<br>Win Prob: {y_val:.1f}%<extra></extra>",
        )
    )

    # Callout above a home-team swing and below an away-team one; near the right edge it drops under the line
    # so it stays inside the plot area
    above = marker_color == HOME_COLOR and not near_end
    fig.add_annotation(
        x=play_idx,
        y=y_val,
        text=f"<b>{label_clean}</b>",
        showarrow=True,
        arrowhead=2,
        arrowwidth=1.5,
        arrowcolor=marker_color,
        ax=0 if near_end else CALLOUT_SHIFT_X[n % len(CALLOUT_SHIFT_X)],
        ay=-55 if above else 55,
        font={"size": 10, "color": marker_color},
        bgcolor=ELEVATED_BG,
        bordercolor=marker_color,
        borderwidth=1.5,
        borderpad=5,
    )

# Team badges
fig.add_annotation(
    x=0.01,
    y=0.97,
    xref="paper",
    yref="paper",
    text=f"<b>▲ PHI {HOME_TEAM}</b>",
    showarrow=False,
    font={"size": 12, "color": HOME_COLOR},
    bgcolor=ELEVATED_BG,
    bordercolor=HOME_COLOR,
    borderwidth=1,
    borderpad=6,
)
fig.add_annotation(
    x=0.01,
    y=0.04,
    xref="paper",
    yref="paper",
    text=f"<b>▼ DAL {AWAY_TEAM}</b>",
    showarrow=False,
    font={"size": 12, "color": AWAY_COLOR},
    bgcolor=ELEVATED_BG,
    bordercolor=AWAY_COLOR,
    borderwidth=1,
    borderpad=6,
)

# Final score from the last scoring event, shown as the subtitle
score = re.findall(r"\d+", ev[EVENT].iloc[-1])[-2:] if len(ev) else []
final_score = f"Final Score: {HOME_TEAM} {score[0]} – {AWAY_TEAM} {score[-1]}" if score else ""

# Layout
fig.update_layout(
    autosize=False,
    title={
        "text": "line-win-probability · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
        "y": 0.97,
        "subtitle": {"text": final_score, "font": {"size": 12, "color": INK_SOFT}},
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    xaxis={
        "title": {"text": PLAY, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showline": True,
        "linewidth": 1,
        "linecolor": INK_SOFT,
        "showgrid": False,
        "zeroline": False,
        "range": [plays.min() - 2, plays.max() + 3],
    },
    yaxis={
        "title": {"text": f"{WIN_PROB} (%)", "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "tickvals": [0, 25, 50, 75, 100],
        "ticktext": ["0%", "25%", "50%", "75%", "100%"],
        "range": [0, 100],
        "showline": True,
        "linewidth": 1,
        "linecolor": INK_SOFT,
        "showgrid": True,
        "zeroline": False,
        "gridwidth": 1,
        "gridcolor": GRID,
    },
    showlegend=False,
    margin={"l": 80, "r": 40, "t": 100, "b": 70},
    hovermode="x unified",
)

fig.update_xaxes(showspikes=True, spikecolor=INK_SOFT, spikethickness=1, spikedash="dot")

# Save — landscape 3200×1800 (width=800, height=450, scale=4)
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
