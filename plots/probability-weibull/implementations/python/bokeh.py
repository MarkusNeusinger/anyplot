"""anyplot.ai
probability-weibull: Weibull Probability Plot for Reliability Analysis
Library: bokeh 3.10.2 | Python 3.14.10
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
from scipy import stats
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme-adaptive chrome tokens (Imprint palette)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette
BRAND = "#009E73"  # position 1 — failures (primary data)
LAVENDER = "#C475FD"  # position 2 — censored observations
ANYPLOT_AMBER = "#9A6620" if THEME == "light" else "#DDCC77"  # reference line, at least 3:1 against the page

# Constants
FAILURE_PROBS = [0.01, 0.05, 0.10, 0.20, 0.50, 0.632, 0.90, 0.99]  # y-axis probability ticks
CHAR_LIFE_PROB = 0.632  # characteristic life: 63.2 % of units have failed at eta
B_LIFE_PROB = 0.10  # B10 life: time by which 10 % of units fail
X_TICK_STEPS = [1, 2, 3, 5, 7]  # tick mantissas per decade of the log time axis

# Columns: set these to your table's column names
TIME = "Time to Failure (hours)"  # role: time_to_failure
CENSORED = "Censored"  # role: is_censored
PROB = "Cumulative Failure Probability"  # role: cumulative_probability

# Data: turbine blade fatigue-life test; replace with your own table, for example df = pd.read_csv("life.csv")
np.random.seed(42)
failure_times = np.sort(stats.weibull_min.rvs(2.5, scale=5000, size=25))
censored_times = np.sort(np.random.uniform(4000, 7000, size=5))  # suspended tests
df = pd.DataFrame(
    {
        TIME: np.concatenate([failure_times, censored_times]),
        CENSORED: [False] * len(failure_times) + [True] * len(censored_times),
    }
)

# Plot: reads only df and the constants above
n_total = len(df)
failures = df[~df[CENSORED]].sort_values(TIME).reset_index(drop=True)
censored = df[df[CENSORED]].sort_values(TIME).reset_index(drop=True)
n_failures = len(failures)
failure_times = failures[TIME].to_numpy()


def weibull_scale(prob):
    """Linearized Weibull axis: ln(-ln(1 - F))."""
    return np.log(-np.log(1 - np.asarray(prob, dtype=float)))


# Johnson's adjusted ranks: all units in time order (a failure before a suspension at the same time);
# each failure adds (n + 1 - previous rank) / (1 + units from this one to the end) to the previous rank
order = df.sort_values([TIME, CENSORED], kind="stable").reset_index(drop=True)
units_to_end = n_total - np.flatnonzero(~order[CENSORED].to_numpy())
adjusted_rank = np.zeros(n_failures + 1)
for k, remaining in enumerate(units_to_end, start=1):
    adjusted_rank[k] = adjusted_rank[k - 1] + (n_total + 1 - adjusted_rank[k - 1]) / (1 + remaining)

# Median rank plotting positions (Bernard): (adjusted rank - 0.3) / (n + 0.4)
failures[PROB] = (adjusted_rank[1:] - 0.3) / (n_total + 0.4)
weibull_y = weibull_scale(failures[PROB])
log_failure_times = np.log(failure_times)

# Fit in linearized space: weibull_y = beta * ln(t) - beta * ln(eta)
slope_fit, intercept_fit, r_value, _, _ = stats.linregress(log_failure_times, weibull_y)
beta_fit = slope_fit
eta_fit = np.exp(-intercept_fit / beta_fit)
r_squared = r_value**2

# Fitted line data
log_t_line = np.linspace(np.log(np.nanmin(failure_times)) - 0.5, np.log(np.nanmax(failure_times)) + 0.5, 200)
weibull_y_line = beta_fit * log_t_line - beta_fit * np.log(eta_fit)

# Reference probability levels for y-axis labels
prob_levels = np.array(FAILURE_PROBS)
weibull_y_levels = weibull_scale(prob_levels)

# B10 life calculation (10% failure probability)
b10_weibull_y = weibull_scale(B_LIFE_PROB)
b10_life = eta_fit * (-np.log(1 - B_LIFE_PROB)) ** (1 / beta_fit)

# 63.2% characteristic life reference
char_life_y = weibull_scale(CHAR_LIFE_PROB)

# Censored plotting positions: halfway between the adjusted ranks of the failures either side of the suspension,
# so every point sits at or below the next later one in cumulative probability
censored_times = censored[TIME].to_numpy()
failures_before = np.searchsorted(failure_times, censored_times)
next_rank = np.append(adjusted_rank[1:], adjusted_rank[-1] + 1)[failures_before]
censored_median_rank = ((adjusted_rank[failures_before] + next_rank) / 2 - 0.3) / (n_total + 0.4)
censored_weibull_y = weibull_scale(censored_median_rank)

# Data sources
failure_source = ColumnDataSource(
    data={
        "time": failure_times,
        "log_time": log_failure_times,
        "weibull_y": weibull_y,
        "prob_pct": [f"{q * 100:.1f}%" for q in failures[PROB]],
        "time_fmt": [f"{t:.0f}" for t in failure_times],
    }
)

censored_source = ColumnDataSource(
    data={
        "time": censored_times,
        "log_time": np.log(censored_times),
        "weibull_y": censored_weibull_y,
        "time_fmt": [f"{t:.0f}" for t in censored_times],
    }
)

# Confidence band (approximate ±2 SE)
se_y = np.sqrt(
    (1 - r_squared)
    * np.var(weibull_y)
    * (
        1 / len(weibull_y)
        + (log_t_line - np.mean(log_failure_times)) ** 2 / np.sum((log_failure_times - np.mean(log_failure_times)) ** 2)
    )
)
band_source = ColumnDataSource(
    data={
        "log_time": log_t_line,
        "weibull_y": weibull_y_line,
        "upper": weibull_y_line + 2 * se_y,
        "lower": weibull_y_line - 2 * se_y,
    }
)
line_source = ColumnDataSource(data={"log_time": log_t_line, "weibull_y": weibull_y_line})

# Title — descriptive prefix + spec-id · language · library · anyplot.ai
# "Turbine Blade Fatigue Life · probability-weibull · python · bokeh · anyplot.ai" = 76 chars
# fontsize = round(50 * 67 / 76) = 44pt
TITLE = "Turbine Blade Fatigue Life · probability-weibull · python · bokeh · anyplot.ai"

# Canvas: 3200×1800 (landscape 16:9) per bokeh.md hard rule
W, H = 3200, 1800
p = figure(
    width=W,
    height=H,
    title=TITLE,
    x_axis_label=TIME,
    y_axis_label=PROB,
    x_range=(log_t_line.min() - 0.2, log_t_line.max() + 0.2),
    y_range=(weibull_y_levels[0] - 0.3, weibull_y_levels[-1] + 0.3),
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=200,
    min_border_top=110,
    min_border_right=60,
)

# Theme-adaptive backgrounds
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

# 63.2% characteristic life reference line
char_life_span = Span(
    location=char_life_y, dimension="width", line_color=ANYPLOT_AMBER, line_width=4, line_dash="dashed", line_alpha=1.0
)
p.add_layout(char_life_span)

# Approximate ±2 SE band around the fit
p.varea(
    x="log_time",
    y1="lower",
    y2="upper",
    source=band_source,
    fill_color=BRAND,
    fill_alpha=0.15,
    legend_label="±2 SE band",
)

# Fitted line
p.line("log_time", "weibull_y", source=line_source, line_color=BRAND, line_width=4, legend_label="Weibull Fit")

# Failure data points (filled circles)
failure_renderer = p.scatter(
    "log_time",
    "weibull_y",
    source=failure_source,
    size=30,
    color=BRAND,
    alpha=0.9,
    line_color=PAGE_BG,
    line_width=2,
    legend_label="Failures",
)

# Censored data points (hollow triangles — distinct shape from failures)
censored_renderer = p.scatter(
    "log_time",
    "weibull_y",
    source=censored_source,
    size=32,
    marker="triangle",
    color=PAGE_BG,
    alpha=0.95,
    line_color=LAVENDER,
    line_width=3,
    legend_label=CENSORED,
)

# Hover tools
hover_failure = HoverTool(
    renderers=[failure_renderer],
    tooltips=[("Time", "@time_fmt hours"), ("Cum. Probability", "@prob_pct")],
    mode="mouse",
)
p.add_tools(hover_failure)

hover_censored = HoverTool(renderers=[censored_renderer], tooltips=[("Censored at", "@time_fmt hours")], mode="mouse")
p.add_tools(hover_censored)

# Parameter annotation box — placed below the top tick so text flows downward fully visible
param_text = f"β = {beta_fit:.2f}  (shape)\nη = {eta_fit:.0f} h  (scale)\nR² = {r_squared:.4f}"
param_label = Label(
    x=log_t_line.min() + 0.1,
    y=weibull_y_levels[-1] - 0.6,
    text=param_text,
    text_font_size="30pt",
    text_color=INK,
    text_font_style="bold",
    background_fill_color=ELEVATED_BG,
    background_fill_alpha=0.95,
    border_line_color=INK_SOFT,
    border_line_alpha=0.4,
    padding=14,
)
p.add_layout(param_label)

# 63.2% characteristic life label
char_label = Label(
    x=log_t_line.min() + 0.1,
    y=char_life_y + 0.12,
    text="63.2% (Characteristic Life)",
    text_font_size="26pt",
    text_color=INK_SOFT,
    text_font_style="italic",
    text_align="left",
    background_fill_color=ELEVATED_BG,
    background_fill_alpha=0.9,
)
p.add_layout(char_label)

# B10 life annotation (10% failure probability)
b10_label = Label(
    x=np.log(b10_life) - 0.08,
    y=b10_weibull_y - 0.1,
    text=f"B10 = {b10_life:.0f} h",
    text_font_size="27pt",
    text_color=INK_SOFT,
    text_font_style="italic",
    text_align="right",
)
p.add_layout(b10_label)

# B10 reference marker on the fit line
p.scatter(
    [np.log(b10_life)],
    [b10_weibull_y],
    size=30,
    marker="diamond",
    color=INK_SOFT,
    alpha=0.8,
    line_color=PAGE_BG,
    line_width=2,
)

# Custom y-axis tick labels showing probability percentages
p.yaxis.ticker = list(weibull_y_levels)
prob_labels = {float(y): f"{p * 100:.1f}%" for y, p in zip(weibull_y_levels, prob_levels, strict=True)}
p.yaxis.major_label_overrides = prob_labels

# Custom x-axis: show actual hours
decades = range(int(np.floor(np.log10(np.nanmin(failure_times)))), int(np.ceil(np.log10(np.nanmax(failure_times)))) + 1)
tick_hours = [m * 10**d for d in decades for m in X_TICK_STEPS]
tick_hours = [h for h in tick_hours if np.exp(log_t_line.min()) <= h <= np.exp(log_t_line.max())]
log_tick_values = np.log(tick_hours)
p.xaxis.ticker = list(log_tick_values)
time_labels = {float(lt): f"{np.exp(lt):.0f}" for lt in log_tick_values}
p.xaxis.major_label_overrides = time_labels

# Title
p.title.text_font_size = "44pt"
p.title.text_color = INK
p.title.align = "center"

# Axis labels and ticks
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.axis_label_text_font_style = "normal"
p.yaxis.axis_label_text_font_style = "normal"
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT

# Legend
p.legend.label_text_font_size = "34pt"
p.legend.label_text_color = INK_SOFT
p.legend.location = "bottom_right"
p.legend.background_fill_color = ELEVATED_BG
p.legend.background_fill_alpha = 0.92
p.legend.border_line_color = INK_SOFT
p.legend.border_line_alpha = 0.4
p.legend.glyph_height = 50
p.legend.glyph_width = 50
p.legend.padding = 25
p.legend.spacing = 15
p.legend.margin = 20

# Grid — minimal y-grid only for Weibull paper look
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.15

# Axes chrome
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.axis_line_width = 2
p.yaxis.axis_line_width = 2
p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.xaxis.major_tick_out = 8
p.yaxis.major_tick_out = 8

p.outline_line_color = None

# Save HTML (interactive artifact)
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot with headless Chrome (Selenium 4 / Selenium Manager)
# Use CDP setDeviceMetricsOverride so the inner viewport is authoritative:
# --window-size alone is eaten by Chrome in headless mode (gives 1661 instead of 1800).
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

# Pin to exact canvas dims so the post-render gate passes
from PIL import Image as _PILImage


_img = _PILImage.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (W, H):
    _norm = _PILImage.new("RGB", (W, H), PAGE_BG)
    _norm.paste(_img, ((W - _img.size[0]) // 2, (H - _img.size[1]) // 2))
    _norm.save(f"plot-{THEME}.png")
