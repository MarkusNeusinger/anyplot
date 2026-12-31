"""anyplot.ai
horizon-basic: Horizon Chart
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
BAND_NAMES = ["Low", "Medium", "High"]  # intensity steps, lowest magnitude first
POSITIVE_ANCHOR = IMPRINT_PALETTE[2]  # imprint_div blue pole
NEGATIVE_ANCHOR = IMPRINT_PALETTE[4]  # imprint_div red pole
# imprint_div midpoint on the light theme: the page. The dark theme lists its steps outright.
DIV_MIDPOINT = PAGE_BG
# Dark steps grow brighter with magnitude, starting near the page color
DARK_POSITIVE = ["#283446", "#364D74", POSITIVE_ANCHOR]
DARK_NEGATIVE = ["#4B211F", "#7D2928", NEGATIVE_ANCHOR]

# Columns: set these to your table's column names
DATE = "Time (15-min intervals)"  # role: date
VALUE = "Deviation from daily mean (% load)"  # role: value
SERIES = "Server"  # role: series

# Data: replace this block with your own table, for example df = pd.read_csv("metrics.csv")
np.random.seed(42)
n_points = 96
hours = pd.date_range("2024-01-15 00:00", periods=n_points, freq="15min")
servers = ["Web Server 1", "Web Server 2", "Database", "Cache", "API Gateway", "Worker"]

frames = []
for server in servers:
    t = np.linspace(0, 2 * np.pi, n_points)
    if server == "Database":
        base = 40 + 30 * np.sin(t - np.pi / 2) + np.random.randn(n_points) * 8
    elif server == "Cache":
        base = 25 + np.random.randn(n_points) * 5
        base[40:45] += 40
    elif server == "Worker":
        base = 20 + 50 * (np.sin(t * 3) > 0.7) + np.random.randn(n_points) * 6
    else:
        base = 30 + 25 * np.sin(t - np.pi / 3) + np.random.randn(n_points) * 10
    frames.append(pd.DataFrame({DATE: hours, VALUE: base - base.mean(), SERIES: server}))
df = pd.concat(frames, ignore_index=True)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
BAND = "Band"
FILL = "Band fill"
LABEL = "Intensity step"


def _lerp_hex(c1, c2, t):
    """Linear-interpolate two hex colors: builds the imprint_div steps."""
    ch1 = [int(c1[i : i + 2], 16) for i in (1, 3, 5)]
    ch2 = [int(c2[i : i + 2], 16) for i in (1, 3, 5)]
    mixed = [round(a + (b - a) * t) for a, b in zip(ch1, ch2, strict=True)]
    return f"#{mixed[0]:02X}{mixed[1]:02X}{mixed[2]:02X}"


# One band height for every row, so a color stands for the same magnitude in all series.
n_bands = len(BAND_NAMES)
band_height = df[VALUE].abs().max() / n_bands

# Fold each polarity into its bands. A polarity series is 0 wherever the value has the
# other sign, so its area never bridges across the opposite stretch.
band_frames = []
for polarity, sign in (("Positive", 1), ("Negative", -1)):
    for band, level in enumerate(BAND_NAMES):
        fill = ((df[VALUE] * sign - band * band_height).clip(lower=0, upper=band_height) / band_height).where(
            df[VALUE].notna()
        )
        part = df.copy()
        part[BAND] = band
        part[FILL] = fill
        part[LABEL] = f"{polarity} {level}"
        band_frames.append(part)
band_df = pd.concat(band_frames, ignore_index=True)

steps = [(i + 1) / n_bands for i in range(n_bands)]
color_scale = alt.Scale(
    domain=[f"Positive {level}" for level in BAND_NAMES] + [f"Negative {level}" for level in BAND_NAMES],
    range=DARK_POSITIVE + DARK_NEGATIVE
    if THEME == "dark"
    else [_lerp_hex(DIV_MIDPOINT, POSITIVE_ANCHOR, s) for s in steps]
    + [_lerp_hex(DIV_MIDPOINT, NEGATIVE_ANCHOR, s) for s in steps],
)

# Canvas: facet cells size each row; the whole chart is padded to 3200x1800 below.
VIEW_W = 590
ROW_H = 59

chart = (
    alt.Chart(band_df)
    .mark_area(clip=True)
    .encode(
        x=alt.X(
            DATE.translate(ESCAPE),
            type="temporal",
            title=DATE,
            axis=alt.Axis(format="%H:%M", labelFontSize=10, titleFontSize=12),
        ),
        y=alt.Y(FILL, type="quantitative", title=None, axis=None, stack=None, scale=alt.Scale(domain=[0, 1])),
        color=alt.Color(
            LABEL,
            type="nominal",
            scale=color_scale,
            legend=alt.Legend(
                title="Intensity",
                orient="right",
                titleFontSize=10,
                labelFontSize=10,
                symbolSize=100,
                padding=8,
                fillColor=ELEVATED_BG,
                strokeColor=INK_SOFT,
                labelColor=INK_SOFT,
                titleColor=INK,
            ),
        ),
        tooltip=[
            alt.Tooltip(DATE.translate(ESCAPE), type="temporal", title=DATE, format="%b %d, %Y, %H:%M"),
            alt.Tooltip(SERIES.translate(ESCAPE), type="nominal", title=SERIES),
            alt.Tooltip(VALUE.translate(ESCAPE), type="quantitative", title=VALUE, format=".1f"),
        ],
        order=alt.Order(BAND, type="ordinal"),
    )
    .properties(width=VIEW_W, height=ROW_H)
    .facet(
        row=alt.Row(
            SERIES.translate(ESCAPE),
            type="nominal",
            title=None,
            sort=None,
            header=alt.Header(labelFontSize=10, labelAngle=0, labelAlign="left", labelPadding=8, labelColor=INK),
        )
    )
    .properties(
        title=alt.Title("horizon-basic · python · altair · anyplot.ai", fontSize=16, anchor="start", offset=12),
        background=PAGE_BG,
    )
    .configure_facet(spacing=4)
    .configure_view(strokeWidth=0, fill=PAGE_BG)
    .configure_axis(
        domainColor=INK_SOFT, tickColor=INK_SOFT, gridColor=INK, gridOpacity=0.10, labelColor=INK_SOFT, titleColor=INK
    )
    .configure_title(color=INK)
)

chart.save(f"plot-{THEME}.png", scale_factor=4.0)

# PAD-only to the canonical landscape target, never crop (would clip text).
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
_w, _h = _img.size
if (_w, _h) != (TW, TH):
    # Scale an overshoot (more rows than the sample) down as a whole, then centre on the canvas.
    _scale = min(1.0, TW / _w, TH / _h)
    _img = _img.resize((round(_w * _scale), round(_h * _scale)), Image.LANCZOS)
    _w, _h = _img.size
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _w) // 2, (TH - _h) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
