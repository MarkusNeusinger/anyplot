""" anyplot.ai
fishbone-basic: Fishbone Diagram for Root Cause Analysis (Ishikawa)
Library: pygal 3.1.3 | Python 3.14.11
Quality: 88/100 | Updated: 2026-12-23
"""

import os
import textwrap

import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: one hue per category, in canonical order
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants: text sizes in source pixels and the geometry of the fish
CAUSE_SIZE = 40  # cause and sub-cause labels (pygal value text)
NAME_SIZE = 52  # category names and the problem statement (pygal label text)
CHAR_WIDTH = 0.55  # average glyph width as a share of the font size, slightly generous
SUB_INDENT = 55  # how far a sub-cause's text and dot sit right of its cause's text start
LEAN = 0.32  # horizontal run of a bone per unit of height: bones lean away from the head
PLOT_W, PLOT_H = 3000, 1580  # drawing area of the 3200 x 1800 canvas, in pixels


def text_width(text, size):
    return len(text) * CHAR_WIDTH * size


# Columns: set these to your table's column names
CATEGORY = "Category"  # role: category
CAUSE = "Cause"  # role: cause
SUB_CAUSE = "Sub-cause"  # role: sub_cause

# Data: replace this block with your own table, for example df = pd.read_csv("causes.csv")
PROBLEM = "Inconsistent loaf volume"
rows = [
    ("Ingredients", "Flour protein varies", "supplier lot changes"),
    ("Ingredients", "Old yeast stock", None),
    ("Ingredients", "Water hardness shifts", None),
    ("Equipment", "Oven hot spots", "worn heating element"),
    ("Equipment", "Mixer speed drift", None),
    ("Equipment", "Proofer humidity faults", None),
    ("Method", "Proofing time not fixed", "no timer per batch"),
    ("Method", "Dough rest skipped", None),
    ("Method", "Shaping varies by shift", None),
    ("People", "New staff untrained", "no onboarding checklist"),
    ("People", "Rushed at peak hours", None),
    ("Measurement", "Scales out of calibration", "no calibration log"),
    ("Measurement", "Dough temp not checked", None),
    ("Measurement", "Volume judged by eye", None),
    ("Environment", "Kitchen temp swings", None),
    ("Environment", "Drafts near proofer", "back door left open"),
    ("Environment", "Summer humidity", None),
]
df = pd.DataFrame(rows, columns=[CATEGORY, CAUSE, SUB_CAUSE])

# Plot: one rib per cause, its sub-causes stacked under it, causes kept in the table's order
categories = df[CATEGORY].dropna().unique().tolist()
bones = []
for name in categories:
    group = df[df[CATEGORY] == name]
    causes = []
    for cause, rows_of_cause in group.groupby(CAUSE, sort=False):
        subs = [str(s) for s in rows_of_cause[SUB_CAUSE] if pd.notna(s) and str(s).strip()]
        causes.append({"text": str(cause), "subs": subs, "depth": CAUSE_SIZE * (1.6 + 1.3 * len(subs))})
    bones.append({"name": str(name), "causes": causes, "upper": len(bones) % 2 == 0})

# Bone length on each side: the most crowded bone sets it, the spare height is spread out
SPINE_GAP, RIB_GAP, END_GAP_UP, END_GAP_DOWN = 40, 36, 90, 40
need_up = max(
    [SPINE_GAP + sum(c["depth"] + RIB_GAP for c in b["causes"]) + END_GAP_UP for b in bones if b["upper"]] or [0]
)
need_down = max(
    [SPINE_GAP + sum(c["depth"] + RIB_GAP for c in b["causes"]) + END_GAP_DOWN for b in bones if not b["upper"]] or [0]
)
name_room = 1.2 * NAME_SIZE
spare = max(PLOT_H - need_up - need_down - name_room, 0)
height_up = need_up + spare / 2
height_down = need_down + spare / 2

# Rib length: the cause text plus the dot offset, and on lower bones the lean of the bone beside the text
for b in bones:
    for c in b["causes"]:
        widest = max([text_width(c["text"], CAUSE_SIZE)] + [SUB_INDENT + text_width(s, CAUSE_SIZE) for s in c["subs"]])
        c["length"] = CAUSE_SIZE + widest + (0 if b["upper"] else LEAN * c["depth"]) + 40

