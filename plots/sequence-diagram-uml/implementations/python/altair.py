""" anyplot.ai
sequence-diagram-uml: Sequence Diagram with Lifelines, Messages and Activation Bars (UML)
Library: altair 6.3.0 | Python 3.14.11
Quality: 88/100 | Updated: 2026-12-25
"""

import os

import altair as alt
import pandas as pd
from PIL import Image


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: one hue per participant, in order of first appearance
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: UML message kinds and their line style
CALL, ASYNC, REPLY = "call", "async", "reply"
DASH = {CALL: [1, 0], ASYNC: [1, 0], REPLY: [7, 5]}

# Columns: set these to your table's column names
STEP = "Step"  # role: step
SENDER = "Sender"  # role: sender
RECEIVER = "Receiver"  # role: receiver
MESSAGE = "Message"  # role: message
KIND = "Kind"  # role: kind
REPLY_TO = "Reply to step"  # role: reply_to

# Data: replace this block with your own table, for example df = pd.read_csv("sequence.csv")
rows = [
    (1, "Player app", "Stream API", "request track", "call", None),
    (2, "Stream API", "Stream API", "verify token", "call", None),
    (3, "Stream API", "Licensing", "check licence", "call", None),
    (4, "Licensing", "Catalog", "look up region", "call", None),
    (5, "Catalog", "Licensing", "region rights", "reply", 4),
    (6, "Licensing", "Stream API", "licence ok", "reply", 3),
    (7, "Stream API", "CDN edge", "sign stream URL", "call", None),
    (8, "CDN edge", "Stream API", "signed URL", "reply", 7),
    (9, "Stream API", "Royalty log", "log play", "async", None),
    (10, "Stream API", "Player app", "stream URL", "reply", 1),
    (11, "Player app", "CDN edge", "fetch audio segments", "call", None),
    (12, "CDN edge", "Player app", "audio segments", "reply", 11),
]
df = pd.DataFrame(rows, columns=[STEP, SENDER, RECEIVER, MESSAGE, KIND, REPLY_TO])
df[REPLY_TO] = df[REPLY_TO].astype("Int64")

# Plot: reads only df and the constants above
seq = df.dropna(subset=[STEP, SENDER, RECEIVER]).sort_values(STEP).reset_index(drop=True)
seq[KIND] = seq[KIND].fillna(CALL).astype(str)
seq[MESSAGE] = seq[MESSAGE].fillna("").astype(str)
seq["y"] = range(1, len(seq) + 1)  # evenly spaced heights: order, not duration
y_of_step = dict(zip(seq[STEP], seq["y"], strict=True))
last_y = len(seq)

participants = list(dict.fromkeys(seq[[SENDER, RECEIVER]].to_numpy().ravel()))
x_of = {name: i for i, name in enumerate(participants)}
# Past eight participants the hues repeat; every box carries its name, so identity stays readable
color_of = {name: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, name in enumerate(participants)}

# Layout in data units; the fitted view is 780 px wide, about 395 px high
KEY_ROOM = 1.5
x_lo, x_hi = -0.55, len(participants) - 1 + KEY_ROOM
y_lo, y_hi = -1.3, last_y + 0.9
px_x = 780 / (x_hi - x_lo)
px_y = 395 / (y_hi - y_lo)
HALF_BAR = 5.5 / px_x
LOOP_W = 26 / px_x
LOOP_DROP = 0.36
FONT = 11
EDGE_INSET = 0.75 / px_x
HEAD_LEN = 17.0 / px_x  # filled head length in data units; its shaft stops inside the triangle
SHAFT_BACK = HEAD_LEN * 0.5
CHAR_W = FONT * 0.56 / px_x

# Activation bars: the starter, every call until its reply, every async receiver, every self call
starter = seq.loc[0, SENDER]
starter_end = seq.loc[(seq[SENDER] == starter) | (seq[RECEIVER] == starter), "y"].max()
bars = [{"who": starter, "y0": 1.0, "y1": float(starter_end)}]
replies = seq[seq[KIND] == REPLY]
reply_y = dict(zip(replies[REPLY_TO], replies["y"], strict=True))
for step, sender, receiver, kind, y in zip(seq[STEP], seq[SENDER], seq[RECEIVER], seq[KIND], seq["y"], strict=True):
    if kind == REPLY:
        continue
    if sender == receiver:
        # starts a little above the loop's return leg so its head lands on the bar's side edge
        bars.append({"who": receiver, "y0": y + LOOP_DROP - 0.12, "y1": y + 0.62})
    elif kind == ASYNC:
        bars.append({"who": receiver, "y0": float(y), "y1": y + 0.6})
    else:
        bars.append({"who": receiver, "y0": float(y), "y1": float(reply_y.get(step, last_y))})
for bar in bars:
    bar["level"] = sum(o["who"] == bar["who"] and o["y0"] < bar["y0"] < o["y1"] for o in bars)
    bar["xc"] = x_of[bar["who"]] + bar["level"] * HALF_BAR
    bar["participant"] = bar["who"]
    bar["fill"] = color_of[bar["who"]]
