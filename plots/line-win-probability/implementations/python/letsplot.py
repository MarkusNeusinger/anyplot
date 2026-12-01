"""anyplot.ai
line-win-probability: Win Probability Chart
Library: letsplot 4.10.1 | Python 3.13.14
Quality: pending | Updated: 2026-06-21
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    coord_cartesian,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_hline,
    geom_label,
    geom_line,
    geom_point,
    geom_ribbon,
    geom_vline,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


LetsPlot.setup_html()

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
EVEN = 0.5  # a win probability of one half: the reference line and the fill baseline
PERIODS = ["Q1", "Q2", "Q3", "Q4"]  # periods of an NFL game, labelled on the x axis
LABEL_NUDGE = [-0.08, 0.07]  # event labels alternate below / above their marker

# Columns: set these to your table's column names
PLAY = "Game progress (play)"  # role: game_time
WIN_PROB = "Eagles Win Probability"  # role: win_probability
EVENT = "Scoring event"  # role: event

# Data: replace this block with your own table, for example df = pd.read_csv("win_probability.csv")
# Simulated NFL game, Eagles vs Cowboys: one row per play, EVENT filled on the labelled scoring plays
np.random.seed(42)
total_plays = 120
shifts = {8: 0.12, 22: -0.15, 35: 0.18, 52: 0.08, 68: -0.22, 78: 0.15, 92: -0.10, 105: 0.20}
labelled = {
    22: "Cowboys TD 3-7",
    35: "Eagles TD 10-7",
    68: "Cowboys TD 13-14",
    78: "Eagles TD 20-14",
    105: "Eagles TD 27-17",
}

win_prob = np.zeros(total_plays)
win_prob[0] = 0.50
for i in range(1, total_plays):
    drift = 0.002 if i > 90 else 0.0
    noise = np.random.normal(0, 0.02)
    win_prob[i] = np.clip(win_prob[i - 1] + shifts.get(i, 0.0) + noise + drift, 0.02, 0.98)

# Converge to an Eagles win at the end
win_prob[-5:] = np.linspace(win_prob[-6], 0.95, 5)
win_prob[-1] = 0.97

df = pd.DataFrame(
    {PLAY: np.arange(total_plays), WIN_PROB: win_prob, EVENT: [labelled.get(i) for i in range(total_plays)]}
)

# Plot: reads only df and the constants above
df["baseline"] = EVEN
df["above"] = np.maximum(df[WIN_PROB], EVEN)
df["below"] = np.minimum(df[WIN_PROB], EVEN)
df["win_pct"] = [f"{v:.0%}" for v in df[WIN_PROB]]

# Key events: the labelled rows, labels alternating below / above the line
key_events = df[df[EVENT].notna()].reset_index(drop=True)
key_events["label_y"] = key_events[WIN_PROB] + [LABEL_NUDGE[j % 2] for j in range(len(key_events))]

# One break per period boundary; the dotted dividers sit on the inner ones
breaks = [float(b) for b in np.linspace(df[PLAY].min(), df[PLAY].max() + 1, len(PERIODS) + 1)]
inner_breaks = breaks[1:-1]

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_grid_major_y=element_line(color=INK_MUTED, size=0.2),
    panel_grid_major_x=element_blank(),
    panel_grid_minor=element_blank(),
    axis_title=element_text(color=INK, size=12),
    axis_text=element_text(color=INK_SOFT, size=10),
    axis_line=element_line(color=INK_SOFT),
    panel_border=element_blank(),
    plot_title=element_text(color=INK, size=16),
    plot_subtitle=element_text(color=INK_SOFT, size=10),
    plot_margin=[40, 60, 20, 20],
)

final_prob = df[WIN_PROB].iloc[-1]
subtitle = (
    f"Eagles 27 – Cowboys 17  ·  Eagles recover from Q3 deficit for convincing finish (final win probability "
    f"{final_prob:.0%})"
)

plot = (
    ggplot(df.drop(columns=EVENT), aes(x=PLAY))
    # Area fills: home color above the baseline, away color below
    + geom_ribbon(aes(ymin="baseline", ymax="above"), fill=HOME_COLOR, alpha=0.28)
    + geom_ribbon(aes(ymin="below", ymax="baseline"), fill=AWAY_COLOR, alpha=0.28)
    + geom_line(
        aes(y=WIN_PROB),
        color=INK,
        size=1.0,
        tooltips=layer_tooltips().line(f"Play @{{{PLAY}}}").line("Win prob: @win_pct"),
    )
    + geom_hline(yintercept=EVEN, color=INK_SOFT, size=0.7, linetype="dashed")
    + geom_vline(
        data=pd.DataFrame({"boundary": inner_breaks}),
        mapping=aes(xintercept="boundary"),
        color=INK_MUTED,
        size=0.5,
        linetype="dotted",
    )
    + scale_y_continuous(breaks=[0.0, 0.25, 0.5, 0.75, 1.0], labels=["0%", "25%", "50%", "75%", "100%"])
    + coord_cartesian(ylim=[0.0, 1.05])
    + scale_x_continuous(breaks=breaks, labels=[*PERIODS, "End"])
    + labs(
        x="Game Progress", y=WIN_PROB, title="line-win-probability · python · letsplot · anyplot.ai", subtitle=subtitle
    )
    # Canvas: 800×450 × scale=4 → 3200×1800 px (landscape)
    + ggsize(800, 450)
    + theme_minimal()
    + anyplot_theme
)

# Key event markers and labels, drawn only when the table carries labelled events
if len(key_events) > 0:
    plot += geom_point(
        data=key_events, mapping=aes(x=PLAY, y=WIN_PROB), size=3.0, color=INK, fill=PAGE_BG, shape=21, stroke=1.5
    )
    plot += geom_label(
        data=key_events,
        mapping=aes(x=PLAY, y="label_y", label=EVENT),
        size=4,
        color=INK,
        fill=ELEVATED_BG,
        alpha=0.92,
        label_padding=0.3,
        label_r=0.15,
        label_size=0.3,
    )

# Save PNG + HTML
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
