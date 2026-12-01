""" anyplot.ai
line-win-probability: Win Probability Chart
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 82/100 | Updated: 2026-12-01
"""

import os
import sys


# Prevent this file from shadowing the plotnine library
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    annotate,
    coord_cartesian,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_hline,
    geom_line,
    geom_point,
    geom_rect,
    geom_ribbon,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_alpha_identity,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
ANYPLOT_AMBER = "#DDCC77"

# Imprint palette: home team takes position 1, the away team the semantic red (position 5)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
MIDLINE = 0.5  # even odds: the reference line and the fill baseline
PERIOD_LABELS = ["Kickoff", "Q2", "Halftime", "Q4", "Final"]  # period markers, evenly spaced over the game
FIELD_GOAL, TOUCHDOWN = 3, 7  # points a scoring event is worth
SURGE_SHARE = 0.75  # the decisive-moment search starts at this share of the game
SURGE_HALF_WIDTH = 6  # plays on either side of the decisive event

# Columns: set these to your table's column names
PLAY = "Game Progression"  # role: game_time
WIN_PROB = "Home Win Probability"  # role: win_probability
EVENT = "Scoring event"  # role: event
HOME_TEAM = "Home team"  # role: extra
AWAY_TEAM = "Away team"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("plays.csv")
np.random.seed(42)

n_plays = 130
scoring_plays = {
    12: ("FG Home", 0.10),
    28: ("TD Away", -0.18),
    42: ("TD Home", 0.22),
    55: ("FG Away", -0.08),
    68: ("TD Home", 0.15),
    82: ("TD Away", -0.20),
    95: ("FG Home", 0.12),
    110: ("TD Home", 0.16),
    122: ("FG Away", -0.05),
}

win_prob = np.zeros(n_plays)
win_prob[0] = 0.50
for i in range(1, n_plays):
    drift = np.random.normal(0, 0.012)
    shift = scoring_plays[i][1] if i in scoring_plays else 0.0
    win_prob[i] = win_prob[i - 1] + shift + drift
win_prob = np.clip(win_prob, 0.04, 0.96)

# The game ends with the home side pulling away to a 78 % finish
for i in range(n_plays - 8, n_plays):
    t = (i - (n_plays - 8)) / 7.0
    win_prob[i] = win_prob[n_plays - 9] * (1 - t) + 0.78 * t

df = pd.DataFrame(
    {
        PLAY: np.arange(n_plays),
        WIN_PROB: win_prob,
        EVENT: [scoring_plays[i][0] if i in scoring_plays else None for i in range(n_plays)],
        HOME_TEAM: "Eagles",
        AWAY_TEAM: "Cowboys",
    }
)

# Plot: reads only df and the constants above
plays = df[PLAY].to_numpy(dtype=float)
probs = df[WIN_PROB].to_numpy(dtype=float)
home_team, away_team = df[HOME_TEAM].iloc[0], df[AWAY_TEAM].iloc[0]
home_label, away_label = f"{home_team} (Home)", f"{away_team} (Away)"

# Fill baseline: add the exact crossing points so the fill changes colour where the line crosses
side = probs - MIDLINE
cross = np.where(side[:-1] * side[1:] < 0)[0]
cross_x = plays[cross] + (plays[cross + 1] - plays[cross]) * (-side[cross]) / (side[cross + 1] - side[cross])
ribbon_x = np.sort(np.concatenate([plays, cross_x]))
ribbon_y = np.interp(ribbon_x, plays, probs)
df_ribbon = pd.concat(
    [
        pd.DataFrame({"x": ribbon_x, "lo": MIDLINE, "hi": np.maximum(ribbon_y, MIDLINE), "team": home_label}),
        pd.DataFrame({"x": ribbon_x, "lo": np.minimum(ribbon_y, MIDLINE), "hi": MIDLINE, "team": away_label}),
    ],
    ignore_index=True,
)

# Scoring events and the points they add up to
event_df = df[df[EVENT].notna()].rename(columns={EVENT: "label"}).reset_index(drop=True)
points = np.where(event_df["label"].str.startswith("FG"), FIELD_GOAL, TOUCHDOWN)
is_home = event_df["label"].str.endswith("Home").to_numpy()
home_score, away_score = int(points[is_home].sum()), int(points[~is_home].sum())

