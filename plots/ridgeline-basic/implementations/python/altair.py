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
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Constants
PEAK_HEIGHT = 2.4  # tallest ridge height in baseline spacings, so ridges reach into the rows above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})

# Columns: set these to your table's column names
PLANT = "Garden plant"  # role: group
FIRST_FLOWER = "First flower (day of the year)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("garden_records.csv")
np.random.seed(42)
plants = ["Snowdrop", "Crocus", "Daffodil", "Tulip", "Lilac", "Peony", "Rose", "Lavender", "Sunflower", "Dahlia"]
median_days = [40, 60, 83, 108, 127, 145, 158, 173, 202, 215]
spreads = np.linspace(15, 7, len(plants))
records = [140, 210, 110, 260, 180, 230, 120, 200, 160, 250]
df = pd.DataFrame(
    {
        PLANT: np.repeat(plants, records),
        FIRST_FLOWER: np.concatenate(
            [np.random.normal(m, s, n) for m, s, n in zip(median_days, spreads, records, strict=True)]
        ),
    }
)

# Plot: reads only df and the constants above
plant_col, day_col = PLANT.translate(ESCAPE), FIRST_FLOWER.translate(ESCAPE)

# One row per ridge: ranked by median, with the span of its own records
ridges = (
    df.groupby(PLANT, sort=False)[FIRST_FLOWER]
    .agg(median="median", lo="min", hi="max")
    .sort_values("median")
    .reset_index()
)
ridges["base"] = range(len(ridges))
n_groups = len(ridges)
# Highest median first, so the tallest-to-latest ridges sit at the top and lower ridges are drawn in front
top_first = ridges[PLANT].tolist()[::-1]
table = df.set_index(PLANT).loc[top_first].reset_index()

# Ordered plants: steps along the imprint_seq marks ramp of the theme, in sRGB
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

# Shared value axis: the data range rounded outward to steps of 10
x_lo = float(np.floor(df[FIRST_FLOWER].min() / 10) * 10)
x_hi = float(np.ceil(df[FIRST_FLOWER].max() / 10) * 10)

# Plant names at their baselines through a label expression
label_pairs = ", ".join(f"{b}: {name!r}" for b, name in zip(ridges["base"], ridges[PLANT], strict=True))
label_expr = f"{{{label_pairs}}}[datum.value]"

# Ridgeline in one chart: each density is lifted onto its baseline, all share one density scale
chart = (
    alt.Chart(table)
    .transform_density(density=day_col, as_=["value", "density"], groupby=[plant_col], extent=[x_lo, x_hi])
    .transform_lookup(
        lookup=plant_col,
        from_=alt.LookupData(ridges, key=PLANT.translate(ESCAPE), fields=["base", "lo", "hi", "median"]),
    )
    .transform_filter("datum.value >= datum.lo && datum.value <= datum.hi")
    .transform_joinaggregate(peak="max(density)")
    .transform_calculate(top=f"datum.base + {PEAK_HEIGHT} * datum.density / datum.peak")
    .mark_area(fillOpacity=1, stroke=PAGE_BG, strokeWidth=1.5, strokeJoin="round", interpolate="monotone")
    .encode(
        x=alt.X(
            "value",
            type="quantitative",
            title=FIRST_FLOWER,
            axis=alt.Axis(labelFontSize=12, titleFontSize=14, grid=False),
            scale=alt.Scale(domain=[x_lo, x_hi], nice=False),
        ),
        y=alt.Y(
            "top",
            type="quantitative",
            title=None,
            stack=None,
            scale=alt.Scale(domain=[-0.3, n_groups - 1 + PEAK_HEIGHT], nice=False),
            axis=alt.Axis(
                values=list(range(n_groups)),
                labelExpr=label_expr,
                labelAlign="right",
                labelFontSize=13,
                labelPadding=8,
                domain=False,
                ticks=False,
                grid=False,
            ),
        ),
        y2="base",
        fill=alt.Fill(
            plant_col, type="nominal", scale=alt.Scale(domain=top_first, range=ridge_colors[::-1]), legend=None
        ),
        tooltip=[
            alt.Tooltip(plant_col, type="nominal", title=PLANT),
            alt.Tooltip("median", type="quantitative", title="Median day", format=".0f"),
        ],
    )
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            text="First Flowers in the Garden · ridgeline-basic · python · altair · anyplot.ai",
            fontSize=16,
            anchor="middle",
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        labelColor=INK_SOFT,
        titleColor=INK,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        labelFontSize=12,
        titleFontSize=14,
    )
    .configure_title(color=INK)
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
