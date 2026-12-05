""" anyplot.ai
venn-basic: Venn Diagram
Library: plotly 7.1.0 | Python 3.14.10
Quality: 84/100 | Updated: 2026-12-05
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
FILL_ALPHA = 0.45  # translucency of each circle, so overlaps read as blends

# Columns: set these to your table's column names; each set column is named by its set label
SET_A = "AWS"  # role: set_a
SET_B = "Azure"  # role: set_b
SET_C = "GCP"  # role: set_c
SIZE = "Size"  # role: size

# Data: replace this block with your own table, for example df = pd.read_csv("sets.csv")
# One row per set or overlap: which sets it flags and its size, inclusive (AWS & Azure also counts the triple overlap).
# Cloud platforms used by 100, 80 and 60 companies in a survey of engineering teams.
df = pd.DataFrame(
    {
        SET_A: [True, False, False, True, True, False, True],
        SET_B: [False, True, False, True, False, True, True],
        SET_C: [False, False, True, False, True, True, True],
        SIZE: [100, 80, 60, 30, 20, 25, 10],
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
radii = np.sqrt(np.array([size_of[name] for name in names]) / np.pi)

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
    """Distance at which circles i and j overlap by their pairwise intersection (bisection)."""
    target = inclusive.get(frozenset([names[i], names[j]]), 0.0) / np.pi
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

# Region masks on a fine grid give each region's label position (its centroid)
pad = 1.15
lo = (centres - radii[:, None]).min(axis=0) - pad
hi = (centres + radii[:, None]).max(axis=0) + pad
gx, gy = np.meshgrid(np.linspace(lo[0], hi[0], 900), np.linspace(lo[1], hi[1], 900))
inside = [(gx - cx) ** 2 + (gy - cy) ** 2 <= r**2 for (cx, cy), r in zip(centres, radii, strict=True)]

fig = go.Figure()
theta = np.linspace(0, 2 * np.pi, 240)
for i, name in enumerate(names):
    color = IMPRINT_PALETTE[i]
    rgb = ", ".join(str(int(color[k : k + 2], 16)) for k in (1, 3, 5))
    others = [f"{other}: {inclusive.get(frozenset([name, other]), 0):.0f}" for other in names if other != name]
    fig.add_trace(
        go.Scatter(
            x=centres[i, 0] + radii[i] * np.cos(theta),
            y=centres[i, 1] + radii[i] * np.sin(theta),
            mode="lines",
            fill="toself",
            fillcolor=f"rgba({rgb}, {FILL_ALPHA})",
            line={"color": color, "width": 2.5},
            hoverinfo="text",
            hovertext=f"<b>{name}</b><br>{SIZE}: {size_of[name]:.0f}<br>Shared with " + ", ".join(others),
            showlegend=False,
        )
    )

# Exclusive count inside each region, at the point farthest from every outline so thin regions keep it off the lines
clearance = np.min([np.abs(np.hypot(gx - cx, gy - cy) - r) for (cx, cy), r in zip(centres, radii, strict=True)], axis=0)
for region, count in exclusive.items():
    mask = np.ones_like(gx, dtype=bool)
    for i in range(n):
        mask &= inside[i] if i in region else ~inside[i]
    if mask.any():
        best = np.argmax(np.where(mask, clearance, -1.0))
        fig.add_annotation(
            x=gx.flat[best],
            y=gy.flat[best],
            text=f"<b>{count:.0f}</b>",
            showarrow=False,
            font={"size": min(17, 1.2 * clearance.flat[best] * 540 / (hi[0] - lo[0])), "color": INK},
        )

# Set names just outside each circle, pointing away from the middle of the diagram
middle = centres.mean(axis=0)
for i, name in enumerate(names):
    away = centres[i] - middle
    away = away / np.linalg.norm(away) if np.linalg.norm(away) > 1e-9 else np.array([0.0, 1.0])
    x, y = centres[i] + away * (radii[i] + 0.8)
    fig.add_annotation(
        x=x, y=y, text=f"<b>{name}</b><br>{size_of[name]:.0f}", showarrow=False, font={"size": 16, "color": INK}
    )

# Style
fig.update_layout(
    autosize=False,
    width=600,
    height=600,
    title={
        "text": "venn-basic · python · plotly · anyplot.ai",
        "font": {"size": 18, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    showlegend=False,
    margin={"l": 30, "r": 30, "t": 70, "b": 30},
    xaxis={"visible": False, "range": [lo[0], hi[0]], "scaleanchor": "y", "scaleratio": 1},
    yaxis={"visible": False, "range": [lo[1], hi[1]]},
)

fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
