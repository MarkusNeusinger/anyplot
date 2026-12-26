"""anyplot.ai
venn-basic: Venn Diagram
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-05
"""

import os
from itertools import combinations

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per set in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
FILL_ALPHA = 0.28  # translucency of each circle, so overlaps read as blends
CANVAS = 600  # square canvas in plotly pixels, saved at scale 4
MARGIN = {"l": 30, "r": 30, "t": 100, "b": 30}
WIDTH_SHARE = 0.9  # the circles together span this share of the plot area's width
COUNT_SIZE = 15  # one font size for every region number
CAPTION = "Households with a dog, a cat or fish"  # what the numbers count

# Columns: set these to your table's column names; each set column is named by its set label
SET_A = "Dog"  # role: set_a
SET_B = "Cat"  # role: set_b
SET_C = "Fish"  # role: set_c
SIZE = "Households"  # role: size

# Data: replace this block with your own table, for example df = pd.read_csv("sets.csv")
# One row per set or overlap: which sets it flags and its size, inclusive (Dog & Cat also counts the triple overlap).
# Pets kept by the households of an invented town.
df = pd.DataFrame(
    {
        SET_A: [True, False, False, True, True, False, True],
        SET_B: [False, True, False, True, False, True, True],
        SET_C: [False, False, True, False, True, True, True],
        SIZE: [312, 358, 177, 98, 75, 68, 37],
    }
)

# Plot: reads only df and the constants above
columns = [column for column in (SET_A, SET_B, SET_C) if column in df.columns]
member = df[columns].fillna(False).astype(bool)
names = [column for column in columns if member[column].any()]  # a set with no row is not drawn
n = len(names)
count = pd.to_numeric(df[SIZE], errors="coerce")
inclusive = {
    frozenset(name for name in names if flags[name]): float(size)
    for (_, flags), size in zip(member.iterrows(), count, strict=True)
    if flags.any() and pd.notna(size)
}
# A set's size is its own row, or else the largest region that contains it
size_of = {name: max(size for sets, size in inclusive.items() if name in sets) for name in names}
inclusive = {**{frozenset([name]): size for name, size in size_of.items()}, **inclusive}
radii = np.sqrt(np.array([size_of[name] for name in names]) / np.pi)  # circle area = set size

# Exclusive count of each region by inclusion-exclusion over the inclusive sizes
exclusive = {}
for k in range(1, n + 1):
    for region in combinations(range(n), k):
        total = 0.0
        for j in range(k, n + 1):
            for sup in combinations(range(n), j):
                if set(region) <= set(sup):
                    total += (-1) ** (j - k) * inclusive.get(frozenset(names[i] for i in sup), 0.0)
        exclusive[region] = total
everyone = sum(exclusive.values())


def lens_area(r1, r2, d):
    """Overlap area of two circles whose centres are d apart."""
    if d >= r1 + r2:
        return 0.0
    if d <= abs(r1 - r2):
        return np.pi * min(r1, r2) ** 2
    a1 = r1**2 * np.arccos((d**2 + r1**2 - r2**2) / (2 * d * r1))
    a2 = r2**2 * np.arccos((d**2 + r2**2 - r1**2) / (2 * d * r2))
    return a1 + a2 - 0.5 * np.sqrt((-d + r1 + r2) * (d + r1 - r2) * (d - r1 + r2) * (d + r1 + r2))


def centre_distance(i, j):
    """Distance at which circles i and j share an area equal to their pairwise count (bisection)."""
    target = inclusive.get(frozenset([names[i], names[j]]), 0.0)
    low, high = abs(radii[i] - radii[j]), radii[i] + radii[j]
    for _ in range(60):
        mid = (low + high) / 2
        low, high = (mid, high) if lens_area(radii[i], radii[j], mid) > target else (low, mid)
    return (low + high) / 2


# Circle centres: set 0 at the origin, set 1 on the x axis, set 2 from the two remaining distances
centres = np.zeros((n, 2))
if n > 1:
    centres[1] = [centre_distance(0, 1), 0.0]
if n > 2:
    d01, d02, d12 = centre_distance(0, 1), centre_distance(0, 2), centre_distance(1, 2)
    x2 = (d02**2 - d12**2 + d01**2) / (2 * d01)
    centres[2] = [x2, -np.sqrt(max(d02**2 - x2**2, 0.0))]

# Axis ranges: the circles span WIDTH_SHARE of the plot area's width, centred in it, one data unit per pixel scale
box_lo = (centres - radii[:, None]).min(axis=0)
box_hi = (centres + radii[:, None]).max(axis=0)
plot_w = CANVAS - MARGIN["l"] - MARGIN["r"]
plot_h = CANVAS - MARGIN["t"] - MARGIN["b"]
unit = max((box_hi[0] - box_lo[0]) / (WIDTH_SHARE * plot_w), (box_hi[1] - box_lo[1]) / (WIDTH_SHARE * plot_h))
mid = (box_lo + box_hi) / 2
x_range = [mid[0] - unit * plot_w / 2, mid[0] + unit * plot_w / 2]
y_range = [mid[1] - unit * plot_h / 2, mid[1] + unit * plot_h / 2]

