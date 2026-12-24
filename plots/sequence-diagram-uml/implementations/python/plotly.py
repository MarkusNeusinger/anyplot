""" anyplot.ai
sequence-diagram-uml: Sequence Diagram with Lifelines, Messages and Activation Bars (UML)
Library: plotly 7.1.0 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-24
"""

import os

import pandas as pd
import plotly.graph_objects as go


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: one hue per participant, in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: UML notation, drawn in logical px of the 800 × 450 canvas
CALL, ASYNC, REPLY = "call", "async", "reply"  # the three UML message kinds
KIND_STYLE = {  # line dash and arrowhead per message kind
    CALL: ("solid", "filled", "call (sender waits)"),
    ASYNC: ("solid", "open", "asynchronous message"),
    REPLY: ("dash", "open", "reply"),
}
BAR_W = 10  # activation bar width
HEAD_L, HEAD_HW = 9, 4  # arrowhead length and half height
LOOP_W, LOOP_H = 22, 10  # self-call loop size

# Columns: set these to your table's column names
STEP = "Step"  # role: step
SENDER = "Sender"  # role: sender
RECEIVER = "Receiver"  # role: receiver
MESSAGE = "Message"  # role: message
KIND = "Kind"  # role: kind
REPLY_TO = "Reply to step"  # role: reply_to

# Data: replace this block with your own table, for example df = pd.read_csv("messages.csv")
# A curator asks the loan desk to lend an amphora to another museum
messages = [
    (1, "Curator", "Loan desk", "request loan", "call", None),
    (2, "Loan desk", "Loan desk", "check object status", "call", None),
    (3, "Loan desk", "Conservation", "condition report", "call", None),
    (4, "Conservation", "Climate log", "read climate", "call", None),
    (5, "Climate log", "Conservation", "within limits", "reply", 4),
    (6, "Conservation", "Conservation", "compare old report", "call", None),
    (7, "Conservation", "Loan desk", "fit to travel", "reply", 3),
    (8, "Loan desk", "Insurer", "request wall-to-wall cover", "call", None),
    (9, "Insurer", "Loan desk", "cover issued", "reply", 8),
    (10, "Loan desk", "Registrar", "file loan record", "async", None),
    (11, "Loan desk", "Curator", "loan approved", "reply", 1),
]
df = pd.DataFrame(messages, columns=[STEP, SENDER, RECEIVER, MESSAGE, KIND, REPLY_TO])
df[REPLY_TO] = df[REPLY_TO].astype("Int64")

# Plot: reads only df and the constants above
W, H = 800, 450
MARGIN = {"l": 12, "r": 12, "t": 46, "b": 6}
PW, PH = W - MARGIN["l"] - MARGIN["r"], H - MARGIN["t"] - MARGIN["b"]

rows = df.dropna(subset=[SENDER, RECEIVER]).sort_values(STEP, kind="stable").reset_index(drop=True)
participants = [p for p in pd.unique(rows[[SENDER, RECEIVER]].to_numpy().ravel()) if pd.notna(p)]
spacing = PW / len(participants)
lane_x = {p: spacing * (i + 0.5) for i, p in enumerate(participants)}
# one Imprint hue per participant; past eight participants every bar takes the brand green
per_lane = len(participants) <= len(IMPRINT_PALETTE)
lane_color = {p: IMPRINT_PALETTE[i] if per_lane else IMPRINT_PALETTE[0] for i, p in enumerate(participants)}

box_top, box_h = 4, 30
first_y = box_top + box_h + 28
key_y = PH - 10
lifeline_end = key_y - 26
gap = (lifeline_end - 14 - first_y) / max(len(rows) - 1, 1)
step_y = [first_y + i * gap for i in range(len(rows))]

# Activation bars, nested like a call stack: a reply closes the call it answers
bars = []  # each: participant, top, bottom, depth
call_stack = []  # (call step, bar index) of the calls still waiting for a reply


def running(who, y):
    """Bars of a participant that run at height y."""
    return [b for b in bars if b["who"] == who and b["top"] - 0.5 <= y <= b["bottom"] + 0.5]


def edge(who, y, side):
    """x of the innermost running bar's left (-1) or right (+1) edge, or of the bare lifeline."""
    live = running(who, y)
    if not live:
        return lane_x[who]
    depth = max(b["depth"] for b in live)
    return lane_x[who] + depth * BAR_W / 2 + side * BAR_W / 2


def arrowhead(tip_x, tip_y, direction):
    back = tip_x - direction * HEAD_L
    return [back, tip_x, back, None], [tip_y - HEAD_HW, tip_y, tip_y + HEAD_HW, None]


lines = {kind: ([], []) for kind in KIND_STYLE}
heads = {"filled": ([], []), "open": ([], [])}
labels = []  # x, y, text, xanchor, yanchor, hover

