""" anyplot.ai
line-win-probability: Win Probability Chart
Library: letsplot 4.11.0 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-04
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

# Team fills — semantic: home team (Eagles) → Imprint green, away (Cowboys) → Imprint blue
HOME_COLOR = IMPRINT_PALETTE[0]
AWAY_COLOR = IMPRINT_PALETTE[2]

# Constants
EVEN_ODDS = 0.5  # the win-probability level where neither team leads
QUARTERS = ["Q1", "Q2", "Q3", "Q4", "End"]  # period markers along the game

# Columns: set these to your table's column names
PLAY = "Play"  # role: game_time
WIN_PROB = "Eagles win probability"  # role: win_probability
EVENT = "Scoring event"  # role: event

# Data: replace this block with your own table, for example df = pd.read_csv("game.csv")
# Simulated NFL game, Eagles vs Cowboys: one row per play
np.random.seed(42)
total_plays = 120
win_prob = np.zeros(total_plays)
win_prob[0] = 0.50

# Scoring events: (play_index, probability_shift, label); field goals swing the line but are not annotated
events = [
    (8, 0.12, None),
    (22, -0.15, "Cowboys TD 3-7"),
    (35, 0.18, "Eagles TD 10-7"),
    (52, 0.08, None),
    (68, -0.22, "Cowboys TD 13-14"),
    (78, 0.15, "Eagles TD 20-14"),
    (92, -0.10, None),
    (105, 0.20, "Eagles TD 27-17"),
]
event_shift = {play: shift for play, shift, _ in events}
event_label = {play: label for play, _, label in events}

for i in range(1, total_plays):
    drift = 0.002 if i > 90 else 0.0
    noise = np.random.normal(0, 0.02)
    win_prob[i] = np.clip(win_prob[i - 1] + event_shift.get(i, 0.0) + noise + drift, 0.02, 0.98)

# Converge to Eagles win at the end
win_prob[-5:] = np.linspace(win_prob[-6], 0.95, 5)
win_prob[-1] = 0.97

df = pd.DataFrame(
    {PLAY: np.arange(total_plays), WIN_PROB: win_prob, EVENT: [event_label.get(i) for i in range(total_plays)]}
)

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

# Annotated events: hollow marker on the line, label alternating below / above it
is_event = df[EVENT].notna()
label_side = np.where(is_event.cumsum() % 2 == 1, -0.08, 0.07)
# Rows without an event carry NaN, which the point and label layers skip
# The last label sits above and left of its marker, clear of the steep final rise and the flat stretch before it
is_last = is_event & (df[PLAY] == df.loc[is_event, PLAY].max())
key_events = df.assign(
    marker_y=df[WIN_PROB].where(is_event),
    label_x=df[PLAY] - np.where(is_last, 12, 0),
    label_y=(df[WIN_PROB] + np.where(is_last, 0.14, label_side)).where(is_event),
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
    )
    + geom_ribbon(  # noqa: F405
        aes(x=PLAY, ymin="below", ymax="baseline"),  # noqa: F405
        data=fills,
        fill=AWAY_COLOR,
        alpha=0.28,
    )
    # Win probability line — theme-adaptive ink
    + geom_line(  # noqa: F405
        aes(y=WIN_PROB),  # noqa: F405
        color=INK,
        size=1.0,
        tooltips=layer_tooltips()  # noqa: F405
        .line(f"Play @{{{PLAY}}}")
        .line(f"Win prob: @{{{WIN_PROB}}}"),
    )
    # 50% reference line and quarter dividers
    + geom_hline(yintercept=EVEN_ODDS, color=INK_SOFT, size=0.7, linetype="dashed")  # noqa: F405
    + geom_vline(  # noqa: F405
        data=pd.DataFrame({PLAY: quarter_x[1:-1]}),
        mapping=aes(xintercept=PLAY),  # noqa: F405
        color=INK_MUTED,
        size=0.5,
        linetype="dotted",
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
    )
    + geom_label(  # noqa: F405
        data=key_events,
        mapping=aes(x="label_x", y="label_y", label=EVENT),  # noqa: F405
        size=4,
        color=INK,
        fill=ELEVATED_BG,
        alpha=0.92,
        label_padding=0.3,
        label_r=0.15,
        label_size=0.3,
    )
    + scale_y_continuous(breaks=[0.0, 0.25, 0.5, 0.75, 1.0], format=".0%")  # noqa: F405
    + coord_cartesian(ylim=[0.0, 1.05])  # noqa: F405
    + scale_x_continuous(breaks=quarter_x.tolist(), labels=QUARTERS)  # noqa: F405
    + labs(  # noqa: F405
        x="Game Progress",
        y="Eagles Win Probability",
        title="line-win-probability · python · letsplot · anyplot.ai",
        subtitle="Eagles 27 – Cowboys 17  ·  Eagles recover from Q3 deficit for convincing finish",
    )
    # Canvas: 800×450 × scale=4 → 3200×1800 px (landscape)
    + ggsize(800, 450)  # noqa: F405
    + theme_minimal()  # noqa: F405
    + anyplot_theme
)

# Save PNG + HTML
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
