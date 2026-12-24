""" anyplot.ai
sequence-diagram-uml: Sequence Diagram with Lifelines, Messages and Activation Bars (UML)
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-24
"""

import os
import time
from pathlib import Path

import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import Arrow, ColumnDataSource, LabelSet, NormalHead, OpenHead, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: one color per participant, in order of first appearance
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: layout of the diagram in data units (one lifeline gap = 1, one step = 1)
BAR_W = 0.11  # width of an activation bar
ASYNC_BAR = 0.55  # length of the short bar an asynchronous message starts
SELF_TOP = 0.18  # where the nested bar of a self call starts, above its returning arrow
SELF_DROP = 0.38  # how far a self call loop runs down before it returns
SELF_END = 0.78  # where the nested bar of a self call ends, before the next step
LOOP_W = 0.12  # how far a self call loop runs to the right
CHAR_W = 0.5  # average glyph width as a share of the font size
CALL, ASYNC, REPLY = "call", "async", "reply"  # the three UML message kinds

# Columns: set these to your table's column names
STEP = "Step"  # role: step
SENDER = "Sender"  # role: sender
RECEIVER = "Receiver"  # role: receiver
MESSAGE = "Message"  # role: message
KIND = "Kind"  # role: kind
REPLY_TO = "Reply to step"  # role: reply_to

# Data: replace this block with your own table, for example df = pd.read_csv("messages.csv")
rows = [
    (1, "Dev CLI", "CI server", "trigger pipeline", "call", None),
    (2, "CI server", "CI server", "validate config", "call", None),
    (3, "CI server", "Build runner", "run build job", "call", None),
    (4, "Build runner", "Build runner", "compile + test", "call", None),
    (5, "Build runner", "Registry", "push image", "call", None),
    (6, "Registry", "Build runner", "image digest", "reply", 5),
    (7, "Build runner", "CI server", "build passed", "reply", 3),
    (8, "CI server", "Cluster API", "roll out release", "call", None),
    (9, "Cluster API", "CI server", "rollout started", "reply", 8),
    (10, "CI server", "Chat bot", "post build status", "async", None),
    (11, "CI server", "Dev CLI", "pipeline green", "reply", 1),
]
df = pd.DataFrame(rows, columns=[STEP, SENDER, RECEIVER, MESSAGE, KIND, REPLY_TO])
df[REPLY_TO] = df[REPLY_TO].astype("Int64")

# Plot: reads only df and the constants above
msgs = df.dropna(subset=[SENDER, RECEIVER]).sort_values(STEP, kind="stable").reset_index(drop=True)
msgs[[SENDER, RECEIVER]] = msgs[[SENDER, RECEIVER]].astype(str)
msgs[MESSAGE] = msgs[MESSAGE].fillna("").astype(str)
msgs[KIND] = msgs[KIND].fillna(CALL).astype(str).str.lower()
order = list(dict.fromkeys(name for pair in zip(msgs[SENDER], msgs[RECEIVER], strict=True) for name in pair))
col = {name: i for i, name in enumerate(order)}
# One Imprint color per participant; past eight participants every bar takes the brand green
many = len(order) > len(IMPRINT_PALETTE)
color = {name: IMPRINT_PALETTE[0 if many else i] for i, name in enumerate(order)}
y_of = {step: -i for i, step in enumerate(msgs[STEP])}  # evenly spaced, top to bottom
last_y = -(len(msgs) - 1)

# Activation bars: a call opens a bar on its receiver, its reply closes it
starter = msgs[SENDER].iloc[0]
starter_rows = msgs[(msgs[SENDER] == starter) | (msgs[RECEIVER] == starter)]
bars = [{"who": starter, "depth": 0, "top": 0.0, "bottom": float(y_of[starter_rows[STEP].iloc[-1]])}]
open_bars = {}  # call step -> index into bars
for _, m in msgs.iterrows():
    y = y_of[m[STEP]]
    running = [b for b in bars if b["top"] >= y and (b["bottom"] is None or b["bottom"] <= y)]
    depth = sum(1 for b in running if b["who"] == m[RECEIVER])
    if m[KIND] == REPLY:
        key = m[REPLY_TO] if pd.notna(m[REPLY_TO]) and m[REPLY_TO] in open_bars else None
        if key is None:  # without reply_to, answer the most recent open call of this pair
            key = next((s for s in reversed(open_bars) if bars[open_bars[s]]["who"] == m[SENDER]), None)
        if key is not None:
            bars[open_bars.pop(key)]["bottom"] = float(y)
    elif m[SENDER] == m[RECEIVER]:
        bars.append({"who": m[SENDER], "depth": depth, "top": y - SELF_TOP, "bottom": y - SELF_END})
    elif m[KIND] == ASYNC:
        bars.append({"who": m[RECEIVER], "depth": depth, "top": float(y), "bottom": y - ASYNC_BAR})
    else:
        open_bars[m[STEP]] = len(bars)
        bars.append({"who": m[RECEIVER], "depth": depth, "top": float(y), "bottom": None})
