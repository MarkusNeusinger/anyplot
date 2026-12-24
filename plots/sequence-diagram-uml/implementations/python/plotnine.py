""" anyplot.ai
sequence-diagram-uml: Sequence Diagram with Lifelines, Messages and Activation Bars (UML)
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-24
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    annotate,
    arrow,
    coord_cartesian,
    element_rect,
    element_text,
    geom_label,
    geom_path,
    geom_rect,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_color_identity,
    scale_fill_identity,
    scale_x_continuous,
    scale_y_reverse,
    theme,
    theme_void,
)


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: one colour per participant, in order of first appearance
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: layout of the diagram in step units (y) and lifeline spacings (x)
BAR_W = 0.07  # activation bar width; a nested bar shifts right by half of it
LOOP_W = 0.16  # how far a self-call loop reaches to the right
LOOP_DROP = 0.35  # how far below its start a self-call loop returns
ASYNC_LEN = 0.45  # length of the short bar of an asynchronous receiver
TEXT_LIFT = 0.34  # message text sits this far above its arrow
HEAD = arrow(length=0.07, angle=24, type="closed")
OPEN_HEAD = arrow(length=0.08, angle=28, type="open")
CALL, ASYNC, REPLY = "call", "async", "reply"  # the three UML message kinds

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
        (1, "Weather buoy", "Satellite link", "send reading", "call", None),
        (2, "Satellite link", "Ground station", "relay packet", "call", None),
        (3, "Ground station", "Ground station", "decode packet", "call", None),
        (4, "Ground station", "Data center", "store reading", "call", None),
        (5, "Data center", "Wave model", "assimilate", "call", None),
        (6, "Wave model", "Wave model", "run swell model", "call", None),
        (7, "Wave model", "Data center", "forecast ready", "reply", 5),
        (8, "Data center", "Storm alerts", "swell warning", "async", None),
        (9, "Data center", "Ground station", "stored", "reply", 4),
        (10, "Ground station", "Satellite link", "packet acked", "reply", 2),
        (11, "Satellite link", "Weather buoy", "delivered", "reply", 1),
    ],
    columns=[STEP, SENDER, RECEIVER, MESSAGE, KIND, REPLY_TO],
)

# Plot: reads only df and the constants above
msgs = df.dropna(subset=[STEP, SENDER, RECEIVER]).sort_values(STEP).reset_index(drop=True)
msgs[MESSAGE] = msgs[MESSAGE].fillna("").astype(str)
msgs[KIND] = msgs[KIND].fillna(CALL).astype(str)  # a row without a kind is drawn as a plain call
participants = list(dict.fromkeys(name for s, r in zip(msgs[SENDER], msgs[RECEIVER], strict=True) for name in (s, r)))
xpos = {name: i for i, name in enumerate(participants)}
first_step, last_step = msgs[STEP].min(), msgs[STEP].max()

# Activation bars: replies close the most recent open call, as on a call stack
bars = [{"who": msgs[SENDER].iloc[0], "start": first_step, "end": None, "depth": 0, "step": None}]
for step, sender, receiver, kind, reply_to in zip(
    msgs[STEP], msgs[SENDER], msgs[RECEIVER], msgs[KIND], msgs[REPLY_TO], strict=True
):
    depth = sum(1 for b in bars if b["who"] == receiver and b["end"] is None)
    if kind == REPLY:
        open_calls = [b for b in bars if b["end"] is None and b["who"] == sender and b["step"] is not None]
        match = [b for b in open_calls if pd.notna(reply_to) and b["step"] == reply_to] or open_calls[-1:]
        for b in match:
            b["end"] = step
    elif sender == receiver:
        bars.append({"who": receiver, "start": step + LOOP_DROP, "end": step + 0.75, "depth": depth, "step": None})
    elif kind == ASYNC:
        bars.append({"who": receiver, "start": step, "end": step + ASYNC_LEN, "depth": depth, "step": None})
    else:
        bars.append({"who": receiver, "start": step, "end": None, "depth": depth, "step": step})
starter_steps = msgs.loc[(msgs[SENDER] == bars[0]["who"]) | (msgs[RECEIVER] == bars[0]["who"]), STEP]
bars[0]["end"] = starter_steps.max()
for b in bars:
    b["end"] = last_step if b["end"] is None else b["end"]
    b["x"] = xpos[b["who"]] + b["depth"] * BAR_W / 2
bar_df = pd.DataFrame(bars)
bar_df["fill"] = [IMPRINT_PALETTE[xpos[w] % len(IMPRINT_PALETTE)] for w in bar_df["who"]]
bar_df["left"], bar_df["right"] = bar_df["x"] - BAR_W / 2, bar_df["x"] + BAR_W / 2


def bar_edges(who, y):
    """Left and right edge of the innermost bar of `who` running at height y, else the lifeline."""
    running = bar_df[(bar_df["who"] == who) & (bar_df["start"] <= y + 1e-9) & (bar_df["end"] >= y - 1e-9)]
    if running.empty:
        return xpos[who], xpos[who]
    xc = running.sort_values("depth")["x"].iloc[-1]
    return xc - BAR_W / 2, xc + BAR_W / 2


# Arrows between participants, and loops for self calls
arrows, loops, texts = [], [], []
for step, sender, receiver, kind, text in zip(
    msgs[STEP], msgs[SENDER], msgs[RECEIVER], msgs[KIND], msgs[MESSAGE], strict=True
):
    s_left, s_right = bar_edges(sender, step)
    if sender == receiver:
        back = bar_edges(receiver, step + LOOP_DROP)[1]
        reach = max(s_right, back) + LOOP_W
        loops += [
            {"x": x, "y": y, "step": step}
            for x, y in [(s_right, step), (reach, step), (reach, step + LOOP_DROP), (back, step + LOOP_DROP)]
        ]
        texts.append({"x": reach + 0.03, "y": step + LOOP_DROP / 2, "label": text, "ha": "left"})
        continue
    r_left, r_right = bar_edges(receiver, step)
    rightward = xpos[receiver] > xpos[sender]
    x0, x1 = (s_right, r_left) if rightward else (s_left, r_right)
    arrows.append({"x": x0, "xend": x1, "y": step, "kind": kind})
    texts.append({"x": (x0 + x1) / 2, "y": step - TEXT_LIFT, "label": text, "ha": "center"})
arrow_df = pd.DataFrame(arrows, columns=["x", "xend", "y", "kind"])
loop_df = pd.DataFrame(loops, columns=["x", "y", "step"])
text_df = pd.DataFrame(texts, columns=["x", "y", "label", "ha"])

# Name boxes, lifelines and the key below the diagram
n = len(participants)
box_top, box_bottom = first_step - 1.45, first_step - 0.75
life_end = last_step + 0.8
box_df = pd.DataFrame(
    {
        "x": range(n),
        "name": participants,
        "fill": [IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(n)],
        "top": box_top,
        "bottom": box_bottom,
        "middle": (box_top + box_bottom) / 2,
        "life_end": life_end,
        "left": np.arange(n) - 0.45,
        "right": np.arange(n) + 0.45,
    }
)
key_y = life_end + 0.75
key_x = (n - 1) / 2 + np.array([-1.6, -0.35, 0.9])
key_df = pd.DataFrame(
    {
        "x": key_x,
        "xend": key_x + 0.4,
        "text_x": key_x + 0.46,
        "y": key_y,
        "kind": [CALL, ASYNC, REPLY],
        "label": ["call", "asynchronous", "reply"],
    }
)

# The key's samples are drawn by the same layers as the messages
lines = pd.concat([arrow_df, key_df[arrow_df.columns]], ignore_index=True)
calls = lines[lines["kind"] == CALL]
asyncs = lines[lines["kind"] == ASYNC]
replies = lines[lines["kind"] == REPLY]
# A reply's dashed body ends in a short solid tip, so its open arrowhead stays whole
reply_tips = replies.assign(x=replies["xend"] - np.sign(replies["xend"] - replies["x"]) * 0.05)

title = "sequence-diagram-uml · python · plotnine · anyplot.ai"

plot = (
    ggplot()
    # Lifelines from the name box to below the last step
    + geom_segment(
        aes(x="x", xend="x", y="bottom", yend="life_end"), data=box_df, color=INK_SOFT, linetype="dashed", size=0.45
    )
    # Activation bars, nested ones drawn later and offset to the right
    + geom_rect(
        aes(xmin="left", xmax="right", ymin="start", ymax="end", fill="fill"),
        data=bar_df.sort_values("depth"),
        color=PAGE_BG,
        size=0.4,
    )
    # Messages: solid + filled head (call), solid + open head (async), dashed + open head (reply)
    + geom_segment(aes(x="x", xend="xend", y="y", yend="y"), data=calls, color=INK, size=0.6, arrow=HEAD)
    + geom_segment(aes(x="x", xend="xend", y="y", yend="y"), data=asyncs, color=INK, size=0.6, arrow=OPEN_HEAD)
    + geom_segment(aes(x="x", xend="xend", y="y", yend="y"), data=replies, color=INK, size=0.6, linetype="dashed")
    + geom_segment(aes(x="x", xend="xend", y="y", yend="y"), data=reply_tips, color=INK, size=0.6, arrow=OPEN_HEAD)
    + geom_path(aes(x="x", y="y", group="step"), data=loop_df, color=INK, size=0.6, arrow=HEAD)
    # Message texts on a patch of page colour, so lifelines behind them are interrupted
    + geom_label(
        aes(x="x", y="y", label="label", ha="ha"),
        data=text_df,
        size=7.5,
        color=INK,
        fill=PAGE_BG,
        label_size=0,
        label_padding=0.12,
        boxstyle="square",
    )
    # Name boxes at the top of each lifeline, bordered in the participant's colour
    + geom_rect(
        aes(xmin="left", xmax="right", ymin="top", ymax="bottom", color="fill"), data=box_df, fill=ELEVATED_BG, size=1.2
    )
    + geom_text(aes(x="x", y="middle", label="name"), data=box_df, size=8, color=INK, fontweight="bold")
    # Key labels beside the sample lines
    + geom_text(aes(x="text_x", y="y", label="label"), data=key_df, size=8, color=INK_SOFT, ha="left")
    + annotate("text", x=key_x[0] - 0.1, y=key_y, label="Messages:", size=8, color=INK, ha="right", fontweight="bold")
    + scale_fill_identity()
    + scale_color_identity()
    + scale_x_continuous(expand=(0, 0))
    + scale_y_reverse(limits=(key_y + 0.45, box_top - 0.2), expand=(0, 0))
    + coord_cartesian(xlim=(-0.55, n - 0.45))
    + labs(title=title)
    + theme_void()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(size=12, color=INK, ha="center", margin={"b": 6}),
        plot_margin=0.02,
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
