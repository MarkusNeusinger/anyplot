"""anyplot.ai
volcano-basic: Volcano Plot for Statistical Significance
Library: bokeh 3.10.2 | Python 3.14.11
Quality: pending | Updated: 2027-01-02
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Label, Span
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

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
P_THRESHOLD = 0.05  # significance cutoff on the p-value
FC_THRESHOLD = 1.0  # log2(2): a 2-fold change in either direction
UP, DOWN, NS = "Increased", "Decreased", "Not significant"
STATUS_COLORS = {NS: INK_MUTED, DOWN: IMPRINT_PALETTE[2], UP: IMPRINT_PALETTE[4]}  # gray, blue, red
TITLE = "Waiting Times at Junctions · volcano-basic · python · bokeh · anyplot.ai"

# Columns: set these to your table's column names
JUNCTION = "Junction"  # role: label
LOG2_FC = "Log₂ change in waiting time (after vs. before the new signal timing)"  # role: log2_fold_change
NEG_LOG_P = "-Log₁₀ p-value"  # role: neg_log10_pvalue

# Data: replace this block with your own table, for example df = pd.read_csv("junctions.csv")
# Invented waiting times at 1,500 junctions after a new signal timing
rng = np.random.default_rng(22)
n_junctions, n_decreased, n_increased = 1500, 110, 46
n_changed = n_decreased + n_increased
magnitude = 0.5 + rng.gamma(2.0, 0.55, n_changed)
sign = np.r_[-np.ones(n_decreased), np.ones(n_increased)]
changed_fc = sign * magnitude
changed_nlp = 4.6 * (magnitude - 0.3) * rng.uniform(0.3, 1, n_changed) + rng.gamma(
    1.5, 0.4, n_changed
)  # significance grows with the change
n_unchanged = n_junctions - n_changed
unchanged_fc = rng.normal(0, 0.4, n_unchanged)
unchanged_nlp = -np.log10(1 - rng.random(n_unchanged))  # p-values spread evenly from 0 to 1
codes = [f"J-{i:04d}" for i in rng.permutation(n_junctions) + 1]
df = pd.DataFrame(
    {JUNCTION: codes, LOG2_FC: np.r_[changed_fc, unchanged_fc], NEG_LOG_P: np.r_[changed_nlp, unchanged_nlp]}
)

# Plot: reads only df and the constants above
p_cutoff = -np.log10(P_THRESHOLD)
significant = df[NEG_LOG_P] > p_cutoff
STATUS = "Status"
df[STATUS] = np.select(
    [significant & (df[LOG2_FC] > FC_THRESHOLD), significant & (df[LOG2_FC] < -FC_THRESHOLD)], [UP, DOWN], default=NS
)

p = figure(
    width=3200,
    height=1800,
    title=TITLE,
    x_axis_label=LOG2_FC,
    y_axis_label=NEG_LOG_P,
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

# Non-significant first, significant on top; alpha keeps the dense mass readable
glyphs = []
for status, size, alpha in ((NS, 12, 0.5), (DOWN, 16, 0.7), (UP, 16, 0.7)):
    rows = ColumnDataSource(df[df[STATUS] == status])
    glyphs.append(
        p.scatter(
            x=LOG2_FC,
            y=NEG_LOG_P,
            source=rows,
            color=STATUS_COLORS[status],
            size=size,
            alpha=alpha,
            legend_label=status,
        )
    )

# Hover box as one styled block, as large as the tick labels
tooltip_html = (
    f'<div style="font-size:34pt; line-height:1.3; padding:8px 14px; color:{INK}; background:{ELEVATED_BG};">'
    f"<b>@{{{JUNCTION}}}</b><br>"
    f"Change: @{{{LOG2_FC}}}{{0.00}}<br>"
    f"{NEG_LOG_P}: @{{{NEG_LOG_P}}}{{0.00}}"
    "</div>"
)
p.add_tools(HoverTool(renderers=glyphs, tooltips=tooltip_html))

# Threshold lines
for location, dimension in ((p_cutoff, "width"), (FC_THRESHOLD, "height"), (-FC_THRESHOLD, "height")):
    p.add_layout(
        Span(
            location=location,
            dimension=dimension,
            line_color=INK_SOFT,
            line_dash="dashed",
            line_width=2,
            line_alpha=0.6,
        )
    )

# Short labels that say what each threshold line marks
label_style = {"text_font_size": "34pt", "text_color": INK_SOFT, "x_units": "data", "y_units": "data"}
x_max, y_max = df[LOG2_FC].max(), df[NEG_LOG_P].max()
p.add_layout(Label(x=x_max, y=p_cutoff, text="p = 0.05", text_align="right", y_offset=8, **label_style))
p.add_layout(Label(x=-FC_THRESHOLD, y=y_max, text="2-fold decrease", text_align="right", x_offset=-12, **label_style))
p.add_layout(Label(x=FC_THRESHOLD, y=y_max, text="2-fold increase", x_offset=12, **label_style))

# Style
p.title.text_font_size = "50pt"
p.title.text_color = INK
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
p.xgrid.grid_line_alpha = 0.1
p.ygrid.grid_line_alpha = 0.1
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = INK_SOFT

# Legend right of the plot
p.add_layout(p.legend[0], "right")
p.legend.label_text_font_size = "34pt"
p.legend.label_text_color = INK_SOFT
p.legend.glyph_height = 36
p.legend.glyph_width = 36
p.legend.spacing = 10
p.legend.padding = 16
p.legend.background_fill_color = ELEVATED_BG
p.legend.border_line_color = INK_SOFT

# Save HTML
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot with headless Chrome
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
