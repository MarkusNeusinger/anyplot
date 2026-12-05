""" anyplot.ai
scatter-complex-plane: Complex Plane Visualization (Argand Diagram)
Library: plotly 7.1.0 | Python 3.14.10
Quality: 88/100 | Updated: 2026-12-05
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens — Imprint palette chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: green for the roots of unity, purple for the spiral
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
N_ROOTS = 8  # 8th roots of unity ω = e^(2πi/8)
N_SPIRAL = 12  # powers z₀^0 … z₀^11
SPIRAL_MODULUS = 0.88  # contraction per step
SPIRAL_ANGLE = np.pi / 6  # rotation per step (30°)
ROOT_GROUP = "8th roots of unity"
SPIRAL_GROUP = "z₀ᵏ, z₀ = 0.88·e^(iπ/6)"
ROOT_NAMES = ["1", "ω", "i", "ω³", "−1", "ω⁵", "−i", "ω⁷"]
# Label sides (dx, dy) for the innermost spiral points, where radial placement collides
CROWDED_SIDES = {1: (0, -1), 2: (0, 1), 7: (-1, 0), 8: (0, -1), 9: (1, -3), 10: (0, -1), 11: (1, 0)}


# Helper: rectangular form a+bi with true minus signs
def rect(re, im, sep=""):
    re, im = round(re, 2) + 0.0, round(im, 2) + 0.0  # + 0.0 turns -0.0 into 0.0
    return f"{re:.2f}".replace("-", "−") + sep + ("+" if im >= 0 else "−") + f"{abs(im):.2f}i"


# Columns
REAL = "Re(z)"  # role: real
IMAGINARY = "Im(z)"  # role: imaginary
LABEL = "label"  # role: label

# Data
roots = np.exp(2j * np.pi * np.arange(N_ROOTS) / N_ROOTS)
spiral = (SPIRAL_MODULUS * np.exp(1j * SPIRAL_ANGLE)) ** np.arange(N_SPIRAL)
z = np.concatenate([roots, spiral])
df = pd.DataFrame({REAL: z.real, IMAGINARY: z.imag, LABEL: ROOT_NAMES + [f"z₀^{k}" for k in range(N_SPIRAL)]})


# Plot
LIMIT = df[[REAL, IMAGINARY]].abs().max().max() * 1.45
pts = df.dropna(subset=[REAL, IMAGINARY]).copy()
zs = pts[REAL] + 1j * pts[IMAGINARY]
pts["modulus"] = zs.abs()
pts["phase"] = np.degrees(np.angle(zs))
# The first rows are the roots, the rest follow the spiral; power is the exponent within each series
pts["is_root"] = pts.index < N_ROOTS
pts["power"] = np.where(pts["is_root"], pts.index, pts.index - N_ROOTS)
pts["group"] = np.where(pts["is_root"], ROOT_GROUP, SPIRAL_GROUP)
fig = go.Figure()

# Unit circle reference (dashed)
theta_c = np.linspace(0, 2 * np.pi, 300)
fig.add_trace(
    go.Scatter(
        x=np.cos(theta_c),
        y=np.sin(theta_c),
        mode="lines",
        line={"color": INK_MUTED, "width": 2, "dash": "dash"},
        name="Unit circle |z| = 1",
        hoverinfo="skip",
    )
)

groups = list(pts.groupby("group", sort=False))
colors = {name: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, (name, _) in enumerate(groups)}

# Dotted connecting path through the spiral
for name, rows in groups:
    if name == ROOT_GROUP:
        continue
    fig.add_trace(
        go.Scatter(
            x=rows[REAL],
            y=rows[IMAGINARY],
            mode="lines",
            line={"color": colors[name], "width": 1.5, "dash": "dot"},
            hoverinfo="skip",
            showlegend=False,
        )
    )

# Vector arrow from the origin to every point
for _, row in pts.iterrows():
    is_root = row["is_root"]
    fig.add_annotation(
        x=row[REAL],
        y=row[IMAGINARY],
        ax=0,
        ay=0,
        xref="x",
        yref="y",
        axref="x",
        ayref="y",
        showarrow=True,
        arrowhead=3,
        arrowsize=1.1 if is_root else 0.9,
        arrowwidth=2.2 if is_root else 1.4,
        arrowcolor=colors[row["group"]],
        opacity=0.65 if is_root else 0.55,
    )

# Markers per group
for name, rows in groups:
    is_root = name == ROOT_GROUP
    fig.add_trace(
        go.Scatter(
            x=rows[REAL],
            y=rows[IMAGINARY],
            mode="markers",
            marker={
                "size": 16 if is_root else [max(7, round(16 - k * 0.75)) for k in rows["power"]],
                "color": colors[name],
                "line": {"color": PAGE_BG, "width": 2.5 if is_root else 2},
                "symbol": "circle" if is_root else "diamond",
            },
            name=name,
            customdata=rows[[LABEL, "modulus", "phase"]],
            hovertemplate=(
                "<b>%{customdata[0]}</b><br>"
                "Re: %{x:.4f}<br>Im: %{y:.4f}<br>"
                "|z| = %{customdata[1]:.4f}<br>"
                "arg(z) = %{customdata[2]:.1f}°"
                f"<extra>{name}</extra>"
            ),
        )
    )

# a+bi annotation beside every point, placed away from the origin and off the axes
for _, row in pts.iterrows():
    re, im = row[REAL], row[IMAGINARY]
    is_root = row["is_root"]
    if not is_root and row["power"] == 0:
        continue  # z₀⁰ = 1 is the root "1", labelled once
    ang = np.degrees(np.arctan2(im, re))
    if min(abs(re), abs(im)) < 1e-9:
        # on an axis: step off the zero line (above the real axis, right of the imaginary one)
        dx, dy = (1, int(np.sign(im)) if is_root else 0) if abs(re) < 1e-9 else (int(np.sign(re)), 1)
    else:
        # radially away from the origin, centred where the direction is near vertical or horizontal
        dx = 0 if abs(np.cos(np.radians(ang))) < 0.3 else int(np.sign(re))
        dy = 0 if abs(np.sin(np.radians(ang))) < 0.3 else int(np.sign(im))
    if not is_root and row["power"] in CROWDED_SIDES:
        dx, dy = CROWDED_SIDES[row["power"]]
    text = rect(re, im, "<br>")
    if is_root:
        text = f"<b>{row[LABEL]}</b><br>{rect(re, im)}"
    fig.add_annotation(
        x=re,
        y=im,
        text=text,
        showarrow=False,
        font={"size": 12 if is_root else 10, "color": colors[row["group"]] if is_root else INK_SOFT},
        xanchor={1: "left", -1: "right", 0: "center"}[int(np.sign(dx))],
        yanchor={1: "bottom", -1: "top", 0: "middle"}[int(np.sign(dy))],
        xshift=10 * dx,
        yshift=10 * dy,
    )

# "r = 1" label at 120° on unit circle
fig.add_annotation(
    x=np.cos(np.radians(120)),
    y=np.sin(np.radians(120)),
    text="<i>r</i> = 1",
    showarrow=False,
    font={"size": 12, "color": INK_MUTED},
    xshift=-16,
    yshift=12,
)

# Title — compute font size from character count
title_str = "scatter-complex-plane · python · plotly · anyplot.ai"
n_chars = len(title_str)
default_fs = 16
title_fs = max(11, round(default_fs * 67 / n_chars)) if n_chars > 67 else default_fs

fig.update_layout(
    autosize=False,
    title={
        "text": (
            f"{title_str}<br>"
            f"<sup style='color:{INK_MUTED}; font-weight:normal'>"
            "Argand diagram — 8th roots of unity &amp; inward geometric spiral"
            "</sup>"
        ),
        "font": {"size": title_fs, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={
        "title": {"text": REAL, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "zeroline": True,
        "zerolinewidth": 2,
        "zerolinecolor": INK_SOFT,
        "gridcolor": GRID,
        "linecolor": INK_SOFT,
        "showgrid": True,
        "dtick": 0.5,
        "range": [-LIMIT, LIMIT],
    },
    yaxis={
        "title": {"text": IMAGINARY, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "zeroline": True,
        "zerolinewidth": 2,
        "zerolinecolor": INK_SOFT,
        "gridcolor": GRID,
        "linecolor": INK_SOFT,
        "showgrid": True,
        "scaleanchor": "x",
        "scaleratio": 1,
        "dtick": 0.5,
        "range": [-LIMIT, LIMIT],
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    legend={
        "font": {"size": 10, "color": INK_SOFT},
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "x": 0.01,
        "y": 0.99,
        "xanchor": "left",
        "yanchor": "top",
    },
    margin={"l": 80, "r": 40, "t": 80, "b": 60},
)

# Save — square canvas: 600×600 × scale=4 → 2400×2400 px
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
