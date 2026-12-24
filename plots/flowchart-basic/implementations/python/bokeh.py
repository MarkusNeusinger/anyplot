""" anyplot.ai
flowchart-basic: Flowchart with Process Steps, Decisions and a Loop
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-24
"""

import os
import textwrap
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import Arrow, ColumnDataSource, HoverTool, NormalHead, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: one hue per step type, in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Flowchart symbol per step type (FIPS PUB 24); an unknown type draws as a process rectangle
STADIUM, RECTANGLE, DIAMOND = "stadium", "rectangle", "diamond"
SYMBOLS = {"start": STADIUM, "process": RECTANGLE, "decision": DIAMOND, "end": STADIUM}
WRAP_CHARS = 15  # characters per text line inside a shape
FONT_PX = 37  # 28pt shape text in canvas pixels
CHAR_W = 0.56 * FONT_PX  # average glyph width of the sans-serif face
LINE_H = 1.25 * FONT_PX

# Columns: set these to your table's column names
STEP_ID = "Step"  # role: step_id
LABEL = "Label"  # role: label
STEP_TYPE = "Step type"  # role: step_type
NEXT_STEP = "Next step"  # role: next_step
EXIT_LABEL = "Exit"  # role: exit_label
ROW = "Row"  # role: row
COLUMN = "Column"  # role: column

# Data: replace this block with your own table, for example df = pd.read_csv("process.csv")
rows = [
    ("S1", "Online order placed", "start", "S2", None, 0, 0),
    ("S2", "Check shelf stock", "process", "S3", None, 1, 0),
    ("S3", "Items on the shelf?", "decision", "S4", "yes", 2, 0),
    ("S3", "Items on the shelf?", "decision", "S9", "no", 2, 0),
    ("S4", "Pick and bag the order", "process", "S5", None, 3, 0),
    ("S5", "Collected within 7 days?", "decision", "S6", "yes", 4, 0),
    ("S5", "Collected within 7 days?", "decision", "S11", "no", 4, 0),
    ("S6", "Take payment at the counter", "process", "S7", None, 5, 0),
    ("S7", "Payment approved?", "decision", "S8", "yes", 6, 0),
    ("S7", "Payment approved?", "decision", "S13", "no", 6, 0),
    ("S8", "Order handed over", "end", None, None, 7, 0),
    ("S9", "Request a stock transfer", "process", "S10", None, 2, 1),
    ("S10", "Receive the transfer", "process", "S4", None, 3, 1),
    ("S11", "Return items to the shelf", "process", "S12", None, 4, -1),
    ("S12", "Order cancelled", "end", None, None, 5, -1),
    ("S13", "Ask for another card", "process", "S6", None, 6, 1),
]
df = pd.DataFrame(rows, columns=[STEP_ID, LABEL, STEP_TYPE, NEXT_STEP, EXIT_LABEL, ROW, COLUMN])

# Plot: reads only df and the constants above
W, H = 2400, 2400
BORDER, BORDER_TOP = 60, 170
frame_w, frame_h = W - 2 * BORDER, H - BORDER - BORDER_TOP

nodes = df.drop_duplicates(STEP_ID).set_index(STEP_ID)
nodes["text"] = [textwrap.fill(str(label), WRAP_CHARS) for label in nodes[LABEL]]
nodes["kind"] = nodes[STEP_TYPE].astype(str).str.lower()
nodes["symbol"] = nodes["kind"].map(SYMBOLS).fillna(RECTANGLE)
type_order = list(SYMBOLS) + [k for k in nodes["kind"].unique() if k not in SYMBOLS]
type_color = {k: IMPRINT_PALETTE[i] if i < len(IMPRINT_PALETTE) else INK_SOFT for i, k in enumerate(type_order)}

