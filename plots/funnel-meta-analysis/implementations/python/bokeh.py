"""anyplot.ai
funnel-meta-analysis: Meta-Analysis Funnel Plot for Publication Bias
Library: bokeh 3.9.1 | Python 3.13.13
Quality: pending | Updated: 2026-06-10
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Label, Range1d, Span
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens — Imprint palette chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]  # inside funnel (first series)
BLUE = IMPRINT_PALETTE[2]  # pooled effect line
RED = IMPRINT_PALETTE[4]  # outside funnel (semantic: bad/error)

# Constants
Z_95 = 1.96  # pseudo 95% confidence limits: pooled effect ± Z_95 * SE
NULL_EFFECT = 0  # log odds ratio of "no effect"

# Columns: set these to your table's column names
STUDY = "Study"  # role: study
EFFECT = "Log Odds Ratio"  # role: effect_size
SE = "Standard Error"  # role: std_error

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

# Plot: reads only df and the constants above
weights = 1 / df[SE] ** 2  # inverse-variance weights
pooled = float((weights * df[EFFECT]).sum() / weights.sum())
outside = (df[EFFECT] - pooled).abs() > Z_95 * df[SE]

# Marker sizes grow with study weight; diamonds (outside) match the circles
marker_size = 40 + weights / weights.max() * 28
studies = df.assign(
    **{
        "Weight": weights.round(1),
        "marker_size": marker_size,
        "Status": np.where(outside, "Outside funnel", "Inside funnel"),
    }
)

# Funnel pseudo-95% limits, drawn down to just below the least precise study
se_max = df[SE].max()
se_bottom = se_max * 1.12
se_top = -0.04 * se_max
se_line = np.linspace(0, se_bottom, 100)
lower_limit = pooled - Z_95 * se_line
upper_limit = pooled + Z_95 * se_line

# x range fitted to the studies and the funnel base
x_low = min(df[EFFECT].min(), lower_limit.min())
x_high = max(df[EFFECT].max(), upper_limit.max())
x_pad = 0.04 * (x_high - x_low)

title = "funnel-meta-analysis · python · bokeh · anyplot.ai"

p = figure(
    width=3200,
    height=1800,
    title=title,
    x_axis_label=EFFECT,
    y_axis_label=SE,
    y_range=Range1d(se_bottom, se_top),
    x_range=Range1d(x_low - x_pad, x_high + x_pad),
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

# Funnel confidence region (pseudo 95% CI shaded area)
FUNNEL_ALPHA = 0.15 if THEME == "light" else 0.10
p.patch(
    np.concatenate([lower_limit, upper_limit[::-1]]).tolist(),
    np.concatenate([se_line, se_line[::-1]]).tolist(),
    fill_color=BRAND,
    fill_alpha=FUNNEL_ALPHA,
    line_color=BRAND,
    line_alpha=0.55,
    line_width=2.5,
    line_dash="dashed",
)

# Pooled effect line and dashed null line
p.add_layout(Span(location=pooled, dimension="height", line_color=BLUE, line_width=3.5, line_alpha=0.85))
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

# Study scatter: one renderer per group so bokeh's own legend explains circle vs diamond
groups = [("Inside funnel", "circle", BRAND, ~outside), ("Outside funnel", "diamond", RED, outside)]
renderers = []
for label, marker, color, mask in groups:
    renderers.append(
        p.scatter(
            x=EFFECT,
            y=SE,
            source=ColumnDataSource(studies[mask]),
            marker=marker,
            size="marker_size",
            fill_alpha=0.85,
            fill_color=color,
            line_color=PAGE_BG,
            line_width=2.0,
        )
    )
    # Off-canvas twin with a fixed size: its legend key stays large beside the 34pt label
    p.scatter(
        x=[x_low - 100],
        y=[se_bottom * 10],
        marker=marker,
        size=44,
        fill_alpha=0.85,
        fill_color=color,
        line_color=PAGE_BG,
        line_width=2.0,
        legend_label=f"{label} ({int(mask.sum())} studies)",
    )

# HoverTool: per-study tooltips in the HTML artifact
p.add_tools(
    HoverTool(
        renderers=renderers,
        tooltips=[
            (STUDY, f"@{{{STUDY}}}"),
            ("Effect Size", f"@{{{EFFECT}}}{{0.3f}}"),
            ("Std Error", f"@{{{SE}}}{{0.3f}}"),
            ("Weight", "@Weight{0.1f}"),
            ("Status", "@Status"),
        ],
    )
)

# Line labels at the top edge, beside their lines
p.add_layout(
    Label(
        x=pooled,
        y=se_top,
        x_offset=14,
        y_offset=-14,
        text=f"Summary: {pooled:.2f}",
        text_font_size="28pt",
        text_color=BLUE if THEME == "light" else INK,
        text_font_style="bold",
        text_align="left",
        text_baseline="top",
    )
)
p.add_layout(
    Label(
        x=NULL_EFFECT,
        y=se_top,
        x_offset=14,
        y_offset=-14,
        text=f"Null ({NULL_EFFECT})",
        text_font_size="28pt",
        text_color=INK_SOFT,
        text_align="left",
        text_baseline="top",
    )
)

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

# Legend: key glyphs sized to sit beside the 34pt labels
p.legend.location = "top_right"
p.legend.background_fill_color = ELEVATED_BG
p.legend.border_line_color = INK_SOFT
p.legend.label_text_color = INK_SOFT
p.legend.label_text_font_size = "34pt"
p.legend.glyph_height = 60
p.legend.glyph_width = 60
p.legend.label_standoff = 20
p.legend.spacing = 14
p.legend.padding = 24
p.legend.margin = 30

# Save — HTML first (interactive artifact), then PNG via headless Chrome
output_file(f"plot-{THEME}.html")
save(p)

# CDP setDeviceMetricsOverride makes the inner viewport authoritative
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
