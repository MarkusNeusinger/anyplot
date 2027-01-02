"""anyplot.ai
probability-weibull: Weibull Probability Plot for Reliability Analysis
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image
from scipy import stats


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
TIME = "Time to Failure (hours)"  # role: time_to_failure
CENSORED = "Is censored"  # role: is_censored

# Data: replace this block with your own table, for example df = pd.read_csv("blades.csv")
# Turbine blade fatigue-life (hours): 25 failures and 5 right-censored suspensions
np.random.seed(42)
failure_times = stats.weibull_min.rvs(2.5, scale=5000, size=25)
censored_times = np.random.uniform(1000, 4500, size=5)
df = pd.DataFrame(
    {TIME: np.concatenate([failure_times, censored_times]), CENSORED: [False] * 25 + [True] * 5}
).sort_values(TIME, ignore_index=True)

# Plot: reads only df and the constants above
FAILURE, SUSPENDED = "Failure", "Censored"

# Median rank plotting positions (Bernard) on Johnson adjusted ranks, which account for suspensions
n_total = len(df)
is_censored = df[CENSORED].to_numpy()
adjusted_rank = np.zeros(n_total)
previous_rank = 0.0
for i in range(n_total):
    if not is_censored[i]:
        previous_rank += (n_total + 1 - previous_rank) / (1 + n_total - i)
    adjusted_rank[i] = previous_rank  # a suspension plots at the rank of the failure before it
median_rank = np.clip((adjusted_rank - 0.3) / (n_total + 0.4), 1e-3, None)

# Weibull y-axis transform: ln(-ln(1 - F))
weibull_y = np.log(-np.log(1 - median_rank))
all_times = df[TIME].to_numpy()
failure_mask = ~df[CENSORED].to_numpy()

slope, intercept, _, _, _ = stats.linregress(np.log(all_times[failure_mask]), weibull_y[failure_mask])
beta_est = slope
eta_est = np.exp(-intercept / slope)

plot_df = pd.DataFrame(
    {
        "time": all_times,
        "weibull_y": weibull_y,
        "status": np.where(failure_mask, FAILURE, SUSPENDED),
        "probability": [f"{p * 100:.1f} %" for p in median_rank],
    }
)

# X-axis domain
x_min = all_times.min() * 0.7
x_max = all_times.max() * 1.3

# Fitted line data
fit_time = np.exp(np.linspace(np.log(x_min), np.log(x_max), 200))
df_fit = pd.DataFrame({"time": fit_time, "weibull_y": slope * np.log(fit_time) + intercept})

# Reference line at 63.2% (characteristic life)
ref_y = np.log(-np.log(1 - 0.632))

# Y-axis range
data_y_min = weibull_y[failure_mask].min()
data_y_max = weibull_y[failure_mask].max()
y_padding = (data_y_max - data_y_min) * 0.2
y_min = data_y_min - y_padding
y_max = data_y_max + y_padding

# Weibull probability labels for y-axis
prob_levels = np.array([0.01, 0.05, 0.10, 0.20, 0.50, 0.632, 0.90, 0.95, 0.99])
weibull_ticks = np.log(-np.log(1 - prob_levels))
prob_labels = ["1%", "5%", "10%", "20%", "50%", "63.2%", "90%", "95%", "99%"]
mask_ticks = (weibull_ticks >= y_min) & (weibull_ticks <= y_max)
visible_ticks = weibull_ticks[mask_ticks]
visible_labels = [prob_labels[i] for i in range(len(prob_labels)) if mask_ticks[i]]

label_cases = " : ".join(
    f"abs(datum.value - {val:.4f}) < 0.01 ? '{lbl}'" for val, lbl in zip(visible_ticks, visible_labels, strict=True)
)
y_label_expr = f"{label_cases} : ''"

# Shared axis encodings
x_enc = alt.X(
    "time:Q", scale=alt.Scale(type="log", domain=[x_min, x_max], nice=False), title=TIME, axis=alt.Axis(format="~s")
)
y_enc = alt.Y(
    "weibull_y:Q",
    scale=alt.Scale(domain=[y_min, y_max]),
    title="Cumulative Failure Probability",
    axis=alt.Axis(values=visible_ticks.tolist(), labelExpr=y_label_expr),
)
tooltip_enc = [
    alt.Tooltip("time:Q", title="Time (hrs)", format=",.0f"),
    alt.Tooltip("status:N", title="Status"),
    alt.Tooltip("probability:N", title="Cumulative failure probability"),
]

# Failure points (filled circles)
failures_chart = (
    alt.Chart(plot_df[plot_df["status"] == FAILURE])
    .mark_point(size=110, filled=True, color=IMPRINT_PALETTE[0], strokeWidth=1.5, stroke=PAGE_BG)
    .encode(x=x_enc, y=y_enc, tooltip=tooltip_enc)
)

# Censored points (open triangles)
censored_chart = (
    alt.Chart(plot_df[plot_df["status"] == SUSPENDED])
    .mark_point(size=80, filled=False, shape="triangle-up", color=IMPRINT_PALETTE[1], strokeWidth=2.0)
    .encode(x=x_enc, y=y_enc, tooltip=tooltip_enc)
)

# Legend layer — invisible markers that expose color+shape in the legend
legend_points = (
    alt.Chart(plot_df)
    .mark_point(size=80, strokeWidth=2)
    .encode(
        x=alt.X("time:Q"),
        y=alt.Y("weibull_y:Q"),
        color=alt.Color(
            "status:N",
            scale=alt.Scale(domain=[FAILURE, SUSPENDED], range=IMPRINT_PALETTE[:2]),
            legend=alt.Legend(title="Observation Type", symbolSize=80, labelFontSize=10, titleFontSize=10),
        ),
        shape=alt.Shape(
            "status:N", scale=alt.Scale(domain=[FAILURE, SUSPENDED], range=["circle", "triangle-up"]), legend=None
        ),
        opacity=alt.value(0),
    )
)

# Fitted Weibull line
fit_line = (
    alt.Chart(df_fit)
    .mark_line(strokeWidth=2.5, color=INK_SOFT, strokeDash=[8, 4])
    .encode(x=alt.X("time:Q", scale=alt.Scale(type="log")), y=alt.Y("weibull_y:Q"))
)

# Reference line at 63.2% characteristic life
df_ref = pd.DataFrame({"weibull_y": [ref_y, ref_y], "time": [x_min, x_max]})
ref_line = (
    alt.Chart(df_ref)
    .mark_line(strokeWidth=1.5, color=INK_MUTED, strokeDash=[4, 4])
    .encode(x=alt.X("time:Q", scale=alt.Scale(type="log")), y=alt.Y("weibull_y:Q"))
)

# Parameter annotation (beta and eta in lower-right)
df_annotation = pd.DataFrame(
    {
        "time": [all_times.max() * 0.85],
        "weibull_y": [y_min + (y_max - y_min) * 0.10],
        "text": [f"β = {beta_est:.2f}   η = {eta_est:.0f} hrs"],
    }
)
param_text = (
    alt.Chart(df_annotation)
    .mark_text(fontSize=12, align="right", fontWeight="bold", color=INK)
    .encode(x=alt.X("time:Q", scale=alt.Scale(type="log")), y=alt.Y("weibull_y:Q"), text="text:N")
)

# 63.2% label
df_ref_label = pd.DataFrame(
    {"time": [x_max * 0.97], "weibull_y": [ref_y - 0.14], "text": ["63.2% Characteristic Life"]}
)
ref_label = (
    alt.Chart(df_ref_label)
    .mark_text(fontSize=10, align="right", color=INK_MUTED, fontStyle="italic")
    .encode(x=alt.X("time:Q", scale=alt.Scale(type="log")), y=alt.Y("weibull_y:Q"), text="text:N")
)

# Interactive hover highlight on failure points
highlight = alt.selection_point(name="hover", on="pointerover", fields=["status"], empty=False)
failures_interactive = failures_chart.add_params(highlight).encode(
    size=alt.condition(highlight, alt.value(170), alt.value(110))
)

# Title: 50 chars — under 67 baseline, no fontsize scaling needed
title_str = "probability-weibull · python · altair · anyplot.ai"

# Combine all layers
chart = (
    (ref_line + fit_line + failures_interactive + censored_chart + legend_points + param_text + ref_label)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            title_str,
            fontSize=16,
            fontWeight="bold",
            color=INK,
            subtitle="Turbine Blade Fatigue-Life Analysis  —  Weibull Distribution Fit",
            subtitleFontSize=12,
            subtitleColor=INK_SOFT,
            subtitlePadding=6,
            anchor="start",
            offset=12,
        ),
    )
    .configure_view(strokeWidth=0, fill=PAGE_BG)
    .configure_axisX(
        labelFontSize=10,
        titleFontSize=12,
        gridOpacity=0.08,
        gridDash=[2, 4],
        gridColor=INK,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        titlePadding=10,
    )
    .configure_axisY(
        labelFontSize=10,
        titleFontSize=12,
        gridOpacity=0.15,
        gridDash=[3, 3],
        gridColor=INK,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        titlePadding=10,
    )
    .configure_legend(
        orient="top-left",
        padding=12,
        cornerRadius=6,
        strokeColor=INK_SOFT,
        fillColor=ELEVATED_BG,
        labelFontSize=10,
        titleFontSize=10,
        labelColor=INK_SOFT,
        titleColor=INK,
    )
)

# Save PNG: autosize "fit" makes the whole chart 800×450, so scale_factor=4.0 gives 3200×1800
chart.save(f"plot-{THEME}.png", scale_factor=4.0)

# Safety net: pad or scale to the exact canvas with PAGE_BG; never crop (AR-09)
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
