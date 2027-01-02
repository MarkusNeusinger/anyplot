"""anyplot.ai
probability-weibull: Weibull Probability Plot for Reliability Analysis
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os
import sys


# Remove the script's own directory so pygal.py doesn't shadow the installed pygal package
_here = os.path.dirname(os.path.abspath(__file__))
if _here in sys.path:
    sys.path.remove(_here)

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style
from scipy import stats


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
MEDIAN_RANK_A = 0.3  # Benard's median-rank approximation (i - 0.3) / (n + 0.4)
CHARACTERISTIC_P = 0.632  # cumulative failure probability at the characteristic life eta
B_LIFE_P = 0.10  # B10 life: time by which 10 % of units have failed
PROB_LEVELS = [0.01, 0.05, 0.10, 0.20, 0.50, CHARACTERISTIC_P, 0.80, 0.90, 0.95, 0.99]
TICK_MANTISSAS = [1, 2, 3, 5, 7]  # 1-2-3-5-7 ticks per decade on the log time axis

# Columns: set these to your table's column names
TIME = "Time to failure (hours)"  # role: time_to_failure
CENSORED = "Censored"  # role: is_censored

# Data: replace this block with your own table, for example df = pd.read_csv("blades.csv")
# Turbine blade fatigue-life test: failures plus suspended (right-censored) units
np.random.seed(42)
n_failures = 18
n_censored = 5
failure_times = stats.weibull_min.rvs(2.5, scale=8000, size=n_failures)
censored_times = np.random.uniform(2000, 9000, n_censored)
df = pd.DataFrame(
    {TIME: np.concatenate([failure_times, censored_times]), CENSORED: [False] * n_failures + [True] * n_censored}
).sort_values(TIME, ignore_index=True)

# Plot: reads only df and the constants above
failures = df[~df[CENSORED]]
suspended = df[df[CENSORED]]


def weibull_y(p):
    """Linearized Weibull ordinate ln(-ln(1 - F))."""
    return np.log(-np.log(1.0 - p))


n_fail = len(failures)
n_units = len(df)

# Johnson's adjusted rank: all units sorted by time, suspensions shift the ranks of later failures
is_failure = ~df[CENSORED].to_numpy()
units_to_end = n_units - np.arange(n_units)
adjusted_rank = 0.0
ranks = []
for fails, remaining in zip(is_failure, units_to_end, strict=True):
    if fails:
        adjusted_rank += (n_units + 1 - adjusted_rank) / (1 + remaining)
        ranks.append(adjusted_rank)
failure_prob = (np.array(ranks) - MEDIAN_RANK_A) / (n_units + 0.4)
ln_x_failures = np.log(failures[TIME].to_numpy())
weibull_y_failures = weibull_y(failure_prob)

# Least-squares fit on the linearized data: slope = beta, eta from the intercept
slope, intercept, r_value, _, _ = stats.linregress(ln_x_failures, weibull_y_failures)
beta_est = slope
eta_est = np.exp(-intercept / beta_est)

# Fitted line spanning the full data range
all_times = df[TIME].to_numpy()
x_fit_range = np.linspace(np.log(np.nanmin(all_times) * 0.7), np.log(np.nanmax(all_times) * 1.3), 100)
y_fit_line = slope * x_fit_range + intercept

# Censored points sit on the fitted line at their log-time
ln_censored_x = np.log(suspended[TIME].to_numpy())
censored_y_on_line = slope * ln_censored_x + intercept

# Characteristic life (63.2 % crossing) and B10 life on the fitted line
ref_y = weibull_y(CHARACTERISTIC_P)
eta_ln_x = (ref_y - intercept) / slope
b10_y = weibull_y(B_LIFE_P)
b10_ln_x = (b10_y - intercept) / slope
b10_hours = np.exp(b10_ln_x)

# Time ticks bracket every observation: the tick below the earliest and the tick above the latest
candidates = [m * 10.0**k for k in range(0, 8) for m in TICK_MANTISSAS]
lo_tick = max(c for c in candidates if c <= np.nanmin(all_times) * 0.8)
hi_tick = min(c for c in candidates + [1.5 * c for c in candidates] if c >= np.nanmax(all_times))
x_tick_values = sorted({c for c in candidates if lo_tick <= c <= hi_tick} | {hi_tick})
x_tick_ln = [np.log(v) for v in x_tick_values]

y_tick_weibull = [weibull_y(p) for p in PROB_LEVELS]
y_tick_labels = [f"{p * 100:.1f}%" if p == CHARACTERISTIC_P else f"{p * 100:.0f}%" for p in PROB_LEVELS]

# Axis bounds
x_min_ln = np.log(lo_tick * 0.8)
x_max_ln = np.log(hi_tick * 1.2)
y_min_w = weibull_y(PROB_LEVELS[0] * 0.8)
y_max_w = weibull_y(1 - (1 - PROB_LEVELS[-1]) * 0.7)

# Title fontsize scaled for title length (baseline 66 at 67 chars, floor 44)
title_str = "Turbine Blade Fatigue Life · probability-weibull · python · pygal · anyplot.ai"
title_font_size = max(44, round(66 * 67 / len(title_str)))

# Style — Imprint palette + theme-adaptive chrome
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    stroke_width=6,
    colors=(
        IMPRINT_PALETTE[0],  # fit line — brand green (Imprint pos 1)
        IMPRINT_PALETTE[1],  # failures — Imprint pos 2
        IMPRINT_PALETTE[2],  # censored — Imprint pos 3
        INK_MUTED,  # 63.2% reference — theme-adaptive neutral
        IMPRINT_PALETTE[3],  # η marker — ochre (Imprint pos 4)
        IMPRINT_PALETTE[4],  # B10 marker — matte red (Imprint pos 5, reliability threshold)
    ),
    font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    title_font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    title_font_size=title_font_size,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    legend_font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    value_font_size=36,
    tooltip_font_size=36,
    tooltip_font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
    opacity=0.92,
    opacity_hover=1.0,
    stroke_opacity=1,
    stroke_opacity_hover=1,
)

# The eta and B10 markers are open rings, so the failure points near them stay visible
ring_css = (
    f"inline:.color-4 .dot {{fill: none !important; stroke: {IMPRINT_PALETTE[3]}; stroke-width: 9px !important; stroke-opacity: 1 !important;}}"
    f" .color-5 .dot {{fill: none !important; stroke: {IMPRINT_PALETTE[4]}; stroke-width: 9px !important; stroke-opacity: 1 !important;}}"
)

# Chart configuration
chart = pygal.XY(
    css=["file://style.css", "file://graph.css", ring_css],
    width=3200,
    height=1800,
    style=custom_style,
    title=title_str,
    x_title=f"{TIME}, log scale",
    y_title="Cumulative Failure Probability",
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=2,
    legend_box_size=30,
    stroke=False,
    dots_size=10,
    show_x_guides=True,
    show_y_guides=True,
    margin_bottom=100,
    margin_left=90,
    margin_right=60,
    margin_top=60,
    truncate_legend=-1,
    range=(y_min_w, y_max_w),
    xrange=(x_min_ln, x_max_ln),
    print_values=False,
    print_zeroes=False,
    js=[],
    x_labels=[float(v) for v in x_tick_ln],
    y_labels=[float(v) for v in y_tick_weibull],
    x_value_formatter=lambda x: f"{np.exp(x):,.0f}h",
    value_formatter=lambda y: f"{(1 - np.exp(-np.exp(y))) * 100:.1f}%",
    tooltip_border_radius=10,
    tooltip_fancy_mode=True,
    dynamic_print_values=True,
)

# Override label display for axes
chart.y_labels = [{"value": float(v), "label": lbl} for v, lbl in zip(y_tick_weibull, y_tick_labels, strict=True)]
chart.x_labels = [{"value": float(v), "label": f"{int(t):,}"} for v, t in zip(x_tick_ln, x_tick_values, strict=True)]

# Fitted line — brand green (Imprint position 1)
fit_points = [(float(x), float(y)) for x, y in zip(x_fit_range, y_fit_line, strict=True)]
chart.add(
    f"Weibull Fit (β={beta_est:.2f}, η={eta_est:,.0f}h, R²={r_value**2:.3f})",
    fit_points,
    stroke=True,
    show_dots=False,
    stroke_style={"width": 8, "linecap": "round", "linejoin": "round"},
)

# Failure data points — Imprint position 2
failure_points = [
    {
        "value": (float(x), float(y)),
        "label": f"Failure at {np.exp(x):,.0f}h — F={((1 - np.exp(-np.exp(y))) * 100):.1f}%",
    }
    for x, y in zip(ln_x_failures, weibull_y_failures, strict=True)
]
chart.add(f"Failures (n={n_fail})", failure_points, stroke=False, dots_size=12)

# Censored data points — Imprint position 3, visually distinct from failures
censored_points = [
    {"value": (float(x), float(y)), "label": f"Censored at {np.exp(x):,.0f}h (suspended test)"}
    for x, y in zip(ln_censored_x, censored_y_on_line, strict=True)
]
chart.add(f"Censored (n={len(suspended)})", censored_points, stroke=False, dots_size=12)

# 63.2% reference line — theme-adaptive muted (structural reference, not data)
ref_line = [(float(x_min_ln), float(ref_y)), (float(x_max_ln), float(ref_y))]
chart.add(
    "63.2% Characteristic Life",
    ref_line,
    stroke=True,
    show_dots=False,
    stroke_style={"width": 6, "dasharray": "16, 10", "linecap": "round"},
)

# η marker — ochre (Imprint position 4), characteristic life
eta_marker = [
    {"value": (float(eta_ln_x), float(ref_y)), "label": f"η = {eta_est:,.0f}h (Characteristic Life at 63.2%)"}
]
chart.add(
    f"η = {eta_est:,.0f}h",
    eta_marker,
    stroke=False,
    dots_size=26,
    print_values=True,
    formatter=lambda x: f"η = {eta_est:,.0f}h",
)
# B10 marker — matte red (Imprint position 5), 10% reliability threshold
b10_marker = [{"value": (float(b10_ln_x), float(b10_y)), "label": f"B10 = {b10_hours:,.0f}h (10% Failure Life)"}]
chart.add(
    f"B10 = {b10_hours:,.0f}h",
    b10_marker,
    stroke=False,
    dots_size=26,
    print_values=True,
    formatter=lambda x: f"B10 = {b10_hours:,.0f}h",
)
# Save
chart.render_to_png(f"plot-{THEME}.png")
chart.render_to_file(f"plot-{THEME}.html")
