"""anyplot.ai
sequence-diagram-uml: Sequence Diagram with Lifelines, Messages and Activation Bars (UML)
Library: letsplot 4.11.0 | Python 3.14.11
Quality: pending | Created: 2026-12-24
"""

import os

import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    arrow,
    coord_cartesian,
    element_rect,
    element_text,
    geom_rect,
    geom_segment,
    geom_text,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_identity,
    scale_fill_identity,
    scale_y_reverse,
    theme,
    theme_void,
)


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: one color per participant, in order of first appearance
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
CALL, ASYNC, REPLY = "call", "async", "reply"  # the three UML message kinds
BAR_W = 0.1  # activation bar width, in lifeline gaps
NEST_OFF = BAR_W / 2  # a nested bar sits half a bar width to the right
LOOP_W = 0.22  # width of a self-call loop
PANEL_W_PX, PANEL_H_PX = 780, 372  # approximate panel size at ggsize(800, 450), below the title and its gaps
MSG_PX = 10  # message text height in px (geom_text size 5)

# Columns: set these to your table's column names
STEP = "step"  # role: step
SENDER = "sender"  # role: sender
RECEIVER = "receiver"  # role: receiver
MESSAGE = "message"  # role: message
KIND = "kind"  # role: kind
REPLY_TO = "reply_to"  # role: reply_to

# Data: replace this block with your own table, for example df = pd.read_csv("messages.csv")
rows = [
    (1, "Guest app", "Booking API", "book 3 nights", CALL, None),
    (2, "Booking API", "Booking API", "check dates", CALL, None),
    (3, "Booking API", "Room inventory", "hold room", CALL, None),
    (4, "Room inventory", "Booking API", "room held", REPLY, 3),
    (5, "Booking API", "Payment gateway", "charge deposit", CALL, None),
    (6, "Payment gateway", "Payment gateway", "fraud screen", CALL, None),
    (7, "Payment gateway", "Card network", "authorize", CALL, None),
    (8, "Card network", "Payment gateway", "approved", REPLY, 7),
    (9, "Payment gateway", "Booking API", "deposit paid", REPLY, 5),
    (10, "Booking API", "Room inventory", "confirm room", CALL, None),
    (11, "Room inventory", "Booking API", "confirmed", REPLY, 10),
    (12, "Booking API", "Mail service", "send voucher", ASYNC, None),
    (13, "Booking API", "Guest app", "stay booked", REPLY, 1),
]
df = pd.DataFrame(rows, columns=[STEP, SENDER, RECEIVER, MESSAGE, KIND, REPLY_TO])
df[REPLY_TO] = df[REPLY_TO].astype("Int64")

# Plot: reads only df and the constants above
msgs = df.dropna(subset=[SENDER, RECEIVER]).sort_values(STEP, kind="stable").reset_index(drop=True)
participants = []
for s, r in zip(msgs[SENDER], msgs[RECEIVER], strict=True):
    for p in (s, r):
        if p not in participants:
            participants.append(p)
xpos = {p: float(i) for i, p in enumerate(participants)}
pcolor = {p: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, p in enumerate(participants)}
n_steps = len(msgs)
x_lo, x_hi = -0.5, len(participants) - 1 + 0.5
y_lo, y_hi = -1.05, n_steps + 2.35
ppu_x = PANEL_W_PX / (x_hi - x_lo)
ppu_y = PANEL_H_PX / (y_hi - y_lo)


def bar_edge(p, stack, toward):
    """x of the edge of p's innermost running bar facing `toward` (+1 right, -1 left), or its lifeline."""
    if not stack:
        return xpos[p]
    return xpos[p] + (len(stack) - 1) * NEST_OFF + toward * BAR_W / 2


