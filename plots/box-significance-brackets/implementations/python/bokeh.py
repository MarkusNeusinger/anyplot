""" anyplot.ai
box-significance-brackets: Box Plot with Significance Brackets for Pairwise Comparisons
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-23
"""

import itertools
import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, Range1d, Title
from bokeh.plotting import figure
from scipy import stats
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
CORRECTION = "holm"  # statsmodels multipletests method, applied over every tested pair
CORRECTION_NAME = "Holm"
ALPHA = 0.05  # a corrected P at or below this counts as significant

# Columns: set these to your table's column names
ARM = "Treatment arm"  # role: group
BP_DROP = "Systolic blood pressure reduction at 12 weeks (mmHg)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("trial.csv")
np.random.seed(42)
arms = {"Placebo": (2.5, 6.0), "ACE inhibitor": (9.5, 6.5), "Beta blocker": (7.0, 6.0), "ACE + diuretic": (15.0, 7.0)}
df = pd.DataFrame(
    [
        {ARM: arm, BP_DROP: round(value, 1)}
        for arm, (mean, sd) in arms.items()
        for value in np.random.normal(mean, sd, 22)
    ]
)

# Plot: reads only df and the constants above
groups = list(df[ARM].dropna().unique())
center = {g: i + 0.5 for i, g in enumerate(groups)}  # bokeh's synthetic coordinate of each factor
values = df.dropna(subset=[ARM, BP_DROP]).groupby(ARM, sort=False)[BP_DROP]

q1, q2, q3 = values.quantile(0.25), values.quantile(0.5), values.quantile(0.75)
iqr = q3 - q1
lower_fence, upper_fence = q1 - 1.5 * iqr, q3 + 1.5 * iqr
box = pd.DataFrame({"q1": q1, "q2": q2, "q3": q3}).reindex(groups)
box["low"] = [values.get_group(g)[values.get_group(g) >= lower_fence[g]].min() for g in groups]
box["high"] = [values.get_group(g)[values.get_group(g) <= upper_fence[g]].max() for g in groups]
box["x"] = [center[g] for g in groups]
box["cap0"], box["cap1"] = box["x"] - 0.09, box["x"] + 0.09
box["box0"], box["box1"] = box["x"] - 0.275, box["x"] + 0.275
box["color"] = [IMPRINT_PALETTE[i] for i in range(len(groups))]
outliers = df[(df[BP_DROP] < df[ARM].map(lower_fence)) | (df[BP_DROP] > df[ARM].map(upper_fence))]

# Pairwise t tests with the SD pooled over all groups, corrected over every pair
counts, means = values.count(), values.mean()
dof = int(counts.sum() - len(counts))
pooled_var = ((values.var(ddof=1) * (counts - 1)).sum() / dof) if dof > 0 else np.nan
tested = list(itertools.combinations(groups, 2))
raw_p = [
    2 * stats.t.sf(abs(means[a] - means[b]) / np.sqrt(pooled_var * (1 / counts[a] + 1 / counts[b])), dof)
    for a, b in tested
]
adjusted = dict(zip(tested, sm.stats.multipletests(raw_p, method=CORRECTION)[1], strict=True)) if tested else {}

# Drawn pairs: every arm against the first (the reference), plus the two highest-mean arms
reference = groups[0]
drawn = [(reference, g) for g in groups[1:]]
top_two = tuple(sorted(means.nlargest(2).index, key=groups.index))
if len(groups) > 2 and top_two not in drawn:
    drawn.append(top_two)

# Stack brackets: shortest first, each on the lowest level free of overlap
data_low = min(box["low"].min(), outliers[BP_DROP].min() if len(outliers) else np.inf)
data_high = max(box["high"].max(), outliers[BP_DROP].max() if len(outliers) else -np.inf)
span = data_high - data_low
step, tick, gap = 0.11 * span, 0.025 * span, 0.06 * span
levels = []
brackets = []
for a, b in sorted(drawn, key=lambda pair: abs(center[pair[1]] - center[pair[0]])):
    x0, x1 = sorted((center[a], center[b]))
    level = next(
        (k for k, used in enumerate(levels) if all(x0 > u1 + 0.1 or x1 < u0 - 0.1 for u0, u1 in used)), len(levels)
    )
    if level == len(levels):
        levels.append([])
    levels[level].append((x0, x1))
    p_value = adjusted[(a, b)]
    label = "P < 0.001" if p_value < 0.001 else f"P = {p_value:.3f}"
    brackets.append({"x0": x0, "x1": x1, "y": data_high + gap + level * step, "label": label, "sig": p_value <= ALPHA})
