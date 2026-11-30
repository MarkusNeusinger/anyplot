"""anyplot.ai
line-load-duration: Load Duration Curve for Energy Systems
Library: altair 6.2.1 | Python 3.13.13
Quality: pending | Updated: 2026-06-10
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


# Theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: peak, intermediate and base load take positions 1-3
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
PEAK_CAP = 1100  # MW, generation capacity tier: load above it is peak load
INTER_CAP = 900  # MW, intermediate capacity tier
BASE_CAP = 550  # MW, load below it is always-on base load

# Columns: set these to your table's column names
HOUR = "Hours of Year (ranked)"  # role: hour
LOAD = "Power Demand (MW)"  # role: load_mw

# Data: replace this block with your own table, for example df = pd.read_csv("load.csv")
np.random.seed(42)
hours_in_year = 8760
t = np.arange(hours_in_year)
load_mw = (
    400
    + 350
    + 200 * np.sin(2 * np.pi * (t % 24 - 6) / 24)
    + 250 * np.cos(2 * np.pi * (t / 24 - 30) / 365)
    + np.where((t // 24) % 7 < 5, 80, 0)
    + np.random.normal(0, 50, hours_in_year)
)
load_mw = np.clip(load_mw, 380, 1250)
df = pd.DataFrame({HOUR: t, LOAD: np.sort(load_mw)[::-1]})

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
HF, LF = HOUR.translate(ESCAPE), LOAD.translate(ESCAPE)

hours = df[HOUR].to_numpy(dtype=float)
load = df[LOAD].to_numpy()
last_hour = hours.max()
peak_end = float((load > PEAK_CAP).sum())
inter_end = float((load > BASE_CAP).sum())
total_gwh = np.trapezoid(load) / 1000

# Downsample to ~875 points for Vega performance, keeping the last hour
step = max(1, len(df) // 876)
keep = np.unique(np.append(np.arange(0, len(df), step), len(df) - 1))
ds = df.iloc[keep]
hour_ds = ds[HOUR].to_numpy(dtype=float)
load_ds = ds[LOAD].to_numpy()


def region(lo, hi):
    """Curve points between two hour ranks, with the boundaries interpolated in."""
    inside = (hour_ds > lo) & (hour_ds < hi)
    xs = np.concatenate([[lo], hour_ds[inside], [hi]])
    return pd.DataFrame({HOUR: xs, LOAD: np.interp(xs, hour_ds, load_ds)})


y_scale = alt.Scale(domain=[0, load.max() * 1.12])
y_enc = alt.Y(LF, type="quantitative", title=LOAD, scale=y_scale)
x_enc = alt.X(HF, type="quantitative", title=HOUR, axis=alt.Axis(format=",d"))

areas = [
    alt.Chart(region(lo, hi)).mark_area(opacity=0.5, color=color).encode(x=x_enc, y=y_enc)
    for (lo, hi), color in zip(
        [(0.0, peak_end), (peak_end, inter_end), (inter_end, last_hour)], IMPRINT_PALETTE, strict=False
    )
]

line = (
    alt.Chart(ds)
    .mark_line(color=INK, strokeWidth=2.0)
    .encode(
        x=x_enc,
        y=y_enc,
        tooltip=[
            alt.Tooltip(HF, type="quantitative", title="Hour rank", format=",d"),
            alt.Tooltip(LF, type="quantitative", title=LOAD, format=",.0f"),
        ],
    )
)

# Horizontal dashed capacity tier lines, labelled at the right edge
tiers = pd.DataFrame(
    {
        LOAD: [PEAK_CAP, INTER_CAP, BASE_CAP],
        HOUR: last_hour,
        "label": [f"Peak cap. {PEAK_CAP:,} MW", f"Inter. cap. {INTER_CAP:,} MW", f"Base cap. {BASE_CAP:,} MW"],
    }
)
tier_rules = (
    alt.Chart(tiers)
    .mark_rule(strokeDash=[8, 4], strokeWidth=1.5, opacity=0.6, color=INK_SOFT)
    .encode(y=alt.Y(LF, type="quantitative", scale=y_scale))
)
tier_labels = (
    alt.Chart(tiers)
    .mark_text(align="right", dx=-4, dy=-9, fontSize=11, fontWeight="bold", color=INK_SOFT)
    .encode(x=alt.X(HF, type="quantitative"), y=alt.Y(LF, type="quantitative", scale=y_scale), text="label:N")
)

# Region names inside each fill, centred in their capacity band
labels = pd.DataFrame(
    {
        HOUR: [peak_end / 2, (peak_end + inter_end) / 2, (inter_end + last_hour) / 2, 0.6 * last_hour],
        LOAD: [(INTER_CAP + BASE_CAP) / 2, (INTER_CAP + BASE_CAP) / 2, load.min() / 2, 0.18 * load.max()],
        "label": ["Peak", "Intermediate", "Base Load", f"Total energy: {total_gwh:,.0f} GWh/yr"],
    }
)
region_labels = (
    alt.Chart(labels.iloc[:3])
    .mark_text(fontSize=11, fontWeight="bold", fontStyle="italic", color=INK)
    .encode(x=alt.X(HF, type="quantitative"), y=alt.Y(LF, type="quantitative", scale=y_scale), text="label:N")
)
energy_label = (
    alt.Chart(labels.iloc[3:])
    .mark_text(fontSize=12, color=INK_SOFT)
    .encode(x=alt.X(HF, type="quantitative"), y=alt.Y(LF, type="quantitative", scale=y_scale), text="label:N")
)

# Crosshair selection for the interactive HTML (invisible until hovered)
nearest = alt.selection_point(nearest=True, on="pointerover", fields=[HF], empty=False)
xhair_pt = (
    alt.Chart(ds)
    .mark_point(size=80, color=INK, filled=True)
    .encode(
        x=alt.X(HF, type="quantitative"),
        y=alt.Y(LF, type="quantitative"),
        opacity=alt.condition(nearest, alt.value(1), alt.value(0)),
    )
    .add_params(nearest)
)
xhair_rule = (
    alt.Chart(ds)
    .mark_rule(color=INK_SOFT, strokeDash=[4, 4], strokeWidth=1)
    .encode(x=alt.X(HF, type="quantitative"), opacity=alt.condition(nearest, alt.value(0.6), alt.value(0)))
)

# Style
chart = (
    alt.layer(*areas, line, tier_rules, tier_labels, region_labels, energy_label, xhair_pt, xhair_rule)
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
    .configure_axisX(grid=False)
    .configure_title(color=INK)
    .interactive()
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)

# Fit-to-canvas safety net (changes nothing on a chart that fits)
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