# Region masks on a fine grid give each region's label position and its hover points
gx, gy = np.meshgrid(np.linspace(box_lo[0], box_hi[0], 900), np.linspace(box_lo[1], box_hi[1], 900))
inside = [(gx - cx) ** 2 + (gy - cy) ** 2 <= r**2 for (cx, cy), r in zip(centres, radii, strict=True)]
region_mask = {}
for region in exclusive:
    mask = np.ones_like(gx, dtype=bool)
    for i in range(n):
        mask &= inside[i] if i in region else ~inside[i]
    region_mask[region] = mask


def region_text(region):
    """Hover text of one region: its sets, then its own count."""
    label = ", ".join(names[i] for i in region[:-1]) + (" and " if len(region) > 1 else "") + names[region[-1]]
    only = " only" if len(region) < n else ""
    return f"{label}{only}: {exclusive[region]:.0f} {SIZE.lower()}"


theta = np.linspace(0, 2 * np.pi, 720)
rings = [(centres[i, 0] + radii[i] * np.cos(theta), centres[i, 1] + radii[i] * np.sin(theta)) for i in range(n)]
fig = go.Figure()
# Fills first, outlines after them so every outline stays in front of every fill
for i, name in enumerate(names):
    color = IMPRINT_PALETTE[i]
    rgb = ", ".join(str(int(color[k : k + 2], 16)) for k in (1, 3, 5))
    fig.add_trace(
        go.Scatter(
            x=rings[i][0],
            y=rings[i][1],
            mode="none",
            fill="toself",
            fillcolor=f"rgba({rgb}, {FILL_ALPHA})",
            name=name,
            hoverinfo="skip",
            showlegend=False,
        )
    )
for i, name in enumerate(names):
    fig.add_trace(
        go.Scatter(
            x=rings[i][0],
            y=rings[i][1],
            mode="lines",
            line={"color": IMPRINT_PALETTE[i], "width": 2.5, "simplify": False},
            name=name,
            hoverinfo="skip",
            showlegend=False,
        )
    )

# Invisible hover layer: points on a fine grid, each carrying the text of the region it lies in
hover_x, hover_y, hover_text = [], [], []
for region, mask in region_mask.items():
    sample = mask[::9, ::9]
    hover_x.extend(gx[::9, ::9][sample])
    hover_y.extend(gy[::9, ::9][sample])
    hover_text.extend([region_text(region)] * int(sample.sum()))
fig.add_trace(
    go.Scatter(
        x=hover_x,
        y=hover_y,
        mode="markers",
        marker={"size": 12, "opacity": 0},
        text=hover_text,
        hovertemplate="%{text}<extra></extra>",
        name="regions",
        showlegend=False,
    )
)

# Exclusive count inside each region, at the point farthest from every outline so thin regions keep it off the lines
clearance = np.min([np.abs(np.hypot(gx - cx, gy - cy) - r) for (cx, cy), r in zip(centres, radii, strict=True)], axis=0)
for region, mask in region_mask.items():
    if mask.any():
        best = np.argmax(np.where(mask, clearance, -1.0))
        fig.add_annotation(
            x=gx.flat[best],
            y=gy.flat[best],
            text=f"<b>{exclusive[region]:.0f}</b>",
            showarrow=False,
            font={"size": COUNT_SIZE, "color": INK},
        )

# Name and total of each set in the free corner of the plot area beside its circle
middle = centres.mean(axis=0)
taken = set()
for i, name in enumerate(names):
    away = centres[i] - middle
    right = away[0] > 0 if abs(away[0]) > 1e-9 else i % 2 == 1
    top = away[1] >= 0
    if (right, top) in taken:
        right = not right
    taken.add((right, top))
    fig.add_annotation(
        xref="paper",
        yref="paper",
        x=1.0 if right else 0.0,
        y=1.0 if top else 0.0,
        xanchor="right" if right else "left",
        yanchor="top" if top else "bottom",
        align="right" if right else "left",
        text=f"<b>{name}</b><br>{size_of[name]:.0f}",
        showarrow=False,
        font={"size": 16, "color": INK},
    )

# Style
fig.update_layout(
    autosize=False,
    width=CANVAS,
    height=CANVAS,
    title={
        "text": "venn-basic · python · plotly · anyplot.ai",
        "font": {"size": 18, "color": INK},
        "subtitle": {"text": f"{CAPTION}, {everyone:.0f} altogether", "font": {"size": 14, "color": INK_SOFT}},
        "x": 0.5,
        "xanchor": "center",
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    showlegend=False,
    margin=MARGIN,
    hoverdistance=8,
    hoverlabel={"bgcolor": PAGE_BG, "font": {"color": INK, "size": 14}, "bordercolor": INK_SOFT},
    xaxis={"visible": False, "range": x_range},
    yaxis={"visible": False, "range": y_range},
)

fig.write_image(f"plot-{THEME}.png", width=CANVAS, height=CANVAS, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
