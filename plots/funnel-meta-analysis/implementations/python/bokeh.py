"""anyplot.ai
funnel-meta-analysis: Meta-Analysis Funnel Plot for Publication Bias
Library: bokeh 3.9.1 | Python 3.13.13
Quality: pending | Updated: 2026-11-30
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


# Theme tokens — Imprint palette chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]  # inside funnel (first series)
BLUE = IMPRINT_PALETTE[2]  # summary effect line
RED = IMPRINT_PALETTE[4]  # semantic anchor: outside funnel (concern)

# Constants
Z_95 = 1.96  # pseudo 95% confidence limits: summary effect +/- 1.96 * SE
NULL_EFFECT = 0.0  # log odds ratio of 0 = no effect

EFFECT = "Log Odds Ratio"  # role: effect_size
SE = "Standard Error"  # role: std_error
STUDY = "Study"  # role: study

# Data: replace this block with your own table, for example df = pd.read_csv("studies.csv")
# Meta-analysis of 15 RCTs comparing drug vs placebo (log odds ratios)
np.random.seed(42)
n_studies = 15
true_effect = 0.3
std_errors = np.concatenate(
    [np.random.uniform(0.05, 0.15, 5), np.random.uniform(0.15, 0.30, 6), np.random.uniform(0.30, 0.50, 4)]
)
effect_sizes = true_effect + np.random.normal(0, 1, n_studies) * std_errors
# Slight positive bias for small studies (simulating publication bias)
small_study_mask = std_errors > 0.30
effect_sizes[small_study_mask] += np.random.uniform(0.05, 0.20, small_study_mask.sum())
df = pd.DataFrame({STUDY: [f"Study {i + 1}" for i in range(n_studies)], EFFECT: effect_sizes, SE: std_errors})

# Plot
# Inverse-variance pooled effect and study weights
weights = 1 / df[SE] ** 2
summary_effect = (weights * df[EFFECT]).sum() / weights.sum()
df["weight"] = weights.round(1)
df["marker_size"] = 24 + weights / weights.max() * 28  # 24-52 px, grows with weight

# Inside/outside funnel classification (color + shape redundancy for color-vision deficiency)
outside = (df[EFFECT] - summary_effect).abs() > Z_95 * df[SE]
df["status"] = np.where(outside, "Outside funnel", "Inside funnel")

# Funnel pseudo-95% confidence limits, down to just below the least precise study
se_max = df[SE].max() * 1.1
se_line = np.linspace(0, se_max, 100)
funnel_xs = np.concatenate([summary_effect - Z_95 * se_line, (summary_effect + Z_95 * se_line)[::-1]])
funnel_ys = np.concatenate([se_line, se_line[::-1]])

title = "funnel-meta-analysis · python · bokeh · anyplot.ai"

p = figure(
    width=3200,
    height=1800,
    title=title,
    x_axis_label=EFFECT,
    y_axis_label=SE,
    y_range=(se_max * 1.09, -se_max * 0.04),  # inverted: precise studies at the top
    x_range=(
        min(df[EFFECT].min(), funnel_xs.min(), NULL_EFFECT) - 0.08,
        max(df[EFFECT].max(), funnel_xs.max(), NULL_EFFECT) + 0.08,
    ),
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

# Funnel region (pseudo 95% CI); a touch more fill on dark so the shape stays visible
p.patch(
    funnel_xs,
    funnel_ys,
    fill_color=BRAND,
    fill_alpha=0.15 if THEME == "light" else 0.10,
    line_color=BRAND,
    line_alpha=0.45,
    line_width=2.5,
    line_dash="dashed",
)

# Summary effect vertical line
p.add_layout(Span(location=summary_effect, dimension="height", line_color=BLUE, line_width=3.5, line_alpha=0.85))

# Null effect line
p.add_layout(
    Span(
        location=NULL_EFFECT,
        dimension="height",
        line_color=INK_SOFT,
        line_width=2.5,
        line_dash="dashed",
        line_alpha=0.70,
    )
)

# Study scatter: sized by weight, shaped by funnel status (circle = inside, diamond = outside)
renderers = []
for status, marker, color in (("Inside funnel", "circle", BRAND), ("Outside funnel", "diamond", RED)):
    rows = ColumnDataSource(df[df["status"] == status])
    renderers.append(
        p.scatter(
            x=EFFECT,
            y=SE,
            source=rows,
            marker=marker,
            size="marker_size",
            fill_alpha=0.80,
            fill_color=color,
            line_color=PAGE_BG,
            line_width=2.0,
            legend_label=f"{status} ({len(rows.data[STUDY])} studies)",
        )
    )

# HoverTool: per-study details in the HTML artifact
p.add_tools(
    HoverTool(
        renderers=renderers,
        tooltips=[
            (STUDY, f"@{{{STUDY}}}"),
            ("Effect Size", f"@{{{EFFECT}}}{{0.000}}"),
            ("Std Error", f"@{{{SE}}}{{0.000}}"),
            ("Weight", "@weight{0.1f}"),
            ("Status", "@status"),
        ],
    )
)

# Line labels, just below the top of the plot
label_y = se_max * 0.02
label_dx = (p.x_range.end - p.x_range.start) * 0.01
p.add_layout(
    Label(
        x=summary_effect + label_dx,
        y=label_y,
        text=f"Summary: {summary_effect:.2f}",
        text_font_size="28pt",
        text_color=INK,
        text_font_style="bold",
        text_align="left",
        text_baseline="top",
    )
)
p.add_layout(
    Label(
        x=NULL_EFFECT + label_dx,
        y=label_y,
        text=f"Null ({NULL_EFFECT:g})",
        text_font_size="28pt",
        text_color=INK_SOFT,
        text_align="left",
        text_baseline="top",
    )
)

# Legend
p.legend.location = "top_left"
p.legend.label_text_font_size = "34pt"
p.legend.glyph_height = 40
p.legend.glyph_width = 40
p.legend.label_standoff = 16
p.legend.spacing = 12
p.legend.padding = 20
p.legend.margin = 30
p.legend.background_fill_color = ELEVATED_BG
p.legend.border_line_color = INK_SOFT
p.legend.label_text_color = INK_SOFT

# Theme-adaptive chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

p.title.text_color = INK
p.title.text_font_size = "50pt"
p.title.align = "center"

p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK

p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT

p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None

p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.12
p.ygrid.grid_line_alpha = 0.12

# Save — HTML first (interactive artifact), then PNG via headless Chrome
output_file(f"plot-{THEME}.html")
save(p)

# Use CDP setDeviceMetricsOverride so the inner viewport is authoritative:
# --window-size alone is eaten by Chrome chrome in headless mode (gives 1661 instead of 1800).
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
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
