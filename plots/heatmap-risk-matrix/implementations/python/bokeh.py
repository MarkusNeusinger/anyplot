"""anyplot.ai
heatmap-risk-matrix: Risk Assessment Matrix (Probability vs Impact)
Library: bokeh 3.9.1 | Python 3.13.14
Quality: pending | Updated: 2026-06-20
"""

import os
import time
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, Label, LabelSet, LinearColorMapper, Range1d
from bokeh.plotting import figure
from bokeh.transform import transform
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_WATERMARK = "#1A1A1720" if THEME == "light" else "#F0EFE820"

# Imprint palette: all eight positions, one per risk category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for filled cells (fields stops), low -> high risk score
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


# Constants
LIKELIHOOD_LEVELS = ["Rare", "Unlikely", "Possible", "Likely", "Almost Certain"]  # ordered rating scale 1-5
IMPACT_LEVELS = ["Negligible", "Minor", "Moderate", "Major", "Catastrophic"]  # ordered rating scale 1-5
ZONES = [("Low", 1, 4), ("Medium", 5, 9), ("High", 10, 16), ("Critical", 20, 25)]  # name, lowest, highest score
# Several risks in one cell: jitter offsets in cell units, by the number sharing the cell
CELL_OFFSETS = {
    1: [(0, 0)],
    2: [(-0.12, 0.2), (0.12, -0.2)],
    3: [(-0.18, 0.22), (0.18, 0.22), (0, -0.22)],
    4: [(-0.18, 0.22), (0.18, 0.22), (-0.18, -0.22), (0.18, -0.22)],
}

# Columns: set these to your table's column names
RISK_NAME = "Risk"  # role: risk_name
LIKELIHOOD = "Likelihood"  # role: likelihood
IMPACT = "Impact"  # role: impact
CATEGORY = "Category"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("risks.csv")
df = pd.DataFrame(
    [
        ("Server Outage", 3, 4, "Technical"),
        ("Data Breach", 2, 5, "Technical"),
        ("Budget Overrun", 4, 3, "Financial"),
        ("Key Staff Loss", 3, 3, "Operational"),
        ("Vendor Failure", 2, 4, "Operational"),
        ("Scope Creep", 4, 2, "Financial"),
        ("Regulatory Change", 2, 3, "Legal"),
        ("Market Shift", 3, 5, "Financial"),
        ("Power Failure", 1, 4, "Technical"),
        ("Supply Delay", 3, 2, "Operational"),
        ("Cyber Attack", 2, 5, "Technical"),
        ("Contract Dispute", 1, 3, "Legal"),
        ("Skill Gap", 4, 2, "Operational"),
        ("Currency Risk", 3, 3, "Financial"),
        ("System Migration", 2, 4, "Technical"),
    ],
    columns=[RISK_NAME, LIKELIHOOD, IMPACT, CATEGORY],
)

# Plot: reads only df and the constants above
CELL_X, CELL_Y, CELL_SCORE, CELL_TEXT = "cell_x", "cell_y", "cell_score", "cell_text"
MARK_X, MARK_Y, MARK_SIZE, MARK_COLOR = "mark_x", "mark_y", "mark_size", "mark_color"

n_like, n_imp = len(LIKELIHOOD_LEVELS), len(IMPACT_LEVELS)
max_score = n_like * n_imp

# Background cells: one per likelihood x impact pair, scored by their product
li, im = np.meshgrid(np.arange(1, n_like + 1), np.arange(1, n_imp + 1), indexing="ij")
cells = pd.DataFrame({CELL_X: (im - 0.5).ravel(), CELL_Y: (li - 0.5).ravel(), CELL_SCORE: (li * im).ravel()})
cells[CELL_TEXT] = cells[CELL_SCORE].astype(str)
mapper = LinearColorMapper(palette=[ramp_color(SEQ_FIELDS, k / 255) for k in range(256)], low=1, high=max_score)

# Risk markers: jitter inside the cell when several risks share it, size grows with the score
marks = df.copy()
marks[MARK_X] = marks[IMPACT] - 0.5
marks[MARK_Y] = marks[LIKELIHOOD] - 0.5
for _, rows in marks.groupby([IMPACT, LIKELIHOOD], sort=False):
    offsets = CELL_OFFSETS.get(len(rows), CELL_OFFSETS[max(CELL_OFFSETS)])
    for (idx, _row), (ox, oy) in zip(rows.iterrows(), offsets, strict=False):
        marks.loc[idx, MARK_X] += ox
        marks.loc[idx, MARK_Y] += oy
