""" anyplot.ai
spectrum-basic: Frequency Spectrum Plot
Library: altair 6.3.0 | Python 3.14.11
Quality: 86/100 | Updated: 2026-12-26
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image
from scipy.signal import find_peaks


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint palette position 1 — a single spectrum uses it alone

# Columns: set these to your table's column names
FREQUENCY = "Frequency (Hz)"  # role: frequency
DENSITY = "Spectral wave density (m²/Hz)"  # role: amplitude

# Data: replace this block with your own table, for example df = pd.read_csv("spectrum.csv")
# Invented wave spectrum of an ocean buoy: a narrow swell hump and a broad wind-sea hump
rng = np.random.default_rng(42)
frequencies = np.linspace(0, 0.5, 500)
swell = 12.0 * np.exp(-0.5 * ((frequencies - 0.08) / 0.011) ** 2)
wind_sea = 3.0 * np.exp(-0.5 * ((frequencies - 0.17) / 0.034) ** 2)
density = (swell + wind_sea) * rng.normal(1.0, 0.004, frequencies.size) + 0.02
df = pd.DataFrame({FREQUENCY: frequencies, DENSITY: density})

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
title = "Swell and Wind Sea at a Buoy · spectrum-basic · python · altair · anyplot.ai"
title_fontsize = round(16 * (67 / len(title) if len(title) > 67 else 1.0))

# The dominant humps, each labelled with its own frequency
peak_rows = find_peaks(df[DENSITY].to_numpy(), prominence=df[DENSITY].max() * 0.1)[0]
peaks = df.iloc[peak_rows].copy()
peaks["label"] = [f"{freq:.2f} Hz" for freq in peaks[FREQUENCY]]

x_enc = alt.X(
    FREQUENCY.translate(ESCAPE),
    type="quantitative",
    title=FREQUENCY,
    scale=alt.Scale(domain=[df[FREQUENCY].min(), df[FREQUENCY].max()], nice=False),
    axis=alt.Axis(format=".1f", tickCount=5),
)
y_enc = alt.Y(
    DENSITY.translate(ESCAPE),
    type="quantitative",
    title=DENSITY,
    scale=alt.Scale(domain=[0, df[DENSITY].max() * 1.15], nice=False),
)

area = (
    alt.Chart(df)
    .mark_area(color=BRAND, opacity=0.3, line={"color": BRAND, "strokeWidth": 2})
    .encode(
        x=x_enc,
        y=y_enc,
        tooltip=[
            alt.Tooltip(FREQUENCY.translate(ESCAPE), type="quantitative", title=FREQUENCY, format=".3f"),
            alt.Tooltip(DENSITY.translate(ESCAPE), type="quantitative", title=DENSITY, format=".1f"),
        ],
    )
)
labels = (
    alt.Chart(peaks)
    .mark_text(baseline="bottom", dy=-8, fontSize=12, color=INK)
    .encode(x=x_enc, y=y_enc, text=alt.Text("label", type="nominal"))
)

chart = (
    alt.layer(area, labels)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(title, fontSize=title_fontsize, anchor="middle", fontWeight="normal"),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        labelFontSize=10,
        titleFontSize=12,
        titleFontWeight="normal",
        domainColor=INK_SOFT,
        ticks=False,
        labelPadding=6,
        titlePadding=10,
        labelColor=INK_SOFT,
        titleColor=INK,
    )
    .configure_axisX(grid=False)
    .configure_axisY(grid=True, gridColor=INK, gridOpacity=0.12)
    .configure_title(color=INK)
)

# Save: PNG padded to exactly 3200 x 1800, plus the interactive HTML
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
_w, _h = _img.size
if _w > TW or _h > TH:
    raise SystemExit(
        f"altair vl-convert produced {_w}×{_h}, exceeds target {TW}×{TH}. "
        f"Shrink chart .properties(width=, height=) values and re-render."
    )
if _w < TW or _h < TH:
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _w) // 2, (TH - _h) // 2))
    _canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
