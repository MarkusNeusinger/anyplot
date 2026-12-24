""" anyplot.ai
sequence-diagram-uml: Sequence Diagram with Lifelines, Messages and Activation Bars (UML)
Library: pygal 3.1.3 | Python 3.14.11
Quality: 85/100 | Created: 2026-12-24
"""

import os

import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: one color per participant, in order of first appearance
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: geometry of the drawing in canvas pixels
WIDTH, HEIGHT = 3200, 1800
MARGIN = 40
TITLE_GAP = 68  # room pygal keeps for the title above the plot box
FONT_SIZE = 40  # message texts, participant names and key labels
CHAR_W = 0.6  # DejaVu Sans Mono advance per character, in em
BAR_W = 34
HEAD_L, HEAD_H = 30, 13  # arrowhead length and half height
BOX_H = 110
SELF_DROP, SELF_END = 0.25, 0.6  # self call: the loop returns and the nested bar ends, in step gaps below the call
LINE_W = 5
CALL, ASYNC, REPLY = "call", "async", "reply"  # the three UML message kinds
KEY_ITEMS = [("call (sender waits)", CALL), ("async message", ASYNC), ("reply", REPLY)]

# Columns: set these to your table's column names
STEP = "Step"  # role: step
SENDER = "Sender"  # role: sender
RECEIVER = "Receiver"  # role: receiver
MESSAGE = "Message"  # role: message
KIND = "Kind"  # role: kind
REPLY_TO = "Reply to step"  # role: reply_to

# Data: replace this block with your own table, for example df = pd.read_csv("messages.csv")
df = pd.DataFrame(
    [
        (1, "Phone app", "Garden hub", "start watering", "call", None),
        (2, "Garden hub", "Garden hub", "load bed plan", "call", None),
        (3, "Garden hub", "Weather feed", "get rain forecast", "call", None),
        (4, "Weather feed", "Garden hub", "no rain tonight", "reply", 3),
        (5, "Garden hub", "Soil sensor", "read moisture", "call", None),
        (6, "Soil sensor", "Garden hub", "moisture 18 %", "reply", 5),
        (7, "Garden hub", "Water valve", "open bed 2", "call", None),
        (8, "Water valve", "Water valve", "check pressure", "call", None),
        (9, "Water valve", "Pump", "start pump", "call", None),
        (10, "Pump", "Water valve", "pump running", "reply", 9),
        (11, "Water valve", "Garden hub", "valve open", "reply", 7),
        (12, "Garden hub", "Pump", "log run start", "async", None),
        (13, "Garden hub", "Phone app", "watering started", "reply", 1),
    ],
    columns=[STEP, SENDER, RECEIVER, MESSAGE, KIND, REPLY_TO],
)

# Plot: reads only df and the constants above
rows = df.sort_values(STEP, kind="stable", na_position="last").reset_index(drop=True)
rows[MESSAGE] = rows[MESSAGE].fillna("").astype(str)
rows[SENDER] = rows[SENDER].fillna("(unnamed)").astype(str)
rows[RECEIVER] = rows[RECEIVER].fillna("(unnamed)").astype(str)
kinds = rows[KIND].fillna(CALL).astype(str).str.lower()
position_of_step = {step: i for i, step in enumerate(rows[STEP]) if pd.notna(step)}
participants = list(dict.fromkeys(name for pair in zip(rows[SENDER], rows[RECEIVER], strict=True) for name in pair))

plot_w, plot_h = WIDTH - 2 * MARGIN, HEIGHT - 2 * MARGIN - TITLE_GAP
spacing = plot_w / len(participants)
lifeline_x = {name: spacing * (i + 0.5) for i, name in enumerate(participants)}
first_y, key_y = BOX_H + 90, plot_h - 40
step_gap = (key_y - 110 - first_y) / max(len(rows) - 0.4, 1)
message_y = [first_y + i * step_gap for i in range(len(rows))]
lifeline_end = message_y[-1] + 0.65 * step_gap

