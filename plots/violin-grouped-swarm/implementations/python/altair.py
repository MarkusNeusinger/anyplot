"""anyplot.ai
violin-grouped-swarm: Grouped Violin Plot with Swarm Overlay
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-22
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image
from scipy.stats import gaussian_kde


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
DODGE = 0.5  # distance between neighbouring group centres inside a category
VIOLIN_HALF_WIDTH = 0.23  # half width of the widest violin, in category-position units
CELL_W, CELL_H = 185, 305  # size of one facet cell in chart pixels
DOT_SIZE = 28  # area of a swarm dot in square pixels
DOT_D = 2 * np.sqrt(DOT_SIZE / np.pi)  # diameter of a swarm dot in pixels

# Columns: set these to your table's column names
TASK_TYPE = "Task type"  # role: category
EXPERTISE = "Expertise"  # role: group
RESPONSE_TIME = "Response time (s)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("response_times.csv")
rng = np.random.default_rng(42)
tasks = {"Simple": 2.0, "Moderate": 4.5, "Complex": 8.0}
levels = {"Novice": (1.0, 1.5), "Expert": (0.6, 0.8)}
n_per_group = 40

rows = []
for task, task_mean in tasks.items():
    for level, (scale, spread) in levels.items():
        # Lognormal times with the given mean and spread: positive without any clipping
        mean = task_mean * scale
        sigma2 = np.log(1 + (spread / mean) ** 2)
        times = rng.lognormal(np.log(mean) - sigma2 / 2, np.sqrt(sigma2), n_per_group)
        rows.append(pd.DataFrame({TASK_TYPE: task, EXPERTISE: level, RESPONSE_TIME: times}))
df = pd.concat(rows, ignore_index=True)

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
task_order = list(df[TASK_TYPE].unique())
group_order = [str(group) for group in df[EXPERTISE].unique()]
group_offset = {g: (i - (len(group_order) - 1) / 2) * DODGE for i, g in enumerate(group_order)}
half_span = max(abs(v) for v in group_offset.values()) + DODGE * 0.75

# One kernel density estimate per group, with a tail beyond its own data so the violin tapers.
# Positive data is smoothed on the log scale, which keeps the violin above zero by itself.
use_log = df[RESPONSE_TIME].min() > 0
violins = []
for (task, group), part in df.groupby([TASK_TYPE, EXPERTISE], sort=False):
    values = part[RESPONSE_TIME].dropna().to_numpy()
    t = np.log(values) if use_log else values
    kde = gaussian_kde(t)
    bandwidth = kde.factor * t.std(ddof=1)
    grid_t = np.linspace(t.min() - 2.5 * bandwidth, t.max() + 2.5 * bandwidth, 120)
    grid = np.exp(grid_t) if use_log else grid_t
    density = kde(grid_t) / grid if use_log else kde(grid_t)
    violins.append((task, str(group), grid, density))

# Widest violin gets VIOLIN_HALF_WIDTH: scale every density by the tallest one
violin_scale = VIOLIN_HALF_WIDTH / max(density.max() for *_, density in violins)
y_lo = min(grid.min() for _, _, grid, _ in violins)
y_hi = max(grid.max() for _, _, grid, _ in violins)
px_per_unit = CELL_H / (y_hi - y_lo)  # vertical pixels per second
px_per_x = CELL_W / (2 * half_span)  # horizontal pixels per category-position unit

violin_parts, swarm_parts = [], []
for task, group, grid, density in violins:
    centre = group_offset[group]
    violin_parts.append(
        pd.DataFrame(
            {
                TASK_TYPE: task,
                EXPERTISE: group,
                "value_axis": grid,
                "left": centre - density * violin_scale,
                "right": centre + density * violin_scale,
            }
        )
    )

    # Swarm: dots keep their value and move sideways only as far as needed to stand
    # side by side without covering each other, and never past the violin outline
    part = df[(df[TASK_TYPE] == task) & (df[EXPERTISE].astype(str) == group)]
    part = part.dropna(subset=[RESPONSE_TIME]).sort_values(RESPONSE_TIME)
    y_px = part[RESPONSE_TIME].to_numpy() * px_per_unit
    room = np.interp(part[RESPONSE_TIME], grid, density) * violin_scale * px_per_x - DOT_D / 2
    steps = np.arange(0, 60) * DOT_D * 0.2
    candidates = np.unique(np.concatenate([steps, -steps]))
    candidates = candidates[np.argsort(np.abs(candidates), kind="stable")]
    placed_x, placed_y = np.empty(0), np.empty(0)
    for y, limit in zip(y_px, room, strict=True):
        options = candidates[np.abs(candidates) <= max(limit, 0)]
        gap = np.hypot(options[:, None] - placed_x[None, :], y - placed_y[None, :]).min(axis=1, initial=np.inf)
        free = np.flatnonzero(gap >= DOT_D * 1.05)
        pick = options[free[0] if len(free) else np.argmax(gap)]
        placed_x, placed_y = np.append(placed_x, pick), np.append(placed_y, y)
    swarm_parts.append(part.assign(swarm_x=centre + placed_x / px_per_x, value_axis=part[RESPONSE_TIME]))

table = pd.concat(
    [pd.concat(violin_parts).assign(kind="violin"), pd.concat(swarm_parts).assign(kind="swarm")], ignore_index=True
)

x_scale = alt.Scale(domain=[-half_span, half_span])
x_axis = alt.Axis(labels=False, ticks=False, grid=False, domain=False, title=None)
color = alt.Color(
    EXPERTISE.translate(ESCAPE),
    type="nominal",
    title=EXPERTISE,
    sort=group_order,
    scale=alt.Scale(domain=group_order, range=IMPRINT_PALETTE),
    legend=alt.Legend(titleFontSize=22, labelFontSize=20, symbolSize=500, offset=10),
)
y_enc = alt.Y(
    "value_axis:Q", title=RESPONSE_TIME, scale=alt.Scale(domain=[y_lo, y_hi], nice=False), axis=alt.Axis(grid=True)
)
group_tip = alt.Tooltip(EXPERTISE.translate(ESCAPE), type="nominal", title=EXPERTISE)
task_tip = alt.Tooltip(TASK_TYPE.translate(ESCAPE), type="nominal", title=TASK_TYPE)

violin = (
    alt.Chart()
    .transform_filter("datum.kind === 'violin'")
    .mark_area(orient="horizontal", opacity=0.5, strokeWidth=2, stroke=None)
    .encode(
        x=alt.X("left:Q", scale=x_scale, axis=x_axis), x2="right:Q", y=y_enc, color=color, tooltip=[task_tip, group_tip]
    )
)

swarm = (
    alt.Chart()
    .transform_filter("datum.kind === 'swarm'")
    .mark_circle(opacity=0.9, size=DOT_SIZE)
    .encode(
        x=alt.X("swarm_x:Q", scale=x_scale, axis=x_axis),
        y=y_enc,
        color=color.legend(None),
        tooltip=[
            task_tip,
            group_tip,
            alt.Tooltip(RESPONSE_TIME.translate(ESCAPE), type="quantitative", title=RESPONSE_TIME, format=".2f"),
        ],
    )
)

chart = (
    alt.layer(violin, swarm, data=table)
    .properties(width=CELL_W, height=CELL_H)
    .facet(
        column=alt.Column(
            TASK_TYPE.translate(ESCAPE),
            type="nominal",
            title=TASK_TYPE,
            sort=task_order,
            header=alt.Header(titleFontSize=24, labelFontSize=22, labelOrient="bottom"),
        ),
        spacing=14,
    )
    .properties(
        title=alt.Title(
            "violin-grouped-swarm · python · altair · anyplot.ai", fontSize=28, anchor="middle", offset=16, color=INK
        ),
        background=PAGE_BG,
        padding={"left": 10, "right": 10, "top": 10, "bottom": 10},
    )
    .configure_axis(
        labelFontSize=18,
        titleFontSize=22,
        labelColor=INK_SOFT,
        titleColor=INK,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.10,
    )
    .configure_header(labelColor=INK, titleColor=INK)
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK, padding=10)
)

# Save: PNG padded (never cropped) to the 3200 x 1800 canvas, plus the interactive HTML
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

TARGET_W, TARGET_H = 3200, 1800
img = Image.open(f"plot-{THEME}.png").convert("RGB")
if img.width > TARGET_W or img.height > TARGET_H:
    # Other data can widen the facets: shrink the whole picture to fit instead of cropping it
    fit = min(TARGET_W / img.width, TARGET_H / img.height)
    img = img.resize((int(img.width * fit), int(img.height * fit)), Image.LANCZOS)
canvas = Image.new("RGB", (TARGET_W, TARGET_H), PAGE_BG)
canvas.paste(img, ((TARGET_W - img.width) // 2, (TARGET_H - img.height) // 2))
canvas.save(f"plot-{THEME}.png")