open_bars = {p: [] for p in participants}
bars, arrows, loops, labels = [], [], [], []
for y, (s, r, raw_kind, raw_text) in enumerate(
    zip(msgs[SENDER], msgs[RECEIVER], msgs[KIND], msgs[MESSAGE], strict=True), start=1
):
    kind = str(raw_kind).strip().lower()
    text = "" if pd.isna(raw_text) else str(raw_text)
    if s == r:
        x_out = bar_edge(s, open_bars[s], 1)
        depth = len(open_bars[s])
        cx = xpos[s] + depth * NEST_OFF
        bars.append({"p": s, "y0": y + 0.3, "y1": y + 0.72, "depth": depth, "cx": cx})
        x_in = cx + BAR_W / 2
        x_far = max(x_out, x_in) + LOOP_W
        loops += [
            {"x": x_out, "y": y, "xend": x_far, "yend": y, "msg": text},
            {"x": x_far, "y": y, "xend": x_far, "yend": y + 0.38, "msg": text},
        ]
        arrows.append({"x": x_far, "y": y + 0.38, "xend": x_in, "yend": y + 0.38, "style": CALL, "msg": text})
        labels.append({"x": x_far + 0.05, "y": y + 0.02, "label": text, "hjust": 0.0})
        continue
    toward = 1 if xpos[r] > xpos[s] else -1
    x0 = bar_edge(s, open_bars[s], toward)
    if kind == REPLY:
        if open_bars[s]:
            bar = open_bars[s].pop()
            bar["y1"] = y
        x1 = bar_edge(r, open_bars[r], -toward)
    else:
        depth = len(open_bars[r])
        cx = xpos[r] + depth * NEST_OFF
        x1 = cx - toward * BAR_W / 2
        bar = {"p": r, "y0": y, "y1": y + 0.6, "depth": depth, "cx": cx}
        bars.append(bar)
        if kind != ASYNC:
            bar["y1"] = None
            open_bars[r].append(bar)
        kind = ASYNC if kind == ASYNC else CALL
    arrows.append({"x": x0, "y": y, "xend": x1, "yend": y, "style": kind, "msg": text})
    labels.append({"x": (x0 + x1) / 2, "y": y - 0.3, "label": text, "hjust": 0.5})

for b in bars:  # a call left without a reply runs to the end of the diagram
    if b["y1"] is None:
        b["y1"] = n_steps + 0.5
bars_df = pd.DataFrame(bars, columns=["p", "y0", "y1", "depth", "cx"]).sort_values("depth", kind="stable")
bars_df["xmin"] = bars_df["cx"] - BAR_W / 2
bars_df["xmax"] = bars_df["cx"] + BAR_W / 2
bars_df["fill"] = bars_df["p"].map(pcolor)
bars_df["edge"] = [PAGE_BG if d > 0 else c for d, c in zip(bars_df["depth"], bars_df["fill"], strict=True)]
arrows_df = pd.DataFrame(arrows, columns=["x", "y", "xend", "yend", "style", "msg"])
loops_df = pd.DataFrame(loops, columns=["x", "y", "xend", "yend", "msg"])
labels_df = pd.DataFrame(labels, columns=["x", "y", "label", "hjust"])

# Page-colored patches behind the texts interrupt the lifelines they cross
char_w = 0.56 * MSG_PX / ppu_x
labels_df["w"] = labels_df["label"].str.len() * char_w + 0.06
labels_df["xmin"] = labels_df["x"] - labels_df["w"] * labels_df["hjust"] - 0.03 * (1 - 2 * labels_df["hjust"])
labels_df["xmax"] = labels_df["xmin"] + labels_df["w"]
half_h = 0.62 * MSG_PX / ppu_y
labels_df["ymin"] = labels_df["y"] - half_h
labels_df["ymax"] = labels_df["y"] + half_h

boxes_df = pd.DataFrame(
    {
        "p": participants,
        "x": [xpos[p] for p in participants],
        "color": [pcolor[p] for p in participants],
        "xmin": [xpos[p] - 0.46 for p in participants],
        "xmax": [xpos[p] + 0.46 for p in participants],
    }
)
# Names print as large as the message texts; the longest keeps about 7 px of padding inside its box
name_px = MSG_PX
lifelines_df = pd.DataFrame({"x": boxes_df["x"], "y": -0.25, "yend": n_steps + 0.75})

# Key below the diagram, centered, one row: title, then a sample and its label per kind
key_rows = [(CALL, "call"), (ASYNC, "async message"), (REPLY, "reply")]
key_y = n_steps + 1.75
char_u = 0.56 * MSG_PX / ppu_x  # width of one text character, in lifeline gaps
SAMPLE_W, SAMPLE_GAP, ITEM_GAP = 0.4, 0.08, 0.3
title_w = len("Message kinds") * char_u * 1.1
item_w = [SAMPLE_W + SAMPLE_GAP + len(lbl) * char_u for _, lbl in key_rows]
key_total = title_w + ITEM_GAP + sum(item_w) + ITEM_GAP * (len(key_rows) - 1)
key_x0 = (len(participants) - 1) / 2 - key_total / 2
sample_x = []
cursor = key_x0 + title_w + ITEM_GAP
for w in item_w:
    sample_x.append(cursor)
    cursor += w + ITEM_GAP
