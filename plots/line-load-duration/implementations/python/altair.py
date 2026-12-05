""" anyplot.ai
line-load-duration: Load Duration Curve for Energy Systems
Library: altair 6.3.0 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-05
"""

import os
import sys


# Remove the script's own directory from sys.path so that `import altair`
# finds the installed package, not this file (which shares the library name).
_this_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p) != _this_dir]

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# The year has 8,760 hours; the sorted curve is drawn from every one of them
alt.data_transformers.disable_max_rows()

# Constants
REGIONS = ["Peak", "Intermediate", "Base"]  # drawn in this order, left to right
TIER_SHARES = [0.88, 0.72, 0.44]  # capacity tiers as shares of the highest load: peak, intermediate, base

# Columns: set these to your table's column names
HOUR = "Hours of year (ranked)"  # role: hour
LOAD = "Power demand (MW)"  # role: load_mw
REGION = "Load region"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("load.csv")
np.random.seed(42)
n_hours = 8760
t = np.arange(n_hours)
raw_load = (
    750
    + 200 * np.sin(2 * np.pi * (t % 24 - 6) / 24)
    + 250 * np.cos(2 * np.pi * (t / 24 - 30) / 365)
    + np.where((t // 24) % 7 < 5, 80, 0)
    + np.random.normal(0, 50, n_hours)
)
# Scale to a 380 to 1,250 MW utility, then rank the hours from highest to lowest load
raw_load = 380 + (raw_load - raw_load.min()) / (raw_load.max() - raw_load.min()) * (1250 - 380)
df = pd.DataFrame({HOUR: t, LOAD: np.sort(raw_load)[::-1]})

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
hour_f, load_f, region_f = (c.translate(ESCAPE) for c in (HOUR, LOAD, REGION))

load_max = df[LOAD].max()
peak_cap, inter_cap, base_cap = (load_max * s for s in TIER_SHARES)
total_gwh = df[LOAD].sum() / 1000  # one sample per hour: MW x 1 h = MWh

# Region of each hour: peak above the peak tier, base below the base tier
df[REGION] = np.select([df[LOAD] >= peak_cap, df[LOAD] >= base_cap], [REGIONS[0], REGIONS[1]], default=REGIONS[2])

# Each region repeats the last point of its left neighbour so the fills meet without a gap
joins = df[df[REGION] != df[REGION].shift(1)].index[1:]
left_neighbours = df.shift(1).loc[joins]
left_neighbours[REGION] = df.loc[joins, REGION]
fills = pd.concat([df, left_neighbours]).sort_values(HOUR, kind="stable")

hour_max = df[HOUR].max()
y_scale = alt.Scale(domain=[0, load_max * 1.1])
x_scale = alt.Scale(domain=[0, hour_max], nice=False)

areas = (
    alt.Chart(fills)
    .mark_area(opacity=0.5)
    .encode(
        x=alt.X(hour_f, type="quantitative", title=HOUR, scale=x_scale, axis=alt.Axis(format=",d", grid=False)),
        y=alt.Y(load_f, type="quantitative", title=LOAD, scale=y_scale, stack=None),
        color=alt.Color(
            region_f,
            type="nominal",
            title=REGION,
            sort=None,
            scale=alt.Scale(domain=REGIONS, range=IMPRINT_PALETTE),
            legend=None,
        ),
    )
)

line = (
    alt.Chart(df)
    .mark_line(color=INK, strokeWidth=2.0)
    .encode(
        x=alt.X(hour_f, type="quantitative", title=HOUR, scale=x_scale),
        y=alt.Y(load_f, type="quantitative", title=LOAD, scale=y_scale),
        tooltip=[
            alt.Tooltip(hour_f, type="quantitative", title=HOUR, format=",d"),
            alt.Tooltip(load_f, type="quantitative", title=LOAD, format=",.0f"),
        ],
    )
)

# Horizontal dashed capacity tiers; the intermediate label sits under its line so the curve never crosses it
tiers = pd.DataFrame(
    {
        LOAD: [peak_cap, inter_cap, base_cap],
        HOUR: 0.12 * hour_max,
        "label_y": [peak_cap, inter_cap - 0.1 * load_max, base_cap],
        "label": [
            f"{name} capacity {cap:,.0f} MW" for name, cap in zip(REGIONS, (peak_cap, inter_cap, base_cap), strict=True)
        ],
    }
)
tier_rules = (
    alt.Chart(tiers)
    .mark_rule(strokeDash=[8, 4], strokeWidth=1.5, opacity=0.7, color=INK_SOFT)
    .encode(y=alt.Y(load_f, type="quantitative", scale=y_scale))
)
tier_labels = (
    alt.Chart(tiers)
    .mark_text(align="left", dx=0, dy=-8, fontSize=11, fontWeight="bold", color=INK_SOFT)
    .encode(
        x=alt.X(hour_f, type="quantitative", scale=x_scale),
        y=alt.Y("label_y", type="quantitative", scale=y_scale),
        text=alt.Text("label", type="nominal"),
    )
)

# Region labels sit in ink inside each fill, under the curve; the sliver of peak hours is labelled beside its spike
spans = df.groupby(REGION, sort=False)[HOUR].agg(["min", "max"])
centres = (spans["min"] + spans["max"]) / 2
labels = pd.DataFrame(
    {
        HOUR: [0.1 * hour_max if name == REGIONS[0] else centres[name] for name in spans.index],
        LOAD: [load_max * 0.99 if name == REGIONS[0] else base_cap * 0.5 for name in spans.index],
        "label": list(spans.index),
    }
)
region_labels = (
    alt.Chart(labels)
    .mark_text(fontSize=12, fontWeight="bold", color=INK)
    .encode(
        x=alt.X(hour_f, type="quantitative", scale=x_scale),
        y=alt.Y(load_f, type="quantitative", scale=y_scale),
        text=alt.Text("label", type="nominal"),
    )
)
energy = pd.DataFrame(
    {HOUR: [hour_max / 2], LOAD: [base_cap * 0.2], "label": [f"Total energy: {total_gwh:,.0f} GWh/yr"]}
)
energy_label = (
    alt.Chart(energy)
    .mark_text(fontSize=12, color=INK_SOFT)
    .encode(
        x=alt.X(hour_f, type="quantitative", scale=x_scale),
        y=alt.Y(load_f, type="quantitative", scale=y_scale),
        text=alt.Text("label", type="nominal"),
    )
)

# Crosshair following the pointer (visible in the interactive HTML only); hover targets are thinned by a step
# that comes from the row count, which keeps the nearest-point lookup fast
hover = df.iloc[:: max(1, len(df) // 500)]
nearest = alt.selection_point(nearest=True, on="pointerover", fields=[HOUR], empty=False)
crosshair_pt = (
    alt.Chart(hover)
    .mark_point(size=80, color=INK, filled=True)
    .encode(
        x=alt.X(hour_f, type="quantitative", scale=x_scale),
        y=alt.Y(load_f, type="quantitative", scale=y_scale),
        opacity=alt.condition(nearest, alt.value(1), alt.value(0)),
    )
    .add_params(nearest)
)
crosshair_rule = (
    alt.Chart(hover)
    .mark_rule(color=INK_SOFT, strokeDash=[4, 4], strokeWidth=1)
    .encode(
        x=alt.X(hour_f, type="quantitative", scale=x_scale),
        opacity=alt.condition(nearest, alt.value(0.6), alt.value(0)),
    )
)

chart = (
    alt.layer(areas, line, tier_rules, tier_labels, region_labels, energy_label, crosshair_pt, crosshair_rule)
    .properties(
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title("line-load-duration · python · altair · anyplot.ai", fontSize=16),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.15,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=12,
    )
    .configure_title(color=INK)
    .interactive()
)

chart.save(f"plot-{THEME}.png", scale_factor=4.0)

# Fit-to-canvas: only a chart that misses 3200 x 1800 lands here; never crop
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