# Activation bars: a call opens a bar on its receiver, its reply closes it; async and self calls get short bars
bars, open_bars, bar_of_call = [], {name: [] for name in participants}, {}
for i, row in rows.iterrows():
    y, sender, receiver = message_y[i], row[SENDER], row[RECEIVER]
    if kinds[i] == REPLY:
        call_pos = position_of_step.get(row[REPLY_TO])
        bar = bar_of_call.pop(call_pos, None) if call_pos is not None else None
        if bar is None and open_bars[sender]:
            bar = open_bars[sender][-1]
        if bar is not None:
            bar["bottom"] = y
            open_bars[bar["who"]].remove(bar)
    elif sender == receiver:
        bars.append(
            {
                "who": sender,
                "top": y + (SELF_DROP - 0.1) * step_gap,
                "bottom": y + SELF_END * step_gap,
                "depth": len(open_bars[sender]),
            }
        )
    elif kinds[i] == ASYNC:
        bars.append({"who": receiver, "top": y, "bottom": y + 0.55 * step_gap, "depth": len(open_bars[receiver])})
    else:
        bar = {"who": receiver, "top": y, "bottom": None, "depth": len(open_bars[receiver])}
        bars.append(bar)
        open_bars[receiver].append(bar)
        bar_of_call[i] = bar
for bar in bars:
    if bar["bottom"] is None:
        bar["bottom"] = lifeline_end - 0.3 * step_gap


def bar_edge(name, y, toward_x):
    """x where an arrow meets the participant at height y: the edge of its innermost running bar, or the lifeline."""
    running = [b for b in bars if b["who"] == name and b["top"] - 1 <= y <= b["bottom"] + 1]
    if not running:
        return lifeline_x[name]
    center = lifeline_x[name] + max(b["depth"] for b in running) * BAR_W / 2
    return center + BAR_W / 2 if toward_x > center else center - BAR_W / 2


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]


def text_w(text):
    return len(text) * CHAR_W * FONT_SIZE


# Messages: line runs, arrowheads, texts and the page-colored patches that interrupt lifelines behind texts
solid, dashed, filled_heads, open_heads, labels, patches = [], [], [], [], [], []
for i, row in rows.iterrows():
    y, sender, receiver, text = message_y[i], row[SENDER], row[RECEIVER], row[MESSAGE]
    if sender == receiver:
        x0 = bar_edge(sender, y, lifeline_x[sender] + spacing)
        y1 = y + SELF_DROP * step_gap
        x1 = bar_edge(sender, y1, lifeline_x[sender] + spacing)
        loop_x = x1 + 90
        solid += [(x0, y), (loop_x, y), (loop_x, y1), (x1 + HEAD_L, y1), (None, None)]
        filled_heads.append([(x1, y1), (x1 + HEAD_L, y1 - HEAD_H), (x1 + HEAD_L, y1 + HEAD_H), (x1, y1)])
        text_x, text_y = loop_x + 20 + text_w(text) / 2, (y + y1) / 2 + FONT_SIZE * 0.35
    else:
        x0 = bar_edge(sender, y, lifeline_x[receiver])
        x1 = bar_edge(receiver, y, lifeline_x[sender])
        sign = 1 if x1 > x0 else -1
        base = x1 - sign * HEAD_L
        if kinds[i] == REPLY:
            dashed += [(x0, y), (x1 - sign * 3, y), (None, None)]
        else:
            solid += [(x0, y), (base if kinds[i] == CALL else x1 - sign * 3, y), (None, None)]
        if kinds[i] == CALL:
            filled_heads.append([(x1, y), (base, y - HEAD_H), (base, y + HEAD_H), (x1, y)])
        else:
            open_heads += [(base, y - HEAD_H), (x1, y), (base, y + HEAD_H), (None, None)]
        text_x, text_y = (x0 + x1) / 2, y - 16
    labels.append({"value": (text_x, text_y), "label": text})
    half = text_w(text) / 2 + 10
    patches.append(rect(text_x - half, text_y - FONT_SIZE * 0.85, text_x + half, text_y + FONT_SIZE * 0.3))

# Key below the diagram: a short sample of each line and arrowhead
sample_l = 150
key_widths = [sample_l + 30 + text_w(name) for name, _ in KEY_ITEMS]
key_x = (plot_w - sum(key_widths) - 120 * (len(KEY_ITEMS) - 1)) / 2
for (name, kind), item_w in zip(KEY_ITEMS, key_widths, strict=True):
    x1 = key_x + sample_l
    if kind == REPLY:
        dashed += [(key_x, key_y), (x1 - 3, key_y), (None, None)]
    else:
        solid += [(key_x, key_y), (x1 - HEAD_L if kind == CALL else x1 - 3, key_y), (None, None)]
    if kind == CALL:
        filled_heads.append([(x1, key_y), (x1 - HEAD_L, key_y - HEAD_H), (x1 - HEAD_L, key_y + HEAD_H), (x1, key_y)])
    else:
        open_heads += [(x1 - HEAD_L, key_y - HEAD_H), (x1, key_y), (x1 - HEAD_L, key_y + HEAD_H), (None, None)]
    labels.append({"value": (x1 + 30 + text_w(name) / 2, key_y + FONT_SIZE * 0.35), "label": name})
    key_x += item_w + 120