for i, row in rows.iterrows():
    y = step_y[i]
    sender, receiver = row[SENDER], row[RECEIVER]
    kind = str(row[KIND]).strip().lower() if pd.notna(row[KIND]) else CALL
    kind = kind if kind in KIND_STYLE else CALL
    text = str(row[MESSAGE]) if pd.notna(row[MESSAGE]) else ""
    hover = f"Step {row[STEP]} · {kind}<br>{sender} → {receiver}"

    if sender == receiver:
        x0 = edge(sender, y, +1)
        top = y + LOOP_H - 3
        bars.append({"who": sender, "top": top, "bottom": y + 0.72 * gap, "depth": len(running(sender, top))})
        x1 = edge(sender, y + LOOP_H, +1)
        xr = max(x0, x1) + LOOP_W
        lines[kind][0].extend([x0, xr, xr, x1, None])
        lines[kind][1].extend([y, y, y + LOOP_H, y + LOOP_H, None])
        hx, hy = arrowhead(x1, y + LOOP_H, -1)
        heads["filled"][0].extend(hx)
        heads["filled"][1].extend(hy)
        labels.append((xr + 4, y + LOOP_H / 2 - 2, text, "left", "middle", hover))
        continue

    if kind == CALL:
        bars.append({"who": receiver, "top": y, "bottom": lifeline_end - 4, "depth": len(running(receiver, y))})
        call_stack.append((row[STEP], len(bars) - 1))
    elif kind == ASYNC:
        bars.append({"who": receiver, "top": y, "bottom": y + 0.5 * gap, "depth": len(running(receiver, y))})
    else:
        answered = [c for c in call_stack if pd.notna(row[REPLY_TO]) and c[0] == row[REPLY_TO]]
        answered = answered or [c for c in call_stack if bars[c[1]]["who"] == sender][-1:]
        if answered:
            bars[answered[0][1]]["bottom"] = y
            call_stack.remove(answered[0])

    direction = 1 if lane_x[receiver] > lane_x[sender] else -1
    x0 = edge(sender, y, direction)
    x1 = edge(receiver, y, -direction)
    lines[kind][0].extend([x0, x1, None])
    lines[kind][1].extend([y, y, None])
    hx, hy = arrowhead(x1, y, direction)
    heads[KIND_STYLE[kind][1]][0].extend(hx)
    heads[KIND_STYLE[kind][1]][1].extend(hy)
    labels.append(((x0 + x1) / 2, y - 1.5, text, "center", "bottom", hover))

# Key below the diagram: a short sample of each line and arrowhead
key_slot = PW / (len(KIND_STYLE) + 1)
for k, (kind, (_, head, name)) in enumerate(KIND_STYLE.items()):
    kx = key_slot * (k + 0.5) + 40
    lines[kind][0].extend([kx, kx + 36, None])
    lines[kind][1].extend([key_y, key_y, None])
    hx, hy = arrowhead(kx + 36, key_y, 1)
    heads[head][0].extend(hx)
    heads[head][1].extend(hy)
    labels.append((kx + 44, key_y, name, "left", "middle", None))

fig = go.Figure()

# Lifelines and name boxes
box_w = spacing * 0.8
for p in participants:
    fig.add_shape(
        type="line",
        x0=lane_x[p],
        x1=lane_x[p],
        y0=box_top + box_h,
        y1=lifeline_end,
        line={"color": INK_SOFT, "width": 1.2, "dash": "dash"},
        layer="below",
    )
    fig.add_shape(
        type="rect",
        x0=lane_x[p] - box_w / 2,
        x1=lane_x[p] + box_w / 2,
        y0=box_top,
        y1=box_top + box_h,
        fillcolor=ELEVATED_BG,
        line={"color": lane_color[p], "width": 2.5},
        layer="below",
    )
    fig.add_annotation(
        x=lane_x[p], y=box_top + box_h / 2, text=f"<b>{p}</b>", showarrow=False, font={"size": 12, "color": INK}
    )

# Activation bars: outer ones first, nested ones on top and offset to the right
for b in sorted(bars, key=lambda b: b["depth"]):
    cx = lane_x[b["who"]] + b["depth"] * BAR_W / 2
    fig.add_shape(
        type="rect",
        x0=cx - BAR_W / 2,
        x1=cx + BAR_W / 2,
        y0=b["top"],
        y1=b["bottom"],
        fillcolor=lane_color[b["who"]],
        line={"color": INK_SOFT if b["depth"] == 0 else PAGE_BG, "width": 1},
        layer="below",
    )

# Messages: line style and arrowhead tell the kind, all in one ink
for kind, (xs, ys) in lines.items():
    fig.add_trace(
        go.Scatter(
            x=xs,
            y=ys,
            mode="lines",
            line={"color": INK, "width": 1.6, "dash": KIND_STYLE[kind][0]},
            hoverinfo="skip",
            showlegend=False,
        )
    )
fig.add_trace(
    go.Scatter(
        x=heads["filled"][0],
        y=heads["filled"][1],
        mode="lines",
        fill="toself",
        fillcolor=INK,
        line={"color": INK, "width": 1},
        hoverinfo="skip",
        showlegend=False,
    )
)
fig.add_trace(
    go.Scatter(
        x=heads["open"][0],
        y=heads["open"][1],
        mode="lines",
        line={"color": INK, "width": 1.6},
        hoverinfo="skip",
        showlegend=False,
    )
)

# Message texts: a page-colored patch interrupts the lifelines behind them
for x, y, text, xanchor, yanchor, hover in labels:
    fig.add_annotation(
        x=x,
        y=y,
        text=text,
        xanchor=xanchor,
        yanchor=yanchor,
        showarrow=False,
        bgcolor=PAGE_BG,
        borderpad=1,
        font={"size": 11, "color": INK if hover else INK_SOFT},
        hovertext=hover,
    )

# Style: no axes, one logical px per data unit
title = "Museum Loan Request · sequence-diagram-uml · python · plotly · anyplot.ai"
fig.update_layout(
    autosize=False,
    width=W,
    height=H,
    margin=MARGIN,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    title={
        "text": title,
        "font": {"size": round(16 * min(1, 67 / len(title))), "color": INK},
        "x": 0.5,
        "xanchor": "center",
        "y": 0.965,
    },
    xaxis={"range": [0, PW], "visible": False, "fixedrange": True},
    yaxis={"range": [PH, 0], "visible": False, "fixedrange": True},
    hoverlabel={"bgcolor": ELEVATED_BG, "font": {"color": INK}},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=W, height=H, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
