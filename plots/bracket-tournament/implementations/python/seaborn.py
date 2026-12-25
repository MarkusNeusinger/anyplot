""" anyplot.ai
bracket-tournament: Knockout Tournament Bracket with Scores and the Champion's Path
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 85/100 | Created: 2026-12-25
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Rectangle
from matplotlib.textpath import TextPath


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"  # Imprint palette position 1 — the champion's path is its only use

sns.set_theme(
    style="white",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "text.color": INK,
        "font.family": "DejaVu Sans",
    },
)

# Constants
ROUND_NAMES = {1: "Final", 2: "Semifinals", 3: "Quarterfinals", 4: "Round of 16", 5: "Round of 32"}  # by rounds left
SCORE_UNIT = "goals"  # what the scores count, named in the subtitle
NAME_PT = 6.5  # font size of names and scores in a slot
SEED_PT = 5.5  # font size of the seed before a name
NOTE_PT = 6.5  # font size of the tiebreak note


def text_width(text, size, weight="normal", style="normal"):
    """Rendered width of a text in inches."""
    if not text.strip():
        return 0.0
    prop = FontProperties(family="DejaVu Sans", weight=weight, style=style)
    return TextPath((0, 0), text, size=size, prop=prop).get_extents().width / 72


def text_height(text, size, style="normal"):
    """Rendered height of a text in inches, from its top to the bottom of its descenders."""
    prop = FontProperties(family="DejaVu Sans", style=style)
    return TextPath((0, 0), text, size=size, prop=prop).get_extents().height / 72


def show(value):
    """A cell as display text: empty when missing, whole numbers without decimals."""
    if pd.isna(value):
        return ""
    if isinstance(value, (int, float, np.integer, np.floating)):
        return f"{value:g}"
    return str(value)


# Columns: set these to your table's column names
ROUND = "Round"  # role: round
MATCH = "Match"  # role: match
TEAM_A = "Upper team"  # role: team_a
TEAM_B = "Lower team"  # role: team_b
SCORE_A = "Upper score (goals)"  # role: score_a
SCORE_B = "Lower score (goals)"  # role: score_b
WINNER = "Winner"  # role: winner
TIEBREAK = "Tiebreak"  # role: tiebreak
SEED_A = "Upper seed"  # role: seed_a
SEED_B = "Lower seed"  # role: seed_b

# Data: replace this block with your own table, for example df = pd.read_csv("cup_results.csv")
# An invented five-a-side charity cup between the teams of a city's public services
teams = {
    1: "Fire Station 4",
    2: "Water Board",
    3: "Transit Depot",
    4: "Parks & Gardens",
    5: "Ambulance Service",
    6: "Street Lighting",
    7: "Public Library",
    8: "Waste Collection",
    9: "City Hall Clerks",
    10: "Housing Office",
    11: "Recycling Centre",
    12: "Tram Drivers",
    13: "Planning Office",
    14: "Lifeguards",
    15: "School Caretakers",
    16: "Snow Ploughs",
}
first_round = [(1, 16), (8, 9), (5, 12), (4, 13), (6, 11), (3, 14), (7, 10), (2, 15)]
goals = [(3, 0), (1, 1), (2, 1), (0, 2), (1, 2), (4, 1), (2, 2), (3, 1), (2, 0), (1, 0), (1, 1), (1, 3), (1, 2)]
goals += [(0, 1), (2, 2)]
penalties = {1: (2, 4), 6: (5, 4), 10: (4, 3), 14: (5, 3)}  # shoot-outs of the level matches, by match index

rows, pairs, k, rnd = [], first_round, 0, 1
while pairs:
    winners = []
    for m, (sa, sb) in enumerate(pairs, start=1):
        ga, gb = goals[k]
        pa, pb = penalties.get(k, (0, 0))
        a_wins = ga > gb or (ga == gb and pa > pb)
        winners.append(sa if a_wins else sb)
        rows.append(
            {
                ROUND: rnd,
                MATCH: m,
                TEAM_A: teams[sa],
                TEAM_B: teams[sb],
                SCORE_A: ga,
                SCORE_B: gb,
                WINNER: teams[winners[-1]],
                TIEBREAK: f"{pa}–{pb} pen." if ga == gb else None,
                SEED_A: sa,
                SEED_B: sb,
            }
        )
        k += 1
    pairs = list(zip(winners[::2], winners[1::2], strict=False)) if len(winners) > 1 else []
    rnd += 1
df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
bracket = df.dropna(subset=[ROUND, MATCH]).copy()
bracket[ROUND] = bracket[ROUND].rank(method="dense").astype(int)
n_rounds = int(bracket[ROUND].max())
# Match numbers beyond what a round can hold are replaced by their order within the round
in_order = bracket.groupby(ROUND)[MATCH].rank(method="dense")
too_many = bracket[MATCH] > 2.0 ** (n_rounds - bracket[ROUND])
bracket[MATCH] = bracket[MATCH].where(~too_many, in_order).astype(int)
final = bracket[bracket[ROUND] == n_rounds].sort_values(MATCH).iloc[0]
champion = show(final[WINNER])
has_seeds = SEED_A in bracket and bracket[[SEED_A, SEED_B]].notna().any().any()
has_notes = TIEBREAK in bracket and bracket[TIEBREAK].notna().any()

# Slot width: wide enough for the longest seed, name, tiebreak note and score
names = pd.concat([bracket[TEAM_A], bracket[TEAM_B]]).map(show)
scores = pd.concat([bracket[SCORE_A], bracket[SCORE_B]]).map(show)
seed_w = (
    max(text_width(show(s), SEED_PT) for s in pd.concat([bracket[SEED_A], bracket[SEED_B]])) + 0.05 if has_seeds else 0
)
name_w = max(text_width(n, NAME_PT, "bold") for n in names)
score_w = max(text_width(s, NAME_PT, "bold") for s in scores)
pad = 0.05
slot_w = pad + seed_w + name_w + 0.08 + score_w + pad

# Canvas in inches: the axes fill the figure, so one data unit is one inch
fig_w, fig_h = 8, 4.5
fig, ax = plt.subplots(figsize=(fig_w, fig_h), dpi=400)
fig.subplots_adjust(left=0, right=1, bottom=0, top=1)
ax.set_xlim(0, fig_w)
ax.set_ylim(0, fig_h)
ax.set_axis_off()

margin_x, top_y, bottom_y = 0.2, fig_h - 0.95, 0.14
box_w = text_width(champion, NAME_PT + 1.5, "bold") + 4 * pad
gap = (fig_w - 2 * margin_x - n_rounds * slot_w - box_w) / n_rounds
col_x = {r: margin_x + (r - 1) * (slot_w + gap) for r in range(1, n_rounds + 2)}
first_matches = 2 ** (n_rounds - 1)
pitch = (top_y - bottom_y) / first_matches
slot_h = min(pitch * 0.36, 0.24) * 6 / 7
cap = 0.729 / 72  # cap height of DejaVu Sans per point of font size, in inches
# A note sits closer to its own match than to the next one: one part above it, four below
note_h = text_height("0–0 pen.", NOTE_PT, "italic")
note_gap = max(pitch - 2 * slot_h - note_h, 0) / 5


def match_y(r, m):
    """Vertical centre of a match: halfway between the two matches that feed it."""
    return top_y - ((m - 0.5) * 2 ** (r - 1)) * pitch


bend = gap / 2  # the vertical runs halfway between the columns
links = []  # connector points, one line per match
for _, row in bracket.iterrows():
    r, m = row[ROUND], row[MATCH]
    x, yc = col_x[r], match_y(r, m)
    winner = show(row[WINNER])
    for team, score, seed, y0 in (
        (row[TEAM_A], row[SCORE_A], row.get(SEED_A), yc),
        (row[TEAM_B], row[SCORE_B], row.get(SEED_B), yc - slot_h),
    ):
        name = show(team)
        won = name == winner and name != ""
        on_path = won and name == champion
        ax.add_patch(
            Rectangle(
                (x, y0),
                slot_w,
                slot_h,
                facecolor=ELEVATED_BG,
                edgecolor=BRAND if on_path else INK_MUTED,
                linewidth=1.6 if on_path else 0.6,
                zorder=4 if on_path else 2,
            )
        )
        ym = y0 + slot_h / 2
        if has_seeds:
            ax.text(
                x + pad, ym - cap * SEED_PT / 2, show(seed), fontsize=SEED_PT, color=INK_MUTED, va="baseline", zorder=5
            )
        ink, weight = (INK, "bold") if won else (INK_SOFT, "normal")
        for tx, text, align in ((x + pad + seed_w, name, "left"), (x + slot_w - pad, show(score), "right")):
            ax.text(
                tx,
                ym - cap * NAME_PT / 2,
                text,
                fontsize=NAME_PT,
                color=ink,
                fontweight=weight,
                ha=align,
                va="baseline",
                zorder=5,
            )

    if has_notes and show(row[TIEBREAK]):
        ax.text(
            x + slot_w - pad,
            yc - slot_h - note_gap,
            show(row[TIEBREAK]),
            fontsize=NOTE_PT,
            style="italic",
            color=INK_SOFT,
            ha="right",
            va="top",
            zorder=5,
        )

    # Right-angled connector from where the two slots meet to the slot the winner fills
    x0, x1 = x + slot_w, col_x[r + 1]
    if r < n_rounds:
        target_y = match_y(r + 1, (m + 1) // 2) + (slot_h / 2 if m % 2 else -slot_h / 2)
    else:
        target_y = yc
    path = "champion" if winner == champion else "other"
    for px, py in zip([x0, x0 + bend, x0 + bend, x1], [yc, yc, target_y, target_y], strict=True):
        links.append({"link": f"{r}-{m}", "x": px, "y": py, "path": path})

# Connectors drawn by seaborn, one line per match; the champion's path is drawn last so it sits on top
sns.lineplot(
    data=pd.DataFrame(links),
    x="x",
    y="y",
    units="link",
    estimator=None,
    sort=False,
    hue="path",
    hue_order=["other", "champion"],
    palette={"other": INK_MUTED, "champion": BRAND},
    size="path",
    size_order=["other", "champion"],
    sizes={"other": 0.7, "champion": 1.6},
    legend=False,
    solid_joinstyle="miter",
    solid_capstyle="butt",
    zorder=3,
    ax=ax,
)
ax.set_xlim(0, fig_w)
ax.set_ylim(0, fig_h)

# Champion's box after the final
final_y = match_y(n_rounds, int(final[MATCH]))
box_x = col_x[n_rounds + 1]
ax.add_patch(
    Rectangle(
        (box_x, final_y - slot_h), box_w, 2 * slot_h, facecolor=ELEVATED_BG, edgecolor=BRAND, linewidth=1.6, zorder=4
    )
)
ax.text(
    box_x + box_w / 2,
    final_y,
    champion,
    fontsize=NAME_PT + 1.5,
    fontweight="bold",
    color=INK,
    ha="center",
    va="center",
    zorder=5,
)

# Round names above their columns
header_y = top_y + 0.12
for r in range(1, n_rounds + 1):
    label = ROUND_NAMES.get(n_rounds - r + 1, f"Round {r}")
    ax.text(col_x[r] + slot_w / 2, header_y, label, fontsize=8.5, fontweight="bold", color=INK, ha="center")
ax.text(box_x + box_w / 2, header_y, "Champion", fontsize=8.5, fontweight="bold", color=INK, ha="center")
ax.plot([margin_x, fig_w - margin_x], [header_y - 0.05] * 2, color=INK_MUTED, linewidth=0.5, alpha=0.5)

# Title and subtitle
title = "Public Services Staff Cup · bracket-tournament · python · seaborn · anyplot.ai"
ax.text(
    margin_x,
    fig_h - 0.22,
    title,
    fontsize=round(12 * 67 / len(title)) if len(title) > 67 else 12,
    fontweight="bold",
    color=INK,
    va="top",
)
subtitle = f"{len(bracket) + 1} teams, {len(bracket)} matches · scores count {SCORE_UNIT}"
subtitle += " · level matches decided on penalties" if has_notes else ""
subtitle += " · green traces the champion's path"
ax.text(margin_x, fig_h - 0.5, subtitle, fontsize=7.5, color=INK_SOFT, va="top")

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
