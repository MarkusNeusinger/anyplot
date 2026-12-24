"""anyplot.ai
scatter-ashby-material: Ashby Material Selection Chart
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from scipy.spatial import ConvexHull


# Theme tokens (Imprint palette — see prompts/default-style-guide.md)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"
MINOR_GRID = "rgba(26,26,23,0.07)" if THEME == "light" else "rgba(240,239,232,0.07)"
GUIDE_LINE = "rgba(26,26,23,0.20)" if THEME == "light" else "rgba(240,239,232,0.20)"

# Imprint palette: all eight positions, one per family in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
SYMBOLS = ["circle", "square", "diamond", "triangle-up", "cross", "star", "x", "hexagon"]  # redundant shape per family
GUIDE_VALUES = [0.1, 1, 10, 100]  # E/rho levels of the guide lines, GPa·m³/Mg
HULL_PAD = 0.06  # envelope padding beyond the outermost points, in decades
# Where each family name sits relative to its envelope: top, bottom, left or right
FAMILY_SIDE = {
    "Metals": "bottom",
    "Ceramics": "top",
    "Polymers": "bottom",
    "Composites": "left",
    "Elastomers": "right",
    "Foams": "bottom",
    "Natural Materials": "left",
}
# Where each well-known material's name sits relative to its point
LANDMARK_SIDE = {
    "Steel": "right",
    "Tungsten": "right",
    "Diamond": "right",
    "Alumina": "right",
    "Concrete": "right",
    "Polyethylene": "left",
    "Natural rubber": "right",
    "Balsa": "top",
    "Cork": "right",
    "Rigid PU foam": "right",
    "Bamboo": "right",
}

# Columns: set these to your table's column names
MATERIAL = "Material"  # role: material
FAMILY = "Material Family"  # role: family
DENSITY = "Density (kg/m³)"  # role: property_x
MODULUS = "Young's Modulus (GPa)"  # role: property_y
LANDMARK = "Landmark"  # role: landmark

# Data: replace this block with your own table, for example df = pd.read_csv("materials.csv")
# Typical rounded handbook values: material, family, density in kg/m³, Young's modulus in GPa
rows_data = [
    ("Magnesium", "Metals", 1740, 45),
    ("Aluminum", "Metals", 2700, 70),
    ("Titanium", "Metals", 4500, 116),
    ("Tin", "Metals", 7300, 50),
    ("Zinc", "Metals", 7100, 90),
    ("Cast iron", "Metals", 7200, 110),
    ("Steel", "Metals", 7850, 210),
    ("Stainless steel", "Metals", 8000, 193),
    ("Brass", "Metals", 8500, 100),
    ("Bronze", "Metals", 8800, 110),
    ("Nickel", "Metals", 8900, 200),
    ("Copper", "Metals", 8960, 120),
    ("Silver", "Metals", 10500, 83),
    ("Molybdenum", "Metals", 10200, 330),
    ("Lead", "Metals", 11340, 16),
    ("Gold", "Metals", 19300, 79),
    ("Tungsten", "Metals", 19250, 410),
    ("Fused silica", "Ceramics", 2200, 72),
    ("Glass", "Ceramics", 2500, 70),
    ("Porcelain", "Ceramics", 2400, 70),
    ("Concrete", "Ceramics", 2400, 30),
    ("Brick", "Ceramics", 2000, 20),
    ("Boron carbide", "Ceramics", 2500, 450),
    ("Silicon carbide", "Ceramics", 3200, 410),
    ("Silicon nitride", "Ceramics", 3200, 300),
    ("Diamond", "Ceramics", 3500, 1050),
    ("Magnesia", "Ceramics", 3580, 300),
    ("Alumina", "Ceramics", 3900, 370),
    ("Zirconia", "Ceramics", 6000, 205),
    ("Polypropylene", "Polymers", 900, 1.3),
    ("Polyethylene", "Polymers", 950, 0.8),
    ("ABS", "Polymers", 1050, 2.3),
    ("Polystyrene", "Polymers", 1050, 3.3),
    ("Nylon 6,6", "Polymers", 1140, 3),
    ("PMMA", "Polymers", 1180, 3),
    ("Polycarbonate", "Polymers", 1200, 2.4),
    ("Epoxy", "Polymers", 1200, 3),
    ("PEEK", "Polymers", 1300, 3.8),
    ("PET", "Polymers", 1380, 2.8),
    ("PVC", "Polymers", 1400, 3),
    ("PTFE", "Polymers", 2200, 0.5),
    ("Kevlar-epoxy", "Composites", 1380, 40),
    ("CFRP", "Composites", 1550, 70),
    ("Carbon-epoxy UD", "Composites", 1600, 130),
    ("GFRP", "Composites", 1900, 25),
    ("Glass-polyester", "Composites", 1800, 15),
    ("Boron-epoxy", "Composites", 2000, 210),
    ("Al-SiC", "Composites", 2900, 110),
    ("EPDM rubber", "Elastomers", 860, 0.0008),
    ("Butyl rubber", "Elastomers", 920, 0.001),
    ("Natural rubber", "Elastomers", 920, 0.0015),
    ("Silicone rubber", "Elastomers", 1100, 0.003),
    ("Nitrile rubber", "Elastomers", 1000, 0.004),
    ("Neoprene", "Elastomers", 1230, 0.0007),
    ("Polyurethane elastomer", "Elastomers", 1200, 0.02),
    ("Flexible PU foam", "Foams", 50, 0.002),
    ("Polyethylene foam", "Foams", 40, 0.01),
    ("Polystyrene foam", "Foams", 30, 0.005),
    ("Phenolic foam", "Foams", 50, 0.03),
    ("Rigid PU foam", "Foams", 100, 0.05),
    ("PVC foam", "Foams", 100, 0.1),
    ("Aluminum foam", "Foams", 300, 1.5),
    ("Balsa", "Natural Materials", 160, 3.7),
    ("Cork", "Natural Materials", 180, 0.03),
    ("Spruce", "Natural Materials", 450, 10),
    ("Pine", "Natural Materials", 520, 9),
    ("Teak", "Natural Materials", 650, 12),
    ("Oak", "Natural Materials", 700, 12),
    ("Bamboo", "Natural Materials", 700, 17),
    ("Beech", "Natural Materials", 720, 14),
    ("Leather", "Natural Materials", 950, 0.2),
    ("Silk", "Natural Materials", 1300, 10),
]
df = pd.DataFrame(rows_data, columns=[MATERIAL, FAMILY, DENSITY, MODULUS])
df[LANDMARK] = df[MATERIAL].isin(LANDMARK_SIDE)

# Plot
fig = go.Figure()

# Axis limits: a little outside the data, in log space, with headroom for the labels
log_d_all, log_m_all = np.log10(df[DENSITY]), np.log10(df[MODULUS])
x_range = [log_d_all.min() - 0.25, log_d_all.max() + 0.25]
y_range = [log_m_all.min() - 0.45, log_m_all.max() + 0.3]

# Performance index guide lines: E/rho = constant (lightweight stiffness), drawn first so they lie below the regions
density_line = 10 ** np.array(x_range)
for gv in GUIDE_VALUES:
    modulus_line = gv * density_line / 1000
    fig.add_trace(
        go.Scatter(
            x=density_line,
            y=modulus_line,
            mode="lines",
            line={"color": GUIDE_LINE, "width": 1.2, "dash": "dot"},
            showlegend=False,
            hoverinfo="skip",
        )
    )

SIDE_ANCHOR = {
    "top": {"xanchor": "center", "yanchor": "bottom", "xshift": 0, "yshift": 8},
    "bottom": {"xanchor": "center", "yanchor": "top", "xshift": 0, "yshift": -8},
    "left": {"xanchor": "right", "yanchor": "middle", "xshift": -8, "yshift": 0},
    "right": {"xanchor": "left", "yanchor": "middle", "xshift": 8, "yshift": 0},
}

for i, (family, rows) in enumerate(df.groupby(FAMILY, sort=False)):
    rows = rows.dropna(subset=[DENSITY, MODULUS])
    d = rows[DENSITY].to_numpy()
    m = rows[MODULUS].to_numpy()
    color = IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]
    r_val, g_val, b_val = (int(color[k : k + 2], 16) for k in (1, 3, 5))
    fill_color = f"rgba({r_val}, {g_val}, {b_val}, 0.15)"

    # Convex hull envelope for each family region
    log_pts = np.column_stack([np.log10(d), np.log10(m)])
    hull = ConvexHull(log_pts)
    hull_pts = log_pts[np.append(hull.vertices, hull.vertices[0])]
    # Pad the hull outward from its centroid so the envelope encloses the marker outlines
    offsets = hull_pts - log_pts.mean(axis=0)
    hull_pts = hull_pts + HULL_PAD * offsets / np.linalg.norm(offsets, axis=1, keepdims=True)
    fig.add_trace(
        go.Scatter(
            x=10 ** hull_pts[:, 0],
            y=10 ** hull_pts[:, 1],
            mode="lines",
            line={"color": color, "width": 2},
            fill="toself",
            fillcolor=fill_color,
            showlegend=False,
            hoverinfo="skip",
        )
    )

    # Scatter points — small, with a distinct shape per family (7 series requires redundant encoding)
    e_over_rho = m / (d / 1000)
    fig.add_trace(
        go.Scatter(
            x=d,
            y=m,
            mode="markers",
            name=family,
            showlegend=False,
            marker={
                "size": 7,
                "color": color,
                "symbol": SYMBOLS[i % len(SYMBOLS)],
                "line": {"width": 1, "color": PAGE_BG},
                "opacity": 0.9,
            },
            text=rows[MATERIAL],
            customdata=e_over_rho,
            hovertemplate=(
                "<b>%{text}</b><br>"
                f"{DENSITY}: " + "%{x:.0f}<br>"
                f"{MODULUS}: " + "%{y:.3g}<br>"
                "E/ρ: %{customdata:.3g} GPa·m³/Mg"
                "<extra></extra>"
            ),
        )
    )

    # Family name beside its envelope, tied to it by place; the names replace a legend
    side = FAMILY_SIDE.get(family, "top")
    top_idx = hull_pts[:, 1].argmax()
    bottom_idx = hull_pts[:, 1].argmin()
    left_idx = hull_pts[:, 0].argmin()
    right_idx = hull_pts[:, 0].argmax()
    anchor_x, anchor_y = {
        "top": (log_pts[:, 0].mean(), hull_pts[top_idx, 1]),
        "bottom": (log_pts[:, 0].mean(), hull_pts[bottom_idx, 1]),
        "left": (hull_pts[left_idx, 0], hull_pts[left_idx, 1]),
        "right": (hull_pts[right_idx, 0], hull_pts[right_idx, 1]),
    }[side]
    fig.add_annotation(
        x=anchor_x,
        y=anchor_y,
        xref="x",
        yref="y",
        text=f"<b>{family}</b>",
        showarrow=False,
        font={"size": 13, "color": color if THEME == "dark" else INK, "family": "Arial, Helvetica, sans-serif"},
        bgcolor=ELEVATED_BG,
        borderpad=4,
        bordercolor=color,
        borderwidth=1.5,
        xanchor=SIDE_ANCHOR[side]["xanchor"],
        yanchor=SIDE_ANCHOR[side]["yanchor"],
        xshift=SIDE_ANCHOR[side]["xshift"],
        yshift=SIDE_ANCHOR[side]["yshift"],
    )

# Well-known materials named at their points, subordinate to the family names
for _, row in df[df[LANDMARK]].iterrows():
    fig.add_annotation(
        x=np.log10(row[DENSITY]),
        y=np.log10(row[MODULUS]),
        xref="x",
        yref="y",
        text=row[MATERIAL],
        showarrow=False,
        font={"size": 10, "color": INK_SOFT, "family": "Arial, Helvetica, sans-serif"},
        xanchor=SIDE_ANCHOR[LANDMARK_SIDE.get(row[MATERIAL], "right")]["xanchor"],
        yanchor=SIDE_ANCHOR[LANDMARK_SIDE.get(row[MATERIAL], "right")]["yanchor"],
        xshift=SIDE_ANCHOR[LANDMARK_SIDE.get(row[MATERIAL], "right")]["xshift"] * 0.7,
        yshift=SIDE_ANCHOR[LANDMARK_SIDE.get(row[MATERIAL], "right")]["yshift"],
    )

# Guide line label: the index and its unit once for all lines, on the E/rho = 1 line near the right edge
fig.add_annotation(
    x=x_range[0] + 1.1,
    y=x_range[0] + 1.1 - 3 + np.log10(GUIDE_VALUES[-1]),
    xref="x",
    yref="y",
    text="<i>E/ρ = const (GPa·m³/Mg)</i>",
    showarrow=False,
    xanchor="left",
    yanchor="bottom",
    font={"size": 10, "color": INK_SOFT, "family": "Arial, Helvetica, sans-serif"},
    textangle=-14,
)

# Title length scaling (floor 11px per plotly family rule)
title = "scatter-ashby-material · python · plotly · anyplot.ai"
title_fontsize = max(11, round(16 * min(1.0, 67 / len(title))))

# Layout — canvas 800×450 @ scale=4 → 3200×1800
fig.update_layout(
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    template="plotly_white",
    margin={"l": 70, "r": 20, "t": 50, "b": 55},
    showlegend=False,
    title={
        "text": title,
        "font": {"size": title_fontsize, "color": INK, "family": "Arial, Helvetica, sans-serif"},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={
        "title": {"text": DENSITY, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "type": "log",
        "showgrid": True,
        "gridcolor": GRID,
        "gridwidth": 1,
        "showline": True,
        "linecolor": INK_SOFT,
        "linewidth": 1,
        "mirror": False,
        "range": x_range,
        "tickmode": "array",
        "tickvals": 10.0 ** np.arange(np.ceil(x_range[0]), x_range[1] + 1e-9),
        "ticktext": [
            "%g" % v if v < 1e4 else "%gk" % (v / 1e3)
            for v in 10.0 ** np.arange(np.ceil(x_range[0]), x_range[1] + 1e-9)
        ],
        "minor": {"showgrid": True, "gridcolor": MINOR_GRID, "dtick": "D1"},
        "zerolinecolor": INK_SOFT,
    },
    yaxis={
        "title": {"text": MODULUS, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "type": "log",
        "showgrid": True,
        "gridcolor": GRID,
        "gridwidth": 1,
        "showline": True,
        "linecolor": INK_SOFT,
        "linewidth": 1,
        "mirror": False,
        "range": y_range,
        "tickmode": "array",
        "tickvals": 10.0 ** np.arange(np.ceil(y_range[0]), y_range[1] + 1e-9),
        "ticktext": [
            "%g" % v if v < 1e4 else "%gk" % (v / 1e3)
            for v in 10.0 ** np.arange(np.ceil(y_range[0]), y_range[1] + 1e-9)
        ],
        "minor": {"showgrid": True, "gridcolor": MINOR_GRID, "dtick": "D1"},
        "zerolinecolor": INK_SOFT,
    },
    font={"family": "Arial, Helvetica, sans-serif", "color": INK},
)

# Save — canvas: 3200×1800 (landscape)
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