for b in bars:
    b["bottom"] = last_y if b["bottom"] is None else b["bottom"]  # a call never answered runs to the end
    b["left"] = col[b["who"]] + (b["depth"] - 1) * BAR_W / 2
    b["right"] = b["left"] + BAR_W
bars_df = pd.DataFrame(bars).sort_values("depth", kind="stable")
bars_df["fill"] = bars_df["who"].map(color)

# Arrow ends: the facing edge of the innermost bar running at that height, else the lifeline
arrows = {CALL: [], ASYNC: [], REPLY: []}
labels = []
loops = []
for _, m in msgs.iterrows():
    y = y_of[m[STEP]]
    ends = []
    for who in (m[SENDER], m[RECEIVER]):
        live = bars_df[(bars_df["who"] == who) & (bars_df["top"] >= y) & (bars_df["bottom"] <= y)]
        ends.append(live.sort_values("depth").iloc[-1] if len(live) else None)
    xs, xr = col[m[SENDER]], col[m[RECEIVER]]
    if m[SENDER] == m[RECEIVER]:
        x0 = ends[0]["right"] if ends[0] is not None else xs
        nested = bars_df[(bars_df["who"] == m[SENDER]) & (bars_df["top"] == y - SELF_TOP)].iloc[-1]
        x_out = max(x0, nested["right"]) + LOOP_W
        loops.append(([x0, x_out, x_out], [y, y, y - SELF_DROP]))
        arrows[CALL].append((x_out, y - SELF_DROP, nested["right"], y - SELF_DROP))
        # the text runs from the loop to the next participant's bar
        labels.append(
            (
                x_out + 0.04,
                y - SELF_DROP / 2,
                m[MESSAGE],
                "left",
                "middle",
                col[m[SENDER]] + 1 - BAR_W / 2 - x_out - 0.04,
            )
        )
        continue
    right = xr > xs
    x0 = xs if ends[0] is None else (ends[0]["right"] if right else ends[0]["left"])
    x1 = xr if ends[1] is None else (ends[1]["left"] if right else ends[1]["right"])
    arrows[m[KIND] if m[KIND] in arrows else CALL].append((x0, y, x1, y))
    labels.append(((x0 + x1) / 2, y + 0.1, m[MESSAGE], "center", "bottom", abs(x1 - x0)))

# Text size: the longest message must fit its arrow (or the gap right of its loop)
x_lo, x_hi = -0.5, len(order) - 0.5
px_per_unit = (3200 - 80) / (x_hi - x_lo)
fits = [span * px_per_unit / (CHAR_W * max(len(text), 1)) for _, _, text, _, _, span in labels]
msg_px = max(min(46, 0.96 * min(fits)), 20)
name_px = max(min(46, 0.8 * px_per_unit / (CHAR_W * max(len(n) for n in order))), 20)

title = "Release Pipeline Run · sequence-diagram-uml · python · bokeh · anyplot.ai"
box_top, box_h = 1.55, 0.75
key_y = last_y - 1.35
p = figure(
    width=3200,
    height=1800,
    title=title,
    toolbar_location=None,
    x_range=Range1d(x_lo, x_hi),
    y_range=Range1d(key_y - 0.6, box_top + 0.15),
    min_border_top=110,
    min_border_bottom=40,
    min_border_left=40,
    min_border_right=40,
)
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None
p.axis.visible = False
p.grid.visible = False
p.title.text_color = INK
p.title.text_font_size = f"{round(50 * min(1, 67 / len(title)))}pt"
p.title.align = "center"

