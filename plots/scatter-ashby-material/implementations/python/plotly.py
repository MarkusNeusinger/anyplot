""" anyplot.ai
scatter-ashby-material: Ashby Material Selection Chart
Library: plotly 7.1.0 | Python 3.14.11
Quality: 88/100 | Updated: 2026-12-24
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
GUIDE_VALUES = [0.1, 1, 10, 100]  # E/rho levels of the guide lines, in GPa·m³/Mg
HULL_PAD = 0.06  # envelope padding beyond the outermost points, in decades
MARKER_SIZE = 7
GUIDE_LABEL_X = [3.9, 3.86, 1.7, 1.85]  # log10 density where each guide label sits
GUIDE_LABEL_LIFT = 0.17  # decades above the line
PLOT_PX = (700, 350)  # approximate inner plot size in px, used to match label angles to the guide slope
# Family label placement: side of its envelope
LABEL_SIDE = {
    "Metals": "below",
    "Ceramics": "above",
    "Polymers": "right",
    "Composites": "upper-left",
    "Elastomers": "right",
    "Foams": "below",
    "Natural Materials": "below",
}
# Landmark name placement: side of its point
LANDMARK_SIDE = {"HDPE": "below", "Steel": "above"}
# Landmarks inside the crowded Metals/Ceramics/Composites overlap: label offset in px, tied back by a leader
LANDMARK_LEADER = {"Aluminum": (22, 52), "CFRP": (-48, -34)}

# Columns: set these to your table's column names
MATERIAL = "Material"  # role: material
FAMILY = "Material Family"  # role: family
DENSITY = "Density (kg/m³)"  # role: property_x
MODULUS = "Young's Modulus (GPa)"  # role: property_y
LANDMARK = "Landmark"  # role: landmark

# Data: replace this block with your own table, for example df = pd.read_csv("materials.csv")
# Typical rounded handbook values: material, family, density (kg/m³), Young's modulus (GPa), landmark
materials = [
    ("Magnesium", "Metals", 1740, 45, False),
    ("Aluminum", "Metals", 2700, 70, True),
    ("Titanium", "Metals", 4500, 116, False),
    ("Zinc", "Metals", 7100, 90, False),
    ("Cast iron", "Metals", 7200, 110, False),
    ("Tin", "Metals", 7300, 50, False),
    ("Steel", "Metals", 7850, 210, True),
    ("Brass", "Metals", 8500, 100, False),
    ("Nickel", "Metals", 8900, 200, False),
    ("Copper", "Metals", 8960, 120, False),
    ("Molybdenum", "Metals", 10200, 330, False),
    ("Silver", "Metals", 10500, 83, False),
    ("Lead", "Metals", 11340, 16, False),
    ("Tungsten", "Metals", 19300, 410, True),
    ("Gold", "Metals", 19300, 79, False),
    ("Concrete", "Ceramics", 2400, 30, False),
    ("Soda-lime glass", "Ceramics", 2500, 70, False),
    ("Porcelain", "Ceramics", 2400, 70, False),
    ("Boron carbide", "Ceramics", 2500, 450, False),
    ("Diamond", "Ceramics", 3500, 1050, True),
    ("Silicon carbide", "Ceramics", 3200, 410, False),
    ("Silicon nitride", "Ceramics", 3200, 300, False),
    ("Alumina", "Ceramics", 3900, 370, False),
    ("Zirconia", "Ceramics", 5700, 200, False),
    ("HDPE", "Polymers", 950, 0.8, True),
    ("Polypropylene", "Polymers", 905, 1.5, False),
    ("ABS", "Polymers", 1050, 2.3, False),
    ("Polystyrene", "Polymers", 1050, 3.2, False),
    ("Nylon 6,6", "Polymers", 1140, 3.0, False),
    ("PMMA", "Polymers", 1180, 3.0, False),
    ("Polycarbonate", "Polymers", 1200, 2.4, False),
    ("Epoxy", "Polymers", 1200, 3.0, False),
    ("PEEK", "Polymers", 1300, 3.8, False),
    ("PVC", "Polymers", 1400, 3.0, False),
    ("PTFE", "Polymers", 2150, 0.5, False),
    ("Kevlar-epoxy", "Composites", 1350, 40, False),
    ("Carbon fiber (quasi-isotropic)", "Composites", 1550, 55, False),
    ("CFRP", "Composites", 1600, 120, True),
    ("Glass-epoxy", "Composites", 1850, 22, False),
    ("GFRP", "Composites", 1900, 25, False),
    ("Boron-epoxy", "Composites", 2000, 200, False),
    ("SiC-aluminum", "Composites", 2900, 110, False),
    ("Butyl rubber", "Elastomers", 920, 0.001, False),
    ("Natural rubber", "Elastomers", 920, 0.002, True),
    ("EPDM", "Elastomers", 860, 0.004, False),
    ("Silicone rubber", "Elastomers", 1100, 0.005, False),
    ("Nitrile rubber", "Elastomers", 1000, 0.005, False),
    ("Neoprene", "Elastomers", 1230, 0.01, False),
    ("Polyurethane elastomer", "Elastomers", 1200, 0.02, False),
    ("Polystyrene foam", "Foams", 30, 0.01, False),
    ("Polyethylene foam", "Foams", 35, 0.02, False),
    ("Flexible PU foam", "Foams", 50, 0.005, False),
    ("Rigid PU foam", "Foams", 60, 0.05, False),
    ("Phenolic foam", "Foams", 100, 0.05, False),
    ("Glass foam", "Foams", 130, 0.5, False),
    ("Aluminum foam", "Foams", 400, 1.0, False),
    ("Cork", "Natural Materials", 180, 0.03, True),
    ("Balsa", "Natural Materials", 150, 3.0, True),
    ("Spruce", "Natural Materials", 450, 10, False),
    ("Pine", "Natural Materials", 500, 9, False),
    ("Plywood", "Natural Materials", 600, 8, False),
    ("Ash", "Natural Materials", 690, 12, False),
    ("Oak", "Natural Materials", 700, 12, False),
    ("Bamboo", "Natural Materials", 700, 18, False),
    ("Silk", "Natural Materials", 1300, 10, False),
    ("Cortical bone", "Natural Materials", 1900, 18, False),
]
df = pd.DataFrame(materials, columns=[MATERIAL, FAMILY, DENSITY, MODULUS, LANDMARK])

# Plot
fig = go.Figure()
label_points = []  # landmark labels and family labels are added after the traces

for i, (family, rows) in enumerate(df.groupby(FAMILY, sort=False)):
    rows = rows.dropna(subset=[DENSITY, MODULUS])
    d = rows[DENSITY].to_numpy()
    m = rows[MODULUS].to_numpy()
    color = IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]
    r_val, g_val, b_val = (int(color[k : k + 2], 16) for k in (1, 3, 5))
    fill_color = f"rgba({r_val}, {g_val}, {b_val}, 0.18)"

    # Convex hull envelope for each family region
    log_pts = np.column_stack([np.log10(d), np.log10(m)])
    hull = ConvexHull(log_pts) if len(rows) >= 3 else None
    hull_indices = np.append(hull.vertices, hull.vertices[0]) if hull is not None else []
    # Pad the hull outward from its centroid so the envelope encloses the marker outlines
    hull_pts = log_pts[hull_indices]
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

    # Scatter points: distinct shape per family (7 series requires redundant encoding)
    e_over_rho = m / (d / 1000)
    fig.add_trace(
        go.Scatter(
            x=d,
            y=m,
            mode="markers",
            name=family,
            legendgroup=family,
            showlegend=False,
            marker={
                "size": MARKER_SIZE,
                "color": color,
                "symbol": SYMBOLS[i % len(SYMBOLS)],
                "line": {"width": 1, "color": PAGE_BG},
                "opacity": 0.95,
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

    # Family label beside its envelope, tied to it by place; the label cards are the color key
    side = LABEL_SIDE.get(family, "above")
    hx, hy = hull_pts[:, 0], hull_pts[:, 1]
    anchor_x = {
        "above": hx[hy.argmax()],
        "below": hx[hy.argmin()],
        "right": hx.max(),
        "left": hx.min(),
        "upper-left": hx.min(),
    }[side]
    anchor_y = {
        "above": hy.max(),
        "below": hy.min(),
        "right": hy[hx.argmax()],
        "left": hy[hx.argmin()],
        "upper-left": hy[hx.argmin()],
    }[side]
    fig.add_annotation(
        x=anchor_x,
        y=anchor_y,
        xanchor={"left": "right", "upper-left": "right", "right": "left"}.get(side, "center"),
        yanchor={"above": "bottom", "upper-left": "bottom", "below": "top"}.get(side, "middle"),
        xshift={"left": -6, "upper-left": -2, "right": 6}.get(side, 0),
        yshift={"above": 5, "upper-left": 5, "below": -5}.get(side, 0),
        xref="x",
        yref="y",
        text=f"<b>{family}</b>",
        showarrow=False,
        font={"size": 12, "color": INK, "family": "Arial, Helvetica, sans-serif"},
        bgcolor=ELEVATED_BG,
        borderpad=4,
        bordercolor=INK_SOFT,
        borderwidth=1,
    )

    # Names of the few well-known materials, in tick-size text beside their points
    for _, row in rows[rows[LANDMARK]].iterrows():
        if row[MATERIAL] in LANDMARK_LEADER:
            ax, ay = LANDMARK_LEADER[row[MATERIAL]]
            fig.add_annotation(
                x=np.log10(row[DENSITY]),
                y=np.log10(row[MODULUS]),
                xref="x",
                yref="y",
                ax=ax,
                ay=ay,
                text=row[MATERIAL],
                showarrow=True,
                arrowhead=0,
                arrowwidth=0.8,
                arrowcolor=INK_SOFT,
                standoff=5,
                font={"size": 10, "color": INK, "family": "Arial, Helvetica, sans-serif"},
            )
            continue
        side = LANDMARK_SIDE.get(row[MATERIAL], "right")
        fig.add_annotation(
            x=np.log10(row[DENSITY]),
            y=np.log10(row[MODULUS]),
            xanchor={"left": "right", "right": "left"}.get(side, "center"),
            yanchor={"above": "bottom", "below": "top"}.get(side, "middle"),
            xshift={"left": -7, "right": 7}.get(side, 0),
            yshift={"above": 6, "below": -6}.get(side, 0),
            xref="x",
            yref="y",
            text=row[MATERIAL],
            showarrow=False,
            font={"size": 10, "color": INK, "family": "Arial, Helvetica, sans-serif"},
        )

# Axis limits: a little outside the data, in log space
log_d_all, log_m_all = np.log10(df[DENSITY]), np.log10(df[MODULUS])
x_range = [log_d_all.min() - 0.25, log_d_all.max() + 0.25]
y_range = [log_m_all.min() - 0.25, log_m_all.max() + 0.25]

# On-screen slope of a constant E/rho line (one decade up per decade right), for the label angle
slope_deg = -np.degrees(np.arctan((PLOT_PX[1] / (y_range[1] - y_range[0])) / (PLOT_PX[0] / (x_range[1] - x_range[0]))))

# Performance index guide lines: E/rho = constant (lightweight stiffness), in GPa·m³/Mg
density_line = 10 ** np.array(x_range)
for k, gv in enumerate(GUIDE_VALUES):
    fig.add_trace(
        go.Scatter(
            x=density_line,
            y=gv * density_line / 1000,
            mode="lines",
            line={"color": GUIDE_LINE, "width": 1.2, "dash": "dot"},
            showlegend=False,
            hoverinfo="skip",
        )
    )
    # Value label above its line, clear of the line, at its own spot along it
    lx = GUIDE_LABEL_X[k]
    fig.add_annotation(
        x=lx,
        y=np.log10(gv) + lx - 3 + GUIDE_LABEL_LIFT,
        xref="x",
        yref="y",
        text=f"E/ρ = {gv:g}" + (" GPa·m³/Mg" if k == len(GUIDE_VALUES) - 1 else ""),
        showarrow=False,
        font={"size": 10, "color": INK_SOFT, "family": "Arial, Helvetica, sans-serif"},
        textangle=slope_deg,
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
    margin={"l": 80, "r": 30, "t": 50, "b": 55},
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
        "dtick": 1,
        "minor": {"showgrid": True, "gridcolor": MINOR_GRID},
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
        "dtick": 1,
        "minor": {"showgrid": True, "gridcolor": MINOR_GRID},
        "zerolinecolor": INK_SOFT,
    },
    font={"family": "Arial, Helvetica, sans-serif", "color": INK},
)

# Save — canvas: 3200×1800 (landscape)
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
