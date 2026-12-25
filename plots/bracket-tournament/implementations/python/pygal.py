""" anyplot.ai
bracket-tournament: Knockout Tournament Bracket with Scores and the Champion's Path
Library: pygal 3.1.3 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-25
"""

import os

import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"  # Imprint palette position 1 — the champion's path is the only coloured element

# Canvas and plot box: with no axes, labels or legend, pygal keeps a 2 % inner pad per side,
# so the x and y ranges below are the plot box in source pixels
WIDTH, HEIGHT, MARGIN = 3200, 1800, 30
TITLE = "Store of the Year Challenge · bracket-tournament · python · pygal · anyplot.ai"
TITLE_FS = round(66 * min(1.0, 67 / len(TITLE)))
PLOT_W = (WIDTH - 2 * MARGIN) / 1.04
PLOT_H = (HEIGHT - 2 * MARGIN - TITLE_FS - 10) / 1.04

# Constants
ROUND_NAMES = {1: "Final", 2: "Semifinals", 4: "Quarterfinals"}  # by the number of matches in a round
NAME_FS, SEED_FS, NOTE_FS, HEAD_FS, CHAMP_FS = 34, 25, 26, 40, 44
CHAR_W = 0.57  # average glyph width of the sans font, in em
SCORES_TEXT = "Mystery-shopper audit score per match (points out of 100)  ·  small numbers: seed by last year's sales"

# Columns: set these to your table's column names
ROUND = "Round"  # role: round
MATCH = "Match"  # role: match
TEAM_A = "Upper store"  # role: team_a
TEAM_B = "Lower store"  # role: team_b
SCORE_A = "Upper score"  # role: score_a
SCORE_B = "Lower score"  # role: score_b
WINNER = "Winner"  # role: winner
TIEBREAK = "Tiebreak"  # role: tiebreak
SEED_A = "Upper seed"  # role: seed_a
SEED_B = "Lower seed"  # role: seed_b

# Data: replace this block with your own table, for example df = pd.read_csv("bracket.csv")
matches = [
    (1, 1, "Harborview", "Elm Row", 88, 71, "Harborview", None, 1, 16),
    (1, 2, "Millbrook", "Cobble Lane", 79, 82, "Cobble Lane", None, 8, 9),
    (1, 3, "Ashford Cross", "Westmoor", 84, 84, "Ashford Cross", "level, won re-audit 90–86", 5, 12),
    (1, 4, "Kestrel Park", "Juniper Square", 86, 77, "Kestrel Park", None, 4, 13),
    (1, 5, "Riverside Mall", "Sutton Heath", 91, 74, "Riverside Mall", None, 3, 14),
    (1, 6, "Northgate Retail Park", "Fenwick Market", 80, 83, "Fenwick Market", None, 6, 11),
    (1, 7, "Brightwater", "Pinegate Centre", 85, 78, "Brightwater", None, 7, 10),
    (1, 8, "Larchmont Plaza", "Old Quarry Road", 89, 76, "Larchmont Plaza", None, 2, 15),
    (2, 1, "Harborview", "Cobble Lane", 87, 85, "Harborview", None, 1, 9),
    (2, 2, "Ashford Cross", "Kestrel Park", 82, 88, "Kestrel Park", None, 5, 4),
    (2, 3, "Riverside Mall", "Fenwick Market", 86, 86, "Fenwick Market", "level, won re-audit 92–89", 3, 11),
    (2, 4, "Brightwater", "Larchmont Plaza", 84, 90, "Larchmont Plaza", None, 7, 2),
    (3, 1, "Harborview", "Kestrel Park", 90, 87, "Harborview", None, 1, 4),
    (3, 2, "Fenwick Market", "Larchmont Plaza", 83, 89, "Larchmont Plaza", None, 11, 2),
    (4, 1, "Harborview", "Larchmont Plaza", 91, 93, "Larchmont Plaza", None, 1, 2),
]
df = pd.DataFrame(matches, columns=[ROUND, MATCH, TEAM_A, TEAM_B, SCORE_A, SCORE_B, WINNER, TIEBREAK, SEED_A, SEED_B])


