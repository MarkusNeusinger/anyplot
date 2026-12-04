"""anyplot.ai
scatter-complex-plane: Complex Plane Visualization (Argand Diagram)
Library: plotly 6.7.0 | Python 3.13.13
Quality: pending | Updated: 2026-06-02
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
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
SYMBOLS = ["circle", "diamond", "square", "triangle-up"]

# Constants
UNIT_RADIUS = 1.0  # the reference circle of an Argand diagram


def rect_form(re, im):
    """Rectangular form a+bi with true minus signs."""
    re, im = round(re, 2) + 0.0, round(im, 2) + 0.0  # + 0.0 turns -0.0 into 0.0
    sign = "−" if im < 0 else "+"
    return f"{re:.2f}".replace("-", "−") + f"{sign}{abs(im):.2f}i"


def label_offset(deg, gap):
    """Pixel offset, anchors and the angle the label sits at; axis-aligned points swing off the zero lines."""
    place = deg + 20 if round(deg) % 90 == 0 else deg
    dx, dy = np.cos(np.radians(place)), np.sin(np.radians(place))
    xanchor = "left" if dx > 0.3 else "right" if dx < -0.3 else "center"
    yanchor = "bottom" if dy > 0.3 else "top" if dy < -0.3 else "middle"
    return xanchor, yanchor, gap * dx, gap * dy


# Columns: set these to your table's column names
REAL = "Re(z)"  # role: real
IMAGINARY = "Im(z)"  # role: imaginary
LABEL = "Point"  # role: label
SERIES = "Series"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("points.csv")
n_roots = 8
roots = np.exp(2j * np.pi * np.arange(n_roots) / n_roots)  # 8th roots of unity, omega = e^(2*pi*i/8)
root_names = ["1", "ω", "i", "ω³", "−1", "ω⁵", "−i", "ω⁷"]
z0 = 0.88 * np.exp(1j * np.pi / 6)  # rotate 30° and contract by 0.88 per step
n_spiral = 12
spiral = z0 ** np.arange(n_spiral)
df = pd.DataFrame(
    {
        REAL: np.concatenate([roots.real, spiral.real]),
        IMAGINARY: np.concatenate([roots.imag, spiral.imag]),
        LABEL: root_names + [f"z₀^{k}" for k in range(n_spiral)],
        SERIES: ["8th roots of unity"] * n_roots + ["z₀ᵏ, z₀ = 0.88·e^(iπ/6)"] * n_spiral,
    }
)

# Plot: reads only df and the constants above
z = df[REAL] + 1j * df[IMAGINARY]
modulus = z.abs()
phase = np.degrees(np.angle(z))
extent = modulus.max() * 1.45
groups = list(dict.fromkeys(df[SERIES]))
# a point that sits exactly on an earlier one (z₀⁰ = 1 on the root 1) gets no second arrow or label
covered = df.round({REAL: 6, IMAGINARY: 6}).duplicated(subset=[REAL, IMAGINARY]).to_numpy()

fig = go.Figure()

theta = np.linspace(0, 2 * np.pi, 300)
fig.add_trace(
    go.Scatter(
        x=UNIT_RADIUS * np.cos(theta),
        y=UNIT_RADIUS * np.sin(theta),
        mode="lines",
        line={"color": INK_MUTED, "width": 2, "dash": "dash"},
        name=f"Unit circle |z| = {UNIT_RADIUS:g}",
        hoverinfo="skip",
    )
)

for i, group in enumerate(groups):
    rows = np.flatnonzero((df[SERIES] == group).fillna(False).to_numpy(dtype=bool))
    color = IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]
    is_first = i == 0
    if not is_first:  # dotted path through the ordered points
        fig.add_trace(
            go.Scatter(
                x=df[REAL].iloc[rows],
                y=df[IMAGINARY].iloc[rows],
                mode="lines",
                line={"color": color, "width": 1.5, "dash": "dot"},
                hoverinfo="skip",
                showlegend=False,
            )
        )
    for r in rows:
        if covered[r] or np.isnan(modulus.iloc[r]):  # no arrow or label for a duplicate or missing point
            continue
        fig.add_annotation(
            x=df[REAL].iloc[r],
            y=df[IMAGINARY].iloc[r],
            ax=0,
            ay=0,
            xref="x",
            yref="y",
            axref="x",
            ayref="y",
            showarrow=True,
            arrowhead=3,
            arrowsize=1.2 if is_first else 0.9,
            arrowwidth=2.2 if is_first else 1.2,
            arrowcolor=color,
            opacity=0.65 if is_first else 0.5,
        )
        xanchor, yanchor, xs, ys = label_offset(phase[r] % 360, 11 if is_first else 9)
        name = f"<b>{df[LABEL].iloc[r]}</b><br>" if is_first else ""
        fig.add_annotation(
            x=df[REAL].iloc[r],
            y=df[IMAGINARY].iloc[r],
            text=f"{name}{rect_form(df[REAL].iloc[r], df[IMAGINARY].iloc[r])}",
            showarrow=False,
            bgcolor=PAGE_BG,
            borderpad=1,
            font={"size": 11 if is_first else 9, "color": color if is_first else INK_SOFT},
            xanchor=xanchor,
            yanchor=yanchor,
            xshift=xs,
            yshift=ys,
        )
    fig.add_trace(
        go.Scatter(
            x=df[REAL].iloc[rows],
            y=df[IMAGINARY].iloc[rows],
            mode="markers",
            marker={
                "size": [16] * len(rows) if is_first else [max(7, round(16 - 0.75 * j)) for j in range(len(rows))],
                "color": color,
                "line": {"color": PAGE_BG, "width": 2.5},
                "symbol": SYMBOLS[i % len(SYMBOLS)],
            },
            name=group,
            customdata=np.column_stack([df[LABEL].iloc[rows], modulus.iloc[rows], phase[rows]]),
            hovertemplate=(
                "<b>%{customdata[0]}</b><br>"
                f"{REAL}: %{{x:.4f}}<br>{IMAGINARY}: %{{y:.4f}}<br>"
                "|z| = %{customdata[1]:.4f}<br>"
                "arg(z) = %{customdata[2]:.1f}°"
                f"<extra>{group}</extra>"
            ),
        )
    )

title_str = "scatter-complex-plane · python · plotly · anyplot.ai"
title_fs = max(11, round(16 * 67 / len(title_str))) if len(title_str) > 67 else 16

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
        "range": [-extent, extent],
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
        "range": [-extent, extent],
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

# Square canvas: 600×600 × scale=4 → 2400×2400 px
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
