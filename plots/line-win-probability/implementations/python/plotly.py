"""anyplot.ai
line-win-probability: Win Probability Chart
Library: plotly 6.8.0 | Python 3.13.14
Quality: pending | Updated: 2026-06-21
"""

import os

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

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Team colors — semantic exception: football teams carry strong real-world color identity.
# Eagles (PHI) → Imprint brand green; Cowboys (DAL) → Imprint blue.
HOME_COLOR = IMPRINT_PALETTE[0]  # Imprint position 1 — Eagles green
AWAY_COLOR = IMPRINT_PALETTE[2]  # Imprint position 3 — Cowboys blue
HOME_FILL = "rgba(0,158,115,0.22)"
AWAY_FILL = "rgba(68,103,163,0.22)"

# Constants
BASELINE = 50  # an even game: the win probability line is read against it
PERIODS = 4  # quarters in the game

# Columns: set these to your table's column names
PLAY = "Play number"  # role: game_time
WIN_PROB = "Win probability (%)"  # role: win_probability
TEAM = "Scoring team"  # role: extra
EVENT = "Scoring event"  # role: event
SCORE = "Score (home-away)"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("game.csv")
# Simulated NFL game: Eagles (home) vs Cowboys (away)
np.random.seed(42)
play_count = 120

# Key scoring events: play index -> (probability shift, team, event, score after the play)
scoring = {
    10: (0.15, "Eagles", "TD", "7-0"),
    25: (-0.10, "Cowboys", "FG", "7-3"),
    40: (0.16, "Eagles", "TD", "14-3"),
    55: (-0.18, "Cowboys", "TD", "14-10"),
    68: (0.12, "Eagles", "FG", "17-10"),
    80: (-0.22, "Cowboys", "TD", "17-17"),
    98: (0.20, "Eagles", "TD", "24-17"),
    112: (0.10, "Eagles", "FG", "27-17"),
}

win_prob = np.zeros(play_count)
win_prob[0] = 0.50
for i in range(1, play_count):
    drift = scoring[i][0] if i in scoring else np.random.normal(0, 0.012)
    win_prob[i] = np.clip(win_prob[i - 1] + drift, 0.03, 0.97)
win_prob[-3:] = [0.92, 0.96, 1.0]

df = pd.DataFrame(
    {
        PLAY: np.arange(play_count),
        WIN_PROB: win_prob * 100,
        TEAM: [scoring[i][1] if i in scoring else None for i in range(play_count)],
        EVENT: [scoring[i][2] if i in scoring else None for i in range(play_count)],
        SCORE: [scoring[i][3] if i in scoring else None for i in range(play_count)],
    }
)

# Plot
plays = df[PLAY].to_numpy()
win_pct = df[WIN_PROB].to_numpy()
n_plays = len(df)
events = df[df[EVENT].notna()]

# The home team is the one whose scoring plays raise the win probability
rising = events[TEAM][df[WIN_PROB].diff()[events.index] > 0]
home_team = next(iter(rising.tolist() + events[TEAM].tolist()), "Home")
away_team = next(iter(events[TEAM][events[TEAM] != home_team].tolist()), "Away")
final_score = (str(events[SCORE].iloc[-1]).split("-") + ["", ""])[:2] if len(events) else ["", ""]

fig = go.Figure()

# Fill above the baseline — home team
win_above = np.fmax(win_pct, BASELINE)
fig.add_trace(go.Scatter(x=plays, y=win_above, mode="lines", line={"width": 0}, showlegend=False, hoverinfo="skip"))
fig.add_trace(
    go.Scatter(
        x=plays,
        y=np.full(n_plays, BASELINE),
        mode="lines",
        line={"width": 0},
        fill="tonexty",
        fillcolor=HOME_FILL,
        showlegend=False,
        hoverinfo="skip",
    )
)

# Fill below the baseline — away team
win_below = np.fmin(win_pct, BASELINE)
fig.add_trace(go.Scatter(x=plays, y=win_below, mode="lines", line={"width": 0}, showlegend=False, hoverinfo="skip"))
fig.add_trace(
    go.Scatter(
        x=plays,
        y=np.full(n_plays, BASELINE),
        mode="lines",
        line={"width": 0},
        fill="tonexty",
        fillcolor=AWAY_FILL,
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
        name="Win Probability",
        hovertemplate=f"{PLAY} %{{x}}<br>{WIN_PROB}: %{{y:.1f}}<extra></extra>",
    )
)

