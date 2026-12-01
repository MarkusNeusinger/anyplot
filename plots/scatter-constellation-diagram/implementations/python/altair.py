""" anyplot.ai
scatter-constellation-diagram: Digital Modulation Constellation Diagram
Library: altair 6.3.0 | Python 3.14.10
Quality: 89/100 | Updated: 2026-12-01
"""

import os
import sys


# Prevent self-import: remove the script's own directory from sys.path
# so that `import altair` resolves to the installed package, not this file.
_thisdir = os.path.dirname(os.path.realpath(__file__))
sys.path[:] = [p for p in sys.path if p not in ("", ".") and os.path.realpath(p) != _thisdir]

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme-adaptive chrome tokens (Imprint palette)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint sequential ramp for marks (imprint_seq): low error → high error, own stops per theme
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Ideal point color — semantic matte red (Imprint position 5: reference/error anchor)
IDEAL_COLOR = "#AE3030"

# Constants
SNR_DB = 20  # signal-to-noise ratio of the simulated link

# Columns: set these to your table's column names
I_RX = "In-Phase (I)"  # role: i
Q_RX = "Quadrature (Q)"  # role: q
I_IDEAL = "Ideal I"  # role: ideal_i
Q_IDEAL = "Ideal Q"  # role: ideal_q
SYMBOL = "Symbol index"  # role: symbol_index

# Data: replace this block with your own table of received symbols, one row each
np.random.seed(42)
levels = np.array([-3, -1, 1, 3])
grid_i, grid_q = np.meshgrid(levels, levels)
grid_i, grid_q = grid_i.flatten(), grid_q.flatten()

n_symbols = 1000
symbol_indices = np.random.randint(0, len(grid_i), size=n_symbols)
noise_std = np.sqrt(np.mean(grid_i**2 + grid_q**2) / (2 * 10 ** (SNR_DB / 10)))  # per I/Q component

df = pd.DataFrame(
    {
        I_RX: grid_i[symbol_indices] + np.random.normal(0, noise_std, n_symbols),
        Q_RX: grid_q[symbol_indices] + np.random.normal(0, noise_std, n_symbols),
        I_IDEAL: grid_i[symbol_indices],
        Q_IDEAL: grid_q[symbol_indices],
        SYMBOL: symbol_indices,
    }
)

# Plot
ERROR = "Error Mag."
df[ERROR] = np.hypot(df[I_RX] - df[I_IDEAL], df[Q_RX] - df[Q_IDEAL])
ideal = df[[I_IDEAL, Q_IDEAL]].drop_duplicates().reset_index(drop=True)
rms_signal = np.sqrt(np.mean(ideal[I_IDEAL] ** 2 + ideal[Q_IDEAL] ** 2))
evm_pct = np.sqrt(np.mean(df[ERROR] ** 2)) / rms_signal * 100

# Decision boundaries midway between neighbouring ideal levels, plus the outer edges
ideal_levels = np.sort(ideal[I_IDEAL].unique())
spacing = ideal_levels[1] - ideal_levels[0]
boundary_vals = np.concatenate([[ideal_levels[0] - spacing / 2], (ideal_levels[:-1] + ideal_levels[1:]) / 2])
boundary_vals = np.append(boundary_vals, ideal_levels[-1] + spacing / 2)
limit = ideal_levels[-1] + 1.25 * spacing
outer = boundary_vals.max()
boundary_h = pd.DataFrame({"x": -outer, "x2": outer, "y": boundary_vals})
boundary_v = pd.DataFrame({"y": -outer, "y2": outer, "x": boundary_vals})

df_evm = pd.DataFrame({"x": [limit * 0.73], "y": [limit * 0.82], "label": [f"EVM = {evm_pct:.1f}%"]})

ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
I_F, Q_F, ERR_F = I_RX.translate(ESCAPE), Q_RX.translate(ESCAPE), ERROR.translate(ESCAPE)
IDEAL_I_F, IDEAL_Q_F = I_IDEAL.translate(ESCAPE), Q_IDEAL.translate(ESCAPE)

# Interactive selection — highlights nearest symbol on hover
nearest = alt.selection_point(on="pointerover", nearest=True, fields=[I_F, Q_F], empty=False)

# Equal symmetric domains for accurate constellation geometry (equal aspect ratio)
scale_x = alt.Scale(domain=[-limit, limit], nice=False)
scale_y = alt.Scale(domain=[-limit, limit], nice=False)

