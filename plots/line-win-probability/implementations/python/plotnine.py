"""anyplot.ai
line-win-probability: Win Probability Chart
Library: plotnine 0.15.9 | Python 3.14.11
Quality: pending | Updated: 2027-01-01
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
    geom_label,
    geom_line,
    geom_point,
    geom_rect,
    geom_ribbon,
    geom_segment,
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
LEAD_SCALE = 8  # win probability = logistic(lead / (LEAD_SCALE * sqrt(share of the game left)))
MIN_TIME_LEFT = 0.002  # keeps the last play finite
NOISE_SD = 0.05  # play-to-play noise on the logistic scale
LABEL_GAP = 0.055  # vertical gap between a marker and its label (share of the axis)
LABEL_GAP_X = 2  # horizontal gap for a label moved left of its marker (plays)
TOP_LIMIT = 0.93  # a label that would pass this height moves beside its marker
LABEL_PT = 8  # label text size in points, the size of the tick labels
HOME_SIDE = "Home"  # side word in an event label that marks a home score
BOX_Y = 0.06  # height of the final-score box on the axis

# Columns: set these to your table's column names
PLAY = "Game Progression"  # role: game_time
WIN_PROB = "Home Win Probability"  # role: win_probability
EVENT = "Scoring event"  # role: event
HOME_TEAM = "Home team"  # role: extra
AWAY_TEAM = "Away team"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("plays.csv")
np.random.seed(42)

n_plays = 130
scoring_plays = {  # play index: (kind of score, side that scored)
    12: ("FG", "Home"),
    31: ("TD", "Away"),
    46: ("TD", "Home"),
    58: ("FG", "Away"),
    70: ("TD", "Home"),
    86: ("TD", "Away"),
    100: ("FG", "Home"),
    112: ("FG", "Away"),
    123: ("TD", "Home"),
}

# Home lead from the running score, turned into a win probability by the time left
home_pts = away_pts = 0
lead = np.zeros(n_plays)
events = [None] * n_plays
for i in range(n_plays):
    if i in scoring_plays:
        kind, side = scoring_plays[i]
        pts = FIELD_GOAL if kind == "FG" else TOUCHDOWN
        home_pts += pts if side == "Home" else 0
        away_pts += pts if side == "Away" else 0
        events[i] = f"{kind} {side} {home_pts}-{away_pts}"
    lead[i] = home_pts - away_pts

time_left = np.maximum(1 - np.arange(n_plays) / (n_plays - 1), MIN_TIME_LEFT)
z = lead / (LEAD_SCALE * np.sqrt(time_left)) + np.random.normal(0, NOISE_SD, n_plays)
win_prob = 1 / (1 + np.exp(-z))

df = pd.DataFrame(
    {
        PLAY: np.arange(n_plays),
        WIN_PROB: win_prob,
        EVENT: events,
        HOME_TEAM: "Tarnside Ibexes",
        AWAY_TEAM: "Quillport Puffins",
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

# Scoring events, the points they add up to, and the swing each one caused
event_df = df[df[EVENT].notna()].copy()
event_df["swing"] = event_df[WIN_PROB] - df[WIN_PROB].shift(1).loc[event_df.index]
event_df = event_df.rename(columns={EVENT: "label"}).reset_index(drop=True)
points = np.where(event_df["label"].str.startswith("FG"), FIELD_GOAL, TOUCHDOWN)
is_home = event_df["label"].str.split().str[1].eq(HOME_SIDE).to_numpy()
home_score, away_score = int(points[is_home].sum()), int(points[~is_home].sum())

# Labels sit beside their own marker: above a rise, below a drop; a rise that ends at the top goes left
rise = event_df["swing"] > 0
label_y = event_df[WIN_PROB] + np.where(rise, LABEL_GAP, -LABEL_GAP)
at_top = label_y > TOP_LIMIT
event_df["label_x"] = np.where(at_top, event_df[PLAY] - LABEL_GAP_X, event_df[PLAY])
event_df["label_y"] = np.where(at_top, event_df[WIN_PROB] - LABEL_GAP / 2, label_y)
event_df["ha"] = np.where(at_top, "right", "center")
event_df["va"] = np.where(at_top, "center", np.where(rise, "bottom", "top"))

# Decisive moment: the largest late-game swing in the home side's favour
late = (event_df[PLAY] >= plays.min() + SURGE_SHARE * (plays.max() - plays.min())) & (event_df["swing"] > 0)
highlight_df = pd.DataFrame(columns=["xmin", "xmax", "ymin", "ymax", "alpha"], dtype=float)
if late.any():
    centre = event_df.loc[event_df.loc[late, "swing"].idxmax(), PLAY]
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
        x=plays.min() + x_pad,
        y=BOX_Y,
        ha="left",
        label=f"Final: {home_team} {home_score} – {away_team} {away_score}",
        size=LABEL_PT,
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

# Event labels, one layer per alignment
for (ha, va), group in event_df.groupby(["ha", "va"]):
    plot += geom_label(
        aes(x="label_x", y="label_y", label="label"),
        data=group,
        size=LABEL_PT,
        ha=ha,
        va=va,
        fontweight="bold",
        color=INK_SOFT,
        fill=PAGE_BG,
        label_size=0,
        label_padding=0.15,
    )

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
