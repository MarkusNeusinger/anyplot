""" anyplot.ai
bracket-tournament: Knockout Tournament Bracket with Scores and the Champion's Path
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-25
"""

import os
import time
from pathlib import Path

import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"  # Imprint palette position 1 — the champion's path is its only use

# Constants
W, H = 3200, 1800  # landscape canvas
ROUND_NAMES = {2: "Final", 4: "Semifinals", 8: "Quarterfinals"}  # by teams left in the round


def as_label(value):
    """A number as slot text, blank when missing."""
    return "" if pd.isna(value) else f"{value:g}"


# Columns: set these to your table's column names
ROUND = "Round"  # role: round
MATCH = "Match"  # role: match
TEAM_A = "Upper variety"  # role: team_a
TEAM_B = "Lower variety"  # role: team_b
SCORE_A = "Upper votes"  # role: score_a
SCORE_B = "Lower votes"  # role: score_b
WINNER = "Winner"  # role: winner
TIEBREAK = "Tiebreak"  # role: tiebreak
SEED_A = "Upper seed"  # role: seed_a
SEED_B = "Lower seed"  # role: seed_b

# Data: replace this block with your own table, for example df = pd.read_csv("bracket.csv")
# An invented heritage-apple tasting cup: each match is a blind tasting by 12 judges
df = pd.DataFrame(
    {
        ROUND: [1, 1, 1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 4],
        MATCH: [1, 2, 3, 4, 5, 6, 7, 8, 1, 2, 3, 4, 1, 2, 1],
        TEAM_A: [
            "Cox's Orange Pippin",
            "Discovery",
            "Blenheim Orange",
            "Bramley's Seedling",
            "Ribston Pippin",
            "Egremont Russet",
            "Worcester Pearmain",
            "Ashmead's Kernel",
            "Cox's Orange Pippin",
            "Braeburn",
            "Ribston Pippin",
            "Spartan",
            "Cox's Orange Pippin",
            "Ribston Pippin",
            "Cox's Orange Pippin",
        ],
        TEAM_B: [
            "Beauty of Bath",
            "James Grieve",
            "Braeburn",
            "Laxton's Superb",
            "Jonagold",
            "Pitmaston Pineapple",
            "Spartan",
            "Court Pendu Plat",
            "James Grieve",
            "Bramley's Seedling",
            "Egremont Russet",
            "Ashmead's Kernel",
            "Bramley's Seedling",
            "Ashmead's Kernel",
            "Ashmead's Kernel",
        ],
        SCORE_A: [9, 6, 5, 8, 7, 10, 4, 9, 8, 5, 6, 3, 7, 4, 5],
        SCORE_B: [3, 6, 7, 4, 5, 2, 8, 3, 4, 7, 6, 9, 5, 8, 7],
        WINNER: [
            "Cox's Orange Pippin",
            "James Grieve",
            "Braeburn",
            "Bramley's Seedling",
            "Ribston Pippin",
            "Egremont Russet",
            "Spartan",
            "Ashmead's Kernel",
            "Cox's Orange Pippin",
            "Bramley's Seedling",
            "Ribston Pippin",
            "Ashmead's Kernel",
            "Cox's Orange Pippin",
            "Ashmead's Kernel",
            "Ashmead's Kernel",
        ],
        TIEBREAK: [None, "5–7 re-taste", None, None, None, None, None, None]
        + [None, None, "8–4 re-taste", None, None, None, None],
        SEED_A: [1, 8, 5, 4, 6, 3, 7, 2, 1, 12, 6, 10, 1, 6, 1],
        SEED_B: [16, 9, 12, 13, 11, 14, 10, 15, 9, 4, 3, 2, 4, 2, 2],
    }
)

# Plot: reads only df and the constants above — every position is computed from round and match
df_layout = df.copy()
df_layout[ROUND] = df[ROUND].rank(method="dense").astype(int)  # rounds as 1, 2, 3 ... in their order
df_layout[MATCH] = (df[MATCH] / df[MATCH].min()).round().astype(int)
n_rounds = int(df_layout[ROUND].max())
first_round_slots = 2 ** (n_rounds - 1)
longest = int(pd.concat([df[TEAM_A], df[TEAM_B]]).astype(str).str.len().max())
has_seeds = SEED_A in df.columns and SEED_B in df.columns

