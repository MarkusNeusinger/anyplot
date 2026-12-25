""" anyplot.ai
sequence-diagram-uml: Sequence Diagram with Lifelines, Messages and Activation Bars (UML)
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 86/100 | Updated: 2026-12-25
"""

import os

import matplotlib.pyplot as plt
import pandas as pd


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

BRAND = "#009E73"  # Imprint palette position 1 — every activation bar

# Constants: geometry of the UML notation, in lifeline-spacing units
BAR_W = 0.11  # activation bar width
NEST = BAR_W / 2  # a nested bar is offset right by half a bar width
SHORT_BAR = 0.55  # length of an async or self-call bar, ends before the next step
BOX_Y = -0.3  # height of the name boxes: a text height of clear space above the first message
LOOP_W = 0.14  # width of a self-call loop
LOOP_DROP = 0.32  # a self-call returns this much lower
REPLY = "reply"  # UML message kinds; any other kind draws as a call
ASYNC = "async"
LINE_STYLE = {REPLY: (0, (4, 2.5))}  # dashed reply, every other kind solid
HEAD_STYLE = {REPLY: "->", ASYNC: "->"}  # open heads, a call keeps the filled "-|>"

# Columns: set these to your table's column names
STEP = "Step"  # role: step
SENDER = "Sender"  # role: sender
RECEIVER = "Receiver"  # role: receiver
MESSAGE = "Message"  # role: message
KIND = "Kind"  # role: kind
REPLY_TO = "Reply to"  # role: reply_to

# Data: replace this block with your own table, for example df = pd.read_csv("pothole_report.csv")
df = pd.DataFrame(
    {
        STEP: range(1, 12),
        SENDER: [
            "Resident app",
            "Service portal",
            "Service portal",
            "Address registry",
            "Service portal",
            "Work orders",
            "Work orders",
            "Crew dispatch",
            "Work orders",
            "Service portal",
            "Service portal",
        ],
        RECEIVER: [
            "Service portal",
            "Service portal",
            "Address registry",
            "Service portal",
            "Work orders",
            "Work orders",
            "Crew dispatch",
            "Work orders",
            "Service portal",
            "Notification hub",
            "Resident app",
        ],
        MESSAGE: [
            "report pothole",
            "check photo",
            "find street",
            "street found",
            "open ticket",
            "set priority",
            "assign crew",
            "crew booked",
            "ticket open",
            "send SMS receipt",
            "report received",
        ],
        KIND: ["call", "call", "call", "reply", "call", "call", "call", "reply", "reply", "async", "reply"],
        REPLY_TO: pd.array([None, None, None, 3, None, None, None, 7, 5, None, 1], dtype="Int64"),
    }
)

# Plot: reads only df and the constants above
rows = df.dropna(subset=[SENDER, RECEIVER]).sort_values(STEP).reset_index(drop=True)
rows[KIND] = rows[KIND].astype(object).fillna("")  # a missing kind draws as a call
rows["y"] = range(1, len(rows) + 1)  # evenly spaced heights: order, not duration
last_y = rows["y"].max()

participants = list(dict.fromkeys(name for pair in zip(rows[SENDER], rows[RECEIVER], strict=True) for name in pair))
lane = {name: i for i, name in enumerate(participants)}

# Activation bars, opened and closed like a call stack
bars = []  # dicts: owner, start, end, depth, call_step, caller
open_calls = []
for step, sender, receiver, kind, reply_to, y in zip(
    rows[STEP], rows[SENDER], rows[RECEIVER], rows[KIND], rows[REPLY_TO], rows["y"], strict=True
):
    active = [b for b in bars if b["owner"] == receiver and b["start"] <= y <= b["end"]]
    depth = max((b["depth"] for b in active), default=-1) + 1
    if kind == REPLY:
        match = [b for b in open_calls if pd.notna(reply_to) and b["call_step"] == reply_to]
        match = match or [b for b in open_calls if b["owner"] == sender and b["caller"] == receiver]
        if match:
            match[-1]["end"] = y
            open_calls.remove(match[-1])
    elif sender == receiver:
        bars.append({"owner": receiver, "start": y + 0.2, "end": y + SHORT_BAR + 0.1, "depth": depth})
    elif kind == ASYNC:
        bars.append({"owner": receiver, "start": y, "end": y + SHORT_BAR, "depth": depth})
    else:
        bar = {"owner": receiver, "start": y, "end": float("inf"), "depth": depth, "call_step": step, "caller": sender}
        bars.append(bar)
        open_calls.append(bar)
for bar in open_calls:
    bar["end"] = last_y + 0.3

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)
fig.subplots_adjust(left=0.01, right=0.99, top=0.91, bottom=0.01)

