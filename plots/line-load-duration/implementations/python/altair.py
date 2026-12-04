"""anyplot.ai
line-load-duration: Load Duration Curve for Energy Systems
Library: altair 6.2.1 | Python 3.13.13
Quality: pending | Updated: 2026-12-04
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens (Imprint palette — see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
REGIONS = ["Peak", "Intermediate", "Base Load"]  # left to right under the curve
PEAK_CAP = 1100  # MW: loads above this are served by peaking plants
INTER_CAP = 900  # MW: intermediate generation capacity tier
BASE_CAP = 550  # MW: loads below this are served by base-load plants

# Columns: set these to your table's column names
HOUR = "Hours of year (ranked)"  # role: hour
LOAD = "Power demand (MW)"  # role: load_mw
REGION = "Load region"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("load.csv")
np.random.seed(42)
hours = np.arange(8760)
raw_mw = (
    750
    + 200 * np.sin(2 * np.pi * (hours % 24 - 6) / 24)
    + 250 * np.cos(2 * np.pi * (hours / 24 - 30) / 365)
    + np.where((hours // 24) % 7 < 5, 80, 0)
    + np.random.normal(0, 50, hours.size)
)
# Soft saturation: the extremes taper smoothly between about 380 and 1250 MW
load_mw = 815 + 435 * np.tanh((raw_mw - 815) / 450)
df = pd.DataFrame({HOUR: hours, LOAD: np.sort(load_mw)[::-1]})

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
HOUR_F, LOAD_F, REGION_F = HOUR.translate(ESCAPE), LOAD.translate(ESCAPE), REGION.translate(ESCAPE)

hour_max = df[HOUR].max()
load_top = df[LOAD].max() * 1.12
total_gwh = np.trapezoid(df[LOAD]) / 1000

# Region boundaries: first rank where the curve drops below each tier
peak_end = int((df[LOAD] >= PEAK_CAP).sum())
inter_end = int((df[LOAD] >= BASE_CAP).sum())
ranks = df[HOUR].to_numpy(dtype=float)
df[REGION] = np.select([ranks < peak_end, ranks < inter_end], REGIONS[:2], default=REGIONS[2])
region_color = {name: IMPRINT_PALETTE[i] for i, name in enumerate(REGIONS)}

x_scale = alt.Scale(domain=[0, hour_max], nice=False)
y_scale = alt.Scale(domain=[0, load_top])

fills = (
    alt.Chart(df)
    .mark_area(opacity=0.5)
    .encode(
        x=alt.X(HOUR_F, type="quantitative", scale=x_scale),
        y=alt.Y(LOAD_F, type="quantitative", scale=y_scale, stack=None),
        color=alt.Color(
            REGION_F,
            type="nominal",
            legend=None,
            scale=alt.Scale(domain=REGIONS, range=[region_color[r] for r in REGIONS]),
        ),
    )
)
curve = (
    alt.Chart(df)
    .mark_line(color=INK, strokeWidth=2.5)
    .encode(
        x=alt.X(HOUR_F, type="quantitative", scale=x_scale, title=HOUR, axis=alt.Axis(format=",d")),
        y=alt.Y(LOAD_F, type="quantitative", scale=y_scale, title=LOAD),
        tooltip=[
            alt.Tooltip(HOUR_F, type="quantitative", title=HOUR, format=",d"),
            alt.Tooltip(LOAD_F, type="quantitative", title=LOAD, format=",.0f"),
        ],
    )
)

# Dashed capacity tiers, labelled above the line at the right edge
tiers = pd.DataFrame(
    {
        "tier_mw": [PEAK_CAP, INTER_CAP, BASE_CAP],
        "label": [
            f"Peak capacity {PEAK_CAP:,} MW",
            f"Intermediate capacity {INTER_CAP:,} MW",
            f"Base capacity {BASE_CAP:,} MW",
        ],
        "hour": hour_max,
    }
)
tier_rules = (
    alt.Chart(tiers)
    .mark_rule(strokeDash=[8, 4], strokeWidth=1.5, color=INK_SOFT)
    .encode(y=alt.Y("tier_mw:Q", scale=y_scale))
)
tier_label_style = {"align": "right", "fontSize": 12, "fontWeight": "bold", "color": INK_SOFT}
tier_labels = (
    alt.Chart(tiers.iloc[:-1])
    .mark_text(baseline="bottom", dx=-4, dy=-4, **tier_label_style)
    .encode(x=alt.X("hour:Q", scale=x_scale), y=alt.Y("tier_mw:Q", scale=y_scale), text="label:N")
)
# The lowest tier meets the curve at the right edge, so its label sits below the line, left of the base region
low_tier = tiers.iloc[-1:].assign(hour=inter_end * 0.97)
low_tier_label = (
    alt.Chart(low_tier)
    .mark_text(baseline="top", dy=6, **tier_label_style)
    .encode(x=alt.X("hour:Q", scale=x_scale), y=alt.Y("tier_mw:Q", scale=y_scale), text="label:N")
)

# Region names sit inside their own fill, below the curve, in page ink
bounds = [0, peak_end, inter_end, hour_max]
centers = (np.array(bounds[:-1]) + np.array(bounds[1:])) / 2
curve_at = np.interp(centers, df[HOUR], df[LOAD])
tier_mid = (INTER_CAP + BASE_CAP) / 2
text_y = [tier_mid, 0.55 * curve_at[1], 0.62 * curve_at[2]]
region_labels = pd.DataFrame({"hour": centers, "load": text_y, "name": REGIONS})
region_text = (
    alt.Chart(region_labels)
    .mark_text(fontSize=14, fontWeight="bold", color=INK)
    .encode(x=alt.X("hour:Q", scale=x_scale), y=alt.Y("load:Q", scale=y_scale), text="name:N")
)
energy = pd.DataFrame(
    {"hour": [centers[1]], "load": [0.2 * curve_at[1]], "text": [f"Total energy: {total_gwh:,.0f} GWh/yr"]}
)
energy_text = (
    alt.Chart(energy)
    .mark_text(fontSize=13, color=INK)
    .encode(x=alt.X("hour:Q", scale=x_scale), y=alt.Y("load:Q", scale=y_scale), text="text:N")
)

chart = (
    alt.layer(fills, curve, tier_rules, tier_labels, low_tier_label, region_text, energy_text)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title("line-load-duration · python · altair · anyplot.ai", fontSize=18),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.15,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=12,
        titleFontSize=14,
    )
    .configure_axisX(grid=False)
    .configure_title(color=INK)
    .interactive()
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
