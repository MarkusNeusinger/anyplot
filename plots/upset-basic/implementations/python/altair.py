"""anyplot.ai
upset-basic: UpSet Plot for Multi-Set Intersection Analysis
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-05
"""

import os
import sys


# Remove script directory from sys.path to avoid importing local altair.py
script_dir = os.path.dirname(os.path.abspath(__file__))
if script_dir in sys.path:
    sys.path.remove(script_dir)

import altair as alt  # noqa: E402
import pandas as pd  # noqa: E402
from PIL import Image  # noqa: E402


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]

# Imprint sequential ramp for marks (position, hex), picked per theme; the ordered Degree levels take steps of it
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def imprint_seq(t):
    """Hex color at position t (0-1) on the piecewise-linear Imprint sequential marks ramp."""
    (p0, c0), (p1, c1) = next(pair for pair in zip(SEQ_MARKS, SEQ_MARKS[1:], strict=False) if t <= pair[1][0])
    f = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(a[i : i + 2], 16) * (1 - f) + int(b[i : i + 2], 16) * f):02x}"
        for a, b in [(c0[1:], c1[1:])]
        for i in (0, 2, 4)
    )


# Columns: set these to your table's column names
ELEMENT = "Gene"  # role: element
EXPERIMENTS = ["RNA-seq", "ATAC-seq", "ChIP-seq", "Proteomics", "Methylation"]  # role: set_

