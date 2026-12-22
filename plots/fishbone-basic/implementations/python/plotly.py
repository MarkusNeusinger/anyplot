""" anyplot.ai
fishbone-basic: Fishbone Diagram for Root Cause Analysis (Ishikawa)
Library: plotly 7.1.0 | Python 3.14.11
Quality: 89/100 | Created: 2026-12-22
"""

import os
import textwrap

import pandas as pd
import plotly.graph_objects as go


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: one hue per category bone, in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: layout geometry in screen pixels of the 800 x 450 layout
WIDTH, HEIGHT = 800, 450
MARGIN = dict(l=20, r=20, t=60, b=20)
CAUSE_FONT, SUB_FONT, CATEGORY_FONT, HEAD_FONT = 11, 10, 13, 13
CHAR_W = 0.56  # average glyph width as a share of the font size, to estimate label widths
LEAN = 0.36  # horizontal run per unit of height: bones lean away from the head
RIB = 30  # length of a cause rib
SUB_TICK = 8  # length of the tick that carries a sub-cause label
GAP = 22  # free space between a label and the next bone to its left

# Columns: set these to your table's column names
CATEGORY = "Category"  # role: category
CAUSE = "Cause"  # role: cause
SUB_CAUSE = "Sub-cause"  # role: sub_cause

# The effect at the head of the spine
PROBLEM = "Checkout API timeouts during peak sales"

# Data: replace this block with your own table, for example df = pd.read_csv("causes.csv")
df = pd.DataFrame(
    [
        ("Code", "N+1 query in cart", "ORM lazy loading"),
        ("Code", "Retry storm", None),
        ("Code", "Unbounded threads", None),
        ("Infrastructure", "LB idle timeout 30 s", None),
        ("Infrastructure", "Undersized node pool", "Autoscaler capped"),
        ("Infrastructure", "Noisy neighbour VMs", None),
        ("Database", "Lock contention", "Nightly report job"),
        ("Database", "Missing index on SKU", None),
        ("Database", "Connection pool full", None),
        ("Dependencies", "Slow payment gateway", None),
        ("Dependencies", "Uncached DNS lookups", None),
        ("Monitoring", "Alerts on averages", "p99 not tracked"),
        ("Monitoring", "No synthetic checks", None),
        ("Monitoring", "Dashboard lag 5 min", None),
        ("Process", "Release on peak day", None),
        ("Process", "Load test skipped", "Tiny staging dataset"),
        ("Process", "Outdated runbook", None),
    ],
    columns=[CATEGORY, CAUSE, SUB_CAUSE],
)

# Plot: reads only df and the constants above
labels = df.fillna("").astype(str)
categories = list(dict.fromkeys(labels[CATEGORY]))

# One row of text per cause and per sub-cause, listed top to bottom on the bone: (is_sub, text)
bone_rows = {}
for category in categories:
    rows = []
    for cause, group in labels[labels[CATEGORY] == category].groupby(CAUSE, sort=False):
        rows.append((False, cause))
        rows += [(True, sub) for sub in group[SUB_CAUSE] if sub.strip()]
    bone_rows[category] = rows

# Row height fills the taller half of the canvas; bone spacing fits the widest label
half_height = (HEIGHT - MARGIN["t"] - MARGIN["b"]) / 2
max_rows = max(len(rows) for rows in bone_rows.values())
row_h = min(30, (half_height - 24) / (max_rows + 0.8))
widest = max(len(text) for rows in bone_rows.values() for _, text in rows) * CHAR_W * CAUSE_FONT
spacing = RIB + 6 + widest + GAP

# Head: a box with a pointed nose, sized to the wrapped problem text
head_lines = textwrap.wrap(PROBLEM, width=22)
head_w = max(len(line) for line in head_lines) * CHAR_W * HEAD_FONT + 22
head_h = len(head_lines) * HEAD_FONT * 1.35 + 16
head_left = 0.0
nose = head_h * 0.35
first_join = head_left - 34

fig = go.Figure()

cause_x, cause_y, cause_text = [], [], []
sub_x, sub_y, sub_text = [], [], []
cat_x, cat_y, cat_text, cat_pos = [], [], [], []
label_left = []

