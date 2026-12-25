""" anyplot.ai
bracket-tournament: Knockout Tournament Bracket with Scores and the Champion's Path
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 89/100 | Created: 2026-12-25
"""

import os

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.colors import to_rgba
from matplotlib.patches import FancyBboxPatch, Rectangle


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"  # Imprint palette position 1 — the champion's path is the only colored element

# Constants
EVENT = "Lakeside Summer Water Polo Cup"
SCORE_UNIT = "goals"
TIEBREAK_NOTE = "level matches decided by penalty shootout"
ROUND_NAMES = {2: "Final", 4: "Semifinals", 8: "Quarterfinals"}

# Columns: set these to your table's column names
ROUND = "round"  # role: round
MATCH = "match"  # role: match
TEAM_A = "team_a"  # role: team_a
TEAM_B = "team_b"  # role: team_b
SCORE_A = "score_a"  # role: score_a
SCORE_B = "score_b"  # role: score_b
WINNER = "winner"  # role: winner
TIEBREAK = "tiebreak"  # role: tiebreak
SEED_A = "seed_a"  # role: seed_a
SEED_B = "seed_b"  # role: seed_b

# Data: replace this block with your own table, for example df = pd.read_csv("cup_results.csv")
seeds = {
    "Northshore Orcas": 1,
    "Kelpie Bay": 2,
    "Riverside Otters": 3,
    "Saltmarsh WPC": 4,
    "Coral Point": 5,
    "Old Harbour": 6,
    "Tidewater SC": 7,
    "Pier Nine": 8,
    "Bluewater Gulls": 9,
    "Lindenmere": 10,
    "Eastpool Sharks": 11,
    "Westbrook Wave": 12,
    "Fenwick Lido": 13,
    "Marlow Divers": 14,
    "Cobble Cove": 15,
    "Granite Quay": 16,
}
matches = [
    # round, match, upper team, lower team, upper score, lower score, penalty shootout
    (1, 1, "Northshore Orcas", "Granite Quay", 14, 6, None),
    (1, 2, "Pier Nine", "Bluewater Gulls", 9, 9, "3–4 pen."),
    (1, 3, "Coral Point", "Westbrook Wave", 8, 10, None),
    (1, 4, "Saltmarsh WPC", "Fenwick Lido", 12, 7, None),
    (1, 5, "Old Harbour", "Eastpool Sharks", 11, 9, None),
    (1, 6, "Riverside Otters", "Marlow Divers", 13, 5, None),
    (1, 7, "Tidewater SC", "Lindenmere", 10, 8, None),
    (1, 8, "Kelpie Bay", "Cobble Cove", 15, 4, None),
    (2, 1, "Northshore Orcas", "Bluewater Gulls", 11, 7, None),
    (2, 2, "Westbrook Wave", "Saltmarsh WPC", 9, 12, None),
    (2, 3, "Old Harbour", "Riverside Otters", 8, 8, "4–5 pen."),
    (2, 4, "Tidewater SC", "Kelpie Bay", 10, 11, None),
    (3, 1, "Northshore Orcas", "Saltmarsh WPC", 9, 10, None),
    (3, 2, "Riverside Otters", "Kelpie Bay", 7, 9, None),
    (4, 1, "Saltmarsh WPC", "Kelpie Bay", 10, 10, "3–2 pen."),
]
penalty_winner = {"3–4 pen.": "Bluewater Gulls", "4–5 pen.": "Riverside Otters", "3–2 pen.": "Saltmarsh WPC"}
df = pd.DataFrame(
    {
        ROUND: [m[0] for m in matches],
        MATCH: [m[1] for m in matches],
        TEAM_A: [m[2] for m in matches],
        TEAM_B: [m[3] for m in matches],
        SCORE_A: [m[4] for m in matches],
        SCORE_B: [m[5] for m in matches],
        WINNER: [penalty_winner[m[6]] if m[6] else (m[2] if m[4] > m[5] else m[3]) for m in matches],
        TIEBREAK: [m[6] for m in matches],
        SEED_A: [seeds[m[2]] for m in matches],
        SEED_B: [seeds[m[3]] for m in matches],
    }
)