# Name boxes and dashed lifelines
for name, x in lane.items():
    ax.plot([x, x], [BOX_Y, last_y + 0.8], color=INK_SOFT, linewidth=0.9, linestyle=(0, (5, 4)), zorder=1)
    ax.text(
        x,
        BOX_Y,
        name,
        ha="center",
        va="center",
        fontsize=8.5,
        fontweight="medium",
        color=INK,
        zorder=7,
        bbox={"boxstyle": "round,pad=0.45", "facecolor": ELEVATED_BG, "edgecolor": BRAND, "linewidth": 1.6},
    )

# Activation bars, outer levels first so nested bars draw on top
for bar in sorted(bars, key=lambda b: b["depth"]):
    ax.bar(
        lane[bar["owner"]] + bar["depth"] * NEST,
        bar["end"] - bar["start"],
        width=BAR_W,
        bottom=bar["start"],
        color=BRAND,
        edgecolor=PAGE_BG,
        linewidth=1.0,
        zorder=4 + bar["depth"] * 0.1,
    )


def bar_edge(owner, y, toward_right):
    """x of the facing edge of the owner's innermost bar running at y, else its lifeline."""
    running = [b for b in bars if b["owner"] == owner and b["start"] <= y <= b["end"]]
    if not running:
        return lane[owner]
    center = lane[owner] + max(b["depth"] for b in running) * NEST
    return center + BAR_W / 2 if toward_right else center - BAR_W / 2


head_len = 0.06
TIP_INSET = 0.012  # arrow tips end this far inside a bar, past its page-colored edge line
head = {"color": INK, "linewidth": 1.2, "shrinkA": 0, "shrinkB": 0, "mutation_scale": 13}
for sender, receiver, text, kind, y in zip(
    rows[SENDER], rows[RECEIVER], rows[MESSAGE], rows[KIND], rows["y"], strict=True
):
    if sender == receiver:
        x0 = bar_edge(sender, y, True)
        x1 = bar_edge(receiver, y + LOOP_DROP, True) - TIP_INSET
        far = max(x0, x1) + LOOP_W
        ax.plot([x0, far, far, x1 + head_len], [y, y, y + LOOP_DROP, y + LOOP_DROP], color=INK, linewidth=1.2, zorder=6)
        ax.annotate(
            "",
            xy=(x1, y + LOOP_DROP),
            xytext=(x1 + head_len, y + LOOP_DROP),
            arrowprops={"arrowstyle": "-|>", **head},
            zorder=6,
        )
        ax.text(
            far + 0.03,
            y,
            text,
            ha="left",
            va="center",
            fontsize=8,
            color=INK,
            zorder=3,
            bbox={"boxstyle": "square,pad=0.12", "facecolor": PAGE_BG, "edgecolor": "none"},
        )
        continue
    rightward = lane[receiver] > lane[sender]
    x0 = bar_edge(sender, y, rightward)
    x1 = bar_edge(receiver, y, not rightward)
    direction = 1 if rightward else -1
    if x1 != lane[receiver]:  # a bar is there: the tip reaches into its green
        x1 += direction * TIP_INSET
    ax.plot(
        [x0, x1 - direction * head_len], [y, y], color=INK, linewidth=1.2, linestyle=LINE_STYLE.get(kind, "-"), zorder=6
    )
    ax.annotate(
        "",
        xy=(x1, y),
        xytext=(x1 - direction * head_len, y),
        arrowprops={"arrowstyle": HEAD_STYLE.get(kind, "-|>"), **head},
        zorder=6,
    )
    ax.annotate(
        text,
        xy=((x0 + x1) / 2, y),
        xytext=(0, 2.5),
        textcoords="offset points",
        ha="center",
        va="bottom",
        fontsize=8,
        color=INK,
        zorder=3,
        bbox={"boxstyle": "square,pad=0.12", "facecolor": PAGE_BG, "edgecolor": "none"},
    )

# Key: a short sample of each line and arrowhead, below the diagram
key_y = last_y + 1.35
key_x = len(participants) - 1 - 4.3
for i, (kind, label) in enumerate(
    [(None, "synchronous message"), (ASYNC, "asynchronous message"), (REPLY, "return message")]
):
    x = key_x + i * 1.6
    ax.plot([x, x + 0.3 - head_len], [key_y, key_y], color=INK, linewidth=1.2, linestyle=LINE_STYLE.get(kind, "-"))
    ax.annotate(
        "",
        xy=(x + 0.3, key_y),
        xytext=(x + 0.3 - head_len, key_y),
        arrowprops={"arrowstyle": HEAD_STYLE.get(kind, "-|>"), **head},
    )
    ax.text(x + 0.36, key_y, label, ha="left", va="center", fontsize=8, color=INK_SOFT)

# Style
title = "Pothole Report · sequence-diagram-uml · python · matplotlib · anyplot.ai"
ax.set_title(title, fontsize=max(8, round(12 * 67 / len(title))), fontweight="medium", color=INK)
ax.set_xlim(-0.6, len(participants) - 0.4)
ax.set_ylim(key_y + 0.45, BOX_Y - 0.55)
ax.set_axis_off()

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