for i, category in enumerate(categories):
    rows = bone_rows[category]
    upper = i % 2 == 0
    side = 1 if upper else -1
    join_x = first_join - (i // 2) * spacing
    n = len(rows)
    bone_h = (n + 0.8) * row_h
    tip_x = join_x - bone_h * LEAN

    line_x = [join_x, tip_x, None]
    line_y = [0, side * bone_h, None]

    # Row heights, top to bottom: upper bones run from the tip down, lower bones from the spine down
    row_ys = [(n - r) * row_h if upper else -(r + 1) * row_h for r in range(n)]

    r = 0
    while r < n:
        y_c = row_ys[r]
        bone_x = join_x - abs(y_c) * LEAN
        line_x += [bone_x, bone_x - RIB, None]
        line_y += [y_c, y_c, None]
        cause_x.append(bone_x - RIB - 3)
        cause_y.append(y_c)
        cause_text.append(rows[r][1])
        label_left.append(bone_x - RIB - 3 - len(rows[r][1]) * CHAR_W * CAUSE_FONT)

        # Sub-causes hang from the middle of their rib on a stem parallel to the bone
        subs = 0
        while r + 1 + subs < n and rows[r + 1 + subs][0]:
            subs += 1
        if subs:
            stem_x0 = bone_x - RIB / 2
            step = side * row_h * LEAN
            line_x += [stem_x0, stem_x0 + step * subs, None]
            line_y += [y_c, y_c - subs * row_h, None]
            for j in range(1, subs + 1):
                stem_x = stem_x0 + step * j
                y_s = y_c - j * row_h
                line_x += [stem_x, stem_x - SUB_TICK, None]
                line_y += [y_s, y_s, None]
                sub_x.append(stem_x - SUB_TICK - 3)
                sub_y.append(y_s)
                sub_text.append(rows[r + j][1])
                label_left.append(stem_x - SUB_TICK - 3 - len(rows[r + j][1]) * CHAR_W * SUB_FONT)
        r += 1 + subs

    fig.add_trace(
        go.Scatter(
            x=line_x,
            y=line_y,
            mode="lines",
            line=dict(color=IMPRINT_PALETTE[i], width=3),
            hoverinfo="skip",
            showlegend=False,
        )
    )
    cat_x.append(tip_x)
    cat_y.append(side * bone_h)
    cat_text.append(f"<b>{category}</b>")
    cat_pos.append("top center" if upper else "bottom center")
    label_left.append(tip_x - len(category) * CHAR_W * CATEGORY_FONT / 2)

# Spine: from just past the farthest bone to the head
spine_start = min(label_left + [first_join - (len(categories) - 1) // 2 * spacing]) - 10
fig.add_trace(
    go.Scatter(
        x=[spine_start, head_left],
        y=[0, 0],
        mode="lines",
        line=dict(color=INK, width=5),
        hoverinfo="skip",
        showlegend=False,
    )
)

# Head shape with the problem statement
fig.add_trace(
    go.Scatter(
        x=[head_left, head_left + head_w, head_left + head_w + nose, head_left + head_w, head_left, head_left],
        y=[-head_h / 2, -head_h / 2, 0, head_h / 2, head_h / 2, -head_h / 2],
        mode="lines",
        fill="toself",
        fillcolor=ELEVATED_BG,
        line=dict(color=INK, width=2.5),
        hoverinfo="skip",
        showlegend=False,
    )
)
fig.add_trace(
    go.Scatter(
        x=[head_left + head_w / 2],
        y=[0],
        mode="text",
        text=["<b>" + "<br>".join(head_lines) + "</b>"],
        textfont=dict(size=HEAD_FONT, color=INK),
        hovertext=[PROBLEM],
        hoverinfo="text",
        showlegend=False,
    )
)

# Labels: causes, sub-causes and category names, all horizontal
fig.add_trace(
    go.Scatter(
        x=cause_x,
        y=cause_y,
        mode="text",
        text=cause_text,
        textposition="middle left",
        textfont=dict(size=CAUSE_FONT, color=INK),
        hoverinfo="text",
        showlegend=False,
    )
)
fig.add_trace(
    go.Scatter(
        x=sub_x,
        y=sub_y,
        mode="text",
        text=sub_text,
        textposition="middle left",
        textfont=dict(size=SUB_FONT, color=INK_SOFT, style="italic"),
        hoverinfo="text",
        showlegend=False,
    )
)
fig.add_trace(
    go.Scatter(
        x=cat_x,
        y=cat_y,
        mode="text",
        text=cat_text,
        textposition=cat_pos,
        textfont=dict(size=CATEGORY_FONT, color=INK),
        hoverinfo="text",
        showlegend=False,
    )
)

# Style: no axes, ticks or grid; equal scale on both axes keeps the bone angles true
y_extent = max(abs(y) for y in cat_y) + CATEGORY_FONT * 2
fig.update_layout(
    autosize=False,
    width=WIDTH,
    height=HEIGHT,
    margin=MARGIN,
    title=dict(
        text="fishbone-basic · python · plotly · anyplot.ai", font=dict(size=16, color=INK), x=0.5, xanchor="center"
    ),
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font=dict(color=INK),
    xaxis=dict(range=[spine_start - 6, head_left + head_w + nose + 6], visible=False),
    yaxis=dict(range=[-y_extent, y_extent], visible=False, scaleanchor="x", scaleratio=1),
    hoverlabel=dict(bgcolor=ELEVATED_BG, font=dict(color=INK)),
)

# Save
fig.write_image(f"plot-{THEME}.png", width=WIDTH, height=HEIGHT, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
