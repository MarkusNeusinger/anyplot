"""anyplot.ai
box-grouped: Grouped Box Plot
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import Arrow, ColumnDataSource, FixedTicker, HoverTool, Label, Legend, LegendItem, NormalHead, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — first categorical series is always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
WHISKER_IQR = 1.5  # whiskers reach to the most extreme value within 1.5 x IQR


def calc_boxplot_stats(values):
    q1, q2, q3 = np.nanpercentile(values, [25, 50, 75])
    iqr = q3 - q1
    upper = min(np.nanmax(values), q3 + WHISKER_IQR * iqr)
    lower = max(np.nanmin(values), q1 - WHISKER_IQR * iqr)
    outliers = values[(values < lower) | (values > upper)]
    return {"q1": q1, "q2": q2, "q3": q3, "lower": lower, "upper": upper, "outliers": outliers}


# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: category
LEVEL = "Level"  # role: subcategory
SCORE = "Performance Score"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("scores.csv")
np.random.seed(42)
departments = ["Sales", "Engineering", "Marketing", "Support"]
levels = ["Junior", "Senior", "Lead"]
dept_base = {"Sales": 70, "Engineering": 75, "Marketing": 68, "Support": 72}
extra_points = {("Engineering", "Lead"): [38, 100, 100], ("Sales", "Junior"): [35, 97]}  # deliberate outliers

rows = []
for dept in departments:
    for i, level in enumerate(levels):
        scores = np.clip(np.random.normal(dept_base[dept] + i * 8, 10, 50), 40, 100)
        scores = np.append(scores, extra_points.get((dept, level), []))
        rows.append(pd.DataFrame({DEPARTMENT: dept, LEVEL: level, SCORE: scores}))
df = pd.concat(rows, ignore_index=True)

# Plot: reads only df and the constants above
categories = [str(c) for c in df[DEPARTMENT].unique()]
subcategories = [str(s) for s in df[LEVEL].unique()]

# Boxes of one width, side by side within each category
step = 0.84 / len(subcategories)
box_width = step * 0.22 / 0.28
offsets = [(i - (len(subcategories) - 1) / 2) * step for i in range(len(subcategories))]

score_span = df[SCORE].max() - df[SCORE].min()
y_pad = score_span / 14
# Headroom above the data for the callout, so it sits clear of every whisker and outlier
y_top = df[SCORE].max() + score_span * 0.17
p = figure(
    width=3200,
    height=1800,
    # Numeric range with room for the widest box offset at the first/last category
    x_range=Range1d(start=0.5, end=len(categories) + 0.5),
    y_range=(df[SCORE].min() - y_pad, y_top),
    title="box-grouped · python · bokeh · anyplot.ai",
    x_axis_label=DEPARTMENT,
    y_axis_label=SCORE,
    tools="",
    toolbar_location=None,  # bokeh's default toolbar shrinks the saved PNG below the target height
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

# Style
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.align = "center"
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.15
p.ygrid.grid_line_alpha = 0.15
p.xgrid.grid_line_dash = "dashed"
p.ygrid.grid_line_dash = "dashed"
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None  # no boxed plot border

legend_items = []
box_renderers = []
medians = {}
top_per_cat = {}
cap_width = box_width * 0.6

for sub_idx, sub in enumerate(subcategories):
    color = IMPRINT_PALETTE[sub_idx]
    recs = []
    outlier_x, outlier_y = [], []
    for cat_idx, cat in enumerate(categories):
        values = df.loc[(df[DEPARTMENT] == cat) & (df[LEVEL] == sub), SCORE].dropna().to_numpy()
        if len(values) == 0:
            continue
        stats = calc_boxplot_stats(values)
        x_pos = (cat_idx + 1) + offsets[sub_idx]
        recs.append(
            {
                "x": x_pos,
                "category": cat,
                "subcategory": sub,
                "median": stats["q2"],
                "q1": stats["q1"],
                "q3": stats["q3"],
                "lower": stats["lower"],
                "upper": stats["upper"],
            }
        )
        medians[(sub, cat)] = stats["q2"]
        top = max([stats["upper"], *stats["outliers"]])
        top_per_cat[cat] = max(top_per_cat.get(cat, top), top)
        outlier_x.extend([x_pos] * len(stats["outliers"]))
        outlier_y.extend(stats["outliers"])
    if not recs:
        continue
    box = pd.DataFrame(recs)

    # Whisker stems and caps
    p.segment(
        x0=box["x"], y0=box["lower"], x1=box["x"], y1=box["q1"], line_color=INK_SOFT, line_width=3, line_cap="round"
    )
    p.segment(
        x0=box["x"], y0=box["q3"], x1=box["x"], y1=box["upper"], line_color=INK_SOFT, line_width=3, line_cap="round"
    )
    for edge in ("lower", "upper"):
        p.segment(
            x0=box["x"] - cap_width / 2,
            y0=box[edge],
            x1=box["x"] + cap_width / 2,
            y1=box[edge],
            line_color=INK_SOFT,
            line_width=3,
            line_cap="round",
        )

    # Boxes (q1 to q3); category/subcategory/median feed the HoverTool of the HTML artifact
    box_renderer = p.vbar(
        x="x",
        width=box_width,
        bottom="q1",
        top="q3",
        source=ColumnDataSource(box),
        fill_color=color,
        fill_alpha=0.85,
        line_color=INK_SOFT,
        line_width=2,
    )
    box_renderers.append(box_renderer)

    # Median lines
    p.segment(
        x0=box["x"] - box_width / 2,
        y0=box["median"],
        x1=box["x"] + box_width / 2,
        y1=box["median"],
        line_color=INK,
        line_width=4,
        line_cap="round",
    )

    # Outliers at their data values
    if outlier_x:
        p.scatter(
            x=outlier_x,
            y=outlier_y,
            size=18,
            color=color,
            alpha=0.9,
            line_color=INK_SOFT,
            line_width=2,
            marker="circle",
        )

    legend_items.append(LegendItem(label=sub, renderers=[box_renderer]))

legend = Legend(
    items=legend_items,
    location="top_right",
    label_text_font_size="30pt",
    label_text_color=INK_SOFT,
    glyph_width=40,
    glyph_height=40,
    spacing=15,
    padding=20,
    background_fill_color=ELEVATED_BG,
    background_fill_alpha=0.9,
    border_line_color=INK_SOFT,
    border_line_width=2,
)
p.add_layout(legend, "right")

# Hover tooltips on the HTML artifact; no effect on the static PNG
p.add_tools(
    HoverTool(
        renderers=box_renderers,
        tooltips=[
            (DEPARTMENT, "@category"),
            (LEVEL, "@subcategory"),
            ("Median", "@median{0.0}"),
            ("Q1 – Q3", "@q1{0.0} – @q3{0.0}"),
        ],
    )
)

# Ticks sit at the 1, 2, 3, ... positions the boxes are offset from
p.xaxis.ticker = FixedTicker(ticks=list(range(1, len(categories) + 1)))
p.xaxis.major_label_overrides = {i + 1: cat for i, cat in enumerate(categories)}

# Callout: the department with the largest first-to-last level gap, computed from the medians
first_level, last_level = subcategories[0], subcategories[-1]
if len(subcategories) > 1:
    gaps = {
        cat: medians[(last_level, cat)] - medians[(first_level, cat)]
        for cat in categories
        if (last_level, cat) in medians and (first_level, cat) in medians
    }
    highlight_cat = max(gaps, key=gaps.get)
    x_first = categories.index(highlight_cat) + 1 + offsets[0]
    x_last = categories.index(highlight_cat) + 1 + offsets[-1]
    annotation_y = top_per_cat[highlight_cat] + score_span * 0.07
    p.add_layout(
        Arrow(
            x_start=x_first,
            y_start=annotation_y,
            x_end=x_last,
            y_end=annotation_y,
            start=NormalHead(size=8, fill_color=INK_SOFT, line_color=INK_SOFT),
            end=NormalHead(size=8, fill_color=INK_SOFT, line_color=INK_SOFT),
            line_color=INK_SOFT,
            line_width=2,
        )
    )
    p.add_layout(
        Label(
            x=(x_first + x_last) / 2,
            y=annotation_y + score_span * 0.02,
            text=f"{first_level} → {last_level}: +{gaps[highlight_cat]:.0f} pts",
            text_font_size="32pt",
            text_font_style="italic",
            text_color=INK_SOFT,
            text_align="center",
            text_baseline="bottom",
        )
    )

# Save the interactive HTML, then screenshot it with headless Chrome
output_file(f"plot-{THEME}.html", title="box-grouped · python · bokeh · anyplot.ai")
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
# Headless Chrome's --window-size sets the OUTER window; pin the viewport exactly via CDP.
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
# Paint the page in the theme color so the canvas's anti-aliased edge shows no white line
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)  # let bokeh's JS render the canvas
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
