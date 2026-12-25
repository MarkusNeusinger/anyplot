""" anyplot.ai
curve-hype-maturity: Technology Hype Curve with Maturity Phases
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-25
"""

import math
import os
import time
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, FixedTicker, HoverTool, Label, LabelSet, Legend, LegendItem, Range1d, Span
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint sequential marks ramp: the year classes are ordered, so they take its steps
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    if not math.isfinite(t):
        return "none"
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Constants
YEAR_CLASSES = ["Under 2 years", "2 to 5 years", "5 to 10 years", "Over 10 years"]
CLASS_MARKERS = ["circle", "square", "triangle", "diamond"]
PHASES = ["Trigger", "Peak", "Trough", "Recovery", "Plateau"]
PHASE_LIMITS = [0.12, 0.30, 0.50, 0.78]  # limits between the five phases along the time axis
TEXT_ALIGNS = {0.0: "left", 0.5: "center", 1.0: "right"}
TEXT_BASELINES = {0.0: "bottom", 0.5: "middle", 1.0: "top"}


def hype_curve(x):
    """Expectations at time x: a narrow bell for the peak on top of a slow logistic rise to the plateau."""
    return 0.95 * np.exp(-(((x - 0.2) / 0.065) ** 2)) + 0.5 / (1 + np.exp(-(x - 0.6) / 0.075)) + 0.08


# Columns: set these to your table's column names
TECHNOLOGY = "Technology"  # role: technology
POSITION = "Position on curve"  # role: position
YEARS = "Years to plateau"  # role: years_to_plateau

# Data: replace this block with your own table, for example df = pd.read_csv("crop_tech.csv")
df = pd.DataFrame(
    {
        TECHNOLOGY: [
            "Gene-edited drought crops",
            "Robotic weeding swarms",
            "AI crop advisors",
            "Autonomous tractors",
            "Drone crop spraying",
            "Perennial grain crops",
            "Vertical farm towers",
            "Soil carbon farming credits",
            "Nitrogen microbes for maize",
            "Variable-rate seeding",
            "Satellite crop monitoring",
            "Camera spot spraying",
            "GPS auto-steering",
            "Soil moisture sensors",
        ],
        POSITION: [0.05, 0.09, 0.155, 0.19, 0.225, 0.265, 0.34, 0.41, 0.465, 0.56, 0.635, 0.71, 0.84, 0.93],
        YEARS: [
            "Over 10 years",
            "5 to 10 years",
            "2 to 5 years",
            "5 to 10 years",
            "2 to 5 years",
            "Over 10 years",
            "5 to 10 years",
            "2 to 5 years",
            "5 to 10 years",
            "2 to 5 years",
            "Under 2 years",
            "2 to 5 years",
            "Under 2 years",
            "Under 2 years",
        ],
    }
)

# Plot: reads only df and the constants above
W, H = 3200, 1800
BORDER_LEFT, BORDER_RIGHT, BORDER_TOP, BORDER_BOTTOM = 150, 60, 130, 210
FW, FH = W - BORDER_LEFT - BORDER_RIGHT, H - BORDER_TOP - BORDER_BOTTOM  # plot frame in pixels

curve_x = np.linspace(0, 1, 801)
curve_y = hype_curve(curve_x)
y_top = curve_y.max() * 1.18
y_bottom = -curve_y.max() * 0.04

df = df.dropna(subset=[POSITION]).sort_values(POSITION).reset_index(drop=True)
df["height"] = hype_curve(df[POSITION].to_numpy(dtype=float))
df["class_index"] = df[YEARS].map({c: i for i, c in enumerate(YEAR_CLASSES)})
class_colors = [ramp_color(SEQ_MARKS, i / (len(YEAR_CLASSES) - 1)) for i in range(len(YEAR_CLASSES))]


def to_px(x, y):
    """Data coordinates to pixels inside the plot frame (origin at its bottom-left)."""
    return x * FW, (y - y_bottom) / (y_top - y_bottom) * FH


def overlaps(a, b):
    """True when two (x0, y0, x1, y1) boxes intersect."""
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def segments_cross(p, q, r, s):
    """True when segment p-q properly crosses segment r-s."""
    d = (q[0] - p[0]) * (s[1] - r[1]) - (q[1] - p[1]) * (s[0] - r[0])
    if abs(d) < 1e-9:
        return False
    t = ((r[0] - p[0]) * (s[1] - r[1]) - (r[1] - p[1]) * (s[0] - r[0])) / d
    u = ((r[0] - p[0]) * (q[1] - p[1]) - (r[1] - p[1]) * (q[0] - p[0])) / d
    return 0 < t < 1 and 0 < u < 1


# Label layout in pixel space: markers stay on the curve, labels search for free room around them
LABEL_PT = 30
CHAR_W, LINE_H = LABEL_PT * 1.333 * 0.53, LABEL_PT * 1.333 * 1.25
MARKER_SIZE = 50
MARKER_R = MARKER_SIZE / 2
curve_px = np.column_stack(to_px(curve_x, curve_y))
marker_px = np.column_stack(to_px(df[POSITION].to_numpy(dtype=float), df["height"].to_numpy()))