# Plot: the layout comes from round and match — every match sits centred between its two feeders
def text_point(x, y, size, text):
    """A printed value whose text starts (or ends) at x with its middle at height y."""
    return {"value": (x - NAME_FS, y - 0.35 * size + 4 * NAME_FS / 3), "formatter": lambda _, t=text: t}


placed = df.dropna(subset=[ROUND, MATCH])  # a match without a round or a position has no place
rounds = sorted(placed[ROUND].unique())
n_rounds = len(rounds)
n_slots = 2 ** (n_rounds - 1)  # first-round matches of a full bracket
champion = placed.loc[placed[ROUND].idxmax(), WINNER]
has_seeds = df[[SEED_A, SEED_B]].notna().to_numpy().any()

longest = max(len(str(name)) for name in pd.concat([df[TEAM_A], df[TEAM_B]]))
score_w = CHAR_W * NAME_FS * max(len(str(s)) for s in pd.concat([df[SCORE_A], df[SCORE_B]]))
seed_w = CHAR_W * SEED_FS * 2 + 16 if has_seeds else 0
slot_w = 18 + seed_w + CHAR_W * NAME_FS * longest + 36 + score_w + 18
champ_w = 1.2 * CHAR_W * CHAMP_FS * max(len(str(champion)), 9) + 60  # bold glyphs run about a fifth wider
gap = (PLOT_W - n_rounds * slot_w - champ_w) / n_rounds

top = PLOT_H - 130  # below the subtitle and the round names
pitch = (top - 20) / n_slots
slot_h = min(0.36 * pitch, 2.2 * NAME_FS)


def match_centre(level, match):
    """Height where the two slots of a match meet; level 0 is the first round."""
    return top - (match - 0.5) * pitch * 2**level


