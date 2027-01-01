"""anyplot.ai
line-win-probability: Win Probability Chart
Library: seaborn 0.13.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — semantic: green=Home (winning/positive), matte red=Away (opponent/loss)
HOME_COLOR = "#009E73"  # Imprint position 1 — brand green
AWAY_COLOR = "#AE3030"  # Imprint position 5 — matte red (semantic: loss / away team)

sns.set_theme(
    style="ticks",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "grid.color": INK,
        "grid.alpha": 0.15,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
        "font.family": "sans-serif",
    },
)

# Constants
NEUTRAL = 0.5  # even odds: the reference line and the start of every game
LEAD_SCALE = 8  # logistic of lead / (LEAD_SCALE * sqrt(share of game left))
NOISE = 0.15  # run-to-run noise on the logit scale
TIME_FLOOR = 1e-4  # smallest share of the game left, keeps the last play finite
QUARTERS = 4
HOME_TEAM = "Larkhaven Egrets"
AWAY_TEAM = "Stonebeck Lapwings"

# Columns: set these to your table's column names
PLAY = "Play number"  # role: game_time
WIN_PROB = "Home win probability"  # role: win_probability
EVENT = "Event"  # role: event
RUN = "Simulation run"  # role: extra
HOME_SCORE = "Home score"  # role: extra
AWAY_SCORE = "Away score"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("win_probability.csv")
# Several Monte Carlo runs of one game, so seaborn's errorbar can show model uncertainty.
# Scoring plays: play -> (home points, away points, kind)
n_plays = 121
scoring_plays = {
    8: (3, 0, "FG"),
    22: (0, 7, "TD"),
    35: (7, 0, "TD"),
    48: (3, 0, "FG"),
    55: (0, 7, "TD"),
    65: (7, 0, "TD"),
    78: (0, 3, "FG"),
    85: (3, 0, "FG"),
    95: (0, 7, "TD"),
    105: (7, 0, "TD"),
}
plays = np.arange(n_plays)
home_pts = np.cumsum([scoring_plays.get(i, (0, 0, ""))[0] for i in plays])
away_pts = np.cumsum([scoring_plays.get(i, (0, 0, ""))[1] for i in plays])
game_left = np.maximum((n_plays - 1 - plays) / (n_plays - 1), TIME_FLOOR)  # share of the game left
labels = [None] * n_plays  # event text, only on the touchdowns
for i, (home, _, kind) in scoring_plays.items():
    if kind == "TD":
        labels[i] = f"{kind} {'Home' if home > 0 else 'Away'}\n{home_pts[i]}–{away_pts[i]}"

runs = []
for seed in range(42, 62):  # 20 simulations for a stable band
    rng = np.random.default_rng(seed)
    logit = (home_pts - away_pts) / (LEAD_SCALE * np.sqrt(game_left)) + rng.normal(0, NOISE, n_plays)
    wp = 1 / (1 + np.exp(-logit))
    wp[0] = NEUTRAL
    runs.append(
        pd.DataFrame({PLAY: plays, WIN_PROB: wp, EVENT: labels, HOME_SCORE: home_pts, AWAY_SCORE: away_pts, RUN: seed})
    )
df = pd.concat(runs, ignore_index=True)

# Plot: reads only df and the constants above
mean_line = df.groupby(PLAY)[WIN_PROB].mean()
x_mean = mean_line.index.to_numpy()
y_mean = mean_line.to_numpy()
x_min, x_max = x_mean.min(), x_mean.max()
events = (
    df.dropna(subset=[EVENT])
    .drop_duplicates(PLAY)
    .assign(y=lambda d: d[PLAY].map(mean_line))
    .assign(swing=lambda d: d[PLAY].map(mean_line.diff()))
)
last = df.loc[df[PLAY].idxmax()]

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)
fig.subplots_adjust(top=0.86)  # reserve headroom for title + subtitle
ax.set_facecolor(PAGE_BG)

# Mean win-probability line with a ±1 SD band, aggregated by seaborn across the runs
sns.lineplot(
    data=df,
    x=PLAY,
    y=WIN_PROB,
    color=HOME_COLOR,
    linewidth=2.5,
    errorbar="sd",
    err_kws={"alpha": 0.07, "linewidth": 0},
    ax=ax,
)
ax.lines[0].set_clip_on(False)  # the line ends on the axis edges; keep its full width

# Fills between mean line and the 50% reference
ax.fill_between(x_mean, y_mean, NEUTRAL, where=(y_mean >= NEUTRAL), color=HOME_COLOR, alpha=0.14, interpolate=True)
ax.fill_between(x_mean, y_mean, NEUTRAL, where=(y_mean < NEUTRAL), color=AWAY_COLOR, alpha=0.14, interpolate=True)
ax.axhline(y=NEUTRAL, color=INK_SOFT, linewidth=0.8, linestyle="--", alpha=0.45)

# Key events: the line is empty before a jump, so the label goes left of it: above a rise, below a drop
for _, ev in events.iterrows():
    color = HOME_COLOR if ev["swing"] > 0 else AWAY_COLOR
    offset = (-34, -30) if ev["swing"] < 0 else (-34, 30)
    if ev["y"] > 0.85:  # near the top the label stays beside the dot, clear of the title
        offset = (-52, 6)
    ax.annotate(
        ev[EVENT],
        xy=(ev[PLAY], ev["y"]),
        xytext=offset,
        textcoords="offset points",
        fontsize=8,
        fontweight="bold",
        color=color,
        ha="center",
        va="center",
        arrowprops={"arrowstyle": "->", "color": color, "lw": 1.0, "connectionstyle": "arc3,rad=0.1"},
    )
if len(events):
    sns.scatterplot(
        x=events[PLAY],
        y=events["y"],
        color=[HOME_COLOR if s > 0 else AWAY_COLOR for s in events["swing"]],
        s=55,
        zorder=5,
        edgecolor=PAGE_BG,
        linewidth=1.0,
        ax=ax,
        legend=False,
    )

# Quarter boundaries; each label sits at the bottom left of its quarter
quarter_len = (x_max - x_min) / QUARTERS
for q in range(1, QUARTERS + 1):
    ax.axvline(x=x_min + q * quarter_len, color=INK_SOFT, linewidth=0.55, linestyle=":", alpha=0.4)
    ax.text(
        x_min + (q - 0.5) * quarter_len,
        0.03,
        f"Q{q}",
        transform=ax.get_xaxis_transform(),
        fontsize=7.5,
        color=INK_MUTED,
        ha="center",
    )

# Final score callout — lower right, clear of the line that ends high
ax.text(
    0.985,
    0.12,
    f"Final: {HOME_TEAM} {last[HOME_SCORE]} – {AWAY_TEAM} {last[AWAY_SCORE]}",
    transform=ax.transAxes,
    fontsize=8,
    ha="right",
    va="bottom",
    color=INK_SOFT,
    fontweight="semibold",
    fontstyle="italic",
    bbox={"boxstyle": "round,pad=0.28", "facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "alpha": 0.9},
)

# Axes styling
ax.set_xlabel(PLAY, fontsize=10, color=INK)
ax.set_ylabel(WIN_PROB, fontsize=10, color=INK)
ax.set_title("line-win-probability · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", pad=4, color=INK)
# subtitle in figure coordinates — sits above the axes title without overlapping
fig.text(
    0.5,
    0.945,
    f"{HOME_TEAM} vs {AWAY_TEAM}  |  Shaded band shows win-probability model uncertainty across simulations",
    ha="center",
    fontsize=7.5,
    color=INK_MUTED,
    fontstyle="italic",
)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.set_ylim(0, 1)
ax.set_xlim(x_min, x_max)
ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
ax.set_yticklabels(["0%", "25%", "50%", "75%", "100%"])

sns.despine(ax=ax)
ax.yaxis.grid(True, alpha=0.15, linewidth=0.6)

# Legend — Home/Away fill patches
home_patch = mpatches.Patch(facecolor=HOME_COLOR, alpha=0.55, label=f"{HOME_TEAM} (home)", edgecolor="none")
away_patch = mpatches.Patch(facecolor=AWAY_COLOR, alpha=0.55, label=f"{AWAY_TEAM} (away)", edgecolor="none")
ax.legend(
    handles=[home_patch, away_patch],
    fontsize=8,
    loc="upper left",
    frameon=True,
    facecolor=ELEVATED_BG,
    edgecolor=INK_SOFT,
    framealpha=0.9,
)

# Save — no bbox_inches so figsize × dpi gives exact 3200×1800 px
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