bars_df = pd.DataFrame(bars).sort_values("level")
bars_df["x0"] = bars_df["xc"] - HALF_BAR
bars_df["x1"] = bars_df["xc"] + HALF_BAR
# Steps are whole numbers: a bar is active from the step it starts in until the step it ends in
bars_df["from_step"] = bars_df["y0"].floordiv(1).astype(int)
bars_df["to_step"] = bars_df["y1"].floordiv(1).astype(int)


def bar_edge(who, y, right):
    """Outer edge of the innermost bar running at height y, or the lifeline."""
    running = [b for b in bars if b["who"] == who and b["y0"] <= y <= b["y1"]]
    if not running:
        return float(x_of[who])
    xc = max(running, key=lambda b: b["level"])["xc"]
    # the page-colored bar outline covers 0.75 px inside the edge: land on the colored fill
    return xc + HALF_BAR - EDGE_INSET if right else xc - HALF_BAR + EDGE_INSET


# Arrows, arrowheads, message texts and the patches that interrupt lifelines behind them
segments, heads, labels, loop_labels, patches = [], [], [], [], []
for sender, receiver, text, kind, y in zip(seq[SENDER], seq[RECEIVER], seq[MESSAGE], seq[KIND], seq["y"], strict=True):
    text_w = len(text) * CHAR_W
    if sender == receiver:
        x_out = bar_edge(sender, y, True)
        x_in = bar_edge(sender, y + LOOP_DROP, True)
        x_far = x_out + LOOP_W
        for xa, ya, xb, yb in [
            (x_out, y, x_far, y),
            (x_far, y, x_far, y + LOOP_DROP),
            (x_far, y + LOOP_DROP, x_in + SHAFT_BACK, y + LOOP_DROP),
        ]:
            segments.append({"x": xa, "y": ya, "x2": xb, "y2": yb, "kind": kind})
        heads.append({"x": x_in, "y": y + LOOP_DROP, "angle": 180, "kind": CALL})
        # The text stands level with the upper edge of the loop
        x_text, y_text = x_far + 6 / px_x, float(y)
        loop_labels.append({"x": x_text, "y": y_text, "text": text})
        # Interrupt a lifeline only where the text really crosses one
        loop_w = len(text) * FONT * 0.46 / px_x  # measured width of this font, tighter than CHAR_W
        if any(x_text - 3 / px_x < x_of[p] < x_text + loop_w + 3 / px_x for p in participants):
            patches.append(
                {
                    "x0": x_text - 3 / px_x,
                    "x1": x_text + loop_w + 3 / px_x,
                    "y0": y_text - 7 / px_y,
                    "y1": y_text + 7 / px_y,
                }
            )
        continue
    to_right = x_of[receiver] > x_of[sender]
    x_start = bar_edge(sender, y, to_right)
    x_end = bar_edge(receiver, y, not to_right)
    # A filled head is sharp only when the shaft stops inside the triangle
    x_line_end = x_end - SHAFT_BACK * (1 if to_right else -1) if kind == CALL else x_end
    segments.append({"x": x_start, "y": y, "x2": x_line_end, "y2": y, "kind": kind})
    heads.append({"x": x_end, "y": y, "angle": 0 if to_right else 180, "kind": kind})
    x_text, y_text = (x_start + x_end) / 2, y - 3 / px_y
    labels.append({"x": x_text, "y": y_text, "text": text})
    patches.append(
        {
            "x0": x_text - text_w / 2 - 3 / px_x,
            "x1": x_text + text_w / 2 + 3 / px_x,
            "y0": y_text - 13 / px_y,
            "y1": y_text + 1 / px_y,
        }
    )
patches_df = pd.DataFrame(patches)

# Key: a short sample of each line and arrowhead, right of the last lifeline
key_x = len(participants) - 1 + 0.45
key_kinds = list(DASH)
key_df = pd.DataFrame(
    {
        "kind": key_kinds,
        "x": [key_x] * len(key_kinds),
        "x2": [key_x + 34 / px_x] * len(key_kinds),
        "y": [last_y - 1.6 + 0.9 * i for i in range(len(key_kinds))],
    }
)
key_df["text"] = key_df["kind"]
key_df["tx"] = key_df["x2"] + 8 / px_x
segments += [
    {"x": r.x, "y": r.y, "x2": r.x2 - (SHAFT_BACK if r.kind == CALL else 0), "y2": r.y, "kind": r.kind}
    for r in key_df.itertuples()
]
heads += [{"x": r.x2, "y": r.y, "angle": 0, "kind": r.kind} for r in key_df.itertuples()]
segments_df = pd.DataFrame(segments)
heads_df = pd.DataFrame(heads)

boxes_df = pd.DataFrame(
    {
        "participant": participants,
        "x": [x_of[p] for p in participants],
        "x0": [x_of[p] - 0.43 for p in participants],
        "x1": [x_of[p] + 0.43 for p in participants],
        "fill": [color_of[p] for p in participants],
        "y": -0.75,
        "y_top": -1.15,
        "y_bottom": -0.35,
    }
)
lifelines_df = boxes_df.assign(y0=-0.35, y1=last_y + 0.65)