slots, links, path = [], [], []
win_names, win_scores, lose_names, lose_scores, seeds, notes, heads = [], [], [], [], [], [], []
for _, row in placed.iterrows():
    level, match = rounds.index(row[ROUND]), int(row[MATCH])
    x0 = level * (slot_w + gap)
    yc = match_centre(level, match)
    for y_top, team, score, seed in (
        (yc + slot_h, row[TEAM_A], row[SCORE_A], row[SEED_A]),
        (yc, row[TEAM_B], row[SCORE_B], row[SEED_B]),
    ):
        y_mid = y_top - slot_h / 2
        box = [(x0, y_top), (x0 + slot_w, y_top), (x0 + slot_w, y_top - slot_h), (x0, y_top - slot_h)]
        (path if pd.notna(team) and team == champion else slots).extend([*box, (x0, y_top), (None, None)])
        won = pd.notna(team) and team == row[WINNER]
        (win_names if won else lose_names).append(text_point(x0 + 18 + seed_w, y_mid, NAME_FS, str(team)))
        (win_scores if won else lose_scores).append(text_point(x0 + slot_w - 18, y_mid, NAME_FS, str(score)))
        if has_seeds and pd.notna(seed):
            seeds.append(text_point(x0 + 18, y_mid, SEED_FS, str(int(seed))))
    if pd.notna(row[TIEBREAK]):
        notes.append(text_point(x0 + 18, yc - slot_h - 0.7 * NOTE_FS, NOTE_FS, str(row[TIEBREAK])))
    # Connector: out of the outer edge where the slots meet, across, then to the middle of the next slot
    x_out, x_in = x0 + slot_w, x0 + slot_w + gap
    if level == n_rounds - 1:
        y_in = yc
    else:
        y_in = match_centre(level + 1, (match + 1) // 2) + (slot_h / 2 if match % 2 else -slot_h / 2)
    line = [(x_out, yc), (x_out + gap / 2, yc), (x_out + gap / 2, y_in), (x_in, y_in), (None, None)]
    (path if row[WINNER] == champion else links).extend(line)

# Champion's box after the final, at the final's height
x_champ = n_rounds * (slot_w + gap)
y_final = match_centre(n_rounds - 1, 1)
path.extend([(x_champ, y_final + slot_h), (x_champ + champ_w, y_final + slot_h)])
path.extend([(x_champ + champ_w, y_final - slot_h), (x_champ, y_final - slot_h), (x_champ, y_final + slot_h)])
champ_text = [text_point(x_champ + 30, y_final - slot_h * 0.3, CHAMP_FS, str(champion))]
notes.append(text_point(x_champ + 30, y_final + slot_h * 0.45, NOTE_FS, "Store of the Year"))

# Round names above their columns, and what the scores count
for level in range(n_rounds):
    n_matches = n_slots // 2**level
    name = ROUND_NAMES.get(n_matches, f"Round of {2 * n_matches}")
    heads.append(text_point(level * (slot_w + gap), top + 60, HEAD_FS, name))
heads.append(text_point(x_champ, top + 60, HEAD_FS, "Champion"))
subtitle = [text_point(0, PLOT_H - 20, NOTE_FS + 6, SCORES_TEXT)]

# Style: one colour per series, in the order they are added below (lines first, then text)
line_series = [("Slots", slots, INK_MUTED), ("Connectors", links, INK_MUTED), ("Champion's path", path, BRAND)]
text_series = [
    ("Advancing name", win_names, INK),
    ("Advancing score", win_scores, INK),
    ("Eliminated name", lose_names, INK_MUTED),
    ("Eliminated score", lose_scores, INK_MUTED),
    ("Seeds", seeds, INK_MUTED),
    ("Round names", heads, INK),
    ("Notes", notes, INK_SOFT),
    ("What the scores count", subtitle, INK_SOFT),
    ("Champion's name", champ_text, INK),
]
series = line_series + text_series
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=tuple(s[2] for s in series),
    value_colors=tuple(s[2] for s in series),
    font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    title_font_size=TITLE_FS,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=NAME_FS,
    stroke_width=3,
    stroke_opacity="1",
    stroke_opacity_hover="1",
)
# Per-series text: bold for the advancing side, scores aligned right, smaller seeds and notes
css = [
    "file://style.css",
    "file://graph.css",
    "inline:.serie-2 .line, .serie-2 .line.active {stroke-width: 8 !important; stroke-linejoin: miter}",
    "inline:.text-overlay .serie-3 text, .text-overlay .serie-4 text, .text-overlay .serie-8 text {font-weight: bold}",
    "inline:.text-overlay .serie-4 text, .text-overlay .serie-6 text {text-anchor: end !important}",
    f"inline:.text-overlay .serie-7 text {{font-size: {SEED_FS}px !important}}",
    f"inline:.text-overlay .serie-8 text {{font-size: {HEAD_FS}px !important}}",
    f"inline:.text-overlay .serie-9 text {{font-size: {NOTE_FS}px !important; font-style: italic}}",
    f"inline:.text-overlay .serie-10 text {{font-size: {NOTE_FS + 6}px !important}}",
    f"inline:.text-overlay .serie-11 text {{font-size: {CHAMP_FS}px !important; font-weight: bold}}",
]

chart = pygal.XY(
    width=WIDTH,
    height=HEIGHT,
    margin=MARGIN,
    title=TITLE,
    style=custom_style,
    css=css,
    xrange=(0, PLOT_W),
    range=(0, PLOT_H),
    show_legend=False,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    print_values=True,
    allow_interruptions=True,
)
for name, values, _ in line_series:
    chart.add(name, values, show_dots=False)
for name, values, _ in text_series:
    chart.add(name, values, stroke=False, dots_size=0)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
