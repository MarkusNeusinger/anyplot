"""anyplot.ai
bracket-tournament: Knockout Tournament Bracket with Scores and the Champion's Path
Library: plotnine 0.15.9 | Python 3.14.11
Quality: pending | Created: 2026-12-25
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    annotate,
    coord_cartesian,
    element_rect,
    element_text,
    geom_path,
    geom_rect,
    geom_text,
    ggplot,
    labs,
    scale_color_identity,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_void,
)


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"  # Imprint palette position 1 — the champion's path is its only use

# Constants
ROUND_NAMES_FROM_FINAL = ["Final", "Semifinals", "Quarterfinals", "Round of 16", "Round of 32", "Round of 64"]
SLOT_H = 0.30  # height of one slot, in first-round match spacings
PANEL_W = 7.36  # width of the drawing area in inches; x is laid out in inches
NAME_PT = 8  # font size of names and scores
CHAR_IN = 0.072  # width of one bold name character at NAME_PT, in inches
MIN_GAP = 0.25  # narrowest space between two columns for the connecting lines, in inches

# Columns: set these to your table's column names
ROUND = "Round"  # role: round
MATCH = "Match"  # role: match
TEAM_A = "Upper team"  # role: team_a
TEAM_B = "Lower team"  # role: team_b
SCORE_A = "Upper score (goals)"  # role: score_a
SCORE_B = "Lower score (goals)"  # role: score_b
WINNER = "Winner"  # role: winner
TIEBREAK = "Decided by"  # role: tiebreak
SEED_A = "Upper seed"  # role: seed_a
SEED_B = "Lower seed"  # role: seed_b

# Data: replace this block with your own table, for example df = pd.read_csv("cup.csv")
df = pd.DataFrame(
    {
        ROUND: [1, 1, 1, 1, 2, 2, 3],
        MATCH: [1, 2, 3, 4, 1, 2, 1],
        TEAM_A: [
            "Vellmoor House",
            "Coral Cove Hotel",
            "Seaglass Resort",
            "Alpenrose Lodge",
            "Vellmoor House",
            "Seaglass Resort",
            "Vellmoor House",
        ],
        TEAM_B: [
            "Pinecrest Lodge",
            "Juniper Inn",
            "Old Mill Inn",
            "Lagoon Suites",
            "Juniper Inn",
            "Alpenrose Lodge",
            "Seaglass Resort",
        ],
        SCORE_A: [3, 2, 1, 4, 2, 1, 1],
        SCORE_B: [1, 2, 0, 2, 1, 1, 2],
        WINNER: [
            "Vellmoor House",
            "Juniper Inn",
            "Seaglass Resort",
            "Alpenrose Lodge",
            "Vellmoor House",
            "Seaglass Resort",
            "Seaglass Resort",
        ],
        TIEBREAK: [None, "3–4 pen.", None, None, None, "5–4 pen.", None],
        SEED_A: [1, 4, 3, 2, 1, 3, 1],
        SEED_B: [8, 5, 6, 7, 5, 2, 3],
    }
)

# Plot: reads only df and the constants above
rounds = sorted(df[ROUND].dropna().unique())
n_rounds = len(rounds)
final_round = rounds[-1]
champion = df.loc[df[ROUND] == final_round, WINNER].iloc[0]
has_seeds = SEED_A in df.columns and SEED_B in df.columns and df[[SEED_A, SEED_B]].notna().any().any()

longest = max(df[TEAM_A].astype(str).str.len().max(), df[TEAM_B].astype(str).str.len().max())
seed_w = 0.16 if has_seeds else 0.0
slot_w = 0.08 + seed_w + longest * CHAR_IN + 0.32  # padding, seed, name, two-digit score
box_w = len(str(champion)) * CHAR_IN * 1.15 + 0.3
gap = max(MIN_GAP, (PANEL_W - 0.08 - n_rounds * slot_w - box_w) / n_rounds)
pitch = slot_w + gap

# Layout: each round is a column; a match sits midway between the two that feed it
matches = df.copy()
matches["col"] = matches[ROUND].map({r: i for i, r in enumerate(rounds)})
matches["x0"] = matches["col"] * pitch
matches["x1"] = matches["x0"] + slot_w
matches["yc"] = -(matches[MATCH] - 0.5) * 2.0 ** matches["col"]

# Slots: two per match, the upper (team_a) above the lower (team_b)
slot_rows = []
for team, score, seed, sign in [(TEAM_A, SCORE_A, SEED_A, 1), (TEAM_B, SCORE_B, SEED_B, -1)]:
    part = pd.DataFrame(
        {
            "x0": matches["x0"],
            "x1": matches["x1"],
            "ymin": matches["yc"] if sign > 0 else matches["yc"] - SLOT_H,
            "ymax": matches["yc"] + SLOT_H if sign > 0 else matches["yc"],
            "team": matches[team].astype(str),
            "score": matches[score],
            "seed": matches[seed] if has_seeds else np.nan,
            "won": (matches[team] == matches[WINNER]).fillna(False).astype(bool),
        }
    )
    slot_rows.append(part)
slots = pd.concat(slot_rows, ignore_index=True)
slots["ymid"] = (slots["ymin"] + slots["ymax"]) / 2
slots["ink"] = np.where(slots["won"], INK, INK_MUTED)
slots["weight"] = np.where(slots["won"], "bold", "normal")
slots["score_label"] = slots["score"].map(lambda v: "" if pd.isna(v) else f"{int(v)}")
slots["seed_label"] = slots["seed"].map(lambda v: "" if pd.isna(v) else f"{int(v)}")
slots["on_path"] = slots["team"] == str(champion)

# Connectors: right-angled, from where a match's slots meet to the middle of the slot its winner fills
paths = []
for _, row in matches.iterrows():
    if pd.isna(row["col"]):
        continue
    exit_x = row["x1"]
    if row["col"] < n_rounds - 1:
        nxt = matches[(matches["col"] == row["col"] + 1) & (matches[MATCH] == (row[MATCH] + 1) // 2)]
        if nxt.empty:
            continue
        target_y = nxt["yc"].iloc[0] + (SLOT_H / 2 if row[MATCH] % 2 == 1 else -SLOT_H / 2)
        elbow_x = exit_x + gap / 2
        xs = [exit_x, elbow_x, elbow_x, nxt["x0"].iloc[0]]
        ys = [row["yc"], row["yc"], target_y, target_y]
    else:
        xs = [exit_x, exit_x + gap]
        ys = [row["yc"], row["yc"]]
    paths.append(
        pd.DataFrame(
            {"x": xs, "y": ys, "group": f"{row[ROUND]}-{row[MATCH]}", "on_path": str(row[WINNER]) == str(champion)}
        )
    )
connectors = pd.concat(paths, ignore_index=True)

# Champion's box after the final, at the final's height
final = matches[matches[ROUND] == final_round].iloc[0]
box_x0 = final["x1"] + gap
box_x1 = box_x0 + box_w
box_h = SLOT_H * 1.5

# Text positions inside the slots: seed and name on the left, score on the right
slots["seed_x"] = slots["x0"] + 0.08
slots["name_x"] = slots["x0"] + 0.08 + seed_w
slots["score_x"] = slots["x1"] - 0.08

# Round names above their columns
top = slots["ymax"].max()
header_y = top + 0.3
to_final = [n_rounds - 1 - i for i in range(n_rounds)]
headers = pd.DataFrame(
    {
        "x": [i * pitch + slot_w / 2 for i in range(n_rounds)] + [(box_x0 + box_x1) / 2],
        "y": header_y,
        "label": [
            ROUND_NAMES_FROM_FINAL[k] if k < len(ROUND_NAMES_FROM_FINAL) else f"Round {r}"
            for k, r in zip(to_final, rounds, strict=True)
        ]
        + ["Champion"],
    }
)

notes = matches[matches[TIEBREAK].notna() & (matches[TIEBREAK].astype(str) != "")] if TIEBREAK in df else matches[:0]
bottom = min(slots["ymin"].min(), final["yc"] - box_h / 2) - (0.3 if len(notes) else 0.08)

plot = (
    ggplot()
    # neutral connectors first, the champion's path on top
    + geom_path(
        connectors[~connectors["on_path"]], aes("x", "y", group="group"), color=INK_MUTED, size=0.7, lineend="square"
    )
    + geom_path(connectors[connectors["on_path"]], aes("x", "y", group="group"), color=BRAND, size=1.6)
    + geom_rect(
        slots[~slots["on_path"]],
        aes(xmin="x0", xmax="x1", ymin="ymin", ymax="ymax"),
        fill=ELEVATED_BG,
        color=INK_MUTED,
        size=0.45,
    )
    + geom_rect(
        slots[slots["on_path"]],
        aes(xmin="x0", xmax="x1", ymin="ymin", ymax="ymax"),
        fill=ELEVATED_BG,
        color=BRAND,
        size=1.3,
    )
    + geom_text(slots, aes(x="seed_x", y="ymid", label="seed_label"), color=INK_MUTED, size=6, ha="left")
    + geom_text(
        slots, aes(x="name_x", y="ymid", label="team", color="ink", fontweight="weight"), size=NAME_PT, ha="left"
    )
    + geom_text(
        slots,
        aes(x="score_x", y="ymid", label="score_label", color="ink", fontweight="weight"),
        size=NAME_PT,
        ha="right",
    )
    + geom_text(
        notes.assign(ny=notes["yc"] - SLOT_H - 0.05, nx=notes["x1"] - 0.06),
        aes(x="nx", y="ny", label=TIEBREAK),
        color=INK_SOFT,
        size=7,
        fontstyle="italic",
        ha="right",
        va="top",
    )
    + geom_text(headers, aes(x="x", y="y", label="label"), color=INK, size=9, fontweight="bold", va="baseline")
    + annotate(
        "rect",
        xmin=box_x0,
        xmax=box_x1,
        ymin=final["yc"] - box_h / 2,
        ymax=final["yc"] + box_h / 2,
        fill=ELEVATED_BG,
        color=BRAND,
        size=2.2,
    )
    + annotate("text", x=(box_x0 + box_x1) / 2, y=final["yc"], label=champion, color=INK, size=9, fontweight="bold")
    + scale_color_identity()
    + scale_x_continuous(expand=(0, 0))
    + scale_y_continuous(expand=(0, 0))
    + coord_cartesian(xlim=(-0.04, box_x1 + 0.04), ylim=(bottom, header_y + 0.3))
    + labs(
        title="bracket-tournament · python · plotnine · anyplot.ai",
        subtitle="Hotel Staff Five-a-Side Cup · scores are goals, level matches were settled on penalties",
    )
    + theme_void()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(color=INK, size=12, weight="bold", ha="left"),
        plot_subtitle=element_text(color=INK_SOFT, size=9, ha="left"),
        plot_margin=0.04,
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
