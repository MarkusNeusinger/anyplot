""" anyplot.ai
line-win-probability: Win Probability Chart
Library: plotly 7.1.0 | Python 3.14.11
Quality: 89/100 | Updated: 2027-01-01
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
# Stoats (home) → Imprint brand green; Gannets (away) → Imprint blue.
HOME_COLOR = "#009E73"  # Imprint position 1 — Stoats green
AWAY_COLOR = "#4467A3"  # Imprint position 3 — Gannets blue
HOME_FILL = "rgba(0,158,115,0.22)"
AWAY_FILL = "rgba(68,103,163,0.22)"

# Constants
BASELINE = 50  # a win probability of 50 % separates the two teams' fills
HOME_TEAM = "Stoats"  # events whose label starts with this name belong to the home team
AWAY_TEAM = "Gannets"
HOME_FULL = "Glenhollow Stoats"
AWAY_FULL = "Brinewick Gannets"
# (x, y) text offset in px from each event's marker, cycled over the events: clear of the line, badges and each other
CALLOUT_SHIFT = [(75, -48), (0, 77), (0, 59), (0, -56), (-49, 6), (0, -56), (44, 64), (5, 42)]

# Columns: set these to your table's column names
PLAY = "Play number"  # role: game_time
WIN_PROB = "Win probability"  # role: win_probability
EVENT = "Event"  # role: event

# Data: replace this block with your own table, for example df = pd.read_csv("game.csv")
# Simulated NFL game, Stoats vs Gannets: the win probability follows the score and the share of the game left
np.random.seed(42)
play_count = 120
scoring = [  # (play, scoring team, kind, home score, away score)
    (10, HOME_TEAM, "TD", 7, 0),
    (25, AWAY_TEAM, "FG", 7, 3),
    (40, AWAY_TEAM, "TD", 7, 10),
    (55, HOME_TEAM, "FG", 10, 10),
    (67, AWAY_TEAM, "TD", 10, 17),
    (80, HOME_TEAM, "TD", 17, 17),
    (98, HOME_TEAM, "TD", 24, 17),
    (112, HOME_TEAM, "FG", 27, 17),
]
plays = np.arange(play_count)
home_score = np.zeros(play_count)
away_score = np.zeros(play_count)
for play, _, _, home, away in scoring:
    home_score[play:] = home
    away_score[play:] = away
share_left = np.maximum(1 - plays / (play_count - 1), 0.002)
logit = (home_score - away_score) / (8 * np.sqrt(share_left)) + np.random.normal(0, 0.06, play_count)
win_prob = 1 / (1 + np.exp(-logit))
labels = {play: f"{team} {kind} {home}-{away}" for play, team, kind, home, away in scoring}
df = pd.DataFrame({PLAY: plays, WIN_PROB: win_prob, EVENT: [labels.get(p) for p in plays]})

# Plot
plays = df[PLAY].to_numpy()
win_pct = df[WIN_PROB].to_numpy() * 100
ev = df[df[EVENT].notna()]
quarter_len = len(df) // 4
fig = go.Figure()

# Fill above the baseline (home team) and below it (away team); each crossing of the baseline between two
# plays becomes a point of its own, so the fill changes exactly where the line crosses 50 %
cross = np.where((win_pct[:-1] - BASELINE) * (win_pct[1:] - BASELINE) < 0)[0]
cross_x = plays[cross] + (BASELINE - win_pct[cross]) / (win_pct[cross + 1] - win_pct[cross])
fill_x = np.insert(plays.astype(float), cross + 1, cross_x)
fill_y = np.insert(win_pct, cross + 1, BASELINE)
for bound, fill in [(np.clip(fill_y, BASELINE, 100), HOME_FILL), (np.clip(fill_y, 0, BASELINE), AWAY_FILL)]:
    fig.add_trace(go.Scatter(x=fill_x, y=bound, mode="lines", line={"width": 0}, showlegend=False, hoverinfo="skip"))
    fig.add_trace(
        go.Scatter(
            x=fill_x,
            y=np.full(len(fill_x), BASELINE),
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
        line={"width": 2.5, "color": INK, "shape": "linear"},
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
    label_clean = label.rsplit(" ", 1)[0] + "<br>" + label.rsplit(" ", 1)[1]
    marker_color = HOME_COLOR if label.startswith(HOME_TEAM) else AWAY_COLOR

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

    shift_x, shift_y = CALLOUT_SHIFT[n % len(CALLOUT_SHIFT)]
    fig.add_annotation(
        x=play_idx,
        y=y_val,
        text=f"<b>{label_clean}</b>",
        showarrow=True,
        arrowhead=2,
        arrowwidth=1.5,
        arrowcolor=marker_color,
        ax=shift_x,
        ay=shift_y,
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
    text=f"<b>▲ {HOME_TEAM}</b>",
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
    text=f"<b>▼ {AWAY_TEAM}</b>",
    showarrow=False,
    font={"size": 12, "color": AWAY_COLOR},
    bgcolor=ELEVATED_BG,
    bordercolor=AWAY_COLOR,
    borderwidth=1,
    borderpad=6,
)

# Final score from the last scoring event, shown as the subtitle
score = re.findall(r"\d+", ev[EVENT].iloc[-1])[-2:] if len(ev) else []
final_score = f"Final Score: {HOME_FULL} {score[0]} – {AWAY_FULL} {score[-1]}" if score else ""

# Layout
fig.update_layout(
    autosize=False,
    width=800,
    height=450,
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
fig.write_image(f"plot-{THEME}.png", scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
