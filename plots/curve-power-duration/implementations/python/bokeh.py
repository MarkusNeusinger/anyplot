"""anyplot.ai
curve-power-duration: Mean-Maximal Power Duration Curve
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, FixedTicker, Label, Range1d, Span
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

# Imprint palette: position 1 for the empirical curve, position 2 for the model
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
REFERENCE_DURATIONS = [5, 60, 300, 1200]  # s: sprint, 1 min, 5 min, 20 min (FTP proxy), named by the spec
MODEL_MIN_DURATION = 120  # s: the hyperbolic CP model holds from about 2 min up, not in the sprint range
TICK_DURATIONS = [1, 5, 30, 60, 300, 600, 1200, 3600, 18000]  # s: human-readable log-axis ticks


def duration_label(seconds):
    """Human-readable duration: seconds below a minute, minutes below an hour, hours above."""
    if seconds < 60:
        return f"{seconds:g} s"
    if seconds < 3600:
        return f"{seconds / 60:g} min"
    return f"{seconds / 3600:g} h"


# Columns: set these to your table's column names
DURATION = "Duration"  # role: duration_s
POWER = "Power (W)"  # role: power_w
MODEL_POWER = "CP model power (W)"  # role: model_power_w

# Data: replace this block with your own table, for example df = pd.read_csv("mmp.csv")
# Well-trained competitive cyclist: CP 280 W, W' 22 kJ, neuromuscular peak 1100 W
np.random.seed(42)
cp, w_prime, tau = 280, 22000, 26
durations = np.logspace(0, np.log10(18000), 52)
# Neuromuscular saturation: the sprint peaks near 1100 W at 1 s and falls steadily
model = cp + w_prime / (durations + tau)
best = model + np.random.normal(0, 5, len(durations)) + np.random.uniform(0, 12, len(durations))
best = np.clip(best, model * 0.97, model * 1.03)
# Best average power never rises with duration
best = np.minimum.accumulate(best)
df = pd.DataFrame({DURATION: durations, POWER: best, MODEL_POWER: model})

# Plot: reads only df and the constants above
# Critical power model refit from the table: P = CP + W'/t on the durations where the hyperbola holds
finite = df[[DURATION, MODEL_POWER]].dropna()
fit_rows = finite[finite[DURATION] >= MODEL_MIN_DURATION]
if len(fit_rows) < 2:
    fit_rows = finite
w_fit, cp_fit = np.polyfit(1 / fit_rows[DURATION], fit_rows[MODEL_POWER], 1)
dense = pd.DataFrame({DURATION: np.logspace(np.log10(fit_rows[DURATION].min()), np.log10(df[DURATION].max()), 400)})
dense[MODEL_POWER] = cp_fit + w_fit / dense[DURATION]

x_lo, x_hi = df[DURATION].min() * 0.6, df[DURATION].max() * 1.22
y_lo, y_hi = df[POWER].min() * 0.7, df[POWER].max() * 1.18
ticks = [t for t in TICK_DURATIONS if df[DURATION].min() <= t <= df[DURATION].max()]

p = figure(
    width=3200,
    height=1800,
    title="curve-power-duration · python · bokeh · anyplot.ai",
    x_axis_label=DURATION,
    y_axis_label=POWER,
    x_axis_type="log",
    x_range=(x_lo, x_hi),
    y_range=Range1d(y_lo, y_hi),
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=60,
)

# Empirical mean-maximal power: primary series
src_emp = ColumnDataSource(df)
p.line(
    DURATION,
    POWER,
    source=src_emp,
    line_color=IMPRINT_PALETTE[0],
    line_width=5,
    line_alpha=0.7,
    legend_label="Mean-maximal power",
)
p.scatter(
    DURATION, POWER, source=src_emp, color=IMPRINT_PALETTE[0], size=14, alpha=0.85, line_color=PAGE_BG, line_width=2
)

# Fitted CP model overlay: dashed, secondary series
p.line(
    DURATION,
    MODEL_POWER,
    source=ColumnDataSource(dense),
    line_color=IMPRINT_PALETTE[1],
    line_width=5,
    line_dash="dashed",
    legend_label=f"CP model (CP = {cp_fit:.0f} W, W′ = {w_fit / 1000:.0f} kJ)",
)

# CP asymptote: neutral dotted horizontal reference line
p.add_layout(
    Span(location=cp_fit, dimension="width", line_color=INK_SOFT, line_width=2, line_dash="dotted", line_alpha=0.75)
)
p.add_layout(
    Label(
        x=df[DURATION].max() * 0.8,
        y=cp_fit + (y_hi - y_lo) * 0.02,
        text=f"CP = {cp_fit:.0f} W",
        text_font_size="34pt",
        text_color=INK_SOFT,
        text_align="right",
        text_baseline="bottom",
        x_units="data",
        y_units="data",
    )
)

# Vertical reference markers with labels near the top
for t in REFERENCE_DURATIONS:
    p.add_layout(
        Span(location=t, dimension="height", line_color=INK_MUTED, line_width=1.5, line_dash="dashed", line_alpha=0.5)
    )
    p.add_layout(
        Label(
            x=t,
            y=df[POWER].max() * 1.1,
            text=duration_label(t),
            text_font_size="34pt",
            text_color=INK_SOFT,
            text_align="center",
            text_baseline="bottom",
            x_units="data",
            y_units="data",
        )
    )

# Log x-axis with human-readable tick labels
p.xaxis.ticker = FixedTicker(ticks=ticks)
p.xaxis.major_label_overrides = {t: duration_label(t) for t in ticks}

# Theme-adaptive chrome
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

p.title.text_color = INK
p.title.text_font_size = "50pt"
p.title.text_font_style = "normal"
p.title.align = "center"

p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"

p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"

p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT

p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.12
p.ygrid.grid_line_alpha = 0.12

p.legend.background_fill_color = ELEVATED_BG
p.legend.border_line_color = INK_SOFT
p.legend.label_text_color = INK_SOFT
p.legend.label_text_font_size = "34pt"
p.legend.location = "center_right"
p.legend.glyph_width = 60
p.legend.glyph_height = 40
p.legend.label_standoff = 16
p.legend.padding = 20

# Save interactive HTML artifact
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot via headless Chrome (Selenium 4 / Selenium Manager)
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
# CDP override pins the viewport to exactly W×H at DPR=1, avoiding
# headless-Chrome viewport-vs-window-size discrepancies
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
# Paint the page in the theme colour so the anti-aliased canvas edge shows no white line
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
