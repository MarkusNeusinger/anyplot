""" anyplot.ai
fishbone-basic: Fishbone Diagram for Root Cause Analysis (Ishikawa)
Library: altair 6.3.0 | Python 3.14.11
Quality: 85/100 | Created: 2026-12-22
"""

import os
import textwrap

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: one colour per category bone, in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: the effect at the head and the layout of the skeleton (view pixels)
PROBLEM = "Checkout API p99 latency above 2 s"
BONE_HEIGHT = 165  # vertical reach of each bone from the spine
BONE_LEAN = 70  # horizontal lean of a bone away from the head
RIB_LENGTH = 26  # length of a cause rib
CAUSE_FONT = 11
SUB_FONT = 10
CATEGORY_FONT = 13
HEAD_FONT = 13
CHAR_WIDTH = 0.56  # average glyph width as a share of the font size

# Columns: set these to your table's column names
CATEGORY = "Category"  # role: category
CAUSE = "Cause"  # role: cause
SUB_CAUSE = "Sub-cause"  # role: sub_cause

# Data: replace this block with your own table, for example df = pd.read_csv("incident_causes.csv")
rows = [
    ("Infrastructure", "Node pool at 95% CPU", "Autoscaler max too low"),
    ("Infrastructure", "Noisy neighbour VM", None),
    ("Infrastructure", "Disk IOPS throttled", None),
    ("Database", "Missing index on orders", None),
    ("Database", "Lock contention at peak", "Long batch transactions"),
    ("Database", "Replica lag", None),
    ("Code", "N+1 query in cart view", "ORM lazy loading"),
    ("Code", "Retry storm on timeouts", None),
    ("Code", "Unbounded session cache", None),
    ("Network", "Slow DNS resolution", None),
    ("Network", "TLS handshake overhead", "Keep-alive disabled"),
    ("Process", "Load test skipped", "Release deadline pressure"),
    ("Process", "Canary stage too short", None),
    ("Process", "No rollback runbook", None),
    ("Monitoring", "Alert threshold too lax", None),
    ("Monitoring", "No p99 dashboard", None),
    ("Monitoring", "Traces sampled at 1%", None),
    ("Monitoring", "On-call not paged", None),
]
df = pd.DataFrame(rows, columns=[CATEGORY, CAUSE, SUB_CAUSE])

# Plot: reads only df and the constants above
categories = list(dict.fromkeys(df[CATEGORY]))
label_widths = [
    len(str(text)) * CHAR_WIDTH * size
    for column, size in ((CAUSE, CAUSE_FONT), (SUB_CAUSE, SUB_FONT))
    for text in df[column].dropna()
]
slot_spacing = max(label_widths) + RIB_LENGTH + 40  # room for the widest label between two bones

head_text = textwrap.wrap(PROBLEM, 18)
head_width = max(len(line) for line in head_text) * CHAR_WIDTH * HEAD_FONT + 30
head_height = len(head_text) * HEAD_FONT * 1.3 + 26
head_left = 30

