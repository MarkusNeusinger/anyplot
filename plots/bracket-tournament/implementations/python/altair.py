"""anyplot.ai
bracket-tournament: Knockout Tournament Bracket with Scores and the Champion's Path
Library: altair 6.3.0 | Python 3.14.11
Quality: pending | Created: 2026-12-25
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: the champion's path is the only use of brand green
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]

# Constants
SCORE_UNIT = "member votes"  # what the scores count, shown in the subtitle
SLOT_H = 0.36  # height of one slot, in units of the first-round match pitch
SLOT_W = 1.0  # width of every slot
COL_GAP = 0.26  # horizontal gap between rounds, where the connectors run
LATE_ROUND_NAMES = ["Final", "Semifinals", "Quarterfinals"]  # by rounds still to play after it

# Columns: set these to your table's column names
ROUND = "Round"  # role: round
MATCH = "Match"  # role: match
TEAM_A = "Upper entry"  # role: team_a
TEAM_B = "Lower entry"  # role: team_b
SCORE_A = "Upper votes"  # role: score_a
SCORE_B = "Lower votes"  # role: score_b
WINNER = "Winner"  # role: winner
TIEBREAK = "Tiebreak"  # role: tiebreak
SEED_A = "Upper seed"  # role: seed_a
SEED_B = "Lower seed"  # role: seed_b

# Data: replace this block with your own table, for example df = pd.read_csv("bracket.csv")
# A garden club's favourite-houseplant vote: 16 plants seeded by last year's ranking
matches = [
    (1, 1, "Monstera", "Air Plant", 24, 6, "Monstera", "", 1, 16),
    (1, 2, "Spider Plant", "Rubber Plant", 14, 16, "Rubber Plant", "", 8, 9),
    (1, 3, "Peace Lily", "Aloe Vera", 13, 17, "Aloe Vera", "", 5, 12),
    (1, 4, "Fiddle-leaf Fig", "Jade Plant", 19, 11, "Fiddle-leaf Fig", "", 4, 13),
    (1, 5, "Pothos", "Bird of Paradise", 21, 9, "Pothos", "", 3, 14),
    (1, 6, "ZZ Plant", "String of Pearls", 18, 12, "ZZ Plant", "", 6, 11),
    (1, 7, "Calathea", "Boston Fern", 12, 18, "Boston Fern", "", 7, 10),
    (1, 8, "Snake Plant", "Prayer Plant", 22, 8, "Snake Plant", "", 2, 15),
    (2, 1, "Monstera", "Rubber Plant", 20, 10, "Monstera", "", 1, 9),
    (2, 2, "Aloe Vera", "Fiddle-leaf Fig", 15, 15, "Fiddle-leaf Fig", "14–16 in re-vote", 12, 4),
    (2, 3, "Pothos", "ZZ Plant", 13, 17, "ZZ Plant", "", 3, 6),
    (2, 4, "Boston Fern", "Snake Plant", 11, 19, "Snake Plant", "", 10, 2),
    (3, 1, "Monstera", "Fiddle-leaf Fig", 17, 13, "Monstera", "", 1, 4),
    (3, 2, "ZZ Plant", "Snake Plant", 12, 18, "Snake Plant", "", 6, 2),
    (4, 1, "Monstera", "Snake Plant", 13, 17, "Snake Plant", "", 1, 2),
]
df = pd.DataFrame(matches, columns=[ROUND, MATCH, TEAM_A, TEAM_B, SCORE_A, SCORE_B, WINNER, TIEBREAK, SEED_A, SEED_B])

# Plot: reads only df and the constants above
# Layout from round and match: round r sits in column r, match m of round r is centred at
# (m - 0.5) * 2^(r-1), which is exactly between the two matches that feed it
layout = df.dropna(subset=[ROUND, MATCH]).copy()  # a match without a position cannot be placed
layout["r"] = layout[ROUND].rank(method="dense").astype(int)
layout["m"] = layout[MATCH].astype(int)
n_rounds = int(layout["r"].max())
layout["yc"] = (layout["m"] - 0.5) * 2.0 ** (layout["r"] - 1)
layout["x0"] = (layout["r"] - 1) * (SLOT_W + COL_GAP)
layout["x1"] = layout["x0"] + SLOT_W
layout["winner_name"] = layout[WINNER]

final = layout.loc[layout["r"] == n_rounds].iloc[0]
champion = final[WINNER]

# One row per slot: the upper slot sits directly above the lower one, touching it
slot_rows = []
for side, team, score, seed in ((0, TEAM_A, SCORE_A, SEED_A), (1, TEAM_B, SCORE_B, SEED_B)):
    part = pd.DataFrame(
        {
            "r": layout["r"],
            "m": layout["m"],
            "team": layout[team].fillna("").astype(str),
            "score": layout[score].map(lambda v: "" if pd.isna(v) else f"{v:g}"),
            "seed": layout[seed].map(lambda v: "" if pd.isna(v) else f"{v:g}") if seed in layout else "",
            "x0": layout["x0"],
            "x1": layout["x1"],
            "y0": layout["yc"] - SLOT_H + side * SLOT_H,
            "won": (layout[team] == layout[WINNER]).fillna(False).astype(bool),
        }
    )
    slot_rows.append(part)
slots = pd.concat(slot_rows, ignore_index=True)
slots["y1"] = slots["y0"] + SLOT_H
slots["ym"] = slots["y0"] + SLOT_H / 2
slots["on_path"] = slots["team"] == champion
slots["fill"] = np.where(slots["on_path"], BRAND, ELEVATED_BG)
slots["stroke"] = np.where(slots["on_path"], BRAND, INK_MUTED)
slots["name_x"] = slots["x0"] + np.where(slots["seed"] != "", 0.17, 0.06)
slots["seed_x"] = slots["x0"] + 0.06
slots["score_x"] = slots["x1"] - 0.06
slots["ink"] = np.where(slots["won"], INK, INK_MUTED)
slots = slots.sort_values("on_path")  # champion's borders drawn last, never covered

# Right-angled connectors: out of the match where its slots meet, across, down or up,
# and into the middle of the slot its winner fills (odd matches feed the upper slot)
targets = layout.set_index(["r", "m"])["yc"]
segments = []
for row in layout.itertuples():
    key = (row.r + 1, int(np.ceil(row.m / 2)))
    if key not in targets.index:
        continue
    y_target = targets[key] - SLOT_H / 2 if row.m % 2 == 1 else targets[key] + SLOT_H / 2
    x_mid = row.x1 + COL_GAP / 2
    x_next = row.x1 + COL_GAP
    path = bool(pd.notna(row.winner_name) and row.winner_name == champion)
    segments += [
        (row.x1, row.yc, x_mid, row.yc, path),
        (x_mid, row.yc, x_mid, y_target, path),
        (x_mid, y_target, x_next, y_target, path),
    ]

# Champion's box after the final, joined to the final at the height where its slots meet
box_x0 = final["x1"] + COL_GAP
box_x1 = box_x0 + SLOT_W
segments.append((final["x1"], final["yc"], box_x0, final["yc"], True))
lines = pd.DataFrame(segments, columns=["x", "y", "x2", "y2", "on_path"]).sort_values("on_path")
lines["stroke"] = np.where(lines["on_path"], BRAND, INK_MUTED)
lines["width"] = np.where(lines["on_path"], 3.0, 1.4)

champ = pd.DataFrame(
    {
        "x0": [box_x0],
        "x1": [box_x1],
        "y0": [final["yc"] - SLOT_H * 1.1],
        "y1": [final["yc"] + SLOT_H * 1.1],
        "xm": [(box_x0 + box_x1) / 2],
        "label_y": [final["yc"] - SLOT_H * 0.45],
        "name_y": [final["yc"] + SLOT_H * 0.35],
        "label": ["Champion"],
        "name": [champion],
    }
)

# Round names above their columns, counted back from the final
rounds_to_go = n_rounds - np.arange(1, n_rounds + 1)
round_names = [LATE_ROUND_NAMES[k] if k < len(LATE_ROUND_NAMES) else f"Round of {2 ** (k + 1)}" for k in rounds_to_go]
headers = pd.DataFrame(
    {
        "x": [(r - 1) * (SLOT_W + COL_GAP) + SLOT_W / 2 for r in range(1, n_rounds + 1)] + [champ["xm"].iloc[0]],
        "label": round_names + ["Champion"],
    }
)
y_top = -0.55
headers["y"] = slots["y0"].min() - 0.27  # just above the first boxes, clear of their borders

# Level scores: how the match was decided, right under its score
notes = layout.loc[layout[TIEBREAK].fillna("").astype(str) != ""].copy() if TIEBREAK in layout else layout.iloc[0:0]
notes["x"] = notes["x1"]
notes["y"] = notes["yc"] + SLOT_H + 0.05
notes["label"] = notes[TIEBREAK].astype(str) if TIEBREAK in notes else ""

# Shared scales: positions in layout units, no axes
y_bottom = 2.0 ** (n_rounds - 1) + 0.05
x_scale = alt.Scale(domain=[-0.02, box_x1 + 0.02], nice=False, zero=False)
y_scale = alt.Scale(domain=[y_top, y_bottom], nice=False, zero=False, reverse=True)
X = alt.X("x0:Q", scale=x_scale, axis=None)
Y = alt.Y("y0:Q", scale=y_scale, axis=None)

connectors = (
    alt.Chart(lines)
    .mark_rule(strokeCap="square")
    .encode(
        x=alt.X("x:Q", scale=x_scale, axis=None),
        y=alt.Y("y:Q", scale=y_scale, axis=None),
        x2="x2:Q",
        y2="y2:Q",
        color=alt.Color("stroke:N", scale=None),
        strokeWidth=alt.StrokeWidth("width:Q", scale=None),
    )
)

slot_tip = [alt.Tooltip("team:N", title="Entry"), alt.Tooltip("score:N", title=SCORE_UNIT.capitalize())]
slot_boxes = (
    alt.Chart(slots)
    .mark_rect()
    .encode(
        x=X,
        x2="x1:Q",
        y=Y,
        y2="y1:Q",
        fill=alt.Fill("fill:N", scale=None),
        fillOpacity=alt.condition(alt.datum.on_path, alt.value(0.16), alt.value(1.0)),
        stroke=alt.Stroke("stroke:N", scale=None),
        strokeWidth=alt.condition(alt.datum.on_path, alt.value(2.6), alt.value(1.0)),
        tooltip=slot_tip,
    )
)

# The text layers carry the same tooltip, so the hover box opens over seed, name and score too
slot_base = alt.Chart(slots).encode(
    y=alt.Y("ym:Q", scale=y_scale, axis=None), color=alt.Color("ink:N", scale=None), tooltip=slot_tip
)
seeds = slot_base.mark_text(align="left", baseline="middle", fontSize=8).encode(
    x=alt.X("seed_x:Q", scale=x_scale, axis=None), text="seed:N", color=alt.value(INK_MUTED)
)
names_won = (
    slot_base.transform_filter(alt.datum.won)
    .mark_text(align="left", baseline="middle", fontSize=10.5, fontWeight="bold")
    .encode(x=alt.X("name_x:Q", scale=x_scale, axis=None), text="team:N")
)
names_lost = (
    slot_base.transform_filter(~alt.datum.won)
    .mark_text(align="left", baseline="middle", fontSize=10.5)
    .encode(x=alt.X("name_x:Q", scale=x_scale, axis=None), text="team:N")
)
scores_won = (
    slot_base.transform_filter(alt.datum.won)
    .mark_text(align="right", baseline="middle", fontSize=10.5, fontWeight="bold")
    .encode(x=alt.X("score_x:Q", scale=x_scale, axis=None), text="score:N")
)
scores_lost = (
    slot_base.transform_filter(~alt.datum.won)
    .mark_text(align="right", baseline="middle", fontSize=10.5)
    .encode(x=alt.X("score_x:Q", scale=x_scale, axis=None), text="score:N")
)

tiebreaks = (
    alt.Chart(notes[["x", "y", "label"]])
    .mark_text(align="right", baseline="top", fontSize=8.5, fontStyle="italic", color=INK_SOFT)
    .encode(x=alt.X("x:Q", scale=x_scale, axis=None), y=alt.Y("y:Q", scale=y_scale, axis=None), text="label:N")
)

champ_box = (
    alt.Chart(champ)
    .mark_rect(fill=BRAND, fillOpacity=0.16, stroke=BRAND, strokeWidth=3)
    .encode(x=X, x2="x1:Q", y=Y, y2="y1:Q")
)
champ_label = (
    alt.Chart(champ)
    .mark_text(baseline="middle", fontSize=9, color=INK_SOFT)
    .encode(x=alt.X("xm:Q", scale=x_scale, axis=None), y=alt.Y("label_y:Q", scale=y_scale, axis=None), text="label:N")
)
champ_name = (
    alt.Chart(champ)
    .mark_text(baseline="middle", fontSize=13, fontWeight="bold", color=INK)
    .encode(x=alt.X("xm:Q", scale=x_scale, axis=None), y=alt.Y("name_y:Q", scale=y_scale, axis=None), text="name:N")
)

round_headers = (
    alt.Chart(headers)
    .mark_text(baseline="middle", fontSize=11, fontWeight="bold", color=INK_SOFT)
    .encode(x=alt.X("x:Q", scale=x_scale, axis=None), y=alt.Y("y:Q", scale=y_scale, axis=None), text="label:N")
)

title = "Favorite Houseplant Vote · bracket-tournament · python · altair · anyplot.ai"
title_size = round(16 * min(1.0, 67 / len(title)))
chart = (
    alt.layer(
        connectors,
        slot_boxes,
        seeds,
        names_won,
        names_lost,
        scores_won,
        scores_lost,
        tiebreaks,
        champ_box,
        champ_label,
        champ_name,
        round_headers,
    )
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            title,
            subtitle=f"Scores are {SCORE_UNIT} · small numbers are seeds · green traces the champion's path",
            fontSize=title_size,
            subtitleFontSize=11,
            anchor="start",
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_title(color=INK, subtitleColor=INK_SOFT)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
# The hover box takes vega-tooltip's light or dark theme to match the page
chart.save(f"plot-{THEME}.html", embed_options={"tooltip": {"theme": THEME}})