legend_box = (FW - 660, FH - 480, FW, FH)  # legend sits in the empty top-right corner
note_box = (FW - 760, 0, FW, 70)  # note sits in the empty bottom-right corner
placed_boxes = [legend_box, note_box]
placed_leaders = []
label_rows = []
angles = np.deg2rad([90, 135, 45, 180, 0, 160, 20, 200, 340, 225, 315, 270, 115, 65, 245, 295])
radii = [MARKER_R + 14, MARKER_R + 70, 150, 230, 320, 420, 540]

for k, name in enumerate(df[TECHNOLOGY].fillna("").astype(str)):
    words = name.split()
    variants = [name]  # one line first; a long name may break once, at its most balanced space
    if len(words) > 1:
        cut = min(range(1, len(words)), key=lambda i: abs(len(" ".join(words[:i])) - len(" ".join(words[i:]))))
        variants.append(" ".join(words[:cut]) + "\n" + " ".join(words[cut:]))
    mx, my = marker_px[k]
    best = None
    for vi, text in enumerate(variants):
        lines = text.split("\n")
        bw, bh = max(len(line) for line in lines) * CHAR_W, len(lines) * LINE_H
        for ri, r in enumerate(radii):
            for ai, a in enumerate(angles):
                ax_, ay_ = mx + r * math.cos(a), my + r * math.sin(a)
                ca, sa = math.cos(a), math.sin(a)
                hx = 0.0 if ca > 0.35 else 1.0 if ca < -0.35 else 0.5  # share of the box left of the anchor
                hy = 0.0 if sa > 0.35 else 1.0 if sa < -0.35 else 0.5  # share of the box below the anchor
                align = TEXT_ALIGNS[hx]
                baseline = TEXT_BASELINES[hy]
                x0, y0 = ax_ - hx * bw, ay_ - hy * bh
                box = (x0 - 8, y0 - 8, x0 + bw + 8, y0 + bh + 8)
                if box[0] < 10 or box[2] > FW - 10 or box[1] < 10 or box[3] > FH - 10:
                    continue
                if any(overlaps(box, b) for b in placed_boxes):
                    continue
                inside = (
                    (curve_px[:, 0] > box[0] - 10)
                    & (curve_px[:, 0] < box[2] + 10)
                    & (curve_px[:, 1] > box[1] - 10)
                    & (curve_px[:, 1] < box[3] + 10)
                )
                if inside.any():
                    continue
                if any(
                    overlaps(box, (px_ - MARKER_R - 6, py_ - MARKER_R - 6, px_ + MARKER_R + 6, py_ + MARKER_R + 6))
                    for px_, py_ in marker_px
                ):
                    continue
                start = (mx + (MARKER_R + 4) * ca, my + (MARKER_R + 4) * sa)
                leader = (start, (ax_, ay_)) if ri > 0 else None
                if leader is not None:
                    if any(segments_cross(*leader, *seg) for seg in placed_leaders):
                        continue
                    seg_pts = np.linspace(leader[0], leader[1], 40)
                    others = np.delete(marker_px, k, axis=0)
                    if len(others) and (
                        np.min(
                            np.hypot(seg_pts[:, None, 0] - others[None, :, 0], seg_pts[:, None, 1] - others[None, :, 1])
                        )
                        < MARKER_R + 6
                    ):
                        continue
                    if any(
                        (
                            (seg_pts[:, 0] > b[0])
                            & (seg_pts[:, 0] < b[2])
                            & (seg_pts[:, 1] > b[1])
                            & (seg_pts[:, 1] < b[3])
                        ).any()
                        for b in placed_boxes
                    ):
                        continue
                if any(
                    ((pts[:, 0] > box[0]) & (pts[:, 0] < box[2]) & (pts[:, 1] > box[1]) & (pts[:, 1] < box[3])).any()
                    for pts in (np.linspace(s0, s1, 40) for s0, s1 in placed_leaders)
                ):
                    continue
                cost = r + ai * 6 + vi * 140
                if best is None or cost < best[0]:
                    best = (cost, text, align, baseline, ax_, ay_, box, leader)
    if best is None:  # no free spot: fall back to the label right above its marker
        best = (0, name, "center", "bottom", mx, my + MARKER_R + 14, (mx, my, mx, my), None)
    _, text, align, baseline, ax_, ay_, box, leader = best
    placed_boxes.append(box)
    if leader is not None:
        placed_leaders.append(leader)
    label_rows.append(
        {
            "x": ax_ / FW,
            "y": ay_ / FH * (y_top - y_bottom) + y_bottom,
            "text": text,
            "align": align,
            "baseline": baseline,
            "lx0": leader[0][0] / FW if leader else np.nan,
            "ly0": leader[0][1] / FH * (y_top - y_bottom) + y_bottom if leader else np.nan,
            "lx1": leader[1][0] / FW if leader else np.nan,
            "ly1": leader[1][1] / FH * (y_top - y_bottom) + y_bottom if leader else np.nan,
        }
    )