# One shape size per step type, large enough for the longest text of that type
text_w = nodes["text"].map(lambda t: max(len(line) for line in t.split("\n")) * CHAR_W)
text_h = nodes["text"].map(lambda t: (t.count("\n") + 1) * LINE_H)
size = pd.DataFrame({"tw": text_w.groupby(nodes["kind"]).max(), "th": text_h.groupby(nodes["kind"]).max()})
diamond = size.index.map(SYMBOLS) == DIAMOND
size["hw"] = np.where(diamond, size["tw"], size["tw"] / 2 + 0.9 * FONT_PX)
size["hh"] = np.where(diamond, size["th"] / 0.84, size["th"] / 2 + 0.6 * FONT_PX)
nodes["hw"] = nodes["kind"].map(size["hw"])
nodes["hh"] = nodes["kind"].map(size["hh"])

# Grid positions in canvas pixels: rows spread over the frame height, columns beside the main path
grid_row = nodes[ROW].astype(float)
grid_col = nodes[COLUMN].astype(float)
widest = nodes["hw"].max()
col_gap = widest + nodes["hw"].median() + 4.5 * FONT_PX
row_span = max(grid_row.max() - grid_row.min(), 1)
row_gap = (frame_h - 2 * nodes["hh"].max() - 60) / row_span
nodes["x"] = grid_col * col_gap
nodes["y"] = -(grid_row - grid_row.min()) * row_gap
x_mid = (nodes["x"] - nodes["hw"]).min() / 2 + (nodes["x"] + nodes["hw"]).max() / 2
y_mid = (nodes["y"] - nodes["hh"]).min() / 2 + (nodes["y"] + nodes["hh"]).max() / 2

# Shapes: stadium for start/end, rectangle for process, diamond for decision
arc = np.linspace(-np.pi / 2, np.pi / 2, 25)
shape_xs, shape_ys = [], []
for x, y, hw, hh, symbol in nodes[["x", "y", "hw", "hh", "symbol"]].itertuples(index=False):
    if symbol == DIAMOND:
        shape_xs.append([x, x + hw, x, x - hw])
        shape_ys.append([y + hh, y, y - hh, y])
    elif symbol == STADIUM:
        cx = hw - hh
        shape_xs.append(list(x + cx + hh * np.cos(arc)) + list(x - cx - hh * np.cos(arc)))
        shape_ys.append(list(y + hh * np.sin(arc[::-1])) + list(y + hh * np.sin(arc)))
    else:
        shape_xs.append([x - hw, x + hw, x + hw, x - hw])
        shape_ys.append([y + hh, y + hh, y - hh, y - hh])

shapes = ColumnDataSource(
    {
        "xs": shape_xs,
        "ys": shape_ys,
        "color": [type_color[k] for k in nodes["kind"]],
        "x": nodes["x"],
        "y": nodes["y"],
        "text": nodes["text"],
        "label": nodes[LABEL].astype(str),
        "kind": nodes["kind"],
    }
)

