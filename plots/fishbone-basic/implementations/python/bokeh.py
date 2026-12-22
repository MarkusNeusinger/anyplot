""" anyplot.ai
fishbone-basic: Fishbone Diagram for Root Cause Analysis (Ishikawa)
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-22
"""

import math
import os
import textwrap
import time
from pathlib import Path

import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: one hue per category bone, in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
PROBLEM = "Checkout API latency spikes above 2 s"  # the effect at the head of the spine
W, H = 3200, 1800

# Columns: set these to your table's column names
CATEGORY = "Category"  # role: category
CAUSE = "Cause"  # role: cause
SUB_CAUSE = "Sub-cause"  # role: sub_cause

# Data: replace this block with your own table, for example df = pd.read_csv("incident_causes.csv")
rows = [
    ("Infrastructure", "Undersized DB pool", "Default config kept"),
    ("Infrastructure", "Noisy neighbour VM", None),
    ("Infrastructure", "Slow disk I/O", None),
    ("Code", "N+1 queries", "ORM lazy loading"),
    ("Code", "Blocking HTTP calls", None),
    ("Code", "No request timeout", None),
    ("Code", "Memory leak", None),
    ("Configuration", "Cache TTL too short", None),
    ("Configuration", "Low autoscale limit", "Copied from staging"),
    ("Data", "Unindexed order table", "Missed in migration"),
    ("Data", "Hot partition key", None),
    ("Data", "Large cart payloads", None),
    ("Monitoring", "No p99 latency alert", None),
    ("Monitoring", "Sparse tracing", "Sampling at 1 %"),
    ("People", "On-call handover gap", None),
    ("People", "Review skipped", "Release deadline"),
    ("People", "New hires untrained", None),
]
df = pd.DataFrame(rows, columns=[CATEGORY, CAUSE, SUB_CAUSE])

# Plot: reads only df and the constants above
categories = list(df[CATEGORY].dropna().unique())
n_pairs = math.ceil(len(categories) / 2)

# One screen row per cause and per sub-cause, in the data's order
bone_rows = {}
for cat in categories:
    cat_rows = df[df[CATEGORY] == cat]
    rows_of_bone = []
    for cause in cat_rows[CAUSE].dropna().unique():
        rows_of_bone.append((str(cause), False))
        subs = cat_rows.loc[cat_rows[CAUSE] == cause, SUB_CAUSE]
        rows_of_bone += [(str(s), True) for s in subs if pd.notna(s) and str(s).strip()]
    bone_rows[cat] = rows_of_bone
max_rows = max(len(r) for r in bone_rows.values())

# Sizes in screen pixels (1 data unit = 1 px; bokeh pt x 1.333 = px)
frame_h = H - 120
spine_y = frame_h / 2
bone_h = spine_y - 170
lean = 0.45  # horizontal run per unit of bone height, leaning away from the head
rib_len = 170
cause_pt, sub_pt, cat_pt, head_pt = 30, 25, 36, 36
max_label = max(len(t) * (cause_pt if not s else sub_pt) for r in bone_rows.values() for t, s in r) * 1.333 * 0.53

head_lines = textwrap.wrap(PROBLEM, 16)
head_w = max(len(line) for line in head_lines) * head_pt * 1.333 * 0.6 + 90
head_h = len(head_lines) * head_pt * 1.333 * 1.35 + 80
spine_end = W - head_w - 50
first_joint = 40 + bone_h * lean + rib_len + max_label
last_joint = spine_end - 140
spacing = (last_joint - first_joint) / max(n_pairs - 1, 1)

# Shrink the text when the bones sit too close for the longest label or the rows crowd a bone
row_slot = 0.7 * bone_h / max(max_rows - 1, 1)
scale = min(1.0, (spacing - rib_len - 60) / max_label if n_pairs > 1 else 1.0, row_slot / (cause_pt * 1.333 * 1.4))

bones = {"x0": [], "y0": [], "x1": [], "y1": [], "color": []}
ribs = {"x0": [], "y0": [], "x1": [], "y1": [], "color": [], "width": []}
cause_txt = {"x": [], "y": [], "text": []}
sub_txt = {"x": [], "y": [], "text": []}
cat_txt = {"x": [], "y": [], "text": [], "color": [], "baseline": []}