# Layout in canvas pixels (x to the right, y downward from the top of the frame)
frame_w, frame_h = W - 40, H - 130
slot_w = longest * 21 + (66 if has_seeds else 24) + 90  # wide enough for the longest name and its score
gap = 120
pitch_x = slot_w + gap
champ_w = max(slot_w, 460)
top, bottom = 210, frame_h - 30
pitch_y = (bottom - top) / first_round_slots
slot_h = min(68.0, pitch_y * 0.36)

df_layout["x0"] = 30 + (df_layout[ROUND] - 1) * pitch_x
df_layout["x1"] = df_layout["x0"] + slot_w
df_layout["yc"] = top + (df_layout[MATCH] - 0.5) * 2 ** (df_layout[ROUND] - 1) * pitch_y

champion = str(df_layout.loc[df_layout[ROUND] == n_rounds, WINNER].iloc[0])

# Slots: two per match, the upper one ending where the lower one starts
slot_frames = []
for team, score, seed, sign in ((TEAM_A, SCORE_A, SEED_A, -1), (TEAM_B, SCORE_B, SEED_B, 1)):
    part = pd.DataFrame(
        {
            "team": df_layout[team].astype(str),
            "score": df_layout[score].map(as_label),
            "seed": df_layout[seed].map(as_label) if has_seeds else "",
            "x0": df_layout["x0"],
            "x1": df_layout["x1"],
            "y_top": df_layout["yc"] + (sign - 1) / 2 * slot_h,
            "y_mid": df_layout["yc"] + sign * slot_h / 2,
        }
    )
    part["y_bot"] = part["y_top"] + slot_h
    part["won"] = df_layout[team].astype(str) == df_layout[WINNER].astype(str)
    part["round"] = df_layout[ROUND]
    slot_frames.append(part)
slots = pd.concat(slot_frames, ignore_index=True)
slots["color"] = [INK if won else INK_MUTED for won in slots["won"]]
slots["weight"] = ["bold" if won else "normal" for won in slots["won"]]
slots["name_x"] = slots["x0"] + (66 if has_seeds else 24)
slots["seed_x"] = slots["x0"] + 20
slots["score_x"] = slots["x1"] - 24
on_path = slots["team"] == champion

# Connectors: from the meeting point of a match's slots to the middle of the slot its winner fills
next_match = df_layout[[ROUND, MATCH, "yc"]].rename(columns={"yc": "yc_next"})
links = df_layout.copy()
links[ROUND] = df_layout[ROUND] + 1
links[MATCH] = (df_layout[MATCH] + 1) // 2
links["upper"] = df_layout[MATCH] % 2 == 1
links = links.merge(next_match, on=[ROUND, MATCH], how="inner")
links["y_end"] = links["yc_next"] + (links["upper"].map({True: -1, False: 1})) * slot_h / 2
links["x_turn"] = links["x1"] + gap / 2
links["x_end"] = links["x1"] + gap
links["champ"] = links[WINNER].astype(str) == champion

final_row = df_layout[df_layout[ROUND] == n_rounds].iloc[0]
champ_x0 = final_row["x1"] + gap
champ_h = max(slot_h * 2.4, 150)

p = figure(
    width=W,
    height=H,
    title="bracket-tournament · python · bokeh · anyplot.ai",
    toolbar_location=None,
    x_range=Range1d(0, max(frame_w, champ_x0 + champ_w + 30)),
    y_range=Range1d(frame_h, 0),
    min_border_top=110,
    min_border_bottom=20,
    min_border_left=20,
    min_border_right=20,
)

# Neutral connectors first, the champion's path on top
for is_champ, color, width in ((False, INK_SOFT, 3), (True, BRAND, 7)):
    rows = links[links["champ"] == is_champ]
    p.multi_line(
        xs=[[x1, xt, xt, xe] for x1, xt, xe in zip(rows["x1"], rows["x_turn"], rows["x_end"], strict=True)],
        ys=[[yc, yc, ye, ye] for yc, ye in zip(rows["yc"], rows["y_end"], strict=True)],
        line_color=color,
        line_width=width,
        line_alpha=0.55 if not is_champ else 1.0,
        line_join="miter",
    )
p.line(
    x=[final_row["x1"], champ_x0], y=[final_row["yc"], final_row["yc"]], line_color=BRAND, line_width=7, line_cap="butt"
)