# Plot: reads only df and the constants above; the axes span the figure in inches
FIG_W, FIG_H = 8, 4.5
fig = plt.figure(figsize=(FIG_W, FIG_H), dpi=400, facecolor=PAGE_BG)
ax = fig.add_axes([0, 0, 1, 1])
ax.set_facecolor(PAGE_BG)
ax.set_xlim(0, FIG_W)
ax.set_ylim(FIG_H, 0)
ax.set_axis_off()

NAME_SIZE, SEED_SIZE, NOTE_SIZE, CHAMP_SIZE = 6.5, 6.5, 6.5, 7.5
has_seeds = SEED_A in df.columns and SEED_B in df.columns
rounds = sorted(df[ROUND].dropna().unique())
column_of = {value: i + 1 for i, value in enumerate(rounds)}
n_rounds = len(rounds)
n_leaves = 2 ** (n_rounds - 1)

# Slot width from the measured longest name (bold) and score, so nothing is cut off
renderer = fig.canvas.get_renderer()


def text_width(s, size, weight="normal"):
    t = ax.text(0, 0, s, fontsize=size, fontweight=weight)
    w = t.get_window_extent(renderer).width / fig.dpi
    t.remove()
    return w


names = pd.concat([df[TEAM_A], df[TEAM_B]]).dropna().astype(str)
name_w = max(text_width(n, NAME_SIZE, "bold") for n in names)
score_w = max(text_width(f"{v:g}", NAME_SIZE, "bold") for v in pd.concat([df[SCORE_A], df[SCORE_B]]).dropna())
seed_w = text_width("88", SEED_SIZE) + 0.05 if has_seeds else 0.0
PAD = 0.05
slot_w = PAD + seed_w + name_w + 0.1 + score_w + PAD
gap = 0.3
final = df[df[ROUND] == rounds[-1]].iloc[0]
champion = final[WINNER]
champ_w = text_width(str(champion), CHAMP_SIZE, "bold") + 2 * PAD + 0.08
total_w = n_rounds * (slot_w + gap) + champ_w
x0 = (FIG_W - total_w) / 2

top, bottom = 0.98, FIG_H - 0.14
unit = (bottom - top) / n_leaves
slot_h = min(0.19, unit * 0.39)


def col_x(r):
    return x0 + (r - 1) * (slot_w + gap)


def center_y(r, m):
    return top + (m - 0.5) * 2 ** (r - 1) * unit


# Round names above their columns
for r in range(1, n_rounds + 1):
    teams_in_round = 2 ** (n_rounds - r + 1)
    label = ROUND_NAMES.get(teams_in_round, f"Round of {teams_in_round}")
    ax.text(
        col_x(r) + slot_w / 2,
        top - 0.17,
        label,
        fontsize=8,
        fontweight="bold",
        color=INK_SOFT,
        ha="center",
        va="bottom",
    )
ax.text(
    col_x(n_rounds + 1) + champ_w / 2,
    top - 0.17,
    "Champion",
    fontsize=8,
    fontweight="bold",
    color=INK_SOFT,
    ha="center",
    va="bottom",
)
ax.plot([x0, x0 + total_w], [top - 0.11, top - 0.11], color=INK_MUTED, linewidth=0.5, alpha=0.5)


def same(a, b):
    return bool(pd.notna(a) and pd.notna(b) and a == b)


# Match numbers count 1, 2, 3, …; dividing by the smallest keeps that count when a table numbers them differently
match_step = df[MATCH].min()

