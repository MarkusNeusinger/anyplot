""" anyplot.ai
scatter-matrix: Scatter Plot Matrix
Library: altair 6.3.0 | Python 3.14.11
Quality: 83/100 | Updated: 2026-12-30
"""

import os
import sys


# Handle module shadowing by removing current directory from path
sys.path = [p for p in sys.path if os.path.abspath(p) != os.getcwd()]

import altair as alt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from PIL import Image  # noqa: E402


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
VARIABLES = ["Width (m)", "Depth (m)", "Flow Speed (m/s)", "Discharge (m³/s)"]  # role: variable_
GROUP = "Catchment"  # role: group

# Data: replace this block with your own table, for example df = pd.read_csv("river_sections.csv")
rng = np.random.default_rng(42)
n_per_group = 50
# width range (m), depth gain per metre of width, mean and spread of flow speed (m/s)
group_params = {
    "Fern Beck": ((4, 10), 0.075, (1.15, 0.14)),
    "Gravel Run": ((8, 15), 0.055, (0.8, 0.1)),
    "Reed River": ((14, 22), 0.092, (0.5, 0.09)),
}
rows = []
for group, ((w_lo, w_hi), depth_gain, (speed_mu, speed_sd)) in group_params.items():
    width = np.sort(rng.uniform(w_lo, w_hi, n_per_group))
    width[[0, -1]] = w_lo, w_hi
    depth = np.clip(0.3 + depth_gain * (width - 4) + rng.normal(0, 0.1, n_per_group), 0.3, 1.9)
    speed = np.clip(rng.normal(speed_mu, speed_sd, n_per_group), 0.3, 1.5)
    discharge = width * depth * speed * rng.normal(1, 0.05, n_per_group)
    for values in zip(width, depth, speed, discharge, strict=True):
        rows.append({**dict(zip(VARIABLES, values, strict=True)), GROUP: group})
df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
groups = list(dict.fromkeys(df[GROUP]))
color_scale = alt.Scale(domain=groups, range=IMPRINT_PALETTE)
color = alt.Color(GROUP.translate(ESCAPE), type="nominal", title=GROUP, scale=color_scale, sort=None)

# One shared domain per variable so cells in a column (and a row) line up
domains = {}
for var in VARIABLES:
    lo, hi = df[var].min(), df[var].max()
    pad = (hi - lo) * 0.05
    domains[var] = [float(lo - pad), float(hi + pad)]

# Round tick values: the smallest 1, 2 or 5 times a power of ten that leaves about four ticks per domain
ticks, formats = {}, {}
for var, (lo, hi) in domains.items():
    raw = (hi - lo) / 4.5
    magnitude = 10 ** np.floor(np.log10(raw))
    step = min(m * magnitude for m in (1, 2, 5, 10) if m * magnitude >= raw)
    ticks[var] = [round(float(v), 6) for v in np.arange(np.ceil(lo / step) * step, hi, step)]
    formats[var] = ".0f" if step >= 1 else ".1f"

# The diagonal counts values on a fixed range; the first row relabels that axis with its variable's own scale
BINS = 14
COUNT_MAX = float(
    np.ceil(1.3 * max(np.histogram(df[v], bins=BINS, range=tuple(domains[v]))[0].max() for v in VARIABLES))
)
first_lo, first_hi = domains[VARIABLES[0]]
first_ticks_as_counts = [(v - first_lo) / (first_hi - first_lo) * COUNT_MAX for v in ticks[VARIABLES[0]]]
first_label = f"format({first_lo} + datum.value / {COUNT_MAX} * {first_hi - first_lo}, '{formats[VARIABLES[0]]}')"

TICKS = 14  # tick label size, in chart units (saved at 2x)
TITLES = 18  # axis title size
CELL_W, CELL_H = 224, 238
last = len(VARIABLES) - 1

charts = []
for i, row_var in enumerate(VARIABLES):
    row_charts = []
    for j, col_var in enumerate(VARIABLES):
        x_axis = alt.Axis(
            title=col_var if i == last else None,
            labels=i == last,
            ticks=i == last,
            values=ticks[col_var],
            format=formats[col_var],
            labelFontSize=TICKS,
            titleFontSize=TITLES,
            titlePadding=8,
            grid=True,
        )
        x_scale = alt.Scale(domain=domains[col_var], nice=False, zero=False)
        if i == j:
            # Diagonal: stacked per-group histogram; the y axis is a count, so it shows only the variable title and, in the first row, the variable's own scale
            cell = (
                alt.Chart(df)
                .mark_bar(opacity=0.8, clip=True)
                .encode(
                    alt.X(
                        col_var.translate(ESCAPE),
                        type="quantitative",
                        bin=alt.Bin(step=(domains[col_var][1] - domains[col_var][0]) / BINS, extent=domains[col_var]),
                        scale=x_scale,
                        axis=x_axis,
                    ),
                    alt.Y(
                        "count()",
                        type="quantitative",
                        scale=alt.Scale(domain=[0, COUNT_MAX], nice=False),
                        axis=alt.Axis(
                            title=row_var if j == 0 else None,
                            labels=i == 0,
                            ticks=i == 0,
                            values=first_ticks_as_counts if i == 0 else alt.Undefined,
                            labelExpr=first_label if i == 0 else alt.Undefined,
                            labelFontSize=TICKS,
                            grid=False,
                            titleFontSize=TITLES,
                            titlePadding=8,
                        ),
                    ),
                    color,
                )
            )
        else:
            cell = (
                alt.Chart(df)
                .mark_circle(size=34, opacity=0.6)
                .encode(
                    alt.X(col_var.translate(ESCAPE), type="quantitative", scale=x_scale, axis=x_axis),
                    alt.Y(
                        row_var.translate(ESCAPE),
                        type="quantitative",
                        scale=alt.Scale(domain=domains[row_var], nice=False, zero=False),
                        axis=alt.Axis(
                            title=row_var if j == 0 else None,
                            labels=j == 0,
                            ticks=j == 0,
                            values=ticks[row_var],
                            format=formats[row_var],
                            labelFontSize=TICKS,
                            titleFontSize=TITLES,
                            titlePadding=8,
                            grid=True,
                        ),
                    ),
                    color,
                    tooltip=[
                        alt.Tooltip(GROUP.translate(ESCAPE), type="nominal", title=GROUP),
                        alt.Tooltip(col_var.translate(ESCAPE), type="quantitative", title=col_var, format=".2f"),
                        alt.Tooltip(row_var.translate(ESCAPE), type="quantitative", title=row_var, format=".2f"),
                    ],
                )
            )
        row_charts.append(cell.properties(width=CELL_W, height=CELL_H))
    charts.append(alt.hconcat(*row_charts, spacing=6))

chart = (
    alt.vconcat(*charts, spacing=6)
    .properties(
        background=PAGE_BG,
        padding=10,
        title=alt.Title(
            text="River Sections · scatter-matrix · python · altair · anyplot.ai",
            fontSize=26,
            anchor="middle",
            offset=12,
        ),
    )
    .configure_axis(
        domainColor=INK_SOFT, tickColor=INK_SOFT, gridColor=INK, gridOpacity=0.10, labelColor=INK_SOFT, titleColor=INK
    )
    .configure_view(fill=PAGE_BG, stroke=INK_SOFT, strokeWidth=1)
    .configure_title(color=INK)
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        titleFontSize=20,
        labelFontSize=18,
        symbolSize=300,
        symbolOpacity=0.85,
        padding=10,
        orient="right",
    )
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=2.0)
TW, TH = 2400, 2400
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    # Scale an overshoot down as a whole (never crop), then centre on the target canvas
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