# Name boxes and dashed lifelines
names = ColumnDataSource({"x": list(range(len(order))), "name": order, "edge": [color[n] for n in order]})
p.rect(
    x="x",
    y=box_top - box_h / 2,
    width=0.8,
    height=box_h,
    source=names,
    fill_color=ELEVATED_BG,
    line_color="edge",
    line_width=7,
)
p.text(
    x="x",
    y=box_top - box_h / 2,
    text="name",
    source=names,
    text_align="center",
    text_baseline="middle",
    text_color=INK,
    text_font_size=f"{name_px * 0.75:.0f}pt",
    text_font_style="bold",
)
p.segment(
    x0="x",
    y0=box_top - box_h,
    x1="x",
    y1=last_y - 0.7,
    source=names,
    line_color=INK_SOFT,
    line_width=3,
    line_dash=[14, 10],
)

# Activation bars, nested bars on top with a page-colored edge
p.quad(
    left="left",
    right="right",
    top="top",
    bottom="bottom",
    source=ColumnDataSource(bars_df),
    fill_color="fill",
    line_color=PAGE_BG,
    line_width=3,
)

# Self call loops: out to the right and down, then back with a filled head
p.multi_line(xs=[lx for lx, _ in loops], ys=[ly for _, ly in loops], line_color=INK, line_width=4, line_join="miter")

# Messages: call = solid + filled head, async = solid + open head, reply = dashed + open head
heads = {
    CALL: lambda: NormalHead(size=34, fill_color=INK, line_color=INK, line_width=2),
    ASYNC: lambda: OpenHead(size=34, line_color=INK, line_width=4),
    REPLY: lambda: OpenHead(size=34, line_color=INK, line_width=4),
}
dashes = {CALL: "solid", ASYNC: "solid", REPLY: [22, 12]}
for kind, segs in arrows.items():
    if segs:
        x0s, y0s, x1s, y1s = zip(*segs, strict=True)
        p.add_layout(
            Arrow(
                end=heads[kind](),
                source=ColumnDataSource({"x0": x0s, "y0": y0s, "x1": x1s, "y1": y1s}),
                x_start="x0",
                y_start="y0",
                x_end="x1",
                y_end="y1",
                line_color=INK,
                line_width=4,
                line_dash=dashes[kind],
            )
        )

# Message texts: a page-colored patch behind each one interrupts the lifelines it crosses
for align, baseline in {(a, b) for _, _, _, a, b, _ in labels}:
    group = [lab for lab in labels if lab[3] == align and lab[4] == baseline]
    p.add_layout(
        LabelSet(
            x="x",
            y="y",
            text="text",
            text_align=align,
            text_baseline=baseline,
            source=ColumnDataSource(
                {"x": [g[0] for g in group], "y": [g[1] for g in group], "text": [g[2] for g in group]}
            ),
            text_color=INK,
            text_font_size=f"{msg_px * 0.75:.0f}pt",
            background_fill_color=PAGE_BG,
            background_fill_alpha=1.0,
        )
    )

# Key below the diagram: a short sample of each line and arrowhead
key_x = (x_lo + x_hi) / 2 - 1.95
p.rect(x=key_x + 1.95, y=key_y, width=4.1, height=0.62, fill_color=ELEVATED_BG, line_color=INK_SOFT, line_width=2)
for i, (kind, text) in enumerate([(CALL, "call (sender waits)"), (ASYNC, "asynchronous"), (REPLY, "reply")]):
    x0 = key_x + 0.15 + i * 1.4
    p.add_layout(
        Arrow(
            end=heads[kind](),
            x_start=x0,
            y_start=key_y,
            x_end=x0 + 0.42,
            y_end=key_y,
            line_color=INK,
            line_width=4,
            line_dash=dashes[kind],
        )
    )
    p.text(
        x=[x0 + 0.5],
        y=[key_y],
        text=[text],
        text_align="left",
        text_baseline="middle",
        text_color=INK_SOFT,
        text_font_size="34pt",
    )

# Save: HTML, then a headless Chrome screenshot of it
output_file(f"plot-{THEME}.html", title=title)
save(p)

W, H = 3200, 1800
opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={W},{H}",
    "--hide-scrollbars",
):
    opts.add_argument(arg)
driver = webdriver.Chrome(options=opts)
driver.set_window_size(W, H)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
