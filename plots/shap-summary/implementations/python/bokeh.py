""" anyplot.ai
shap-summary: SHAP Summary Plot
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 85/100 | Updated: 2027-01-01
"""

import os
import time
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.models import ColorBar, ColumnDataSource, FixedTicker, HoverTool, LinearColorMapper, Range1d, Span
from bokeh.plotting import figure, output_file, save
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: imprint_div for marks, low = blue to high = red, grey midpoint that stays visible on the page
DIV_MARKS = [(0.0, "#4467A3"), (0.5, "#6B6A63" if THEME == "light" else "#686762"), (1.0, "#AE3030")]


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


IMPRINT_DIV256 = [ramp_color(DIV_MARKS, k / 255) for k in range(256)]

# Columns: set these to your table's column names
FEATURE = "Feature"  # role: feature_names
SHAP = "SHAP value (impact on predicted price, thousand USD)"  # role: shap_values
FEATURE_VALUE = "Feature value"  # role: feature_values

# Data: replace this block with your own table, for example df = pd.read_csv("shap.csv")
rng = np.random.default_rng(42)
n_samples = 150
age = rng.uniform(1, 90, n_samples)
raw = {
    "Square Footage": np.clip(rng.normal(2200, 700, n_samples), 600, None).round(-1),
    "Age (years)": age.round(),
    "Bedrooms": np.clip(rng.normal(3.3, 1.0, n_samples).round(), 1, 6),
    "Bathrooms": np.clip((rng.normal(2.0, 0.7, n_samples) * 2).round() / 2, 1, 4),
    "Distance to Center": np.clip(rng.normal(10, 4, n_samples), 0.5, 22).round(1),
    "Lot Size": np.clip(rng.normal(7500, 2500, n_samples), 1500, None).round(-2),
    "Condition Score": np.clip(rng.normal(6.5, 1.8, n_samples).round(), 1, 10),
    "Parking Spaces": np.clip(rng.normal(1.8, 0.9, n_samples).round(), 0, 4),
    "Garage Size": np.clip(rng.normal(420, 170, n_samples), 0, None).round(-1),
    "Year Built": 2025 - age.round(),
}
# Effect on the predicted price per standard deviation of the feature value (thousand USD);
# Age acts U-shaped (new and old houses both raise the price), Distance to Center lowers it
effect = {
    "Square Footage": 42,
    "Age (years)": 20,
    "Bedrooms": 9,
    "Bathrooms": 13,
    "Distance to Center": -19,
    "Lot Size": 15,
    "Condition Score": 13,
    "Parking Spaces": 6,
    "Garage Size": 7,
    "Year Built": 5,
}
rows = []
for name, values in raw.items():
    z = (values - values.mean()) / values.std()
    signal = (z**2 - 1) if name == "Age (years)" else z
    shap_values = effect[name] * signal + rng.normal(0, 0.18 * abs(effect[name]), n_samples)
    rows.append(pd.DataFrame({FEATURE: name, SHAP: shap_values, FEATURE_VALUE: values}))
df = pd.concat(rows, ignore_index=True)

# Plot: reads only df and the constants above
importance = df.groupby(FEATURE, sort=False)[SHAP].apply(lambda s: s.abs().mean()).sort_values(ascending=False)
ranked = list(importance.index)
n_rows = len(ranked)
row_of = {name: n_rows - 1 - i for i, name in enumerate(ranked)}  # most important on top

# Vertical jitter inside each row is layout only
by_feature = df.groupby(FEATURE, sort=False)[FEATURE_VALUE]
df["relative"] = (df[FEATURE_VALUE] - by_feature.transform("min")) / (
    by_feature.transform("max") - by_feature.transform("min")
)
df["row"] = df[FEATURE].map(row_of) + np.random.default_rng(7).uniform(-0.3, 0.3, len(df))
source = ColumnDataSource(df.rename(columns={SHAP: "shap", FEATURE_VALUE: "fvalue"}))

mapper = LinearColorMapper(palette=IMPRINT_DIV256, low=0, high=1)
span = df[SHAP].abs().max() * 1.08

p = figure(
    width=3200,
    height=1800,
    title="shap-summary · python · bokeh · anyplot.ai",
    x_axis_label=SHAP,
    y_axis_label=FEATURE,
    x_range=Range1d(-span, span),
    y_range=Range1d(-0.7, n_rows - 0.3),
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=60,
)

cloud = p.scatter(
    x="shap",
    y="row",
    source=source,
    size=15,
    fill_color={"field": "relative", "transform": mapper},
    fill_alpha=0.85,
    line_color=INK_SOFT,
    line_alpha=0.55,
    line_width=1.2,
)
p.add_layout(
    Span(
        location=0,
        dimension="height",
        line_color=INK,
        line_width=3,
        line_alpha=0.6,
        line_dash="dashed",
        level="underlay",
    )
)
p.add_tools(
    HoverTool(
        renderers=[cloud],
        tooltips=[
            (FEATURE, f"@{{{FEATURE}}}"),
            ("SHAP value (thousand USD)", "@shap{0.0}"),
            (FEATURE_VALUE, "@fvalue{0,0.[0]}"),
        ],
    )
)

color_bar = ColorBar(
    color_mapper=mapper,
    ticker=FixedTicker(ticks=[0, 1]),
    major_label_overrides={0: "Low", 1: "High"},
    title=FEATURE_VALUE,
    title_text_font_size="30pt",
    title_text_color=INK,
    major_label_text_font_size="28pt",
    major_label_text_color=INK_SOFT,
    major_tick_line_color=None,
    bar_line_color=INK_SOFT,
    background_fill_color=PAGE_BG,
    border_line_color=None,
    width=60,
    height=700,
    padding=20,
)
p.add_layout(color_bar, "right")

# Style
p.yaxis.ticker = FixedTicker(ticks=list(row_of.values()))
p.yaxis.major_label_overrides = {row_of[name]: name for name in ranked}

p.title.text_font_size = "50pt"
p.title.text_color = INK
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT

p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = INK_SOFT
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.xaxis.minor_tick_line_color = None

p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.10
p.ygrid.grid_line_alpha = 0.10

output_file(f"plot-{THEME}.html")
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
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