# Layer: dashed decision boundary grid lines
h_rules = (
    alt.Chart(boundary_h)
    .mark_rule(strokeDash=[8, 5], strokeWidth=1, opacity=0.45)
    .encode(x=alt.X("x:Q", scale=scale_x), x2="x2:Q", y=alt.Y("y:Q", scale=scale_y), color=alt.value(INK_MUTED))
)

v_rules = (
    alt.Chart(boundary_v)
    .mark_rule(strokeDash=[8, 5], strokeWidth=1, opacity=0.45)
    .encode(y=alt.Y("y:Q", scale=scale_y), y2="y2:Q", x=alt.X("x:Q", scale=scale_x), color=alt.value(INK_MUTED))
)

# Layer: received symbols, color-coded by error magnitude (imprint_seq)
received_layer = (
    alt.Chart(df)
    .mark_circle(size=60)
    .encode(
        x=alt.X(I_F, type="quantitative", title=I_RX, scale=scale_x),
        y=alt.Y(Q_F, type="quantitative", title=Q_RX, scale=scale_y),
        color=alt.Color(
            ERR_F,
            type="quantitative",
            scale=alt.Scale(
                domain=[df[ERROR].min() + p * (df[ERROR].max() - df[ERROR].min()) for p, _ in SEQ_MARKS],
                range=[c for _, c in SEQ_MARKS],
                interpolate="rgb",
            ),
            legend=alt.Legend(
                title=ERROR,
                titleFontSize=12,
                labelFontSize=12,
                orient="top-left",
                direction="horizontal",
                gradientLength=150,
                padding=8,
                offset=6,
            ),
        ),
        opacity=alt.condition(nearest, alt.value(0.95), alt.value(0.55)),
        size=alt.condition(nearest, alt.value(160), alt.value(60)),
        tooltip=[
            alt.Tooltip(I_F, type="quantitative", title=I_RX, format=".3f"),
            alt.Tooltip(Q_F, type="quantitative", title=Q_RX, format=".3f"),
            alt.Tooltip(ERR_F, type="quantitative", title=ERROR, format=".3f"),
            alt.Tooltip(IDEAL_I_F, type="quantitative", title=I_IDEAL, format=".0f"),
            alt.Tooltip(IDEAL_Q_F, type="quantitative", title=Q_IDEAL, format=".0f"),
        ],
    )
    .add_params(nearest)
)

# Layer: ideal constellation points (cross markers, Imprint matte red semantic anchor)
ideal_layer = (
    alt.Chart(ideal)
    .mark_point(size=400, filled=False, strokeWidth=3.5, opacity=1)
    .encode(
        x=alt.X(IDEAL_I_F, type="quantitative", scale=scale_x),
        y=alt.Y(IDEAL_Q_F, type="quantitative", scale=scale_y),
        color=alt.value(IDEAL_COLOR),
        shape=alt.value("cross"),
        tooltip=[
            alt.Tooltip(IDEAL_I_F, type="quantitative", title=I_IDEAL, format=".0f"),
            alt.Tooltip(IDEAL_Q_F, type="quantitative", title=Q_IDEAL, format=".0f"),
        ],
    )
)

# Layer: EVM annotation
evm_label = (
    alt.Chart(df_evm)
    .mark_text(fontSize=16, fontWeight="bold", align="right", font="monospace")
    .encode(x=alt.X("x:Q", scale=scale_x), y=alt.Y("y:Q", scale=scale_y), text="label:N", color=alt.value(INK))
)

chart = (
    alt.layer(h_rules, v_rules, received_layer, ideal_layer, evm_label)
    .properties(
        width=600,
        height=600,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title(
            "scatter-constellation-diagram · python · altair · anyplot.ai",
            fontSize=17,
            fontWeight="bold",
            anchor="middle",
            offset=10,
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        labelFontSize=12,
        titleFontSize=14,
        tickSize=4,
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        grid=False,
    )
    .configure_title(color=INK)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK)
)

# Save PNG: the fit autosize makes the chart exactly 2400×2400
chart.save(f"plot-{THEME}.png", scale_factor=4.0)

TW, TH = 2400, 2400
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    # Scale an overshoot down as a whole (never crop), then centre on the target canvas
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
