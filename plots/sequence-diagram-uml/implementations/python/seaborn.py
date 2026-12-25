"""anyplot.ai
sequence-diagram-uml: Sequence Diagram with Lifelines, Messages and Activation Bars (UML)
Library: seaborn 0.13.2 | Python 3.14.11
Quality: pending | Created: 2026-12-24
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: one hue per participant, in order of first appearance
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

sns.set_theme(style="white", rc={"figure.facecolor": PAGE_BG, "axes.facecolor": PAGE_BG, "text.color": INK})

# Constants
CALL, ASYNC, REPLY = "call", "async", "reply"  # the three UML message kinds
BAR_W = 0.07  # activation bar width, in lifeline spacings
SHORT_BAR = 0.55  # length of an async or self-call bar, in steps: ends before the next step
LOOP_W, LOOP_H = 0.16, 0.32  # self-call loop size, in lifeline spacings and steps
FIRST_Y = 1.3  # height of step 1: leaves one text height of air under the name boxes


def head(ax, tip, back, kind):
    """Arrowhead at tip, pointing away from back: filled for a call, open otherwise."""
    style = "-|>" if kind == CALL else "->"
    ax.annotate(
        "",
        xy=tip,
        xytext=back,
        zorder=6,
        arrowprops={
            "arrowstyle": f"{style},head_length=0.55,head_width=0.28",
            "color": INK,
            "lw": 1.1,
            "shrinkA": 0,
            "shrinkB": 0,
        },
    )


# Columns: set these to your table's column names
STEP = "Step"  # role: step
SENDER = "Sender"  # role: sender
RECEIVER = "Receiver"  # role: receiver
MESSAGE = "Message"  # role: message
KIND = "Kind"  # role: kind
REPLY_TO = "Reply to step"  # role: reply_to

# Data: replace this block with your own table, for example df = pd.read_csv("messages.csv")
rows = [
    (1, "Soil sensor", "Farm controller", "low moisture", CALL, None),
    (2, "Farm controller", "Farm controller", "compute water need", CALL, None),
    (3, "Farm controller", "Weather service", "rain forecast?", CALL, None),
    (4, "Weather service", "Farm controller", "no rain 48 h", REPLY, 3),
    (5, "Farm controller", "Irrigation valve", "open zone 4", CALL, None),
    (6, "Irrigation valve", "Water pump", "start pump", CALL, None),
    (7, "Water pump", "Irrigation valve", "pressure ok", REPLY, 6),
    (8, "Irrigation valve", "Farm controller", "zone 4 open", REPLY, 5),
    (9, "Farm controller", "Farm controller", "log start time", CALL, None),
    (10, "Farm controller", "Farmer app", "irrigation started", ASYNC, None),
    (11, "Farm controller", "Soil sensor", "watering", REPLY, 1),
]
df = pd.DataFrame(rows, columns=[STEP, SENDER, RECEIVER, MESSAGE, KIND, REPLY_TO]).astype({REPLY_TO: "Int64"})

# Plot: reads only df and the constants above
msgs = df.dropna(subset=[STEP, SENDER, RECEIVER]).sort_values(STEP).reset_index(drop=True)
msgs[KIND] = msgs[KIND].fillna(CALL)
msgs[MESSAGE] = msgs[MESSAGE].fillna("")
participants = list(dict.fromkeys(msgs[[SENDER, RECEIVER]].to_numpy().ravel()))
lane = {p: i for i, p in enumerate(participants)}
# One Imprint hue per participant; past eight participants every bar takes the brand green
hue = {
    p: IMPRINT_PALETTE[i] if len(participants) <= len(IMPRINT_PALETTE) else IMPRINT_PALETTE[0] for p, i in lane.items()
}
y_of = {s: i + FIRST_Y for i, s in enumerate(msgs[STEP])}  # evenly spaced heights, in step order
first_y = FIRST_Y
last_y = FIRST_Y + len(msgs) - 1

# Activation bars from the call stack: a reply closes the call it answers
bars = []  # [participant, level, start, end]
open_bar = {}  # call step -> bar index
starter = msgs.loc[0, SENDER]
starter_rows = msgs[(msgs[SENDER] == starter) | (msgs[RECEIVER] == starter)]
bars.append([starter, 0, first_y, y_of[starter_rows[STEP].iloc[-1]]])

arrows = []  # (x0, y0, x1, y1, kind, text, self_call)
for _, m in msgs.iterrows():
    y, s, r, kind = y_of[m[STEP]], m[SENDER], m[RECEIVER], m[KIND]
    running = [b for b in bars if b[0] == s and b[2] <= y <= b[3]]
    s_level = max((b[1] for b in running), default=-1)
    if s == r:
        level = s_level + 1
        bars.append([s, level, y + LOOP_H * 0.7, y + SHORT_BAR])
        x_out = lane[s] + max(s_level, 0) * BAR_W / 2 + (BAR_W / 2 if s_level >= 0 else 0)
        x_in = lane[s] + level * BAR_W / 2 + BAR_W / 2
        arrows.append((x_out, y, x_in, y + LOOP_H, CALL, m[MESSAGE], True))
        continue
    if kind == REPLY:
        target = m[REPLY_TO]
        if pd.notna(target) and int(target) in open_bar:
            closing = bars[open_bar.pop(int(target))]
            closing[3] = y
            s_level = closing[1]
    r_running = [b for b in bars if b[0] == r and b[2] <= y <= b[3]]
    r_level = max((b[1] for b in r_running), default=-1)
    if kind in (CALL, ASYNC):
        r_level += 1
        bars.append([r, r_level, y, y + SHORT_BAR if kind == ASYNC else last_y])
        if kind == CALL:
            open_bar[m[STEP]] = len(bars) - 1
    side = 1 if lane[r] > lane[s] else -1
    x0 = lane[s] + max(s_level, 0) * BAR_W / 2 + (side * BAR_W / 2 if s_level >= 0 else 0)
    x1 = lane[r] + max(r_level, 0) * BAR_W / 2 - (side * BAR_W / 2 if r_level >= 0 else 0)
    arrows.append((x0, y, x1, y, kind, m[MESSAGE], False))

bar_df = pd.DataFrame(bars, columns=["who", "level", "start", "end"]).sort_values("level")

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)
fig.subplots_adjust(left=0.01, right=0.99, top=0.9, bottom=0.01)

# Lifelines: dashed, from the name box to below the last step
lifelines = pd.DataFrame(
    {
        "x": np.repeat(np.arange(len(participants)), 2),
        "y": [0.35, last_y + 0.8] * len(participants),
        "who": np.repeat(participants, 2),
    }
)
sns.lineplot(
    data=lifelines,
    x="x",
    y="y",
    units="who",
    estimator=None,
    sort=False,
    color=INK_SOFT,
    lw=0.9,
    dashes=(4, 3),
    legend=False,
    ax=ax,
)
for line in ax.lines:
    line.set_linestyle((0, (4, 3)))
    line.set_zorder(1)

# Name boxes: participant color as border
for p, i in lane.items():
    ax.text(
        i,
        0.1,
        p,
        ha="center",
        va="center",
        fontsize=8.5,
        fontweight="medium",
        color=INK,
        zorder=5,
        bbox={"boxstyle": "round,pad=0.45", "fc": ELEVATED_BG, "ec": hue[p], "lw": 1.8},
    )

# Activation bars: nested levels drawn last, offset right by half a bar width
ax.bar(
    [lane[w] + lv * BAR_W / 2 for w, lv in zip(bar_df["who"], bar_df["level"], strict=True)],
    bar_df["end"] - bar_df["start"],
    bottom=bar_df["start"],
    width=BAR_W,
    color=[hue[w] for w in bar_df["who"]],
    edgecolor=INK,
    linewidth=0.6,
    zorder=3,
)

# Message lines through seaborn: style by kind (replies dashed)
segments = []
for k, (x0, y0, x1, y1, kind, _, self_call) in enumerate(arrows):
    pts = [(x0, y0), (x0 + LOOP_W, y0), (x0 + LOOP_W, y1), (x1, y1)] if self_call else [(x0, y0), (x1, y1)]
    segments += [{"x": px, "y": py, "id": k, KIND: kind} for px, py in pts]
seg_df = pd.DataFrame(segments)
n_lines = len(ax.lines)
sns.lineplot(
    data=seg_df,
    x="x",
    y="y",
    units="id",
    style=KIND,
    dashes={k: (4, 2.5) if k == REPLY else "" for k in seg_df[KIND].unique()},
    estimator=None,
    sort=False,
    color=INK,
    lw=1.1,
    legend=False,
    ax=ax,
)
for line in ax.lines[n_lines:]:
    line.set_zorder(4)

# Arrowheads and message texts; the page-colored patch interrupts lifelines behind the text
for x0, y0, x1, y1, kind, text, self_call in arrows:
    if self_call:
        head(ax, (x1, y1), (x1 + 0.02, y1), kind)
        ax.text(
            x0 + LOOP_W + 0.03,
            y0 - 0.02,
            text,
            ha="left",
            va="top",
            fontsize=8,
            color=INK,
            zorder=5,
            bbox={"boxstyle": "square,pad=0.15", "fc": PAGE_BG, "ec": "none"},
        )
    else:
        head(ax, (x1, y1), (x1 - np.sign(x1 - x0) * 0.02, y1), kind)
        ax.text(
            (x0 + x1) / 2,
            y0 - 0.1,
            text,
            ha="center",
            va="bottom",
            fontsize=8,
            color=INK,
            zorder=5,
            bbox={"boxstyle": "square,pad=0.1", "fc": PAGE_BG, "ec": "none"},
        )

# Key: a short sample of each line and arrowhead, below the last participant
key_y = last_y + 1.35
kx = len(participants) - 3.0
ax.text(kx - 0.25, key_y, "Key", ha="left", va="center", fontsize=8, fontweight="bold", color=INK)
kinds = sorted(msgs[KIND].unique(), key=lambda k: [CALL, ASYNC, REPLY, k].index(k))
for kind in kinds:
    label = f"{kind} message" if kind == ASYNC else kind
    ax.plot([kx, kx + 0.2], [key_y, key_y], color=INK, lw=1.1, ls=(0, (4, 2.5)) if kind == REPLY else "-")
    head(ax, (kx + 0.2, key_y), (kx + 0.18, key_y), kind)
    ax.text(kx + 0.27, key_y, label, ha="left", va="center", fontsize=8, color=INK_SOFT)
    kx += 0.35 + 0.05 * len(label)

# Style: no axes, ticks or grid — steps show order, not duration
ax.set_xlim(-0.6, len(participants) - 0.4)
ax.set_ylim(key_y + 0.5, -0.45)
ax.set_axis_off()
title = "Field Irrigation Run · sequence-diagram-uml · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=max(8, round(12 * min(1, 67 / len(title)))), fontweight="medium", color=INK, pad=6)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