labels = pd.DataFrame(label_rows)

title = "Hype Curve of Crop Farming Technologies · curve-hype-maturity · python · bokeh · anyplot.ai"
p = figure(
    width=W,
    height=H,
    title=title,
    x_axis_label="Time",
    y_axis_label="Expectations",
    x_range=Range1d(0, 1),
    y_range=Range1d(y_bottom, y_top),
    toolbar_location=None,
    min_border_left=BORDER_LEFT,
    min_border_right=BORDER_RIGHT,
    min_border_top=BORDER_TOP,
    min_border_bottom=BORDER_BOTTOM,
)

# Phase limits behind everything else
for limit in PHASE_LIMITS:
    p.add_layout(
        Span(location=limit, dimension="height", line_color=INK_MUTED, line_width=2.5, line_alpha=0.7, level="underlay")
    )

p.line(curve_x, curve_y, line_color=INK, line_width=6)

leaders = labels.dropna(subset=["lx0"])
p.segment(
    x0="lx0", y0="ly0", x1="lx1", y1="ly1", source=ColumnDataSource(leaders), line_color=INK_MUTED, line_width=2.5
)

legend_items = []
marker_renderers = []
for i, year_class in enumerate(YEAR_CLASSES):
    rows = df[df["class_index"] == i]
    renderer = p.scatter(
        x=POSITION,
        y="height",
        source=ColumnDataSource(rows),
        marker=CLASS_MARKERS[i],
        size=MARKER_SIZE * (1.15 if CLASS_MARKERS[i] in ("triangle", "diamond") else 1.0),
        fill_color=class_colors[i],
        line_color=PAGE_BG,
        line_width=3,
    )
    marker_renderers.append(renderer)
    legend_items.append(LegendItem(label=year_class, renderers=[renderer]))

# Hover box: an HTML card in the size of the technology names and the page's own colors, over the box's padding
p.add_tools(
    HoverTool(
        renderers=marker_renderers,
        tooltips=(
            f"<div style='margin:-6px;padding:16px 22px;font-size:{LABEL_PT:d}pt;line-height:1.4;color:{INK};"
            f"background:{ELEVATED_BG};border:2px solid {INK_MUTED}'>"
            f"<b>@{{{TECHNOLOGY}}}</b><br>{YEARS}: @{{{YEARS}}}</div>"
        ),
    )
)

for (align, baseline), part in labels.groupby(["align", "baseline"], sort=False):
    p.add_layout(
        LabelSet(
            x="x",
            y="y",
            text="text",
            source=ColumnDataSource(part),
            text_align=align,
            text_baseline=baseline,
            text_font_size=f"{LABEL_PT}pt",
            text_color=INK,
            text_line_height=1.1,
        )
    )

legend = Legend(items=legend_items, location="top_right", title=YEARS)
p.add_layout(legend)
p.legend.label_text_font_size = "34pt"
p.legend.title_text_font_size = "34pt"
p.legend.glyph_height = 84  # bokeh draws a scatter key at 40 % of this box
p.legend.glyph_width = 84
p.legend.label_standoff = 12
p.legend.spacing = 0
p.legend.padding = 22
p.legend.margin = 0
p.legend.background_fill_color = ELEVATED_BG
p.legend.border_line_color = INK_SOFT
p.legend.label_text_color = INK_SOFT
p.legend.title_text_color = INK

p.add_layout(
    Label(
        x=FW - 16,
        y=18,
        x_units="screen",
        y_units="screen",
        text="Positions are illustrative assessments",
        text_align="right",
        text_font_size="28pt",
        text_font_style="italic",
        text_color=INK_MUTED,
    )
)

# Phase names as the only x-axis labels, centered under each phase
bounds = [0.0, *PHASE_LIMITS, 1.0]
centers = [(a + b) / 2 for a, b in pairwise(bounds)]
p.xaxis.ticker = FixedTicker(ticks=centers)
p.xaxis.major_label_overrides = dict(zip(centers, PHASES, strict=True))
p.xaxis.major_tick_line_color = None
p.xaxis.minor_tick_line_color = None
p.yaxis.ticker = FixedTicker(ticks=[])
p.yaxis.major_tick_line_color = None
p.yaxis.minor_tick_line_color = None
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = None

# Style
p.title.text_font_size = f"{max(34, round(50 * 67 / len(title)))}pt" if len(title) > 67 else "50pt"
p.title.text_color = INK
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_font_style = "normal"
p.yaxis.axis_label_text_font_style = "normal"
p.xaxis.major_label_text_font_size = "34pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_color = INK_SOFT
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.axis_line_width = 2
p.yaxis.axis_line_width = 2

# Save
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