# Arrows: orthogonal routes from the border of one shape to the border of the next
edges = df[df[NEXT_STEP].notna() & df[NEXT_STEP].isin(nodes.index)]
paths_x, paths_y, heads = [], [], []
exit_x, exit_y, exit_text, exit_align, exit_base = [], [], [], [], []
for src, dst, answer in edges[[STEP_ID, NEXT_STEP, EXIT_LABEL]].itertuples(index=False):
    s, t = nodes.loc[src], nodes.loc[dst]
    side = np.sign(t["x"] - s["x"])
    if side == 0 and t["y"] < s["y"]:  # downward on the same column: bottom to top
        px, py = [s["x"], t["x"]], [s["y"] - s["hh"], t["y"] + t["hh"]]
    elif t["y"] == s["y"]:  # side by side: corner or side to the near side
        px, py = [s["x"] + side * s["hw"], t["x"] - side * t["hw"]], [s["y"], t["y"]]
    elif side != 0 and t["y"] < s["y"] and s["symbol"] == DIAMOND:  # from a side corner down
        px, py = [s["x"] + side * s["hw"], t["x"], t["x"]], [s["y"], s["y"], t["y"] + t["hh"]]
    elif side != 0:  # down or up beside the target, then in through its near side
        start_y = s["y"] - s["hh"] if t["y"] < s["y"] else s["y"] + s["hh"]
        px, py = [s["x"], s["x"], t["x"] - side * t["hw"]], [start_y, t["y"], t["y"]]
    else:  # loop back on the same column: a track outside the shapes on the right
        track = s["x"] + widest + 1.2 * FONT_PX
        px = [s["x"] + s["hw"], track, track, t["x"] + t["hw"]]
        py = [s["y"], s["y"], t["y"], t["y"]]
    paths_x.append(px)
    paths_y.append(py)
    heads.append((px[-2], py[-2], px[-1], py[-1]))
    if pd.notna(answer) and str(answer).strip():
        if px[0] == s["x"]:  # bottom or top corner: the answer sits right of the corner
            exit_x.append(s["x"] + 0.4 * FONT_PX)
            exit_y.append(py[0] - 0.3 * FONT_PX * np.sign(s["y"] - py[0]))
            exit_align.append("left")
            exit_base.append("top" if py[0] < s["y"] else "bottom")
        else:  # side corner: the answer sits above the arrow, beside the corner
            exit_x.append(px[0] + side * 0.4 * FONT_PX)
            exit_y.append(s["y"] + 0.3 * FONT_PX)
            exit_align.append("left" if side > 0 else "right")
            exit_base.append("bottom")
        exit_text.append(str(answer))

p = figure(
    width=W,
    height=H,
    title="Click-and-Collect Order · flowchart-basic · python · bokeh · anyplot.ai",
    toolbar_location=None,
    x_range=Range1d(x_mid - frame_w / 2, x_mid + frame_w / 2),
    y_range=Range1d(y_mid - frame_h / 2, y_mid + frame_h / 2),
    min_border_left=BORDER,
    min_border_right=BORDER,
    min_border_bottom=BORDER,
    min_border_top=BORDER_TOP,
)

p.multi_line(xs=paths_x, ys=paths_y, line_color=INK_SOFT, line_width=4)
p.add_layout(
    Arrow(
        end=NormalHead(size=30, fill_color=INK_SOFT, line_color=INK_SOFT, line_width=1),
        line_alpha=0,
        source=ColumnDataSource(
            {
                "x0": [h[0] for h in heads],
                "y0": [h[1] for h in heads],
                "x1": [h[2] for h in heads],
                "y1": [h[3] for h in heads],
            }
        ),
        x_start="x0",
        y_start="y0",
        x_end="x1",
        y_end="y1",
    )
)

shape_renderer = p.patches(
    xs="xs", ys="ys", source=shapes, fill_color="color", fill_alpha=0.22, line_color="color", line_width=5
)
p.add_tools(HoverTool(renderers=[shape_renderer], tooltips=[(LABEL, "@label"), (STEP_TYPE, "@kind")]))
p.text(
    x="x",
    y="y",
    text="text",
    source=shapes,
    text_align="center",
    text_baseline="middle",
    text_font_size="28pt",
    text_color=INK,
    text_line_height=1.25,
)
p.text(
    x=exit_x,
    y=exit_y,
    text=exit_text,
    text_align=exit_align,
    text_baseline=exit_base,
    text_font_size="26pt",
    text_font_style="italic",
    text_color=INK_SOFT,
)

# Style: no axes, ticks or grid, because positions carry no scale
p.title.text_font_size = "48pt"
p.title.text_color = INK
p.title.align = "center"
p.axis.visible = False
p.grid.visible = False
p.outline_line_color = None
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG

# Save: interactive HTML, then a headless Chrome screenshot of it
output_file(f"plot-{THEME}.html")
save(p)

opts = Options()
for arg in ("--headless=new", "--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu", f"--window-size={W},{H}"):
    opts.add_argument(arg)
opts.add_argument("--hide-scrollbars")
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