X = alt.Scale(domain=[x_lo, x_hi], nice=False, zero=False)
Y = alt.Scale(domain=[y_lo, y_hi], reverse=True, nice=False, zero=False)
x_enc = alt.X("x:Q", scale=X, axis=None)
y_enc = alt.Y("y:Q", scale=Y, axis=None)

lifelines = (
    alt.Chart(lifelines_df)
    .mark_rule(color=INK_SOFT, strokeWidth=1.3, strokeDash=[5, 4], opacity=0.8)
    .encode(x=x_enc, y=alt.Y("y0:Q", scale=Y, axis=None), y2="y1:Q")
)
gaps = (
    alt.Chart(patches_df)
    .mark_rect(color=PAGE_BG)
    .encode(x=alt.X("x0:Q", scale=X, axis=None), x2="x1:Q", y=alt.Y("y0:Q", scale=Y, axis=None), y2="y1:Q")
)
bar_rects = (
    alt.Chart(bars_df)
    .mark_rect(stroke=PAGE_BG, strokeWidth=1.5)
    .encode(
        x=alt.X("x0:Q", scale=X, axis=None),
        x2="x1:Q",
        y=alt.Y("y0:Q", scale=Y, axis=None),
        y2="y1:Q",
        color=alt.Color("fill:N", scale=None),
        tooltip=[
            alt.Tooltip("participant:N", title="Participant"),
            alt.Tooltip("from_step:Q", title="Active from step"),
            alt.Tooltip("to_step:Q", title="Active until step"),
        ],
    )
)
box_rects = (
    alt.Chart(boxes_df)
    .mark_rect(fill=ELEVATED_BG, strokeWidth=2.2, cornerRadius=3)
    .encode(
        x=alt.X("x0:Q", scale=X, axis=None),
        x2="x1:Q",
        y=alt.Y("y_top:Q", scale=Y, axis=None),
        y2="y_bottom:Q",
        stroke=alt.Stroke("fill:N", scale=None),
    )
)
box_names = (
    alt.Chart(boxes_df)
    .mark_text(color=INK, fontSize=12, fontWeight="bold")
    .encode(x=x_enc, y=y_enc, text="participant:N")
)
arrow_lines = (
    alt.Chart(segments_df)
    .mark_rule(color=INK, strokeWidth=1.7)
    .encode(
        x=x_enc,
        y=y_enc,
        x2="x2:Q",
        y2="y2:Q",
        strokeDash=alt.StrokeDash("kind:N", scale=alt.Scale(domain=list(DASH), range=list(DASH.values())), legend=None),
    )
)
filled_heads = (
    alt.Chart(heads_df)
    .transform_filter(alt.datum.kind == CALL)
    .mark_point(shape="M0,0L-1.6,-0.6L-1.6,0.6Z", filled=True, color=INK, opacity=1, size=110)
    .encode(x=x_enc, y=y_enc, angle=alt.Angle("angle:Q", scale=None))
)
open_heads = (
    alt.Chart(heads_df)
    .transform_filter(alt.datum.kind != CALL)
    .mark_point(shape="M-1.6,-0.6L0,0L-1.6,0.6", filled=False, color=INK, opacity=1, strokeWidth=1.7, size=110)
    .encode(x=x_enc, y=y_enc, angle=alt.Angle("angle:Q", scale=None))
)
message_texts = (
    alt.Chart(pd.DataFrame(labels))
    .mark_text(color=INK, fontSize=FONT, baseline="bottom", align="center")
    .encode(x=x_enc, y=y_enc, text="text:N")
)
loop_texts = (
    alt.Chart(pd.DataFrame(loop_labels, columns=["x", "y", "text"]))
    .mark_text(color=INK, fontSize=FONT, baseline="middle", align="left")
    .encode(x=x_enc, y=y_enc, text="text:N")
)
key_texts = (
    alt.Chart(key_df)
    .mark_text(color=INK_SOFT, fontSize=10, baseline="middle", align="left")
    .encode(x=alt.X("tx:Q", scale=X, axis=None), y=y_enc, text="text:N")
)
key_title = (
    alt.Chart(pd.DataFrame({"x": [key_x], "y": [key_df["y"].min() - 0.8], "text": ["Message kind"]}))
    .mark_text(color=INK, fontSize=10, fontWeight="bold", baseline="middle", align="left")
    .encode(x=x_enc, y=y_enc, text="text:N")
)

title = "Playing a Streamed Track · sequence-diagram-uml · python · altair · anyplot.ai"
chart = (
    alt.layer(
        lifelines,
        gaps,
        bar_rects,
        box_rects,
        box_names,
        arrow_lines,
        filled_heads,
        open_heads,
        message_texts,
        loop_texts,
        key_title,
        key_texts,
    )
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(title, fontSize=round(16 * min(1.0, 67 / len(title))), fontWeight="bold"),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_title(color=INK, anchor="start", offset=6)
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