segments, labels = [], []
for i, category in enumerate(categories):
    side = 1 if i % 2 == 0 else -1  # opposite pairs: even above, odd below the spine
    join_x = -(i // 2) * slot_spacing
    outer_x = join_x - BONE_LEAN
    segments.append({"x": join_x, "y": 0, "x2": outer_x, "y2": side * BONE_HEIGHT, "kind": "bone", "group": category})
    labels.append(
        {"x": outer_x, "y": side * (BONE_HEIGHT + 14), "text": category, "kind": "category", "group": category}
    )

    # One row per cause and per sub-cause, outer end first; sub-causes sit on the spine side of their cause
    group = df[df[CATEGORY] == category]
    entries = []
    for cause, items in group.groupby(CAUSE, sort=False):
        entries.append(("cause", cause))
        entries.extend(("sub", sub) for sub in items[SUB_CAUSE].dropna())
    heights = np.linspace(BONE_HEIGHT - 16, 30, len(entries)) if len(entries) > 1 else np.array([BONE_HEIGHT / 2])

    for (kind, text), height in zip(entries, heights, strict=True):
        y = side * height
        if kind == "cause":
            bone_x = join_x - BONE_LEAN * height / BONE_HEIGHT
            cause_y = y
            segments.append({"x": bone_x, "y": y, "x2": bone_x - RIB_LENGTH, "y2": y, "kind": "rib", "group": category})
            labels.append({"x": bone_x - RIB_LENGTH - 5, "y": y, "text": text, "kind": "cause", "group": category})
        else:
            stem_x = bone_x - RIB_LENGTH * 0.45
            end_x = bone_x - RIB_LENGTH * 0.95
            segments.append({"x": stem_x, "y": cause_y, "x2": end_x, "y2": y, "kind": "sub", "group": category})
            labels.append({"x": end_x - 5, "y": y, "text": text, "kind": "sub", "group": category})

segments = pd.DataFrame(segments)
labels = pd.DataFrame(labels)

label_size = labels["kind"].map({"cause": CAUSE_FONT, "sub": SUB_FONT, "category": CATEGORY_FONT})
label_reach = labels["text"].str.len() * CHAR_WIDTH * label_size
label_left = labels["x"] - label_reach.where(labels["kind"] != "category", label_reach / 2)
spine_start = min(label_left.min(), segments["x2"].min()) - 10
spine = pd.DataFrame({"x": [spine_start], "y": [0], "x2": [head_left], "y2": [0]})
head = pd.DataFrame(
    {
        "x": [head_left],
        "x2": [head_left + head_width],
        "y": [-head_height / 2],
        "y2": [head_height / 2],
        "text": ["\n".join(head_text)],
        "cx": [head_left + head_width / 2],
        "cy": [0],
    }
)

x_scale = alt.Scale(domain=[spine_start - 5, head_left + head_width + 5], nice=False, zero=False)
y_scale = alt.Scale(domain=[-(BONE_HEIGHT + 30), BONE_HEIGHT + 30], nice=False, zero=False)
x_enc = alt.X("x", type="quantitative", scale=x_scale, axis=None)
y_enc = alt.Y("y", type="quantitative", scale=y_scale, axis=None)
color = alt.Color("group", type="nominal", scale=alt.Scale(domain=categories, range=IMPRINT_PALETTE), legend=None)

spine_layer = (
    alt.Chart(spine).mark_rule(color=INK, strokeWidth=5, strokeCap="round").encode(x=x_enc, y=y_enc, x2="x2", y2="y2")
)
bone_layer = (
    alt.Chart(segments[segments["kind"] == "bone"])
    .mark_rule(strokeWidth=3.5, strokeCap="round")
    .encode(x=x_enc, y=y_enc, x2="x2", y2="y2", color=color)
)
rib_layer = (
    alt.Chart(segments[segments["kind"] == "rib"])
    .mark_rule(strokeWidth=2)
    .encode(x=x_enc, y=y_enc, x2="x2", y2="y2", color=color)
)
sub_layer = (
    alt.Chart(segments[segments["kind"] == "sub"])
    .mark_rule(strokeWidth=1.4)
    .encode(x=x_enc, y=y_enc, x2="x2", y2="y2", color=color)
)
cause_text = (
    alt.Chart(labels[labels["kind"] == "cause"])
    .mark_text(align="right", baseline="middle", fontSize=CAUSE_FONT, color=INK)
    .encode(x=x_enc, y=y_enc, text="text")
)
sub_text = (
    alt.Chart(labels[labels["kind"] == "sub"])
    .mark_text(align="right", baseline="middle", fontSize=SUB_FONT, fontStyle="italic", color=INK_SOFT)
    .encode(x=x_enc, y=y_enc, text="text")
)
category_text = (
    alt.Chart(labels[labels["kind"] == "category"])
    .mark_text(align="center", baseline="middle", fontSize=CATEGORY_FONT, fontWeight="bold")
    .encode(x=x_enc, y=y_enc, text="text", color=color)
)
head_box = (
    alt.Chart(head)
    .mark_rect(fill=ELEVATED_BG, stroke=INK, strokeWidth=2.5, cornerRadius=6)
    .encode(x=x_enc, y=y_enc, x2="x2", y2="y2")
)
head_label = (
    alt.Chart(head)
    .mark_text(
        align="center",
        baseline="middle",
        fontSize=HEAD_FONT,
        fontWeight="bold",
        color=INK,
        lineBreak="\n",
        lineHeight=HEAD_FONT * 1.3,
        dy=-(len(head_text) - 1) * HEAD_FONT * 1.3 / 2,  # Vega centres the first line, so lift the block
    )
    .encode(
        x=alt.X("cx", type="quantitative", scale=x_scale, axis=None),
        y=alt.Y("cy", type="quantitative", scale=y_scale, axis=None),
        text="text",
    )
)

title = "fishbone-basic · python · altair · anyplot.ai"
chart = (
    alt.layer(spine_layer, bone_layer, rib_layer, sub_layer, head_box, head_label, cause_text, sub_text, category_text)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(title, fontSize=16, color=INK, anchor="middle"),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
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
chart.save(f"plot-{THEME}.html")