key_df = pd.DataFrame(
    {"style": [k for k, _ in key_rows], "label": [lbl for _, lbl in key_rows], "x": sample_x, "y": key_y}
)
key_df["xend"] = key_df["x"] + SAMPLE_W

head_closed = arrow(angle=22, length=8, ends="last", type="closed")
head_open = arrow(angle=28, length=8, ends="last", type="open")
label_tip = layer_tooltips().line("@label")  # the one hover target of a message: its text patch

title = "Hotel Booking with Deposit · sequence-diagram-uml · python · letsplot · anyplot.ai"
title_size = max(11, round(16 * (67 / len(title) if len(title) > 67 else 1.0)))

plot = (
    ggplot()
    # lifelines
    + geom_segment(
        aes(x="x", y="y", xend="x", yend="yend"),
        data=lifelines_df,
        color=INK_SOFT,
        linetype="dashed",
        size=0.6,
        tooltips="none",
    )
    # patches behind the message texts
    + geom_rect(
        aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
        data=labels_df,
        fill=PAGE_BG,
        color=PAGE_BG,
        size=0,
        tooltips=label_tip,
    )
    # activation bars, nested ones drawn last with a page-colored edge
    + geom_rect(
        aes(xmin="xmin", xmax="xmax", ymin="y0", ymax="y1", fill="fill", color="edge"),
        data=bars_df,
        size=0.8,
        tooltips=layer_tooltips().line("@p"),
    )
    # name boxes
    + geom_rect(
        aes(xmin="xmin", xmax="xmax", color="color"),
        data=boxes_df,
        ymin=-0.95,
        ymax=-0.25,
        fill=ELEVATED_BG,
        size=1.4,
        tooltips="none",
    )
    + geom_text(
        aes(x="x", label="p"), data=boxes_df, y=-0.6, color=INK, size=name_px / 2, fontface="bold", tooltips="none"
    )
    # self-call loops and messages by kind: line style and arrowhead tell the kind
    + geom_segment(aes(x="x", y="y", xend="xend", yend="yend"), data=loops_df, color=INK, size=0.8, tooltips="none")
    + geom_segment(
        aes(x="x", y="y", xend="xend", yend="yend"),
        data=arrows_df[arrows_df["style"] == CALL],
        color=INK,
        size=0.8,
        arrow=head_closed,
        tooltips="none",
    )
    + geom_segment(
        aes(x="x", y="y", xend="xend", yend="yend"),
        data=arrows_df[arrows_df["style"] == ASYNC],
        color=INK,
        size=0.8,
        arrow=head_open,
        tooltips="none",
    )
    + geom_segment(
        aes(x="x", y="y", xend="xend", yend="yend"),
        data=arrows_df[arrows_df["style"] == REPLY],
        color=INK,
        size=0.8,
        linetype="dashed",
        arrow=head_open,
        tooltips="none",
    )
    + geom_text(
        aes(x="x", y="y", label="label", hjust="hjust"),
        data=labels_df,
        color=INK,
        size=MSG_PX / 2,
        vjust=0.5,
        tooltips="none",
    )
    # key
    + geom_text(
        x=key_x0, y=key_y, label="Message kinds", hjust=0, color=INK, size=MSG_PX / 2, fontface="bold", tooltips="none"
    )
    + geom_segment(
        aes(x="x", y="y", xend="xend", yend="y"),
        data=key_df[key_df["style"] == CALL],
        color=INK,
        size=0.8,
        arrow=head_closed,
        tooltips="none",
    )
    + geom_segment(
        aes(x="x", y="y", xend="xend", yend="y"),
        data=key_df[key_df["style"] == ASYNC],
        color=INK,
        size=0.8,
        arrow=head_open,
        tooltips="none",
    )
    + geom_segment(
        aes(x="x", y="y", xend="xend", yend="y"),
        data=key_df[key_df["style"] == REPLY],
        color=INK,
        size=0.8,
        linetype="dashed",
        arrow=head_open,
        tooltips="none",
    )
    + geom_text(
        aes(x="xend", y="y", label="label"),
        data=key_df,
        nudge_x=SAMPLE_GAP,
        hjust=0,
        color=INK_SOFT,
        size=MSG_PX / 2,
        tooltips="none",
    )
    + scale_fill_identity()
    + scale_color_identity()
    + scale_y_reverse()
    + coord_cartesian(xlim=[x_lo, x_hi], ylim=[y_lo, y_hi])
    + labs(title=title)
    + theme_void()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        plot_title=element_text(color=INK, size=title_size, hjust=0.5, margin=[14, 0, 16, 0]),
        legend_position="none",
    )
    + ggsize(800, 450)
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
