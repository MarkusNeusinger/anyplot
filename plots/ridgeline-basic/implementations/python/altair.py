"""anyplot.ai
ridgeline-basic: Basic Ridgeline Plot
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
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
BANDWIDTH = 2  # Gaussian kernel width of the density estimate, in the unit of the value axis
ROW_HEIGHT = 29  # height of one ridge row in px; the tallest ridge is drawn OVERLAP times this high
OVERLAP = 1.8  # tallest ridge height as a multiple of the row step, so ridges reach into the row above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})

# Columns: set these to your table's column names
MONTH = "Month"  # role: group
TEMPERATURE = "Temperature (°C)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("temperatures.csv")
np.random.seed(42)
month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
base_temps = [2, 4, 8, 14, 18, 22, 25, 24, 20, 14, 8, 4]
temp_stds = [4, 5, 5, 4, 4, 3, 3, 3, 4, 5, 5, 4]
df = pd.DataFrame(
    {
        MONTH: np.repeat(month_names, 200),
        TEMPERATURE: np.concatenate([np.random.normal(m, s, 200) for m, s in zip(base_temps, temp_stds, strict=True)]),
    }
)

# Plot: reads only df and the constants above
groups = list(df[MONTH].unique())
n_groups = len(groups)

# Ordered months: twelve steps along the imprint_seq marks ramp of the theme, in sRGB
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
stop_pos = [p for p, _ in SEQ_MARKS]
stop_rgb = np.array([[int(c[i : i + 2], 16) for i in (1, 3, 5)] for _, c in SEQ_MARKS])
steps = np.linspace(0, 1, n_groups)
ridge_rgb = np.round([np.interp(steps, stop_pos, stop_rgb[:, k]) for k in range(3)]).astype(int).T
ridge_colors = [f"#{r:02x}{g:02x}{b:02x}" for r, g, b in ridge_rgb]

# Shared value axis: the data range rounded outward to steps of 5, with room on the right for the tails
x_lo = float(np.floor(df[TEMPERATURE].min() / 5) * 5)
x_hi = float(np.ceil(df[TEMPERATURE].max() / 5) * 5 + 5)

# Common density scale: the tallest Gaussian-kernel peak over the grid, with headroom
grid = np.linspace(x_lo, x_hi, 2000)
peak = max(
    np.exp(-0.5 * ((grid[:, None] - g[TEMPERATURE].to_numpy()[None, :]) / BANDWIDTH) ** 2).sum(axis=1).max()
    / (len(g) * BANDWIDTH * np.sqrt(2 * np.pi))
    for _, g in df.groupby(MONTH, sort=False)
)

# Ridgeline via row faceting; the y domain ends below the peak and the unclipped areas spill into the row above
chart = (
    alt.Chart(df)
    .transform_density(
        density=TEMPERATURE.translate(ESCAPE),
        as_=["value", "density"],
        groupby=[MONTH.translate(ESCAPE)],
        extent=[x_lo, x_hi],
        bandwidth=BANDWIDTH,
    )
    .mark_area(clip=False, fillOpacity=0.85, stroke=INK_SOFT, strokeWidth=1, interpolate="monotone")
    .encode(
        x=alt.X(
            "value",
            type="quantitative",
            title=TEMPERATURE,
            axis=alt.Axis(labelFontSize=10, titleFontSize=12, grid=False),
            scale=alt.Scale(domain=[x_lo, x_hi]),
        ),
        y=alt.Y("density", type="quantitative", title=None, axis=None, scale=alt.Scale(domain=[0, peak / OVERLAP])),
        fill=alt.Fill(
            MONTH.translate(ESCAPE), type="nominal", scale=alt.Scale(domain=groups, range=ridge_colors), legend=None
        ),
        row=alt.Row(
            MONTH.translate(ESCAPE),
            type="nominal",
            sort=groups,
            header=alt.Header(
                labelFontSize=12, labelAngle=0, labelAlign="right", labelPadding=8, title=None, labelColor=INK_SOFT
            ),
        ),
    )
    .properties(
        width=650,
        height=ROW_HEIGHT,
        bounds="flush",
        background=PAGE_BG,
        title=alt.Title(
            text="Monthly Temperature Distribution · ridgeline-basic · python · altair · anyplot.ai",
            fontSize=16,
            anchor="middle",
        ),
    )
    .configure_facet(spacing=0)
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        labelFontSize=10,
        titleFontSize=12,
        labelColor=INK_SOFT,
        titleColor=INK,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
    )
    .configure_title(color=INK)
    .configure_header(labelColor=INK_SOFT)
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)

# PAD-only to exact target canvas — see prompts/library/altair.md "Canvas"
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
