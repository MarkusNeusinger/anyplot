"""anyplot.ai
line-parametric: Parametric Curve Plot
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.colors import sample_colorscale
from plotly.subplots import make_subplots


THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint sequential ramp for marks (colored lines and points on the page), per theme
SEQ_MARKS = (
    [[0.0, "#009E73"], [0.687, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#6F7E20"], [0.21, "#009E73"], [1.0, "#CDD9FF"]]
)
START_COLOR, END_COLOR = SEQ_MARKS[0][1], SEQ_MARKS[-1][1]

# Columns: set these to your table's column names
CURVE = "Curve"  # role: extra
FORMULA = "Formula"  # role: extra
T = "t"  # role: t
X = "x(t)"  # role: x
Y = "y(t)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("curves.csv")
n_pts = 2000
t_liss = np.linspace(0, 2 * np.pi, n_pts)
t_spiral = np.linspace(0, 4 * np.pi, n_pts)
df = pd.DataFrame(
    {
        CURVE: ["Lissajous Figure"] * n_pts + ["Archimedean Spiral"] * n_pts,
        FORMULA: ["x = sin(3t), y = sin(2t),  t ∈ [0, 2π]"] * n_pts
        + ["x = t·cos(t), y = t·sin(t),  t ∈ [0, 4π]"] * n_pts,
        T: np.concatenate([t_liss, t_spiral]),
        X: np.concatenate([np.sin(3 * t_liss), t_spiral * np.cos(t_spiral)]),
        Y: np.concatenate([np.sin(2 * t_liss), t_spiral * np.sin(t_spiral)]),
    }
)

# Plot: reads only df and the constants above
curves = [(name, rows) for name, rows in df.groupby(CURVE, sort=False)]

# 100 segment colors sampled along the Imprint marks ramp
n_seg = 200
seg_overlap = 3  # points each segment runs under the next one, so no light seam shows at the joints
seg_colors = sample_colorscale(SEQ_MARKS, np.linspace(0, 1, n_seg).tolist())

fig = make_subplots(
    rows=1,
    cols=len(curves),
    subplot_titles=[f"<b>{name}</b><br><i>{rows[FORMULA].iloc[0]}</i>" for name, rows in curves],
    horizontal_spacing=0.14 / max(len(curves) - 1, 1),
)

# Capture subplot title annotation count before adding data annotations
n_title_anns = len(fig.layout.annotations)

for col_idx, (_, rows) in enumerate(curves, start=1):
    xx, yy, tt = rows[X].to_numpy(), rows[Y].to_numpy(), rows[T].to_numpy()
    n_rows = len(rows)
    seg_size = n_rows // n_seg
    t_max = tt.max()
    t_end_lbl = f"{t_max / np.pi:g}π"
    suffix = "" if col_idx == 1 else str(col_idx)
    xref, yref = f"x{suffix}", f"y{suffix}"
    # Start label above its point on the first panel and below on the second; the end label takes the other side
    start_above = col_idx == 1
    label_gap = 13  # px between the marker center and the label box

    # Gradient line segments sampled from the Imprint ramp
    for i, color in enumerate(seg_colors):
        s = i * seg_size
        e = min(s + seg_size + seg_overlap, n_rows)
        fig.add_trace(
            go.Scatter(
                x=xx[s:e], y=yy[s:e], mode="lines", line=dict(width=3, color=color), showlegend=False, hoverinfo="skip"
            ),
            row=1,
            col=col_idx,
        )

    # Invisible markers for hover + single shared colorbar on far right
    fig.add_trace(
        go.Scatter(
            x=xx,
            y=yy,
            mode="markers",
            marker=dict(
                size=0.1,
                opacity=0,
                color=tt / t_max,
                colorscale=SEQ_MARKS,
                showscale=(col_idx == len(curves)),
                colorbar=dict(
                    title=dict(text="Curve progress (t)", font=dict(size=12, color=INK), side="right"),
                    tickvals=[0.0, 0.5, 1.0],
                    ticktext=["Start", "Midpoint", "End"],
                    tickfont=dict(size=10, color=INK_SOFT),
                    len=0.7,
                    x=1.03,
                    thickness=14,
                    outlinewidth=0,
                    bgcolor=ELEVATED_BG,
                ),
            ),
            hovertemplate="t = %{customdata:.3f} rad<br>x = %{x:.3f}<br>y = %{y:.3f}<extra></extra>",
            customdata=tt,
            showlegend=False,
        ),
        row=1,
        col=col_idx,
    )

    # Start marker (the start of the gradient)
    fig.add_trace(
        go.Scatter(
            x=[xx[0]],
            y=[yy[0]],
            mode="markers",
            marker=dict(size=14, color=START_COLOR, symbol="circle", line=dict(color=PAGE_BG, width=2)),
            showlegend=False,
            hovertemplate="<b>Start</b>: t = 0<extra></extra>",
        ),
        row=1,
        col=col_idx,
    )
    fig.add_annotation(
        x=xx[0],
        y=yy[0],
        text="<b>t = 0</b>",
        showarrow=False,
        xanchor="center",
        yanchor="bottom" if start_above else "top",
        yshift=label_gap if start_above else -label_gap,
        font=dict(size=11, color=INK),
        bgcolor=ELEVATED_BG,
        bordercolor=START_COLOR,
        borderwidth=1,
        borderpad=3,
        xref=xref,
        yref=yref,
    )

    # End marker (the end of the gradient)
    fig.add_trace(
        go.Scatter(
            x=[xx[-1]],
            y=[yy[-1]],
            mode="markers",
            marker=dict(size=14, color=END_COLOR, symbol="square", line=dict(color=PAGE_BG, width=2)),
            showlegend=False,
            hovertemplate=f"<b>End</b>: t = {t_end_lbl}<extra></extra>",
        ),
        row=1,
        col=col_idx,
    )
    fig.add_annotation(
        x=xx[-1],
        y=yy[-1],
        text=f"<b>t = {t_end_lbl}</b>",
        showarrow=False,
        xanchor="center",
        yanchor="top" if start_above else "bottom",
        yshift=-label_gap if start_above else label_gap,
        font=dict(size=11, color=INK),
        bgcolor=ELEVATED_BG,
        bordercolor=END_COLOR,
        borderwidth=1,
        borderpad=3,
        xref=xref,
        yref=yref,
    )

# Apply theme-adaptive INK color to subplot title annotations only
for ann in list(fig.layout.annotations)[:n_title_anns]:
    ann.update(font=dict(size=12, color=INK))

# Layout — canvas: width=800, height=450, scale=4 → 3200×1800 px (landscape)
fig.update_layout(
    title=dict(
        text="line-parametric · python · plotly · anyplot.ai", font=dict(size=16, color=INK), x=0.5, xanchor="center"
    ),
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    autosize=False,
    width=800,
    height=450,
    margin=dict(l=80, r=100, t=90, b=80),
    font=dict(color=INK),
)

for col in range(1, len(curves) + 1):
    y_ref = "y" if col == 1 else f"y{col}"
    fig.update_xaxes(
        title=dict(text=X, font=dict(size=12, color=INK), standoff=8),
        tickfont=dict(size=10, color=INK_SOFT),
        showgrid=True,
        gridwidth=1,
        gridcolor=GRID,
        zeroline=True,
        zerolinewidth=1,
        zerolinecolor=INK_SOFT,
        showline=True,
        linewidth=1,
        linecolor=INK_SOFT,
        scaleanchor=y_ref,
        scaleratio=1,
        row=1,
        col=col,
    )
    fig.update_yaxes(
        title=dict(text=Y, font=dict(size=12, color=INK), standoff=8),
        tickfont=dict(size=10, color=INK_SOFT),
        showgrid=True,
        gridwidth=1,
        gridcolor=GRID,
        zeroline=True,
        zerolinewidth=1,
        zerolinecolor=INK_SOFT,
        showline=True,
        linewidth=1,
        linecolor=INK_SOFT,
        row=1,
        col=col,
    )

# Interactive reset button (Plotly-specific feature)
fig.update_layout(
    updatemenus=[
        dict(
            type="buttons",
            showactive=False,
            x=0.5,
            y=-0.14,
            xanchor="center",
            buttons=[
                dict(
                    label="Reset View",
                    method="relayout",
                    args=[
                        {
                            f"{axis}{'' if i == 1 else i}.autorange": True
                            for i in range(1, len(curves) + 1)
                            for axis in ("xaxis", "yaxis")
                        }
                    ],
                )
            ],
            font=dict(size=12, color=INK),
            bgcolor=ELEVATED_BG,
            bordercolor=INK_SOFT,
            borderwidth=1,
        )
    ]
)

# Save — 3200×1800 landscape (width=800, height=450, scale=4)
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