for i, cat in enumerate(categories):
    color = IMPRINT_PALETTE[i]
    side = 1 if i % 2 == 0 else -1
    joint_x = first_joint + (i // 2) * spacing if n_pairs > 1 else (first_joint + last_joint) / 2
    tip_x, tip_y = joint_x - bone_h * lean, spine_y + side * bone_h
    bones["x0"].append(joint_x)
    bones["y0"].append(spine_y)
    bones["x1"].append(tip_x)
    bones["y1"].append(tip_y)
    bones["color"].append(color)
    cat_txt["x"].append(tip_x)
    cat_txt["y"].append(tip_y + side * 26)
    cat_txt["text"].append(str(cat))
    cat_txt["color"].append(color)
    cat_txt["baseline"].append("bottom" if side == 1 else "top")

    # Rows run top to bottom on screen; t is the share of the bone height from the spine
    entries = bone_rows[cat]
    k = len(entries)
    ts = [0.88 - r * 0.7 / max(k - 1, 1) for r in range(k)] if k > 1 else [0.55]
    if side == -1:
        ts = ts[::-1]
    parent = None
    for (label, is_sub), t in zip(entries, ts, strict=True):
        y = spine_y + side * bone_h * t
        bone_x = joint_x - bone_h * lean * t
        if not is_sub:
            parent = (bone_x - rib_len * 0.6, y)
            ribs["x0"].append(bone_x)
            ribs["y0"].append(y)
            ribs["x1"].append(bone_x - rib_len)
            ribs["y1"].append(y)
            ribs["color"].append(color)
            ribs["width"].append(5)
            cause_txt["x"].append(bone_x - rib_len - 14)
            cause_txt["y"].append(y)
            cause_txt["text"].append(label)
        else:
            # A sub-cause hangs from its cause's rib: a drop line, then a short twig to its label
            px, py = parent
            ribs["x0"] += [px, px]
            ribs["y0"] += [py, y]
            ribs["x1"] += [px, px - 70]
            ribs["y1"] += [y, y]
            ribs["color"] += [color, color]
            ribs["width"] += [3, 3]
            sub_txt["x"].append(px - 84)
            sub_txt["y"].append(y)
            sub_txt["text"].append(label)

p = figure(
    width=W,
    height=H,
    title="fishbone-basic · python · bokeh · anyplot.ai",
    toolbar_location=None,
    x_range=Range1d(0, W),
    y_range=Range1d(0, frame_h),
    min_border_top=40,
    min_border_bottom=0,
    min_border_left=0,
    min_border_right=0,
)

# Spine into the head
p.segment(x0=40, y0=spine_y, x1=spine_end, y1=spine_y, line_color=INK_SOFT, line_width=12)
p.segment(x0="x0", y0="y0", x1="x1", y1="y1", line_color="color", line_width=9, source=ColumnDataSource(bones))
p.segment(x0="x0", y0="y0", x1="x1", y1="y1", line_color="color", line_width="width", source=ColumnDataSource(ribs))

# Problem statement boxed at the head
p.quad(
    left=spine_end,
    right=spine_end + head_w,
    bottom=spine_y - head_h / 2,
    top=spine_y + head_h / 2,
    fill_color=ELEVATED_BG,
    line_color=INK,
    line_width=6,
)
p.text(
    x=spine_end + head_w / 2,
    y=spine_y,
    text=["\n".join(head_lines)],
    text_align="center",
    text_baseline="middle",
    text_color=INK,
    text_font_style="bold",
    text_font_size=f"{round(head_pt * scale)}pt",
    text_line_height=1.3,
)

# Labels: causes, sub-causes, and the category name boxed at each bone's outer end
p.text(
    x="x",
    y="y",
    text="text",
    source=ColumnDataSource(cause_txt),
    text_align="right",
    text_baseline="middle",
    text_color=INK,
    text_font_size=f"{round(cause_pt * scale)}pt",
)
p.text(
    x="x",
    y="y",
    text="text",
    source=ColumnDataSource(sub_txt),
    text_align="right",
    text_baseline="middle",
    text_color=INK_SOFT,
    text_font_style="italic",
    text_font_size=f"{round(sub_pt * scale)}pt",
)
p.text(
    x="x",
    y="y",
    text="text",
    source=ColumnDataSource(cat_txt),
    text_align="center",
    text_baseline="baseline",
    text_color=INK,
    text_font_style="bold",
    text_font_size=f"{round(cat_pt * scale)}pt",
    background_fill_color="color",
    background_fill_alpha=0.22,
    border_line_color="color",
    border_line_width=4,
    border_radius=10,
    padding=14,
)

# Style: positions carry no scale, so no axes, ticks or grid
p.axis.visible = False
p.xgrid.visible = False
p.ygrid.visible = False
p.outline_line_color = None
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.title.text_color = INK
p.title.text_font_size = "50pt"
p.title.align = "center"

# Save: interactive HTML, then a headless-Chrome screenshot at the exact canvas size
output_file(f"plot-{THEME}.html")
save(p)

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
