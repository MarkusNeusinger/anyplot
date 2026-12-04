"""anyplot.ai
bubble-packed: Basic Packed Bubble Chart
Library: plotly 6.7.0 | Python 3.13.13
Quality: pending | Updated: 2026-05-29
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order, first series #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
LIGHT_LABEL = "#F0EFE8"  # label ink on dark fills
DARK_LABEL = "#1A1A17"  # label ink on light fills

# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: label
BUDGET = "Budget (USD)"  # role: value
DIVISION = "Division"  # role: group

# Data: replace this block with your own table, for example df = pd.read_csv("budgets.csv")
df = pd.DataFrame(
    {
        DEPARTMENT: [
            "Engineering",
            "R&D",
            "IT",
            "Data Science",
            "QA",
            "Sales",
            "Marketing",
            "Operations",
            "Finance",
            "Support",
            "Admin",
            "HR",
            "Legal",
            "Product",
            "Design",
        ],
        BUDGET: [
            4500000,
            3800000,
            2100000,
            1650000,
            880000,
            3200000,
            2800000,
            1800000,
            1200000,
            1100000,
            450000,
            950000,
            650000,
            1500000,
            720000,
        ],
        DIVISION: ["Technology"] * 5 + ["Revenue"] * 2 + ["Operations"] * 4 + ["Corporate"] * 4,
    }
)

# Plot: reads only df and the constants above
n = len(df)
groups = list(dict.fromkeys(df[DIVISION]))
group_idx = np.array([groups.index(g) for g in df[DIVISION]])
values = df[BUDGET].to_numpy(dtype=float)

# Square canvas: 600x600 at scale 4 gives 2400x2400
fig_w = fig_h = 600
m_l, m_r, m_t, m_b = 20, 20, 50, 60

# Radii scale with the square root of the value, so area is proportional to the value
radii = np.sqrt(values / values.max()) * 100

# Circle packing: group anchors on a ring, soft pull to the anchor and the center, hard overlap resolution
rng = np.random.default_rng(42)
ring = 2 * np.pi * np.arange(len(groups)) / len(groups) + np.pi / 4
anchors = np.column_stack([np.cos(ring), np.sin(ring)]) * 130
pos = anchors[group_idx] + rng.normal(0, 25, size=(n, 2))
same_group = group_idx[:, None] == group_idx[None, :]
gap = np.where(same_group, 3.0, 9.0)
min_dist = radii[:, None] + radii[None, :] + gap
np.fill_diagonal(min_dist, 0)

for step in range(1500):
    pull = 0.04 * (anchors[group_idx] - pos) + 0.015 * (0 - pos)
    pos += pull * (1 - step / 1500)
    for _ in range(4):
        diff = pos[:, None, :] - pos[None, :, :]
        dist = np.linalg.norm(diff, axis=2) + np.eye(n)
        overlap = np.clip(min_dist - dist, 0, None)
        push = (diff / dist[:, :, None]) * overlap[:, :, None] * 0.5
        pos += push.sum(axis=1) * 0.5
pos -= pos.mean(axis=0)

# Axis ranges fitted to the cluster, equal scale on both axes
pad = 6
x_lo, x_hi = (pos[:, 0] - radii).min() - pad, (pos[:, 0] + radii).max() + pad
y_lo, y_hi = (pos[:, 1] - radii).min() - pad, (pos[:, 1] + radii).max() + pad
mid_x, mid_y = (x_lo + x_hi) / 2, (y_lo + y_hi) / 2
plot_w, plot_h = fig_w - m_l - m_r, fig_h - m_t - m_b
half_span = max((x_hi - x_lo) / plot_w, (y_hi - y_lo) / plot_h) / 2
x_range = [mid_x - half_span * plot_w, mid_x + half_span * plot_w]
y_range = [mid_y - half_span * plot_h, mid_y + half_span * plot_h]
px_per_unit = plot_w / (x_range[1] - x_range[0])
diameters = 2 * radii * px_per_unit

# Label ink per fill: the darker or lighter ink with the higher WCAG contrast
fills = [IMPRINT_PALETTE[i] for i in group_idx]
rgb = np.array([[int(c[k : k + 2], 16) / 255 for k in (1, 3, 5)] for c in fills])
lin = np.where(rgb <= 0.03928, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
fill_lum = lin @ np.array([0.2126, 0.7152, 0.0722])
ink_lum = {DARK_LABEL: 0.0098, LIGHT_LABEL: 0.86}
label_ink = [max(ink_lum, key=lambda k: (max(L, ink_lum[k]) + 0.05) / (min(L, ink_lum[k]) + 0.05)) for L in fill_lum]

# Labels: name and value when both fit inside the circle, name alone when only it fits, none otherwise
amounts = [f"${v / 1e6:.1f}M" if v >= 1e6 else f"${v / 1e3:.0f}K" for v in values]
shares = values / values.sum() * 100
font_px = np.clip(diameters * 0.13, 8, 11)
labels = []
for i in range(n):
    name_w = len(df[DEPARTMENT].iloc[i]) * font_px[i] * 0.55
    if name_w <= diameters[i] * 0.85 and diameters[i] > 62:
        labels.append(f"<b>{df[DEPARTMENT].iloc[i]}</b><br>{amounts[i]}")
    elif name_w <= diameters[i] * 0.85:
        labels.append(f"<b>{df[DEPARTMENT].iloc[i]}</b>")
    else:
        labels.append("")

fig = go.Figure()
for g, group in enumerate(groups):
    idx = np.flatnonzero(group_idx == g)
    fig.add_trace(
        go.Scatter(
            x=pos[idx, 0],
            y=pos[idx, 1],
            mode="markers+text",
            name=group,
            marker={
                "size": diameters[idx],
                "sizemode": "diameter",
                "color": IMPRINT_PALETTE[g],
                "opacity": 1,
                "line": {"color": PAGE_BG, "width": 2},
            },
            text=[labels[i] for i in idx],
            textposition="middle center",
            textfont={"size": [float(font_px[i]) for i in idx], "color": [label_ink[i] for i in idx]},
            customdata=[[df[DEPARTMENT].iloc[i], amounts[i], f"{shares[i]:.1f}"] for i in idx],
            hovertemplate="<b>%{customdata[0]}</b> (%{fullData.name})<br>"
            + f"{BUDGET}: "
            + "%{customdata[1]}<br>Share: %{customdata[2]}%<extra></extra>",
        )
    )

title_text = "Department Budgets · bubble-packed · python · plotly · anyplot.ai"
fig.update_layout(
    autosize=False,
    width=fig_w,
    height=fig_h,
    title={"text": title_text, "font": {"size": 15, "color": INK}, "x": 0.5, "xanchor": "center"},
    xaxis={"visible": False, "range": x_range},
    yaxis={"visible": False, "range": y_range, "scaleanchor": "x", "scaleratio": 1},
    template="plotly_white",
    font={"color": INK},
    legend={
        "title": {"text": DIVISION, "font": {"size": 12, "color": INK}},
        "font": {"size": 12, "color": INK_SOFT},
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "orientation": "h",
        "yanchor": "top",
        "y": -0.01,
        "xanchor": "center",
        "x": 0.5,
        "itemsizing": "constant",
    },
    margin={"l": m_l, "r": m_r, "t": m_t, "b": m_b},
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
)

fig.write_image(f"plot-{THEME}.png", width=fig_w, height=fig_h, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn", full_html=True)