# Spine joints: opposite pairs at even spacing, from the left margin to the head
problem_lines = textwrap.wrap(PROBLEM, width=max(len(w) for w in PROBLEM.split()) + 2) or [PROBLEM]
head_w = max(text_width(line, NAME_SIZE) for line in problem_lines) + 2 * CAUSE_SIZE + NAME_SIZE
head_h = NAME_SIZE * (1.25 * len(problem_lines) + 0.9)
head_left = PLOT_W - head_w
pairs = (len(bones) + 1) // 2
first_reach = max(
    LEAN * max(height_up, height_down), *(LEAN * height_up + c["length"] for b in bones[:2] for c in b["causes"])
)
joint_first = first_reach + 20
joint_last = head_left - 130
step = (joint_last - joint_first) / (pairs - 1) if pairs > 1 else 0

# Series order: each bone (cause text in ink), then its sub-cause twigs (sub-cause text in softer ink)
series_colors, series_inks = [], []
for i, b in enumerate(bones):
    series_colors.append(IMPRINT_PALETTE[i])
    series_inks.append(INK)
    if any(c["subs"] for c in b["causes"]):
        series_colors.append(IMPRINT_PALETTE[i])
        series_inks.append(INK_MUTED)

style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=(*series_colors, INK),
    value_colors=(*series_inks, INK),  # explicit ink per series, never pygal's black-or-white pick
    font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    title_font_size=66,
    value_font_size=CAUSE_SIZE,
    value_label_font_size=NAME_SIZE,
    stroke_width=5,
    opacity="1",
)
chart = pygal.XY(
    width=3200,
    height=1800,
    style=style,
    title="fishbone-basic · python · pygal · anyplot.ai",
    show_legend=False,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    print_values=True,
    print_labels=True,
    formatter=lambda value: "",
    allow_interruptions=True,
    dots_size=0,
    margin=40,
    xrange=(0, PLOT_W),
    range=(-height_down - name_room, height_up),
    tooltip_font_size=36,
)

# Each bone is one series: the bone, then its ribs and sub-cause twigs, broken by None
for i, b in enumerate(bones):
    side = 1 if b["upper"] else -1
    height = height_up if b["upper"] else height_down
    joint = joint_first + (i // 2) * step
    end = (joint - LEAN * height, side * height)
    points = [(joint, 0), {"value": end, "label": b["name"], "node": {"r": 12}}]
    ideal = SPINE_GAP + sum(c["depth"] + RIB_GAP for c in b["causes"])
    gap = RIB_GAP + (height - (END_GAP_UP if b["upper"] else END_GAP_DOWN) - ideal) / len(b["causes"])
    level = SPINE_GAP
    twigs = []
    for c in b["causes"]:
        rib_y = level + c["depth"] + gap if b["upper"] else level
        level += c["depth"] + gap
        attach = joint - LEAN * rib_y
        tip = attach - c["length"]
        points += [
            None,
            (attach, side * rib_y),
            {"value": (tip, side * rib_y), "node": {"r": 10}, "formatter": lambda v, t=c["text"]: t},
        ]
        for k, sub in enumerate(c["subs"], start=1):
            # twig drops from the rib to the sub-cause text's mid-line, then steps in to its dot
            row_y = side * rib_y - 1.3 * CAUSE_SIZE * k - CAUSE_SIZE
            sub_x = tip + SUB_INDENT
            twigs += [
                None,
                (tip, side * rib_y),
                (tip, row_y),
                {"value": (sub_x, row_y), "node": {"r": 7}},
                # text-only point: pygal prints the text just below and right of its point
                None,
                {
                    "value": (sub_x - 0.25 * CAUSE_SIZE, row_y + CAUSE_SIZE),
                    "node": {"r": 0},
                    "formatter": lambda v, t=sub: t,
                },
            ]
    chart.add(b["name"], points, stroke_style={"width": 6, "linecap": "round"})
    if twigs:
        chart.add(b["name"], twigs, stroke_style={"width": 4, "linecap": "round"})

# Spine and head: the spine runs into a boxed problem statement
spine_start = joint_first - 0.55 * step if pairs > 1 else joint_first - 400
head_right = head_left + head_w
head = [(spine_start, 0), (head_left, 0), None]
head += [(head_left, -head_h / 2), (head_right, -head_h / 2), (head_right, head_h / 2), (head_left, head_h / 2)]
head += [(head_left, -head_h / 2), None]
line_top = head_h / 2 - 0.5 * NAME_SIZE
for n, line in enumerate(problem_lines):
    anchor_x = head_left + (head_w - text_width(line, NAME_SIZE)) / 2 - CAUSE_SIZE
    anchor_y = line_top - 1.25 * NAME_SIZE * n + 0.83 * CAUSE_SIZE - 0.8 * NAME_SIZE
    head += [{"value": (anchor_x, anchor_y), "label": line, "node": {"r": 0}}, None]
chart.add(PROBLEM, head, stroke_style={"width": 9, "linecap": "round"})

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
