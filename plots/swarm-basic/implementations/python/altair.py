""" anyplot.ai
swarm-basic: Basic Swarm Plot
Library: altair 6.3.0 | Python 3.14.11
Quality: 84/100 | Updated: 2027-01-01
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

# Imprint palette: all eight positions, one per department in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
POINT_PX = 11  # marker diameter in chart pixels; neighbours in a swarm keep this distance

# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: category
SCORE = "Performance Score"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("scores.csv")
rng = np.random.default_rng(42)
sizes = {"Engineering": 45, "Marketing": 38, "Sales": 52, "HR": 35}
scores = {
    "Engineering": rng.normal(78, 8, sizes["Engineering"]),
    "Marketing": rng.normal(72, 12, sizes["Marketing"]),
    "Sales": np.concatenate([rng.normal(65, 6, 26), rng.normal(82, 5, 26)]),
    "HR": np.concatenate([rng.normal(68, 9, 32), [45, 92, 95]]),
}
df = pd.DataFrame(
    {
        DEPARTMENT: np.repeat(list(sizes), list(sizes.values())),
        SCORE: np.clip(np.concatenate(list(scores.values())), 30, 100),
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
FIELD_X = "Swarm position"
categories = list(dict.fromkeys(df[DEPARTMENT]))
lo, hi = df[SCORE].min(), df[SCORE].max()
y_pad = (hi - lo) * 0.06
y_domain = [lo - y_pad, hi + y_pad]

# Swarm layout: approximate pixels per axis unit of the 800x450 chart, then place
# each point (in value order) at the smallest sideways offset that clears its neighbours
px_per_x = 600 / len(categories)
px_per_y = 330 / (y_domain[1] - y_domain[0])
df[FIELD_X] = 0.0
for i, category in enumerate(categories):
    rows = df.index[df[DEPARTMENT] == category]
    order = rows[np.argsort(df.loc[rows, SCORE].to_numpy())]
    placed = []  # (x_px, y_px) of points already in this swarm
    for row in order:
        y_px = df.at[row, SCORE] * px_per_y
        x_px = 0.0
        for step in range(1, 200):
            clear = all((x_px - px) ** 2 + (y_px - py) ** 2 >= POINT_PX**2 for px, py in placed)
            if clear:
                break
            x_px = (step + 1) // 2 * POINT_PX * 0.5 * (1 if step % 2 else -1)
        placed.append((x_px, y_px))
        df.at[row, FIELD_X] = i + x_px / px_per_x

means = df.groupby(DEPARTMENT, sort=False)[SCORE].mean().reset_index()
means[FIELD_X] = means[DEPARTMENT].map({c: i for i, c in enumerate(categories)})

x_axis = alt.Axis(
    values=list(range(len(categories))),
    labelExpr=f"{[str(c) for c in categories]}[datum.value]",
    title=DEPARTMENT,
    grid=False,
    labelAngle=0,
)
x_enc = alt.X(
    FIELD_X.translate(ESCAPE), type="quantitative", scale=alt.Scale(domain=[-0.6, len(categories) - 0.4]), axis=x_axis
)
y_enc = alt.Y(SCORE.translate(ESCAPE), type="quantitative", title=SCORE, scale=alt.Scale(domain=y_domain, nice=False))

swarm = (
    alt.Chart(df)
    .mark_circle(size=POINT_PX**2 * 1.1, opacity=0.9, stroke=PAGE_BG, strokeWidth=0.5)
    .encode(
        x=x_enc,
        y=y_enc,
        color=alt.Color(
            DEPARTMENT.translate(ESCAPE),
            type="nominal",
            title=DEPARTMENT,
            sort=None,
            scale=alt.Scale(domain=categories, range=IMPRINT_PALETTE),
            legend=alt.Legend(orient="right"),
        ),
        tooltip=[
            alt.Tooltip(DEPARTMENT.translate(ESCAPE), title=DEPARTMENT),
            alt.Tooltip(SCORE.translate(ESCAPE), type="quantitative", title=SCORE, format=".1f"),
        ],
    )
)

# Subtle per-department mean marker
mean_markers = (
    alt.Chart(means)
    .mark_point(shape="diamond", size=170, filled=True, color=INK, stroke=PAGE_BG, strokeWidth=1.2)
    .encode(
        x=x_enc,
        y=y_enc,
        tooltip=[
            alt.Tooltip(DEPARTMENT.translate(ESCAPE), title=DEPARTMENT),
            alt.Tooltip(SCORE.translate(ESCAPE), type="quantitative", title=f"Mean {SCORE}", format=".1f"),
        ],
    )
)

chart = (
    (swarm + mean_markers)
    .properties(
        width=800,
        height=450,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title("swarm-basic · python · altair · anyplot.ai", fontSize=16, anchor="middle"),
    )
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.12,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=12,
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_title(color=INK)
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        padding=8,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=10,
    )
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