# Slots
slot_source = ColumnDataSource(slots)
slot_glyph = p.quad(
    left="x0",
    right="x1",
    top="y_top",
    bottom="y_bot",
    source=slot_source,
    fill_color=ELEVATED_BG,
    line_color=INK_SOFT,
    line_alpha=0.6,
    line_width=2,
)
p.quad(
    left="x0",
    right="x1",
    top="y_top",
    bottom="y_bot",
    source=ColumnDataSource(slots[on_path]),
    fill_color=BRAND,
    fill_alpha=0.12,
    line_color=BRAND,
    line_width=6,
)

# Slot text: seed, name and score, winner bold in ink and loser muted
if has_seeds:
    p.text(
        x="seed_x",
        y="y_mid",
        text="seed",
        source=slot_source,
        text_font_size="22pt",
        text_color=INK_MUTED,
        text_baseline="middle",
    )
for column, x, align in (("team", "name_x", "left"), ("score", "score_x", "right")):
    p.text(
        x=x,
        y="y_mid",
        text=column,
        source=slot_source,
        text_font_size="27pt",
        text_color="color",
        text_font_style="weight",
        text_align=align,
        text_baseline="middle",
    )

# Decision of a level match, written directly below it
level = df_layout[df_layout[TIEBREAK].notna() & (df_layout[TIEBREAK].astype(str) != "")] if TIEBREAK in df else []
if len(level):
    p.text(
        x=level["x1"] - 24,
        y=level["yc"] + slot_h + 8,
        text=[f"level · {decision}" for decision in level[TIEBREAK].astype(str)],
        text_font_size="20pt",
        text_font_style="italic",
        text_color=INK_SOFT,
        text_align="right",
        text_baseline="top",
    )

# Champion's box after the final
p.quad(
    left=[champ_x0],
    right=[champ_x0 + champ_w],
    top=[final_row["yc"] - champ_h / 2],
    bottom=[final_row["yc"] + champ_h / 2],
    fill_color=BRAND,
    fill_alpha=0.16,
    line_color=BRAND,
    line_width=7,
)
p.text(
    x=[champ_x0 + champ_w / 2],
    y=[final_row["yc"] - champ_h * 0.2],
    text=["CHAMPION"],
    text_font_size="24pt",
    text_color=INK_SOFT,
    text_align="center",
    text_baseline="middle",
)
p.text(
    x=[champ_x0 + champ_w / 2],
    y=[final_row["yc"] + champ_h * 0.18],
    text=[champion],
    text_font_size="32pt",
    text_font_style="bold",
    text_color=INK,
    text_align="center",
    text_baseline="middle",
)

# Round names above their columns, and what the scores count
round_x = [30 + (r - 1) * pitch_x + slot_w / 2 for r in range(1, n_rounds + 1)]
round_labels = [
    ROUND_NAMES.get(2 ** (n_rounds - r + 1), f"Round of {2 ** (n_rounds - r + 1)}") for r in range(1, n_rounds + 1)
]
p.text(
    x=round_x + [champ_x0 + champ_w / 2],
    y=[top - 50] * (n_rounds + 1),
    text=round_labels + ["Champion"],
    text_font_size="30pt",
    text_font_style="bold",
    text_color=INK_SOFT,
    text_align="center",
    text_baseline="middle",
)
p.text(
    x=[30],
    y=[40],
    text=[
        "Heritage Apple Tasting Cup — scores are votes of a 12-judge blind tasting panel; a level vote is settled by a re-taste"
    ],
    text_font_size="28pt",
    text_color=INK_SOFT,
    text_baseline="middle",
)

# Hover box: an HTML card in the variety names' size and the page's own colors (it covers the box's padding)
card = (
    f"<div style='margin:-6px;padding:16px 22px;font-size:27pt;line-height:1.5;color:{INK};"
    f"background:{ELEVATED_BG};border:2px solid {INK_MUTED}'>"
    "<b>@team</b><br>Seed @seed · Votes @score</div>"
)
p.add_tools(HoverTool(renderers=[slot_glyph], tooltips=card))

# Style
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.text_font_style = "bold"
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None
p.axis.visible = False
p.grid.visible = False

# Save
output_file(f"plot-{THEME}.html")
save(p)

opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={W},{H}",
    "--hide-scrollbars",
):
    opts.add_argument(arg)
driver = webdriver.Chrome(options=opts)
driver.set_window_size(W, H)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