# Matches: two equal slots, the winner in bold ink, the loser in muted ink
for row in df.itertuples(index=False):
    rec = dict(zip(df.columns, row, strict=False))
    if pd.isna(rec[ROUND]) or pd.isna(rec[MATCH]):
        continue  # a match without a round or a position has no place in the bracket
    r, m = column_of[rec[ROUND]], round(float(rec[MATCH] / match_step))
    x, cy = col_x(r), center_y(r, m)
    slots = [(TEAM_A, SCORE_A, SEED_A, cy - slot_h), (TEAM_B, SCORE_B, SEED_B, cy)]
    for team_col, score_col, seed_col, y in slots:
        team = rec[team_col]
        won = same(team, rec[WINNER])
        ax.add_patch(
            Rectangle((x, y), slot_w, slot_h, facecolor=ELEVATED_BG, edgecolor=INK_MUTED, linewidth=0.6, zorder=2)
        )
        if same(team, champion):
            ax.add_patch(Rectangle((x, y), slot_w, slot_h, facecolor="none", edgecolor=BRAND, linewidth=1.6, zorder=4))
        ink, weight = (INK, "bold") if won else (INK_MUTED, "normal")
        mid = y + slot_h / 2
        if has_seeds and pd.notna(rec[seed_col]):
            ax.text(
                x + PAD + seed_w - 0.05,
                mid,
                f"{rec[seed_col]:g}",
                fontsize=SEED_SIZE,
                color=INK_MUTED,
                ha="right",
                va="center_baseline",
                zorder=5,
            )
        ax.text(
            x + PAD + seed_w,
            mid,
            "" if pd.isna(team) else str(team),
            fontsize=NAME_SIZE,
            fontweight=weight,
            color=ink,
            ha="left",
            va="center_baseline",
            zorder=5,
        )
        score = rec[score_col]
        ax.text(
            x + slot_w - PAD,
            mid,
            "" if pd.isna(score) else f"{score:g}",
            fontsize=NAME_SIZE,
            fontweight=weight,
            color=ink,
            ha="right",
            va="center_baseline",
            zorder=5,
        )

    # Connector: leaves where the two slots meet, runs right, turns, ends at the middle of the winner's slot
    on_path = same(champion, rec[WINNER])
    line_color, line_w, z = (BRAND, 1.6, 3) if on_path else (INK_MUTED, 0.8, 1)
    x_out = x + slot_w
    if r < n_rounds:
        nm = (m + 1) // 2
        ty = center_y(r + 1, nm) - slot_h / 2 if m % 2 == 1 else center_y(r + 1, nm) + slot_h / 2
        xm = x_out + gap / 2
        ax.plot([x_out, xm, xm, col_x(r + 1)], [cy, cy, ty, ty], color=line_color, linewidth=line_w, zorder=z)
        # beside the match, on the side away from the connector's turn
        note_xy, note_ha, note_va = (x_out + 0.03, cy - 0.025), "left", "bottom"
        if ty < cy:
            note_xy, note_va = (x_out + 0.03, cy + 0.025), "top"
    else:
        ax.plot([x_out, col_x(r + 1)], [cy, cy], color=BRAND, linewidth=1.6, zorder=3)
        # directly below the final, under its scores
        note_xy, note_ha, note_va = (x_out - PAD, cy + slot_h + 0.03), "right", "top"

    # A level score names how it was decided
    note = rec.get(TIEBREAK)
    if isinstance(note, str) and note.strip():
        ax.text(*note_xy, note, fontsize=NOTE_SIZE, style="italic", color=INK_SOFT, ha=note_ha, va=note_va, zorder=5)

# Champion's box after the final, on the final's center line
cx, cy = col_x(n_rounds + 1), center_y(n_rounds, 1)
ax.add_patch(
    FancyBboxPatch(
        (cx, cy - slot_h),
        champ_w,
        slot_h * 2,
        boxstyle="round,pad=0,rounding_size=0.04",
        facecolor=to_rgba(BRAND, 0.14),
        edgecolor=BRAND,
        linewidth=1.8,
        zorder=3,
    )
)
ax.text(
    cx + champ_w / 2,
    cy,
    str(champion),
    fontsize=CHAMP_SIZE,
    fontweight="bold",
    color=INK,
    ha="center",
    va="center_baseline",
    zorder=5,
)

# Title and subtitle
title = f"{EVENT} · bracket-tournament · python · matplotlib · anyplot.ai"
title_size = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
fig.text(0.5, 1 - 0.2 / FIG_H, title, fontsize=title_size, fontweight="medium", color=INK, ha="center", va="center")
n_teams = len(set(names))
seeded = " seeded" if has_seeds else ""
fig.text(
    0.5,
    1 - 0.43 / FIG_H,
    f"{n_teams}{seeded} teams · scores in {SCORE_UNIT} · {TIEBREAK_NOTE} · winners in bold, the champion's path in green",
    fontsize=7.5,
    color=INK_SOFT,
    ha="center",
    va="center",
)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