# Annotation positioning: alternate offset direction for closely-spaced events
y_offsets = []
for k, (play, prob) in enumerate(zip(event_df[PLAY], event_df[WIN_PROB], strict=True)):
    base = 0.12 if prob > MIDLINE else -0.12
    if k > 0 and play - event_df[PLAY].iloc[k - 1] < 22:
        prev_y = y_offsets[-1]
        if (prev_y > event_df[WIN_PROB].iloc[k - 1]) == (base > 0):
            base = -base
    y_offsets.append(float(np.clip(prob + base, 0.07, 0.93)))
event_df["label_y"] = y_offsets

# Decisive moment: the largest late-game swing in the home side's favour
swing = event_df[WIN_PROB] - df[WIN_PROB].shift(1).reindex(event_df[PLAY]).to_numpy()
late = (event_df[PLAY] >= plays.min() + SURGE_SHARE * (plays.max() - plays.min())) & (swing > 0)
highlight_df = pd.DataFrame(columns=["xmin", "xmax", "ymin", "ymax", "alpha"], dtype=float)
if late.any():
    centre = event_df.loc[swing[late].idxmax(), PLAY]
    highlight_df.loc[0] = [centre - SURGE_HALF_WIDTH, centre + SURGE_HALF_WIDTH, MIDLINE, probs.max(), 0.12]

# Period boundaries: evenly spaced markers over the game
quarter_breaks = np.linspace(plays.min(), plays.max(), len(PERIOD_LABELS))
quarter_df = pd.DataFrame({"x": quarter_breaks[1:-1], "lo": 0.0, "hi": 1.0})
x_pad = 0.03 * (plays.max() - plays.min())

title = "line-win-probability · python · plotnine · anyplot.ai"
title_fontsize = round(12 * (67 / len(title))) if len(title) > 67 else 12

plot = (
    ggplot()
    # Decisive moment highlight zone (golden background)
    + geom_rect(
        aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax", alpha="alpha"),
        data=highlight_df,
        fill=ANYPLOT_AMBER,
        inherit_aes=False,
    )
    + scale_alpha_identity()
    # Team-colored area fills above/below the 50 % line
    + geom_ribbon(aes(x="x", ymin="lo", ymax="hi", fill="team"), data=df_ribbon, alpha=0.35)
    # 50% reference line
    + geom_hline(yintercept=MIDLINE, color=INK_MUTED, size=0.6, linetype="dashed")
    # Period boundary markers
    + geom_segment(
        aes(x="x", xend="x", y="lo", yend="hi"),
        data=quarter_df,
        color=INK_MUTED,
        size=0.4,
        linetype="dotted",
        inherit_aes=False,
    )
    # Win probability trace
    + geom_line(aes(x=PLAY, y=WIN_PROB), data=df, color=INK, size=1.2)
    # Scoring event markers
    + geom_point(aes(x=PLAY, y=WIN_PROB), data=event_df, color=INK, fill=ELEVATED_BG, size=4, stroke=0.8, shape="o")
    # Event annotation labels (size in mm; 4mm ≈ 11pt — visibly larger than tick labels)
    + geom_text(aes(x=PLAY, y="label_y", label="label"), data=event_df, size=4, fontweight="bold", color=INK_SOFT)
    # Scales
    + scale_fill_manual(values={home_label: IMPRINT_PALETTE[0], away_label: IMPRINT_PALETTE[4]})
    + scale_x_continuous(breaks=quarter_breaks, labels=PERIOD_LABELS, expand=(0.03, 2))
    + scale_y_continuous(
        labels=lambda lst: [f"{int(v * 100)}%" for v in lst], limits=(0, 1), breaks=[0, 0.25, 0.5, 0.75, 1.0]
    )
    + coord_cartesian(xlim=(plays.min() - x_pad, plays.max() + x_pad))
    + labs(x=PLAY, y=WIN_PROB, title=title, fill="")
    # Final score callout box
    + annotate(
        "label",
        x=plays.min() + 2.5 * x_pad,
        y=0.06,
        label=f"Final: {home_team} {home_score} – {away_team} {away_score}",
        size=3.5,
        fill=ELEVATED_BG,
        color=INK,
        fontweight="bold",
        label_padding=0.5,
    )
    # Theme — canvas 8×4.5 in @ 400 dpi → 3200×1800 px
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG),
        plot_title=element_text(size=title_fontsize, weight="bold", color=INK),
        axis_title_x=element_text(size=10, color=INK),
        axis_title_y=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_title=element_text(size=8, color=INK),
        legend_position="top",
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key_size=14,
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        panel_grid_major_y=element_line(color=INK, size=0.3, alpha=0.15),
        axis_line=element_line(color=INK_SOFT, size=0.3),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