marks_score = (marks[LIKELIHOOD] * marks[IMPACT]).to_numpy(dtype=float)
marks[MARK_SIZE] = np.select(
    [marks_score >= 0.8 * max_score, marks_score >= 0.4 * max_score, marks_score >= 0.2 * max_score], [44, 36, 28], 22
)
categories = list(df[CATEGORY].unique())
marks[MARK_COLOR] = marks[CATEGORY].map(
    {cat: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, cat in enumerate(categories)}
)

W, H = 2400, 2400
legend_x = n_imp + 0.15  # legend column right of the matrix
p = figure(
    width=W,
    height=H,
    x_range=Range1d(0, n_imp + 1.5),
    y_range=Range1d(0, n_like),
    title="heatmap-risk-matrix · python · bokeh · anyplot.ai",
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

# Background heatmap cells
cell_source = ColumnDataSource(cells)
p.rect(
    x=CELL_X,
    y=CELL_Y,
    width=1,
    height=1,
    source=cell_source,
    fill_color=transform(CELL_SCORE, mapper),
    line_color=PAGE_BG,
    line_width=3,
)

# Risk score watermark in each cell
p.text(
    x=CELL_X,
    y=CELL_Y,
    text=CELL_TEXT,
    source=cell_source,
    text_align="center",
    text_baseline="middle",
    text_font_size="24pt",
    text_color=INK_WATERMARK,
    text_font_style="bold",
)

# Risk markers, outlined in ink so every category color stands out on any cell color
mark_source = ColumnDataSource(marks)
p.scatter(x=MARK_X, y=MARK_Y, source=mark_source, size=MARK_SIZE, color=MARK_COLOR, line_color=INK, line_width=3)
p.add_layout(
    LabelSet(
        x=MARK_X,
        y=MARK_Y,
        text=RISK_NAME,
        source=mark_source,
        y_offset=-24,
        text_align="center",
        text_baseline="top",
        text_font_size="22pt",
        text_color=INK,
        text_font_style="bold",
        background_fill_color=ELEVATED_BG,
        background_fill_alpha=0.8,
        border_line_color=None,
    )
)

# Descriptive rating terms on both axes
p.xaxis.ticker = list(np.arange(n_imp) + 0.5)
p.yaxis.ticker = list(np.arange(n_like) + 0.5)
p.xaxis.major_label_overrides = {i + 0.5: label for i, label in enumerate(IMPACT_LEVELS)}
p.yaxis.major_label_overrides = {i + 0.5: label for i, label in enumerate(LIKELIHOOD_LEVELS)}

# Separator between matrix and legend column
p.line([n_imp + 0.05] * 2, [0.1, n_like - 0.1], line_color=INK_SOFT, line_width=1, line_alpha=0.4)

# Zone legend: swatches take the cell color at the middle of each zone's score range
p.add_layout(
    Label(x=legend_x, y=n_like - 0.28, text="Risk Zones", text_font_size="22pt", text_font_style="bold", text_color=INK)
)
for i, (zone, low, high) in enumerate(ZONES):
    zone_y = n_like - 0.7 - i * 0.42
    swatch = ramp_color(SEQ_FIELDS, ((low + high) / 2 - 1) / (max_score - 1))
    p.rect(x=[legend_x + 0.2], y=[zone_y], width=0.2, height=0.24, color=swatch, line_color=None)
    p.add_layout(
        Label(
            x=legend_x + 0.37,
            y=zone_y,
            text=f"{zone} ({low}–{high})",
            text_font_size="20pt",
            text_color=INK_SOFT,
            y_offset=-9,
        )
    )

# Category legend
cat_top = n_like - 2.5
p.add_layout(Label(x=legend_x, y=cat_top, text=CATEGORY, text_font_size="22pt", text_font_style="bold", text_color=INK))
for i, cat_name in enumerate(categories):
    cat_y = cat_top - 0.4 - i * 0.38
    p.scatter(
        x=[legend_x + 0.2],
        y=[cat_y],
        size=20,
        color=IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)],
        line_color=INK,
        line_width=1.5,
    )
    p.add_layout(
        Label(x=legend_x + 0.37, y=cat_y, text=cat_name, text_font_size="20pt", text_color=INK_SOFT, y_offset=-9)
    )

# Style — theme-adaptive chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.align = "center"

p.xaxis.axis_label = "Impact (Consequence Severity)"
p.yaxis.axis_label = "Likelihood (Probability of Occurrence)"
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK

p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT

p.axis.axis_line_color = None
p.axis.major_tick_line_color = None
p.grid.grid_line_color = None

# Save HTML (catalog artifact) then screenshot with headless Chrome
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
# CDP override forces an exact W×H viewport regardless of outer window chrome
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
# Paint the page in the theme color so the canvas edge shows no white line
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