# Name boxes, colored border per participant
box_w = {name: min(spacing - 40, text_w(name) + 70) for name in participants}
boxes = {name: rect(x - box_w[name] / 2, 0, x + box_w[name] / 2, BOX_H) for name, x in lifeline_x.items()}
box_fills = [rect(x - box_w[name] / 2 + 6, 6, x + box_w[name] / 2 - 6, BOX_H - 6) for name, x in lifeline_x.items()]
for name, x in lifeline_x.items():
    labels.append({"value": (x, BOX_H / 2 + FONT_SIZE * 0.35), "label": name})


def shapes(polygons):
    """One fill series from several polygons: (x, None) breaks keep pygal's fill closures apart."""
    points = [(0, None)]
    for polygon in polygons:
        points += polygon + [(0, None)]
    return points


# Layers in drawing order: (color, points, stroke style); FILL marks filled shapes, None the text layer
FILL = {"width": "0px"}
color_of = {name: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, name in enumerate(participants)}
layers = [
    (
        INK_SOFT,
        [p for x in lifeline_x.values() for p in [(x, BOX_H), (x, lifeline_end), (None, None)]],
        {"width": 3.5, "dasharray": "14,12"},
    ),
    (PAGE_BG, shapes(patches), FILL),
]
for depth in sorted({b["depth"] for b in bars}):
    level = [b for b in bars if b["depth"] == depth]
    if depth:
        layers.append(
            (
                INK,
                shapes(
                    rect(
                        lifeline_x[b["who"]] + depth * BAR_W / 2 - BAR_W / 2 - 3,
                        b["top"] - 3,
                        lifeline_x[b["who"]] + depth * BAR_W / 2 + BAR_W / 2 + 3,
                        b["bottom"] + 3,
                    )
                    for b in level
                ),
                FILL,
            )
        )
    for name in participants:
        mine = [b for b in level if b["who"] == name]
        if mine:
            cx = lifeline_x[name] + depth * BAR_W / 2
            layers.append(
                (
                    color_of[name],
                    shapes(rect(cx - BAR_W / 2, b["top"], cx + BAR_W / 2, b["bottom"]) for b in mine),
                    FILL,
                )
            )
layers += [
    (INK, solid, {"width": LINE_W}),
    (INK, dashed, {"width": LINE_W, "dasharray": "18,12"}),
    (INK, shapes(filled_heads), FILL),
    (INK, open_heads, {"width": LINE_W, "linejoin": "miter"}),
]
layers += [(color_of[name], shapes([boxes[name]]), FILL) for name in participants]
layers += [(ELEVATED_BG, shapes(box_fills), FILL), (INK, labels, None)]

style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_SOFT,
    colors=[color for color, _, _ in layers],
    value_colors=[INK] * len(layers),
    font_family="DejaVu Sans Mono, monospace",
    title_font_size=58,
    value_label_font_size=FONT_SIZE,
    value_font_size=0,
    opacity="1",
    stroke_opacity="1",
    stroke_opacity_hover="1",
    stroke_width="inherit",  # each series keeps the width of its own stroke_style
    stroke_width_hover="inherit",
    opacity_hover="1",
)

title = "Evening Garden Watering · sequence-diagram-uml · python · pygal · anyplot.ai"
chart = pygal.XY(
    width=WIDTH,
    height=HEIGHT,
    style=style,
    title=title,
    margin=MARGIN,
    xrange=(0, plot_w),
    range=(0, plot_h),
    inverse_y_axis=True,
    show_legend=False,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    print_labels=True,
    css=["file://style.css", "file://graph.css", "inline:.text-overlay text.label { text-anchor: middle; }"],
)
for k, (_, points, stroke_style) in enumerate(layers):
    chart.add(
        f"layer {k}",
        points,
        stroke=stroke_style is not None,
        show_dots=stroke_style is None,
        dots_size=0,
        fill=stroke_style is FILL,
        stroke_style=stroke_style,
        allow_interruptions=True,
    )

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
