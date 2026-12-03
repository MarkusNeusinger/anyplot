"""anyplot.ai
horizon-basic: Horizon Chart
Library: altair 6.2.2 | Python 3.13.15
Quality: pending | Updated: 2026-08-18
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (diverging anchors: position 3 blue for positive, position 5 red for negative)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
POSITIVE_ANCHOR = IMPRINT_PALETTE[2]
NEGATIVE_ANCHOR = IMPRINT_PALETTE[4]

# Constants
N_BANDS = 3  # intensity steps per polarity
INTENSITY_LABELS = ["Low", "Medium", "High"]
FADE_START = "#D9D7CE"  # fixed neutral the light steps fade from, so every swatch is identical in both themes


def lerp_hex(c1, c2, t):
    """Linear-interpolate two hex colors."""
    r1, g1, b1 = (int(c1[i : i + 2], 16) for i in (1, 3, 5))
    r2, g2, b2 = (int(c2[i : i + 2], 16) for i in (1, 3, 5))
    return f"#{round(r1 + (r2 - r1) * t):02X}{round(g1 + (g2 - g1) * t):02X}{round(b1 + (b2 - b1) * t):02X}"


# Columns: set these to your table's column names
DATE = "Time (15-min intervals)"  # role: date
VALUE = "Deviation from daily mean (% load)"  # role: value
SERIES = "Server"  # role: series

# Data: replace this block with your own table, for example df = pd.read_csv("metrics.csv")
np.random.seed(42)
n_points = 96
hours = pd.date_range("2024-01-15 00:00", periods=n_points, freq="15min")
t = np.linspace(0, 2 * np.pi, n_points)
servers = ["Web Server 1", "Web Server 2", "Database", "Cache", "API Gateway", "Worker"]
frames = []
for server in servers:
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
# Fold each series' magnitude into N_BANDS mirrored bands. The band height is per
# series so quiet rows still span the full Low/Medium/High range.
polarity = np.where(df[VALUE] >= 0, "Positive", "Negative")
magnitude = df[VALUE].abs()
band_height = magnitude.groupby(df[SERIES]).transform("max") / N_BANDS
pieces = []
for band in range(N_BANDS):
    fill = ((magnitude - band * band_height).clip(lower=0).clip(upper=band_height) / band_height).fillna(0.0)
    pieces.append(
        pd.DataFrame(
            {
                DATE: df[DATE],
                SERIES: df[SERIES],
                "band": band,
                "fill": fill,
                "label": [f"{p} {INTENSITY_LABELS[band]}" for p in polarity],
            }
        )
    )
band_df = pd.concat(pieces, ignore_index=True)

steps = [(i + 1) / N_BANDS for i in range(N_BANDS)]
color_scale = alt.Scale(
    domain=[f"{p} {lab}" for p in ("Positive", "Negative") for lab in INTENSITY_LABELS],
    range=[lerp_hex(FADE_START, POSITIVE_ANCHOR, s) for s in steps]
    + [lerp_hex(FADE_START, NEGATIVE_ANCHOR, s) for s in steps],
)

# Canvas: landscape inner view sized so vl-convert's title/legend/facet-header
# padding still lands the saved PNG within 3200x1800 at scale_factor=4.0.
VIEW_W = 600
ROW_H = 44

ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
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
        y=alt.Y("fill", type="quantitative", title=None, axis=None, stack=None, scale=alt.Scale(domain=[0, 1])),
        color=alt.Color(
            "label",
            type="nominal",
            scale=color_scale,
            legend=alt.Legend(
                title="Intensity",
                orient="right",
                titleFontSize=10,
                labelFontSize=10,
                symbolSize=100,
                fillColor=ELEVATED_BG,
                strokeColor=INK_SOFT,
                labelColor=INK_SOFT,
                titleColor=INK,
            ),
        ),
        tooltip=[
            alt.Tooltip(DATE.translate(ESCAPE), type="temporal", title=DATE),
            alt.Tooltip(SERIES.translate(ESCAPE), type="nominal", title=SERIES),
        ],
        order=alt.Order("band", type="ordinal"),
    )
    .properties(width=VIEW_W, height=ROW_H)
    .facet(
        row=alt.Row(
            SERIES.translate(ESCAPE),
            type="nominal",
            title=None,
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

# PAD-only to the canonical landscape target — never crop (would clip text).
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
_w, _h = _img.size
if _w > TW or _h > TH:
    raise SystemExit(f"altair vl-convert produced {_w}x{_h}, exceeds target {TW}x{TH}. Shrink the view sizes.")
if _w < TW or _h < TH:
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _w) // 2, (TH - _h) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
