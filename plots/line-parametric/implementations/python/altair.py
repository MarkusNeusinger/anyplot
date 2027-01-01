""" anyplot.ai
line-parametric: Parametric Curve Plot
Library: altair 6.3.0 | Python 3.14.11
Quality: 89/100 | Updated: 2027-01-01
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: ochre (position 4) marks the start, matte red (position 5) the end
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
MARKER_START, MARKER_END = IMPRINT_PALETTE[3], IMPRINT_PALETTE[4]
# Imprint sequential ramp for marks (lines on the page), as (position, hex) stops with their own stops per theme
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
N_SEG = 100  # a Vega-Lite line takes one color, so each curve is drawn as N_SEG colored pieces
PANEL = 288  # square panel edge in chart units (about 1,150 px after the 4x export)
PAD = 1.15  # share of the largest coordinate that the equal axes span

# Columns: set these to your table's column names
CURVE = "Curve"  # role: extra
T = "Parameter t"  # role: t
X = "x(t)"  # role: x
Y = "y(t)"  # role: y

# Data: replace this block with your own table, one row per sample of each curve
t_liss = np.linspace(0, 2 * np.pi, 1200)
t_spir = np.linspace(0, 6 * np.pi, 1200)
df = pd.concat(
    [
        pd.DataFrame(
            {CURVE: "Lissajous · x = sin(3t), y = sin(2t)", T: t_liss, X: np.sin(3 * t_liss), Y: np.sin(2 * t_liss)}
        ),
        pd.DataFrame(
            {
                CURVE: "Archimedean Spiral · x = t·cos(t), y = t·sin(t)",
                T: t_spir,
                X: t_spir * np.cos(t_spir),
                Y: t_spir * np.sin(t_spir),
            }
        ),
    ],
    ignore_index=True,
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
ramp_pos = [p for p, _ in SEQ_MARKS]
ramp_rgb = np.array([[int(c[i : i + 2], 16) for i in (1, 3, 5)] for _, c in SEQ_MARKS])
seg_colors = [
    "#" + "".join(f"{round(np.interp(i / (N_SEG - 1), ramp_pos, ramp_rgb[:, ch])):02x}" for ch in range(3))
    for i in range(N_SEG)
]

axis_cfg = alt.Axis(labelFontSize=10, titleFontSize=12, domain=False, ticks=False)

panels = []
for name, curve in df.groupby(CURVE, sort=False):
    t_vals = curve[T].to_numpy()
    # Equal axes: one square domain per panel, shared by its x and y axes, from the curve's own values
    limit = curve[[X, Y]].abs().to_numpy().max() * PAD
    scale_xy = alt.Scale(domain=[-limit, limit])
    t_lo, t_hi = t_vals[0], t_vals[-1]
    color_scale = alt.Scale(
        domain=[t_lo + p * (t_hi - t_lo) for p in ramp_pos], range=[c for _, c in SEQ_MARKS], interpolate="rgb"
    )
    t_breaks = np.linspace(t_vals[0], t_vals[-1], N_SEG + 1)

    # Colored pieces share their end points, so the line stays closed between pieces
    layers = []
    for i in range(N_SEG):
        piece = curve[(t_vals >= t_breaks[i]) & (t_vals <= t_breaks[i + 1])]
        layers.append(
            alt.Chart(piece)
            .mark_line(strokeWidth=3, color=seg_colors[i], clip=True, strokeCap="square")
            .encode(
                x=alt.X(X.translate(ESCAPE), type="quantitative", title=X, scale=scale_xy, axis=axis_cfg),
                y=alt.Y(Y.translate(ESCAPE), type="quantitative", title=Y, scale=scale_xy, axis=axis_cfg),
                order=alt.Order(T.translate(ESCAPE), type="quantitative"),
                tooltip=[
                    alt.Tooltip(T.translate(ESCAPE), type="quantitative", title=T, format=".2f"),
                    alt.Tooltip(X.translate(ESCAPE), type="quantitative", title=X, format=".2f"),
                    alt.Tooltip(Y.translate(ESCAPE), type="quantitative", title=Y, format=".2f"),
                ],
            )
        )

    # Invisible layer that carries the gradient legend and fixes the color domain
    ends = curve.iloc[[0, -1]]
    # One horizontal bar per panel, as wide as the panel, labelled with round values that span its own range of t
    label_step = max(1, round(t_hi / 6))
    legend = alt.Legend(
        orient="bottom",
        direction="horizontal",
        gradientLength=PANEL,
        gradientThickness=10,
        values=[int(v) for v in np.arange(0, t_hi, label_step)],
        format="d",
        titleAnchor="middle",
        fillColor=PAGE_BG,
        strokeColor=PAGE_BG,
        padding=0,
        offset=8,
    )
    layers.append(
        alt.Chart(ends)
        .mark_point(opacity=0, size=0)
        .encode(
            x=alt.X(X.translate(ESCAPE), type="quantitative", scale=scale_xy),
            y=alt.Y(Y.translate(ESCAPE), type="quantitative", scale=scale_xy),
            color=alt.Color(T.translate(ESCAPE), type="quantitative", title=T, scale=color_scale, legend=legend),
        )
    )

    # Start and end markers sit on the true first and last sample
    start, end = curve.iloc[[0]], curve.iloc[[-1]]
    closed = np.allclose(start[[X, Y]].to_numpy(), end[[X, Y]].to_numpy())
    start_dy, start_dx, end_dy, end_dx = (-22, 0, 22, 0) if closed else (-18, 10, -18, -15)
    start_text = f"t = {start[T].iloc[0] / np.pi:g}π" if start[T].iloc[0] else "t = 0"
    end_text = f"t = {end[T].iloc[0] / np.pi:g}π"
    xy = {"x": alt.X(X.translate(ESCAPE), type="quantitative"), "y": alt.Y(Y.translate(ESCAPE), type="quantitative")}
    layers += [
        alt.Chart(start)
        .mark_point(size=160, filled=True, color=MARKER_START, stroke=PAGE_BG, strokeWidth=1.5)
        .encode(**xy),
        alt.Chart(end)
        .mark_point(size=160, shape="triangle-up", filled=True, color=MARKER_END, stroke=PAGE_BG, strokeWidth=1.5)
        .encode(**xy),
        alt.Chart(start)
        .mark_text(fontSize=11, fontWeight="bold", dy=start_dy, dx=start_dx, color=MARKER_START)
        .encode(**xy, text=alt.value(start_text)),
        alt.Chart(end)
        .mark_text(fontSize=11, fontWeight="bold", dy=end_dy, dx=end_dx, color=MARKER_END)
        .encode(**xy, text=alt.value(end_text)),
    ]

    panels.append(
        alt.layer(*layers).properties(width=PANEL, height=PANEL, title=alt.Title(name, fontSize=12, color=INK_SOFT))
    )

chart = (
    alt.hconcat(*panels, spacing=25)
    .resolve_scale(color="independent")
    .properties(
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            "line-parametric · python · altair · anyplot.ai",
            fontSize=16,
            anchor="middle",
            color=INK,
            subtitle="Color gradient encodes traversal direction: t increases from the start marker to the end marker",
            subtitleFontSize=10,
            subtitleColor=INK_MUTED,
        ),
    )
    .configure_view(strokeWidth=0, fill=PAGE_BG)
    .configure_axis(
        gridColor=INK, gridOpacity=0.10, domainColor=INK_SOFT, tickColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK
    )
    .configure_title(color=INK)
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=10,
    )
)

# Save: a compound chart cannot fit, so scale an overshoot down and pad a shortfall (never crop)
TW, TH = 3200, 1800
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