# Baseline reference line
fig.add_hline(y=BASELINE, line_dash="dash", line_color=INK_SOFT, line_width=1.5, opacity=0.6)

# Period dividers and labels: the game split into equal periods
for k in range(PERIODS):
    q_play = plays.min() + k * n_plays / PERIODS
    if k > 0:
        fig.add_vline(x=q_play, line_dash="dot", line_color=GRID_RULE, line_width=1.5)
    fig.add_annotation(
        x=q_play,
        y=1,
        yref="paper",
        text=f"<b>Q{k + 1}</b>",
        showarrow=False,
        font={"size": 10, "color": INK_MUTED},
        yshift=14,
    )

# Scoring event markers and annotations
prev_side, prev_progress = 0, -1.0
for _, row in events.iterrows():
    play_idx = row[PLAY]
    label_clean = f"{row[TEAM]} {row[EVENT]}<br>{row[SCORE]}"
    marker_color = HOME_COLOR if row[TEAM] == home_team else AWAY_COLOR
    y_val = row[WIN_PROB]

    fig.add_trace(
        go.Scatter(
            x=[play_idx],
            y=[y_val],
            mode="markers",
            marker={"size": 10, "color": marker_color, "line": {"color": PAGE_BG, "width": 2}},
            showlegend=False,
            hovertemplate=f"{label_clean}<br>{PLAY} {play_idx}<br>{WIN_PROB}: {y_val:.1f}<extra></extra>",
        )
    )

    # Callouts point away from the baseline; steer them off the corner legends and the right edge
    progress = (play_idx - plays.min()) / (plays.max() - plays.min())
    side = -1 if y_val > BASELINE else 1
    if side == prev_side and progress - prev_progress < 0.15:
        side = -side  # a close neighbour on the same side: flip to the other side of the line
    prev_side, prev_progress = side, progress
    ay_offset = 55 * side
    ax_offset = 60 if progress < 0.15 else (-55 if progress > 0.9 else 0)

    fig.add_annotation(
        x=play_idx,
        y=y_val,
        text=f"<b>{label_clean}</b>",
        showarrow=True,
        arrowhead=2,
        arrowwidth=1.5,
        arrowcolor=marker_color,
        ax=ax_offset,
        ay=ay_offset,
        font={"size": 10, "color": marker_color},
        bgcolor=ELEVATED_BG,
        bordercolor=marker_color,
        borderwidth=1.5,
        borderpad=5,
    )

# Team legend
fig.add_annotation(
    x=0.01,
    y=0.97,
    xref="paper",
    yref="paper",
    text=f"<b>▲ {home_team}</b>",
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
    text=f"<b>▼ {away_team}</b>",
    showarrow=False,
    font={"size": 12, "color": AWAY_COLOR},
    bgcolor=ELEVATED_BG,
    bordercolor=AWAY_COLOR,
    borderwidth=1,
    borderpad=6,
)

# Final score — upper right corner inside the plot
fig.add_annotation(
    x=0.99,
    y=0.97,
    xref="paper",
    yref="paper",
    xanchor="right",
    yanchor="top",
    text=f"Final Score: {home_team} {final_score[0]} – {away_team} {final_score[1]}",
    showarrow=False,
    font={"size": 12, "color": INK_SOFT},
    bgcolor=ELEVATED_BG,
    borderpad=5,
)

# Layout
fig.update_layout(
    autosize=False,
    title={
        "text": "line-win-probability · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
        "y": 0.97,
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    xaxis={
        "title": {"text": PLAY, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showline": True,
        "zeroline": False,
        "linewidth": 1,
        "linecolor": INK_SOFT,
        "showgrid": False,
        "range": [plays.min() - 2, plays.max() + 2],
    },
    yaxis={
        "title": {"text": WIN_PROB, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "tickvals": [0, 25, 50, 75, 100],
        "ticktext": ["0%", "25%", "50%", "75%", "100%"],
        "range": [0, 100],
        "showline": True,
        "zeroline": False,
        "linewidth": 1,
        "linecolor": INK_SOFT,
        "showgrid": True,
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
