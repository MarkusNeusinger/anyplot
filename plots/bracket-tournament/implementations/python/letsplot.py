""" anyplot.ai
bracket-tournament: Knockout Tournament Bracket with Scores and the Champion's Path
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-25
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_rect,
    element_text,
    geom_path,
    geom_rect,
    geom_text,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_void,
)


LetsPlot.setup_html()

# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"  # Imprint palette position 1 — the champion's path is the only coloured element

# Constants
ROUND_NAMES = ["Final", "Semifinals", "Quarterfinals"]  # by the number of rounds still to come
CHAR_W = 0.55  # width of one character as a share of the font size in px (bold sans)
PANEL_W = 780  # drawing width in px of the 800 px canvas
PANEL_H = 392  # drawing height in px below the title and the subtitle

# Columns: set these to your table's column names
ROUND = "Round"  # role: round
MATCH = "Match"  # role: match
TEAM_A = "Upper species"  # role: team_a
TEAM_B = "Lower species"  # role: team_b
SCORE_A = "Upper share (%)"  # role: score_a
SCORE_B = "Lower share (%)"  # role: score_b
WINNER = "Advances"  # role: winner
TIEBREAK = "Tiebreak"  # role: tiebreak
SEED_A = "Upper seed"  # role: seed_a
SEED_B = "Lower seed"  # role: seed_b

# Data: replace this block with your own table, for example df = pd.read_csv("bracket.csv")
# An invented public vote for a favourite bird: 16 seeded species, each score is a share of the vote
df = pd.DataFrame(
    [
        (1, 1, "Puffin", "Great Crested Grebe", 71, 29, "Puffin", None, 1, 16),
        (1, 2, "Goldfinch", "Lapwing", 50, 50, "Lapwing", "re-vote 54–46", 8, 9),
        (1, 3, "Red Kite", "Curlew", 58, 42, "Red Kite", None, 5, 12),
        (1, 4, "Barn Owl", "Bittern", 66, 34, "Barn Owl", None, 4, 13),
        (1, 5, "Kingfisher", "Nightjar", 69, 31, "Kingfisher", None, 3, 14),
        (1, 6, "Wren", "Dipper", 47, 53, "Dipper", None, 6, 11),
        (1, 7, "Grey Heron", "Avocet", 55, 45, "Grey Heron", None, 7, 10),
        (1, 8, "Robin", "Little Tern", 74, 26, "Robin", None, 2, 15),
        (2, 1, "Puffin", "Lapwing", 62, 38, "Puffin", None, 1, 9),
        (2, 2, "Red Kite", "Barn Owl", 44, 56, "Barn Owl", None, 5, 4),
        (2, 3, "Kingfisher", "Dipper", 50, 50, "Kingfisher", "re-vote 51–49", 3, 11),
        (2, 4, "Grey Heron", "Robin", 41, 59, "Robin", None, 7, 2),
        (3, 1, "Puffin", "Barn Owl", 48, 52, "Barn Owl", None, 1, 4),
        (3, 2, "Kingfisher", "Robin", 57, 43, "Kingfisher", None, 3, 2),
        (4, 1, "Barn Owl", "Kingfisher", 46, 54, "Kingfisher", None, 4, 3),
    ],
    columns=[ROUND, MATCH, TEAM_A, TEAM_B, SCORE_A, SCORE_B, WINNER, TIEBREAK, SEED_A, SEED_B],
)

# Plot: reads only df and the constants above
matches = df.dropna(subset=[ROUND, MATCH]).copy()
matches[ROUND] = matches[ROUND].rank(method="dense").astype(int)  # rounds as 1, 2, … whatever their values
matches[MATCH] = matches[MATCH].astype(int)
n_rounds = int(matches[ROUND].max())
first_round_matches = 2 ** (n_rounds - 1)
final_idx = matches.index[matches[ROUND] == n_rounds][0]
champion = str(matches.loc[final_idx, WINNER])
notes = matches[TIEBREAK].where(matches[TIEBREAK].notna(), "").astype(str).str.strip()

# Horizontal layout in px: the slot width fits the longest name with its seed and score
seeds = pd.concat([matches[SEED_A], matches[SEED_B]]).dropna()
seed_digits = max((len(f"{s:.0f}") for s in seeds), default=0)
score_digits = max((len(f"{s:.0f}") for s in pd.concat([matches[SCORE_A], matches[SCORE_B]]).dropna()), default=1)
longest_name = max(len(str(t)) for t in pd.concat([matches[TEAM_A], matches[TEAM_B]]).dropna())
name_px, seed_px, note_px, head_px, champ_px = 11.0, 9.0, 9.0, 12.0, 13.0
pad = 5.0
seed_w = seed_digits * CHAR_W * seed_px + (7 if seed_digits else 0)
slot_w = 2 * pad + seed_w + longest_name * CHAR_W * name_px + 10 + score_digits * CHAR_W * name_px
gap = 28.0  # room for the connector's elbow; a tiebreak note runs on into the free space of the next column
champ_w = max(len(champion) * CHAR_W * champ_px, len("Champion") * CHAR_W * name_px) + 2 * pad + 10
total_w = n_rounds * (slot_w + gap) + champ_w
fit = min(1.0, PANEL_W / total_w)  # long names shrink every text and width so the bracket still fits
slot_w, gap, champ_w, seed_w, pad = (v * fit for v in (slot_w, gap, champ_w, seed_w, pad))
name_px, seed_px, note_px, head_px, champ_px = (v * fit for v in (name_px, seed_px, note_px, head_px, champ_px))
x_left = (PANEL_W - total_w * fit) / 2

# Vertical layout: a match of round r sits in the middle of the 2^(r-1) first-round places it spans
header_h = 24
bracket_h = PANEL_H - header_h - 4
slot_h = min(bracket_h / (2.4 * first_round_matches - 0.4), 30)
pitch = 2.4 * slot_h
y_top = PANEL_H - header_h - (bracket_h - (first_round_matches * pitch - 0.4 * slot_h)) / 2

matches["x0"] = x_left + (matches[ROUND] - 1) * (slot_w + gap)
matches["x1"] = matches["x0"] + slot_w
matches["mid"] = y_top - slot_h - ((matches[MATCH] - 0.5) * 2 ** (matches[ROUND] - 1) - 0.5) * pitch

# Slots: two equal rectangles per match, upper and lower, touching where the match's two halves meet
slot_rows = []
for _, m in matches.iterrows():
    for upper, team, score, seed in (
        (True, m[TEAM_A], m[SCORE_A], m[SEED_A]),
        (False, m[TEAM_B], m[SCORE_B], m[SEED_B]),
    ):
        slot_rows.append(
            {
                "xmin": m["x0"],
                "xmax": m["x1"],
                "ymin": m["mid"] if upper else m["mid"] - slot_h,
                "ymax": m["mid"] + slot_h if upper else m["mid"],
                "yc": m["mid"] + (slot_h / 2 if upper else -slot_h / 2),
                "team": str(team),
                "score": "" if pd.isna(score) else f"{score:.0f}",
                "seed": "" if pd.isna(seed) else f"{seed:.0f}",
                "won": str(team) == str(m[WINNER]),
                "champ": str(team) == champion,
            }
        )
slots = pd.DataFrame(slot_rows)
slots["x_seed"] = slots["xmin"] + pad
slots["x_name"] = slots["xmin"] + pad + seed_w
slots["x_score"] = slots["xmax"] - pad

# Connectors: right-angled path from the match's middle to the middle of the slot its winner fills
lookup = matches.set_index([ROUND, MATCH])
path_rows = []
for _, m in matches.iterrows():
    nxt = (m[ROUND] + 1, (m[MATCH] + 1) // 2)
    if nxt not in lookup.index:
        continue
    target = lookup.loc[nxt]
    target_y = target["mid"] + slot_h / 2 if m[MATCH] % 2 == 1 else target["mid"] - slot_h / 2
    elbow = m["x1"] + gap / 2
    for x, y in ((m["x1"], m["mid"]), (elbow, m["mid"]), (elbow, target_y), (target["x0"], target_y)):
        path_rows.append({"x": x, "y": y, "id": f"{m[ROUND]}-{m[MATCH]}", "champ": str(m[WINNER]) == champion})
connectors = pd.DataFrame(path_rows, columns=["x", "y", "id", "champ"])

# The champion's box after the final, reached by a straight line from the final's middle
final_x1 = matches.loc[final_idx, "x1"]
box_x0 = final_x1 + gap
box_mid = matches.loc[final_idx, "mid"]
connectors = pd.concat(
    [connectors, pd.DataFrame({"x": [final_x1, box_x0], "y": [box_mid, box_mid], "id": "final", "champ": True})]
)
connectors["champ"] = connectors["champ"].astype(bool)
champ_box = pd.DataFrame(
    {
        "xmin": [box_x0],
        "xmax": [box_x0 + champ_w],
        "ymin": [box_mid - 1.15 * slot_h],
        "ymax": [box_mid + 1.15 * slot_h],
        "xc": [box_x0 + champ_w / 2],
        "label": ["Champion"],
        "name": [champion],
        "y_label": [box_mid + 0.5 * slot_h],
        "y_name": [box_mid - 0.35 * slot_h],
    }
)

# Tiebreak notes beside their match, on the side its connector leaves free; the final's goes below it,
# because the line to the champion's box leaves it on both sides
level = matches[notes != ""].copy()
is_final = level[ROUND] == n_rounds
heads_up = level[MATCH] % 2 == 0
level["note_y"] = np.select(
    [is_final, heads_up], [level["mid"] - 1.6 * slot_h, level["mid"] - slot_h / 2], level["mid"] + slot_h / 2
)
level["note_x"] = np.where(is_final, level["x0"], level["x1"] + 6)  # clear of the champion's 1.8-wide border
level["note"] = notes[notes != ""]

# Round names above their columns
rounds = pd.DataFrame({"r": range(1, n_rounds + 1)})
rounds["x"] = x_left + (rounds["r"] - 1) * (slot_w + gap) + slot_w / 2
rounds["y"] = PANEL_H - header_h / 2
rounds["label"] = [
    ROUND_NAMES[n_rounds - r] if n_rounds - r < len(ROUND_NAMES) else f"Round of {2 ** (n_rounds - r + 1)}"
    for r in rounds["r"]
]

winners = slots[slots["won"]]
losers = slots[~slots["won"]]
slot_tips = layer_tooltips().title("@team").line("seed|@seed").line("share of the vote|@score %")

title = "bracket-tournament · python · letsplot · anyplot.ai"
plot = (
    ggplot()
    + geom_path(
        aes("x", "y", group="id"), data=connectors[~connectors["champ"]], color=INK_MUTED, size=0.8, tooltips="none"
    )
    + geom_rect(
        aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
        data=slots,
        fill=ELEVATED_BG,
        color=INK_MUTED,
        size=0.5,
        tooltips=slot_tips,
    )
    # The champion's path: its slot in every match and the lines between them, drawn last so nothing covers it
    + geom_path(aes("x", "y", group="id"), data=connectors[connectors["champ"]], color=BRAND, size=1.8, tooltips="none")
    + geom_rect(
        aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
        data=slots[slots["champ"]],
        fill=ELEVATED_BG,
        color=BRAND,
        size=1.6,
        tooltips=slot_tips,
    )
    + geom_rect(
        aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
        data=champ_box,
        fill=ELEVATED_BG,
        color=BRAND,
        size=2.2,
        tooltips="none",
    )
    + geom_text(aes("xc", "y_label", label="label"), data=champ_box, color=INK_SOFT, size=name_px / 2 * 0.9)
    + geom_text(aes("xc", "y_name", label="name"), data=champ_box, color=INK, size=champ_px / 2, fontface="bold")
    # Names and scores: the winner in bold ink, the loser in muted ink at normal weight
    + geom_text(aes("x_seed", "yc", label="seed"), data=slots, color=INK_MUTED, size=seed_px / 2, hjust=0)
    + geom_text(aes("x_name", "yc", label="team"), data=winners, color=INK, size=name_px / 2, hjust=0, fontface="bold")
    + geom_text(
        aes("x_score", "yc", label="score"), data=winners, color=INK, size=name_px / 2, hjust=1, fontface="bold"
    )
    + geom_text(aes("x_name", "yc", label="team"), data=losers, color=INK_MUTED, size=name_px / 2, hjust=0)
    + geom_text(aes("x_score", "yc", label="score"), data=losers, color=INK_MUTED, size=name_px / 2, hjust=1)
    + geom_text(
        aes("note_x", "note_y", label="note"), data=level, color=INK_SOFT, size=note_px / 2, hjust=0, fontface="italic"
    )
    + geom_text(aes("x", "y", label="label"), data=rounds, color=INK, size=head_px / 2, fontface="bold")
    + scale_x_continuous(limits=[-6, PANEL_W + 6], expand=[0, 0])
    + scale_y_continuous(limits=[0, PANEL_H], expand=[0, 0])
    + labs(
        title=title,
        subtitle="An invented public vote for a favourite bird · each score is the species' share of the vote in its match (%)",
    )
    + theme_void()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(color=INK, size=16, face="bold"),
        plot_subtitle=element_text(color=INK_SOFT, size=11),
        plot_margin=[14, 5, 6, 5],
    )
    + ggsize(800, 450)
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
