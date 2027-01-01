"""anyplot.ai
line-win-probability: Win Probability Chart
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *  # noqa: F403, F401
from lets_plot import ggsave


LetsPlot.setup_html()  # noqa: F405

THEME = os.getenv("ANYPLOT_THEME", "light")

# Theme-adaptive chrome tokens
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Team fills — semantic: home team (Fernmoor Marmots) → Imprint green, away (Saltmarsh Curlews) → Imprint blue
HOME_COLOR = IMPRINT_PALETTE[0]
AWAY_COLOR = IMPRINT_PALETTE[2]

# Constants
EVEN_ODDS = 0.5  # the win-probability level where neither team leads
QUARTERS = ["Q1", "Q2", "Q3", "Q4", "End"]  # period markers along the game
HOME = "Fernmoor Marmots"
AWAY = "Saltmarsh Curlews"

# Columns: set these to your table's column names
PLAY = "Play"  # role: game_time
WIN_PROB = "Fernmoor Marmots win probability"  # role: win_probability
EVENT = "Scoring event"  # role: event

# Data: replace this block with your own table, for example df = pd.read_csv("game.csv")
# Simulated game, Fernmoor Marmots vs Saltmarsh Curlews: one row per play
np.random.seed(42)
total_plays = 120

# Scoring events: (play, scoring team, kind, home score, away score after the play)
events = [
    (8, "Marmots", "FG", 3, 0),
    (22, "Curlews", "TD", 3, 7),
    (35, "Marmots", "TD", 10, 7),
    (52, "Marmots", "FG", 13, 7),
    (68, "Curlews", "TD", 13, 14),
    (78, "Marmots", "TD", 20, 14),
    (92, "Curlews", "FG", 20, 17),
    (105, "Marmots", "TD", 27, 17),
]
lead = np.zeros(total_plays)
event_label = [None] * total_plays
for play, team, kind, home_score, away_score in events:
    lead[play:] = home_score - away_score
    event_label[play] = f"{team} {kind} {home_score}-{away_score}"

# The same lead counts more the later it is: logistic of lead / (8 * sqrt(share of the game left)), plus little noise
share_left = np.maximum(1 - np.arange(total_plays) / (total_plays - 1), 0.004)
logit = lead / (8 * np.sqrt(share_left)) + np.random.normal(0, 0.08, total_plays)
win_prob = 1 / (1 + np.exp(-logit))

df = pd.DataFrame({PLAY: np.arange(total_plays), WIN_PROB: win_prob, EVENT: event_label})

# Plot
# Fill bounds: add the exact crossing of the 50% line between plays so each fill ends where the line crosses
x_obs = df[PLAY].to_numpy(dtype=float)
y_obs = df[WIN_PROB].to_numpy()
d0, d1 = y_obs[:-1] - EVEN_ODDS, y_obs[1:] - EVEN_ODDS
crossing = d0 * d1 < 0
x_cross = x_obs[:-1][crossing] + d0[crossing] / (d0[crossing] - d1[crossing])
x_fill = np.sort(np.concatenate([x_obs, x_cross]))
y_fill = np.interp(x_fill, x_obs, y_obs)
fills = pd.DataFrame(
    {
        PLAY: x_fill,
        "baseline": EVEN_ODDS,
        "above": np.maximum(y_fill, EVEN_ODDS),
        "below": np.minimum(y_fill, EVEN_ODDS),
    }
)

# Annotated events: hollow marker on the line; an event off the axis gets no marker and no label
is_event = df[EVENT].notna() & df[WIN_PROB].between(0.0, 1.0)
# A label sits clear of the line: above-left after a rise, below-right after a fall;
# a rise too close to the top of the axis puts it below-left instead
rising = df[WIN_PROB].diff().fillna(0) > 0
has_room = df[WIN_PROB] + 0.09 <= 1.0
nudge = 0.04 * (df[PLAY].max() - df[PLAY].min())
label_dx = np.where(rising, -nudge, nudge) - np.where(rising & ~has_room, 0.6 * nudge, 0.0)
label_dy = np.where(rising & has_room, 0.07, np.where(rising, -0.10, -0.09))
# Rows without an event carry NaN, which the point and label layers skip
key_events = df.assign(
    marker_y=df[WIN_PROB].where(is_event),
    label_x=(df[PLAY] + label_dx).where(is_event),
    label_y=(df[WIN_PROB] + label_dy).where(is_event),
    label_text=df[EVENT].where(is_event),
)

# Quarter markers: the game split into four equal periods
quarter_x = np.linspace(0, len(df), len(QUARTERS))

anyplot_theme = theme(  # noqa: F405
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),  # noqa: F405
    panel_background=element_rect(fill=PAGE_BG, size=0),  # noqa: F405
    panel_grid_major_y=element_line(color=INK_MUTED, size=0.2),  # noqa: F405
    panel_grid_major_x=element_blank(),  # noqa: F405
    panel_grid_minor=element_blank(),  # noqa: F405
    axis_title=element_text(color=INK, size=12),  # noqa: F405
    axis_text=element_text(color=INK_SOFT, size=10),  # noqa: F405
    axis_line=element_line(color=INK_SOFT),  # noqa: F405
    panel_border=element_blank(),  # noqa: F405
    plot_title=element_text(color=INK, size=16),  # noqa: F405
    plot_subtitle=element_text(color=INK_SOFT, size=10),  # noqa: F405
    plot_margin=[40, 60, 20, 20],
)

plot = (
    ggplot(df, aes(x=PLAY))  # noqa: F405
    # Area fills — team colors, exact switch at each crossing
    + geom_ribbon(  # noqa: F405
        aes(x=PLAY, ymin="baseline", ymax="above"),  # noqa: F405
        data=fills,
        fill=HOME_COLOR,
        alpha=0.28,
        tooltips="none",
    )
    + geom_ribbon(  # noqa: F405
        aes(x=PLAY, ymin="below", ymax="baseline"),  # noqa: F405
        data=fills,
        fill=AWAY_COLOR,
        alpha=0.28,
        tooltips="none",
    )
    # Win probability line — theme-adaptive ink
    + geom_line(  # noqa: F405
        aes(y=WIN_PROB),  # noqa: F405
        color=INK,
        size=1.0,
        tooltips=layer_tooltips().line(f"Play @{{{PLAY}}}, Win prob: @{{{WIN_PROB}}}"),  # noqa: F405
    )
    # 50% reference line and quarter dividers
    + geom_hline(yintercept=EVEN_ODDS, color=INK_SOFT, size=0.7, linetype="dashed", tooltips="none")  # noqa: F405
    + geom_vline(  # noqa: F405
        data=pd.DataFrame({PLAY: quarter_x[1:-1]}),
        mapping=aes(xintercept=PLAY),  # noqa: F405
        color=INK_MUTED,
        size=0.5,
        linetype="dotted",
        tooltips="none",
    )
    # Annotated scoring events
    + geom_point(  # noqa: F405
        data=key_events,
        mapping=aes(x=PLAY, y="marker_y"),  # noqa: F405
        size=3.0,
        color=INK,
        fill=PAGE_BG,
        shape=21,
        stroke=1.5,
        tooltips="none",
    )
    + geom_label(  # noqa: F405
        data=key_events,
        mapping=aes(x="label_x", y="label_y", label="label_text"),  # noqa: F405
        size=4,
        color=INK,
        fill=ELEVATED_BG,
        alpha=0.92,
        label_padding=0.3,
        label_r=0.15,
        label_size=0.3,
        tooltips="none",
    )
    + scale_y_continuous(breaks=[0.0, 0.25, 0.5, 0.75, 1.0], format=".0%")  # noqa: F405
    + coord_cartesian(ylim=[0.0, 1.05])  # noqa: F405
    + scale_x_continuous(breaks=quarter_x.tolist(), labels=QUARTERS)  # noqa: F405
    + labs(  # noqa: F405
        x="Game Progress",
        y=f"{HOME} Win Probability",
        title="line-win-probability · python · letsplot · anyplot.ai",
        subtitle=f"{HOME} 27 – {AWAY} 17  ·  {HOME} recover from Q3 deficit for convincing finish",
    )
    # Canvas: 800×450 × scale=4 → 3200×1800 px (landscape)
    + ggsize(800, 450)  # noqa: F405
    + theme_minimal()  # noqa: F405
    + anyplot_theme
)

# Save PNG + HTML
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
