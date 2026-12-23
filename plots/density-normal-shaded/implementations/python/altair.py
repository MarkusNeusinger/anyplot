""" anyplot.ai
density-normal-shaded: Normal Distribution Curve with Shaded Probability Region
Library: altair 6.3.0 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-23
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image
from scipy.stats import norm


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"  # Imprint palette position 1 — the shaded tail

# Constants
CUTOFF = 45.0  # seeded start wave: finish faster than this to qualify (minutes)

# Columns: set these to your table's column names
FINISH_TIME = "10 km finish time (min)"  # role: x
DENSITY = "Probability density (per min)"  # role: density

# Data: replace this block with your own table, for example df = pd.read_csv("finish_times.csv")
mean_time, sd_time = 56.0, 8.0  # club runners' 10 km finish times
grid = np.union1d(np.linspace(mean_time - 4 * sd_time, mean_time + 4 * sd_time, 400), [CUTOFF])
df = pd.DataFrame({FINISH_TIME: grid, DENSITY: norm.pdf(grid, mean_time, sd_time)})

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
X_FIELD, Y_FIELD = FINISH_TIME.translate(ESCAPE), DENSITY.translate(ESCAPE)

curve = df.dropna().sort_values(FINISH_TIME)
# The log of a normal density is a parabola: its fit recovers the exact mean and SD for the CDF
times, dens = curve[FINISH_TIME].to_numpy(), curve[DENSITY].to_numpy()
quad, lin, _ = np.polyfit(times[dens > 0], np.log(dens[dens > 0]), 2)
mu, sigma = -lin / (2 * quad), np.sqrt(-1 / (2 * quad))
tail_share = norm.cdf(CUTOFF, mu, sigma)
peak = curve[DENSITY].max()

tail = curve[curve[FINISH_TIME] <= CUTOFF]
sd_steps = [mu + k * sigma for k in range(-4, 5)]
x_min, x_max = min(times.min(), sd_steps[0]), max(times.max(), sd_steps[-1])

x_axis = alt.X(
    X_FIELD,
    type="quantitative",
    title=f"{FINISH_TIME} — ticks at the mean ± 1 to 4 standard deviations",
    scale=alt.Scale(domain=[x_min, x_max], nice=False, zero=False),
    axis=alt.Axis(values=sd_steps, format=".0f", grid=False, ticks=True, tickSize=6),
)
y_axis = alt.Y(
    Y_FIELD,
    type="quantitative",
    title=DENSITY,
    scale=alt.Scale(domain=[0, peak * 1.12], nice=False, zero=True),
    axis=alt.Axis(format=".3f", tickCount=6),
)

body = (
    alt.Chart(curve)
    .mark_area(color=INK_MUTED, opacity=0.12)
    .encode(x=x_axis, y=y_axis, tooltip=[alt.Tooltip(X_FIELD, title=FINISH_TIME, format=".1f")])
)

shaded = alt.Chart(tail).mark_area(color=BRAND, opacity=0.85).encode(x=x_axis, y=y_axis)

line = (
    alt.Chart(curve)
    .mark_line(color=INK, strokeWidth=3.5)
    .encode(
        x=x_axis,
        y=y_axis,
        tooltip=[
            alt.Tooltip(X_FIELD, title=FINISH_TIME, format=".1f"),
            alt.Tooltip(Y_FIELD, title=DENSITY, format=".4f"),
        ],
    )
)

markers = pd.DataFrame(
    {
        FINISH_TIME: [CUTOFF, mu],
        "label": [f"Cut-off {CUTOFF:g} min", f"Mean {mu:.0f} min"],
        "base": [0.0, 0.0],
        "top": [peak * 1.06, peak * 1.06],
    }
)
rules = (
    alt.Chart(markers)
    .mark_rule(color=INK_SOFT, strokeWidth=1.6, strokeDash=[6, 4])
    .encode(x=alt.X(X_FIELD, type="quantitative"), y=alt.Y("base", type="quantitative"), y2=alt.Y2("top"))
)
rule_labels = (
    alt.Chart(markers)
    .mark_text(color=INK, fontSize=13, align="center", baseline="bottom", dy=-4)
    .encode(
        x=alt.X(X_FIELD, type="quantitative"),
        y=alt.Y("top", type="quantitative"),
        text=alt.Text("label", type="nominal"),
    )
)

annotation = pd.DataFrame(
    {
        FINISH_TIME: [x_min + 0.25 * sigma],
        DENSITY: [peak * 0.55],
        "label": [f"P(time < {CUTOFF:g} min) = {tail_share:.4f}\n{tail_share:.1%} qualify (lower tail)"],
    }
)
callout = (
    alt.Chart(annotation)
    .mark_text(color=INK, fontSize=15, align="left", baseline="bottom", lineBreak="\n", lineHeight=22)
    .encode(
        x=alt.X(X_FIELD, type="quantitative"),
        y=alt.Y(Y_FIELD, type="quantitative"),
        text=alt.Text("label", type="nominal"),
    )
)

title = "density-normal-shaded · python · altair · anyplot.ai"
chart = (
    alt.layer(body, shaded, line, rules, rule_labels, callout)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            title,
            fontSize=16,
            subtitle=f"Club 10 km finish times, normal with mean {mu:.0f} min and SD {sigma:.0f} min",
            subtitleFontSize=12,
            subtitleColor=INK_SOFT,
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.12,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=11,
        titleFontSize=13,
        titleFontWeight="normal",
    )
    .configure_axisY(domain=True, ticks=False)
    .configure_title(color=INK, anchor="start")
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