# Data: replace this block with your own table, one row per element and one True/False column per set
unique_sizes = [220, 180, 160, 140, 120]
shared_groups = [
    ([0, 1], 60),
    ([0, 2], 40),
    ([1, 2], 35),
    ([0, 1, 2], 25),
    ([1, 3], 30),
    ([2, 3], 20),
    ([0, 3], 18),
    ([3, 4], 22),
    ([0, 1, 3], 15),
    ([0, 1, 2, 3], 10),
    ([0, 4], 12),
    ([1, 2, 4], 8),
    ([0, 1, 2, 3, 4], 5),
]
memberships = [[i] for i, size in enumerate(unique_sizes) for _ in range(size)]
memberships += [members for members, count in shared_groups for _ in range(count)]
df = pd.DataFrame(
    {
        ELEMENT: [f"g{i}" for i in range(len(memberships))],
        **{name: [i in members for members in memberships] for i, name in enumerate(EXPERIMENTS)},
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
INTERSECTION = "Intersection"
SIZE = "Intersection Size (genes)"
SET_SIZE = "Set Size (genes)"
DEGREE = "Degree"
ROW = "Row"
SET = "Set"
MEMBERS = "Members"

# One flag per element and set, in the columns' order; an unknown membership counts as not a member
in_set = df[EXPERIMENTS].eq(True).fillna(False).astype(bool)
set_order = list(EXPERIMENTS)
n_sets = len(set_order)
set_sizes = [df.loc[in_set[s], ELEMENT].nunique() for s in set_order]
set_df = pd.DataFrame({SET: set_order, SET_SIZE: set_sizes, ROW: range(n_sets)})

# Each element's combination of sets; an element in no set belongs to no intersection
membership = pd.DataFrame(
    {
        ELEMENT: df[ELEMENT],
        MEMBERS: [tuple(s for s, flag in zip(set_order, row, strict=True) if flag) for row in in_set.to_numpy()],
    }
)
membership = membership[membership[MEMBERS].map(len) > 0]

combo_counts = membership.groupby(MEMBERS, sort=False)[ELEMENT].nunique().rename(SIZE).reset_index()
combo_counts = combo_counts.sort_values(SIZE, ascending=False, kind="stable").reset_index(drop=True)
combo_counts[INTERSECTION] = combo_counts.index
combo_counts[DEGREE] = combo_counts[MEMBERS].map(len)
combo_counts["Label"] = combo_counts[MEMBERS].map(lambda members: " ∩ ".join(members))
n_cols = len(combo_counts)

row_of = dict(zip(set_order, range(n_sets), strict=True))
dots = pd.DataFrame(
    [
        {INTERSECTION: r[INTERSECTION], ROW: row_of[s], SET: s, DEGREE: r[DEGREE], "Member": s in r[MEMBERS]}
        for _, r in combo_counts.iterrows()
        for s in set_order
    ]
)
links = pd.DataFrame(
    [
        {
            INTERSECTION: r[INTERSECTION],
            "Top": min(row_of[s] for s in r[MEMBERS]),
            "Bottom": max(row_of[s] for s in r[MEMBERS]),
        }
        for _, r in combo_counts.iterrows()
        if r[DEGREE] > 1
    ]
)

# Layout of the compound chart (each view's width/height, in px before the 4x scale)
BAR_H = 190
ROW_H = 30
MATRIX_H = ROW_H * n_sets
COL_W = 31
MAIN_W = COL_W * n_cols
SET_W = 120
TITLE_EXTENT = 16  # the rotated count-axis title sits outside the axis extent and shifts the top panel right
NAMES_EXTENT = 78  # room right of the set bars for the set names, between the bars and the matrix
COUNT_EXTENT = 28  # tight extent of the count axis keeps its title next to its tick labels

x_col = alt.X(f"{INTERSECTION}:O", axis=None, scale=alt.Scale(paddingInner=0.3, paddingOuter=0.15))
row_scale = alt.Scale(domain=[-0.5, n_sets - 0.5], reverse=True, nice=False)
degrees = sorted(combo_counts[DEGREE].unique().tolist())
degree_colors = [imprint_seq((d - degrees[0]) / max(degrees[-1] - degrees[0], 1)) for d in degrees]
degree_scale = alt.Scale(domain=degrees, range=degree_colors)
degree_color = alt.Color(
    f"{DEGREE}:O",
    title=DEGREE,
    scale=degree_scale,
    legend=alt.Legend(orient="right", symbolSize=140, labelFontSize=11, titleFontSize=12, offset=4),
)
axis_style = {
    "labelColor": INK_SOFT,
    "titleColor": INK,
    "domainColor": INK_SOFT,
    "tickColor": INK_SOFT,
    "gridColor": INK,
    "gridOpacity": 0.1,
    "labelFontSize": 11,
    "titleFontSize": 12,
}

bar_base = alt.Chart(combo_counts).encode(
    x=x_col,
    y=alt.Y(
        f"{SIZE.translate(ESCAPE)}:Q",
        title=SIZE,
        axis=alt.Axis(minExtent=COUNT_EXTENT, maxExtent=COUNT_EXTENT, tickCount=5, **axis_style),
    ),
)
# Bars take the Degree color of the filled dots in their column; the legend stays with the matrix
bars = bar_base.mark_bar().encode(
    color=alt.Color(f"{DEGREE}:O", scale=degree_scale),
    tooltip=[alt.Tooltip("Label:N", title="Intersection"), alt.Tooltip(f"{SIZE.translate(ESCAPE)}:Q", title=SIZE)],
)
bar_labels = bar_base.mark_text(dy=-6, fontSize=10, fontWeight="bold", color=INK_SOFT).encode(
    text=alt.Text(f"{SIZE.translate(ESCAPE)}:Q", format="d")
)
top_panel = alt.layer(bars, bar_labels).properties(width=MAIN_W, height=BAR_H)

# Dot matrix: dots and links share one quantitative row scale
row_axis = alt.Axis(
    values=list(range(n_sets)),
    labels=False,
    ticks=False,
    grid=False,
    domain=False,
    title=None,
    orient="right",
    minExtent=NAMES_EXTENT,
    maxExtent=NAMES_EXTENT,
)
row_y = alt.Y(f"{ROW}:Q", scale=row_scale, axis=None)
dots_chart = alt.Chart(dots)
inactive = (
    dots_chart.transform_filter("!datum.Member")
    .mark_circle(size=130, color=INK_SOFT, opacity=0.22)
    .encode(x=x_col, y=row_y)
)
active = (
    dots_chart.transform_filter("datum.Member")
    .mark_circle(size=190, opacity=1)
    .encode(x=x_col, y=row_y, color=degree_color, tooltip=[alt.Tooltip(f"{SET}:N", title=SET)])
)
connectors = (
    alt.Chart(links)
    .mark_rule(strokeWidth=3.5, color=INK_SOFT)
    .encode(x=x_col, y=alt.Y("Top:Q", scale=row_scale, axis=None), y2="Bottom:Q")
)
matrix = alt.layer(inactive, connectors, active).properties(width=MAIN_W, height=MATRIX_H)

# Set-size bars share the same row positions as the matrix
set_bars = (
    alt.Chart(set_df)
    .mark_rule(color=BRAND, opacity=0.85, strokeWidth=ROW_H * 0.6, strokeCap="butt")
    .encode(
        y=alt.Y(f"{ROW}:Q", scale=row_scale, axis=row_axis),
        x2=alt.X2(datum=0),
        x=alt.X(
            f"{SET_SIZE.translate(ESCAPE)}:Q",
            title=SET_SIZE,
            scale=alt.Scale(reverse=True),
            axis=alt.Axis(tickCount=3, **axis_style),
        ),
        tooltip=[alt.Tooltip(f"{SET}:N", title=SET), alt.Tooltip(f"{SET_SIZE.translate(ESCAPE)}:Q", title=SET_SIZE)],
    )
)
set_names = (
    alt.Chart(set_df)
    .mark_text(align="left", dx=8, fontSize=11, color=INK_SOFT)
    .encode(y=alt.Y(f"{ROW}:Q", scale=row_scale), x=alt.X(datum=0), text=f"{SET}:N")
)
set_panel = alt.layer(set_bars, set_names).properties(width=SET_W, height=MATRIX_H)

spacer = (
    alt.Chart(pd.DataFrame({"x": [0]}))
    .mark_point(opacity=0)
    .encode(x=alt.X("x:Q", axis=None))
    .properties(
        width=SET_W + NAMES_EXTENT - COUNT_EXTENT - TITLE_EXTENT, height=BAR_H, view=alt.ViewConfig(stroke=None)
    )
)

title = "upset-basic · python · altair · anyplot.ai"
chart = (
    alt.vconcat(alt.hconcat(spacer, top_panel, spacing=0), alt.hconcat(set_panel, matrix, spacing=0), spacing=6)
    .properties(title=alt.Title(title, fontSize=18, color=INK, anchor="start"), background=PAGE_BG, padding=10)
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK, padding=6)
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