brackets = pd.DataFrame(brackets)

title = "box-significance-brackets · python · bokeh · anyplot.ai"
title_size = f"{max(34, round(50 * 67 / len(title))) if len(title) > 67 else 50}pt"
top = brackets["y"].max() + 0.09 * span if len(brackets) else data_high + gap
p = figure(
    width=3200,
    height=1800,
    title=title,
    x_range=groups,
    y_range=Range1d(data_low - 0.06 * span, top),
    x_axis_label=ARM,
    y_axis_label=BP_DROP,
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=200,
    min_border_top=110,
    min_border_right=80,
)

# Boxes: whiskers, quartile box, median line, outliers
box_source = ColumnDataSource(box)
p.segment(x0="x", y0="low", x1="x", y1="q1", source=box_source, line_color=INK_SOFT, line_width=4)
p.segment(x0="x", y0="q3", x1="x", y1="high", source=box_source, line_color=INK_SOFT, line_width=4)
for end in ("low", "high"):
    p.segment(x0="cap0", y0=end, x1="cap1", y1=end, source=box_source, line_color=INK_SOFT, line_width=4)
p.vbar(
    x="x",
    bottom="q1",
    top="q3",
    width=0.55,
    source=box_source,
    fill_color="color",
    fill_alpha=0.85,
    line_color=INK_SOFT,
    line_width=3,
)
p.segment(x0="box0", y0="q2", x1="box1", y1="q2", source=box_source, line_color=INK, line_width=7)
outlier_source = ColumnDataSource(
    {"x": outliers[ARM].map(center), "y": outliers[BP_DROP], "color": outliers[ARM].map(box["color"].to_dict())}
)
p.scatter(x="x", y="y", source=outlier_source, size=26, fill_color="color", line_color=INK_SOFT, line_width=3)

# Brackets: horizontal line, downward ticks at both group centers, centered label
if len(brackets):
    brackets["tick_y"] = brackets["y"] - tick
    brackets["mid"] = (brackets["x0"] + brackets["x1"]) / 2
    brackets["label_y"] = brackets["y"] + 0.012 * span
    brackets["ink"] = [INK if s else INK_MUTED for s in brackets["sig"]]
    bracket_source = ColumnDataSource(brackets)
    p.segment(x0="x0", y0="y", x1="x1", y1="y", source=bracket_source, line_color="ink", line_width=4)
    p.segment(x0="x0", y0="y", x1="x0", y1="tick_y", source=bracket_source, line_color="ink", line_width=4)
    p.segment(x0="x1", y0="y", x1="x1", y1="tick_y", source=bracket_source, line_color="ink", line_width=4)
    p.text(
        x="mid",
        y="label_y",
        text="label",
        source=bracket_source,
        text_align="center",
        text_baseline="bottom",
        text_font_size="32pt",
        text_color="ink",
    )

# Caption naming the test and the correction
caption = (
    f"Two-sided t tests, SD pooled over all {len(groups)} arms (df = {dof}); "
    f"{CORRECTION_NAME} correction over all {len(tested)} pairs. Box: quartiles and median; whiskers: 1.5 × IQR."
)
p.add_layout(
    Title(text=caption, text_font_size="28pt", text_color=INK_MUTED, text_font_style="normal", align="left"), "below"
)

# Style
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None
p.title.text_color = INK
p.title.text_font_size = title_size
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "38pt"
p.xaxis.major_label_text_font_size = "36pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = None
p.yaxis.major_tick_line_color = INK_SOFT
p.yaxis.minor_tick_line_color = None
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.12

# Save: interactive HTML, then a headless Chrome screenshot as the PNG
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
