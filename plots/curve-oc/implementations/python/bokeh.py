"""anyplot.ai
curve-oc: Operating Characteristic (OC) Curve
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os
import time
from math import comb
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import BoxAnnotation, ColumnDataSource, HoverTool, Label, Legend, LegendItem, Span
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — canonical order, theme-independent
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
ANYPLOT_AMBER = "#DDCC77"  # warning / caution anchor (outside categorical pool)

# Constants
AQL = 0.01  # acceptable quality level: fraction defective a lot is accepted at
LTPD = 0.08  # lot tolerance percent defective: fraction defective a lot is rejected at

# Columns: set these to your table's column names
FRACTION_DEFECTIVE = "Fraction Defective (p)"  # role: fraction_defective
PROBABILITY_ACCEPTANCE = "Probability of Acceptance P(a)"  # role: probability_acceptance
SAMPLE_PLAN = "Sample plan"  # role: sample_plan

# Data: replace this block with your own table of OC curve points
# Binomial CDF: P(accept) = sum C(n,k)*p^k*(1-p)^(n-k), k=0..c
fraction = np.linspace(0, 0.12, 200)
rows = []
for n, c in [(50, 1), (100, 2), (150, 3)]:
    for p_val in fraction:
        pa = sum(comb(n, k) * p_val**k * (1 - p_val) ** (n - k) for k in range(c + 1))
        rows.append((p_val, pa, f"n={n}, c={c}"))
df = pd.DataFrame(rows, columns=[FRACTION_DEFECTIVE, PROBABILITY_ACCEPTANCE, SAMPLE_PLAN])

# Plot
plans = list(df[SAMPLE_PLAN].unique())
x_max = df[FRACTION_DEFECTIVE].max()
x_end = x_max * 1.04

# Risk values at AQL and LTPD, read off the curve of the risk plan
risk_rows = df[df[SAMPLE_PLAN] == plans[len(plans) // 2]]
pa_at_aql = float(np.interp(AQL, risk_rows[FRACTION_DEFECTIVE], risk_rows[PROBABILITY_ACCEPTANCE]))
pa_at_ltpd = float(np.interp(LTPD, risk_rows[FRACTION_DEFECTIVE], risk_rows[PROBABILITY_ACCEPTANCE]))
alpha = 1 - pa_at_aql

# Title font scaling — shrink only when title exceeds 67-char baseline
title_str = "curve-oc · python · bokeh · anyplot.ai"
n_chars = len(title_str)
title_pt = round(50 * 67 / n_chars) if n_chars > 67 else 50
title_fontsize = f"{title_pt}pt"

# Figure — 3200×1800 landscape canvas (hard contract, no deviation)
p = figure(
    width=3200,
    height=1800,
    title=title_str,
    x_axis_label=FRACTION_DEFECTIVE,
    y_axis_label=PROBABILITY_ACCEPTANCE,
    x_range=(-x_max * 0.025, x_end),
    y_range=(-0.03, 1.06),
    toolbar_location=None,  # REQUIRED: default toolbar adds ~30-50px, shrinking the PNG
    min_border_bottom=160,  # room for 34pt tick labels + 42pt axis label
    min_border_left=180,
    min_border_top=110,  # room for 50pt title
    min_border_right=50,
)

# Shaded risk regions
producer_risk_zone = BoxAnnotation(left=0, right=AQL, fill_color=IMPRINT_PALETTE[0], fill_alpha=0.07)
p.add_layout(producer_risk_zone)

consumer_risk_zone = BoxAnnotation(left=LTPD, right=x_end, fill_color=IMPRINT_PALETTE[4], fill_alpha=0.07)
p.add_layout(consumer_risk_zone)

# Zone label
zone_reject = Label(
    x=LTPD + (x_end - LTPD) * 0.15,
    y=0.50,
    text="Rejectable\nQuality",
    text_font_size="34pt",
    text_color=IMPRINT_PALETTE[4],
    text_alpha=0.9,
    text_font_style="italic",
)
p.add_layout(zone_reject)

# OC curves with distinct line dashes for redundant encoding (3 series)
LINE_WIDTH = 9
line_dashes = ["solid", [4 * LINE_WIDTH, 2 * LINE_WIDTH], [4 * LINE_WIDTH, 2 * LINE_WIDTH, LINE_WIDTH, 2 * LINE_WIDTH]]
lines = []
for i, plan in enumerate(plans):
    source = ColumnDataSource(df[df[SAMPLE_PLAN] == plan])
    line = p.line(
        FRACTION_DEFECTIVE,
        PROBABILITY_ACCEPTANCE,
        source=source,
        line_width=LINE_WIDTH,
        line_color=IMPRINT_PALETTE[i],
        line_dash=line_dashes[i % len(line_dashes)],
    )
    lines.append(line)

p.add_tools(
    HoverTool(
        renderers=lines,
        line_policy="nearest",
        tooltips=[
            ("Plan", "@{Sample plan}"),
            ("Fraction defective", "@{Fraction Defective (p)}{0.000}"),
            ("P(accept)", "@{Probability of Acceptance P(a)}{0.000}"),
        ],
    )
)

# AQL vertical reference line
aql_line = Span(location=AQL, dimension="height", line_color=INK_SOFT, line_width=2, line_dash="dashed", line_alpha=0.6)
p.add_layout(aql_line)

aql_label = Label(
    x=AQL + 0.002, y=0.04, text=f"AQL = {AQL:.0%}", text_font_size="32pt", text_color=INK_SOFT, text_font_style="italic"
)
p.add_layout(aql_label)

# LTPD vertical reference line
ltpd_line = Span(
    location=LTPD, dimension="height", line_color=INK_SOFT, line_width=2, line_dash="dashed", line_alpha=0.6
)
p.add_layout(ltpd_line)

ltpd_label = Label(
    x=LTPD + 0.002,
    y=0.90,
    text=f"LTPD = {LTPD:.0%}",
    text_font_size="32pt",
    text_color=INK_SOFT,
    text_font_style="italic",
)
p.add_layout(ltpd_label)

# Short thin leader lines join each risk label to its diamond (drawn first, so the diamonds sit on top)
p.segment(x0=[AQL], y0=[pa_at_aql], x1=[AQL + 0.004], y1=[pa_at_aql + 0.045], line_color=INK_SOFT, line_width=2)
p.segment(x0=[LTPD], y0=[pa_at_ltpd], x1=[LTPD + 0.004], y1=[pa_at_ltpd + 0.13], line_color=INK_SOFT, line_width=2)

# Producer's risk (alpha) marker — repositioned above the curve cluster to avoid congestion
risk_source_alpha = ColumnDataSource(data={"x": [AQL], "y": [pa_at_aql]})
p.scatter(
    "x", "y", source=risk_source_alpha, size=36, color=ANYPLOT_AMBER, line_color=INK, line_width=3, marker="diamond"
)

alpha_label = Label(
    x=AQL + 0.004,
    y=pa_at_aql + 0.04,
    text=f"α (producer) = {alpha:.3f}, {plans[len(plans) // 2]}",
    text_font_size="32pt",
    text_color=INK_SOFT,
    text_font_style="bold",
)
p.add_layout(alpha_label)

# Consumer's risk (beta) marker
risk_source_beta = ColumnDataSource(data={"x": [LTPD], "y": [pa_at_ltpd]})
p.scatter(
    "x", "y", source=risk_source_beta, size=36, color=IMPRINT_PALETTE[4], line_color=INK, line_width=3, marker="diamond"
)

beta_label = Label(
    x=LTPD + 0.004,
    y=pa_at_ltpd + 0.13,
    text=f"β (consumer) = {pa_at_ltpd:.3f}, {plans[len(plans) // 2]}",
    text_font_size="32pt",
    text_color=INK_SOFT,
    text_font_style="bold",
)
p.add_layout(beta_label)

# Legend
legend = Legend(
    items=[LegendItem(label=plan, renderers=[ln]) for plan, ln in zip(plans, lines, strict=True)], location="top_right"
)
legend.label_text_font_size = "34pt"
legend.background_fill_color = ELEVATED_BG
legend.border_line_color = INK_SOFT
legend.border_line_width = 1
legend.spacing = 12
legend.padding = 20
legend.glyph_width = 200
legend.label_standoff = 20
legend.glyph_height = 34
legend.label_text_color = INK_SOFT
p.add_layout(legend)

# Style — theme-adaptive chrome
p.title.text_font_size = title_fontsize
p.title.text_font_style = "bold"
p.title.text_color = INK

p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.axis_label_text_font_style = "bold"
p.yaxis.axis_label_text_font_style = "bold"

p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT

p.xgrid.grid_line_alpha = 0.15
p.ygrid.grid_line_alpha = 0.15
p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = INK

p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None

# Save — write HTML then screenshot with headless Chrome (export_png unavailable in CI)
output_file(f"plot-{THEME}.html", title="Operating Characteristic (OC) Curve")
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
# Pin the viewport exactly: headless --window-size reserves a phantom title bar
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
# Paint the page in the theme color so the anti-aliased canvas edge shows no white line
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
