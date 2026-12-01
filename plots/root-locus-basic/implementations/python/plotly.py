""" anyplot.ai
root-locus-basic: Root Locus Plot for Control Systems
Library: plotly 7.1.0 | Python 3.14.10
Quality: 88/100 | Updated: 2026-12-01
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"
REF_LINE = "rgba(107,106,99,0.28)" if THEME == "light" else "rgba(168,167,159,0.28)"

# Imprint palette, all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
DAMPING_RATIOS = [0.2, 0.4, 0.6, 0.8]  # reference rays of constant damping ratio
ARROW_POSITIONS = [0.3, 0.65]  # share of each branch's path length inside the view that carries a direction arrow

# Columns: set these to your table's column names
REAL = "Real axis (σ)"  # role: real
IMAG = "Imaginary axis (jω)"  # role: imaginary
GAIN = "Gain K"  # role: gain
BRANCH = "Branch"  # role: branch

# Data: replace this block with your own table, for example df = pd.read_csv("locus.csv")
# Example system G(s) = 1 / (s(s+1)(s+3)); characteristic equation s^3 + 4s^2 + 3s + K = 0
start_poles = np.array([0.0, -1.0, -3.0], dtype=complex)
gains = np.concatenate(
    [
        np.linspace(0, 0.5, 200),
        np.linspace(0.5, 4, 400),
        np.linspace(4, 12, 400),
        np.linspace(12, 50, 300),
        np.linspace(50, 200, 200),
    ]
)
previous = start_poles.copy()
paths = []
for k in gains:
    roots = np.roots([1, 4, 3, k])
    # follow each branch to the nearest unused root of the next gain step
    free = list(range(len(roots)))
    order = []
    for p in previous:
        best = min(free, key=lambda j: abs(roots[j] - p))
        free.remove(best)
        order.append(best)
    previous = roots[order]
    paths.append(previous)
paths = np.array(paths)
df = pd.DataFrame(
    {
        REAL: paths.real.T.ravel(),
        IMAG: paths.imag.T.ravel(),
        GAIN: np.tile(gains, len(start_poles)),
        BRANCH: np.repeat([f"Branch {i + 1} (from s={p.real:g})" for i, p in enumerate(start_poles)], len(gains)),
    }
)

# Plot: reads only df and the constants above
branches = [(name, rows.reset_index(drop=True)) for name, rows in df.groupby(BRANCH, sort=False)]
limit = float(np.ceil(df[IMAG].abs().max()))
step = max(1.0, float(np.ceil(limit / 6)))  # grid and arc spacing that keeps the plane readable at any scale

# Open-loop poles: every branch starts at its pole, at the lowest gain
poles = df[df[GAIN] == df[GAIN].min()]
pole_labels = [f"s={x:g}" for x in poles[REAL]]

fig = go.Figure()

# Real-axis segments of the locus: left of an odd number of real poles
real_poles = np.sort(poles[REAL][poles[IMAG].abs() < 1e-9].to_numpy())[::-1]
edges = np.append(real_poles, -limit)
for hi, lo in zip(edges[0::2], edges[1::2], strict=False):
    fig.add_trace(
        go.Scatter(
            x=[lo, hi],
            y=[0, 0],
            mode="lines",
            line={"width": 7, "color": "rgba(0,158,115,0.18)"},
            showlegend=False,
            hoverinfo="skip",
        )
    )

# Constant damping ratio rays
r_label = limit * 0.95
for zeta in DAMPING_RATIOS:
    x_end = -r_label * zeta
    y_end = r_label * np.sqrt(1 - zeta**2)
    for sign in [1, -1]:
        fig.add_trace(
            go.Scatter(
                x=[0, x_end],
                y=[0, sign * y_end],
                mode="lines",
                line={"width": 1, "color": REF_LINE, "dash": "dash"},
                showlegend=False,
                hoverinfo="skip",
            )
        )
    fig.add_annotation(
        x=x_end, y=y_end, yshift=9, text=f"ζ={zeta}", showarrow=False, font={"size": 10, "color": INK_MUTED}
    )

# Constant natural frequency arcs, labelled just below the real axis
theta = np.linspace(np.pi / 2, np.pi, 100)
for wn in np.arange(step, limit, step):
    for sign in [1, -1]:
        fig.add_trace(
            go.Scatter(
                x=wn * np.cos(theta),
                y=sign * wn * np.sin(theta),
                mode="lines",
                line={"width": 1, "color": REF_LINE, "dash": "dot"},
                showlegend=False,
                hoverinfo="skip",
            )
        )
    fig.add_annotation(
        x=-wn, y=0, yshift=-14, text=f"ωn={wn:g}", showarrow=False, font={"size": 10, "color": INK_MUTED}
    )

# Root locus branches with direction arrows toward increasing gain
for i, (name, rows) in enumerate(branches):
    fig.add_trace(
        go.Scatter(
            x=rows[REAL],
            y=rows[IMAG],
            mode="lines",
            line={"width": 2.5, "color": IMPRINT_PALETTE[i]},
            name=name,
            customdata=rows[GAIN],
            hovertemplate=f"<b>Branch {i + 1}</b><br>σ = %{{x:.3f}}<br>jω = %{{y:.3f}}<br>K = %{{customdata:.2f}}<extra></extra>",
        )
    )
    for frac in ARROW_POSITIONS:
        in_view = (rows[REAL].abs() <= limit) & (rows[IMAG].abs() <= limit)
        seen = rows[in_view].reset_index(drop=True)
        if len(seen) < 2:
            continue
        steps = np.hypot(np.diff(seen[REAL]), np.diff(seen[IMAG]))
        arc = np.concatenate([[0], np.cumsum(steps)])
        idx = max(min(int(np.searchsorted(arc, arc[-1] * frac)), len(seen) - 6), 0)
        x0, y0 = seen[REAL][idx], seen[IMAG][idx]
        dx = seen[REAL].iloc[-1 if len(seen) < 6 else idx + 5] - x0
        dy = seen[IMAG].iloc[-1 if len(seen) < 6 else idx + 5] - y0
        norm = np.hypot(dx, dy)
        if norm > 1e-6:
            fig.add_annotation(
                x=x0,
                y=y0,
                ax=-dx / norm * 25,
                ay=dy / norm * 25,
                xref="x",
                yref="y",
                axref="pixel",
                ayref="pixel",
                showarrow=True,
                arrowhead=3,
                arrowsize=1.8,
                arrowwidth=2,
                arrowcolor=IMPRINT_PALETTE[i],
                text="",
            )

# Open-loop poles (× markers)
fig.add_trace(
    go.Scatter(
        x=poles[REAL],
        y=poles[IMAG],
        mode="markers+text",
        marker={"symbol": "x-thin", "size": 16, "color": INK, "line": {"width": 3, "color": INK}},
        text=pole_labels,
        textposition=[
            "top right" if abs(x) < 1e-9 else "top center" for x in poles[REAL]
        ],  # keep labels off the jω axis line,
        textfont={"size": 10, "color": INK},
        name="Open-loop poles",
        hovertemplate="Pole at s = %{x:.1f}<extra></extra>",
    )
)

# Imaginary-axis crossings: where a branch changes sign in its real part, interpolated between samples
cross_imag, cross_gain = [], []
for _, rows in branches:
    real = rows[REAL].to_numpy()
    for j in np.flatnonzero((real[:-1] < 0) & (real[1:] >= 0)):
        t = -real[j] / (real[j + 1] - real[j])
        cross_imag.append(rows[IMAG][j] + t * (rows[IMAG][j + 1] - rows[IMAG][j]))
        cross_gain.append(rows[GAIN][j] + t * (rows[GAIN][j + 1] - rows[GAIN][j]))
crossings = pd.DataFrame({IMAG: cross_imag, GAIN: cross_gain})
fig.add_trace(
    go.Scatter(
        x=np.zeros(len(crossings)),
        y=crossings[IMAG],
        mode="markers",
        marker={"symbol": "diamond", "size": 14, "color": IMPRINT_PALETTE[4], "line": {"width": 2, "color": PAGE_BG}},
        name=f"jω crossing (K={crossings[GAIN].mean():.0f})",
        customdata=crossings[GAIN],
        hovertemplate="s = %{y:+.3f}j<br>K = %{customdata:.2f} (critical gain)<extra></extra>",
    )
)
if len(crossings):
    top = crossings.loc[crossings[IMAG].idxmax()]
    fig.add_annotation(
        x=0,
        y=top[IMAG],
        text=f"  K={top[GAIN]:.0f}",
        showarrow=True,
        arrowhead=0,
        arrowwidth=1,
        arrowcolor=IMPRINT_PALETTE[4],
        ax=50,
        ay=-20,
        font={"size": 10, "color": IMPRINT_PALETTE[4]},
    )

# Style — square canvas keeps equal axis scaling for the complex plane
fig.update_layout(
    autosize=False,
    title={
        "text": "root-locus-basic · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK, "family": "Arial, sans-serif"},
        "x": 0.5,
        "xanchor": "center",
        "y": 0.975,
    },
    xaxis={
        "title": {"text": REAL, "font": {"size": 12, "color": INK, "family": "Arial, sans-serif"}, "standoff": 12},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "zeroline": True,
        "zerolinewidth": 1.5,
        "zerolinecolor": INK_SOFT,
        "showgrid": True,
        "gridwidth": 1,
        "gridcolor": GRID,
        "range": [-limit, limit],
        "constrain": "domain",
        "dtick": step,
        "linecolor": INK_SOFT,
    },
    yaxis={
        "title": {"text": IMAG, "font": {"size": 12, "color": INK, "family": "Arial, sans-serif"}, "standoff": 12},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "zeroline": True,
        "zerolinewidth": 1.5,
        "zerolinecolor": INK_SOFT,
        "showgrid": True,
        "gridwidth": 1,
        "gridcolor": GRID,
        "range": [-limit, limit],
        "scaleanchor": "x",
        "scaleratio": 1,
        "dtick": step,
        "linecolor": INK_SOFT,
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    legend={
        "font": {"size": 10, "color": INK_SOFT, "family": "Arial, sans-serif"},
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "x": 0.99,
        "y": 0.01,
        "xanchor": "right",
        "yanchor": "bottom",
        "itemsizing": "constant",
    },
    margin={"l": 80, "r": 40, "t": 80, "b": 60},
    hoverlabel={"bgcolor": ELEVATED_BG, "font_size": 12, "bordercolor": INK_SOFT},
)

# Save — square canvas (2400×2400)
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
