"""anyplot.ai
feynman-basic: Feynman Diagram for Particle Interactions
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-30
"""

import os

import altair as alt
import numpy as np
import pandas as pd


# Theme tokens — Imprint palette chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette, all eight positions in canonical order; the first four map to the four particle types
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
PARTICLE_TYPES = ["fermion", "photon", "gluon", "boson"]

# Columns: set these to your table's column names
X_POS = "x"  # role: extra
Y_POS = "y"  # role: extra
X_END = "x2"  # role: extra
Y_END = "y2"  # role: extra
PARTICLE = "particle_type"  # role: extra
LABEL = "label"  # role: extra
LINE_ID = "line_id"  # role: extra
ORDER = "order"  # role: extra
ANGLE = "angle"  # role: extra
VERTEX = "vertex"  # role: extra

# Data: Higgs boson production and decay, g + g → [t loop] → H → [t loop] → γ + γ.
# All 4 particle types: fermion (straight + arrows), photon (wavy), gluon (curly), boson (dashed).
# Replace the vertices and the line lists below to draw another process.
v1 = (2.4, 5.2)  # upper-left corner of the first triangle (g-t-t)
v2 = (2.4, 1.8)  # lower-left corner of the first triangle (g-t-t)
v3 = (4.0, 3.5)  # right corner of the first triangle (t-t-H)
v4 = (6.0, 3.5)  # left corner of the second triangle (H-t-t)
v5 = (7.6, 5.2)  # upper-right corner of the second triangle (t-t-γ)
v6 = (7.6, 1.8)  # lower-right corner of the second triangle (t-t-γ)

# Straight lines: two closed fermion loops, each circulating clockwise, plus the dashed Higgs propagator
fermion_edges = [(v1, v3, "t1"), (v3, v2, "t2"), (v2, v1, "t3"), (v4, v5, "t4"), (v5, v6, "t5"), (v6, v4, "t6")]
straight_df = pd.DataFrame(
    [
        {X_POS: f[0], Y_POS: f[1], X_END: t[0], Y_END: t[1], PARTICLE: "fermion", LABEL: "t", LINE_ID: pid}
        for f, t, pid in fermion_edges
    ]
    + [{X_POS: v3[0], Y_POS: v3[1], X_END: v4[0], Y_END: v4[1], PARTICLE: "boson", LABEL: "H", LINE_ID: "H"}]
)

# Fermion direction arrows at edge midpoints
arrows_df = pd.DataFrame(
    [
        {
            X_POS: (f[0] + t[0]) / 2,
            Y_POS: (f[1] + t[1]) / 2,
            ANGLE: 90 - np.degrees(np.arctan2(t[1] - f[1], t[0] - f[0])),
            PARTICLE: "fermion",
            LABEL: "t",
        }
        for f, t, _ in fermion_edges
    ]
)

# Wavy paths (photon): sinusoidal transverse offset, zero at both ends so the wave starts and ends on a vertex
n_wavy = 200
wavy_paths = []
for x0, y0, x1, y1, lid in [(*v5, 8.9, 6.0, "γ1"), (*v6, 8.9, 1.0, "γ2")]:
    t = np.linspace(0, 1, n_wavy)
    dx, dy = x1 - x0, y1 - y0
    length = np.hypot(dx, dy)
    nx, ny = -dy / length, dx / length
    offset = 0.2 * np.sin(2 * np.pi * 5 * t)
    wavy_paths.append(
        pd.DataFrame(
            {
                X_POS: x0 + t * dx + offset * nx,
                Y_POS: y0 + t * dy + offset * ny,
                ORDER: np.arange(n_wavy),
                PARTICLE: "photon",
                LABEL: "γ",
                LINE_ID: lid,
            }
        )
    )

# Curly paths (gluon): helical loop offset
n_curly, n_loops, loop_r = 400, 4, 0.24
curly_paths = []
for x0, y0, x1, y1, lid in [(0.3, 5.2, *v1, "g1"), (0.3, 1.8, *v2, "g2")]:
    dx, dy = x1 - x0, y1 - y0
    length = np.hypot(dx, dy)
    tx, ty = dx / length, dy / length
    nx, ny = -ty, tx
    theta = np.linspace(0, n_loops * 2 * np.pi, n_curly)
    base = np.linspace(0, length, n_curly)
    curly_paths.append(
        pd.DataFrame(
            {
                X_POS: x0 + (base + loop_r * np.sin(theta)) * tx + loop_r * np.cos(theta) * nx,
                Y_POS: y0 + (base + loop_r * np.sin(theta)) * ty + loop_r * np.cos(theta) * ny,
                ORDER: np.arange(n_curly),
                PARTICLE: "gluon",
                LABEL: "g",
                LINE_ID: lid,
            }
        )
    )

path_df = pd.concat(wavy_paths + curly_paths, ignore_index=True)

# Particle labels colored by type; each top-quark label sits just outside its own edge, away from its loop's centre
centres = [np.mean(corners, axis=0) for corners in [(v1, v2, v3)] * 3 + [(v4, v5, v6)] * 3]
label_df = pd.DataFrame(
    [
        {
            X_POS: x + 0.5 * (x - c[0]) / np.hypot(x - c[0], y - c[1]),
            Y_POS: y + 0.5 * (y - c[1]) / np.hypot(x - c[0], y - c[1]),
            LABEL: "t",
            PARTICLE: "fermion",
        }
        for x, y, c in zip(arrows_df[X_POS], arrows_df[Y_POS], centres, strict=True)
    ]
    + [
        {X_POS: (v3[0] + v4[0]) / 2, Y_POS: v3[1] + 0.5, LABEL: "H", PARTICLE: "boson"},
        {X_POS: 1.1, Y_POS: 5.9, LABEL: "g", PARTICLE: "gluon"},
        {X_POS: 1.1, Y_POS: 1.1, LABEL: "g", PARTICLE: "gluon"},
        {X_POS: 9.25, Y_POS: 5.55, LABEL: "γ", PARTICLE: "photon"},
        {X_POS: 9.25, Y_POS: 1.45, LABEL: "γ", PARTICLE: "photon"},
    ]
)

# Vertex interaction points
vertex_df = pd.DataFrame(
    [
        {X_POS: v1[0], Y_POS: v1[1], VERTEX: "g-t-t"},
        {X_POS: v2[0], Y_POS: v2[1], VERTEX: "g-t-t"},
        {X_POS: v3[0], Y_POS: v3[1], VERTEX: "t-t-H"},
        {X_POS: v4[0], Y_POS: v4[1], VERTEX: "H-t-t"},
        {X_POS: v5[0], Y_POS: v5[1], VERTEX: "t-t-γ"},
        {X_POS: v6[0], Y_POS: v6[1], VERTEX: "t-t-γ"},
    ]
)

time_line_df = pd.DataFrame([{X_POS: 1.5, Y_POS: 0.2, X_END: 8.5, Y_END: 0.2}])
time_arrow_df = pd.DataFrame([{X_POS: 8.5, Y_POS: 0.2}])
time_label_df = pd.DataFrame([{X_POS: 5.0, Y_POS: -0.1, LABEL: "time"}])

# Subtle elevated background panel for the interaction region
bg_df = pd.DataFrame([{X_POS: 0.0, Y_POS: 0.5, X_END: 9.6, Y_END: 6.5}])

# Plot
color_scale = alt.Scale(domain=PARTICLE_TYPES, range=IMPRINT_PALETTE[: len(PARTICLE_TYPES)])
x_scale = alt.Scale(domain=[-0.3, 9.8])
y_scale = alt.Scale(domain=[-0.3, 7.2])

# Color and dash share one legend, so the boson key is dashed like the Higgs line
dash_scale = alt.Scale(domain=PARTICLE_TYPES, range=[[1, 0], [1, 0], [1, 0], [10, 6]])
particle_legend = alt.Legend(
    title="Particle Type",
    symbolSize=400,
    symbolStrokeWidth=3,
    orient="top",
    direction="horizontal",
    offset=6,
    padding=8,
)

highlight = alt.selection_point(fields=[PARTICLE], bind="legend")
opacity_cond = alt.condition(highlight, alt.value(1.0), alt.value(0.25))

bg_layer = (
    alt.Chart(bg_df)
    .mark_rect(color=ELEVATED_BG, cornerRadius=18, stroke=INK_SOFT, strokeWidth=0.5)
    .encode(
        x=alt.X(X_POS, type="quantitative", scale=x_scale, axis=None),
        y=alt.Y(Y_POS, type="quantitative", scale=y_scale, axis=None),
        x2=alt.X2(X_END),
        y2=alt.Y2(Y_END),
    )
)

straight_layer = (
    alt.Chart(straight_df)
    .mark_rule(strokeWidth=3)
    .encode(
        x=alt.X(X_POS, type="quantitative", scale=x_scale, axis=None),
        y=alt.Y(Y_POS, type="quantitative", scale=y_scale, axis=None),
        x2=alt.X2(X_END),
        y2=alt.Y2(Y_END),
        color=alt.Color(PARTICLE, type="nominal", scale=color_scale, legend=particle_legend),
        strokeDash=alt.StrokeDash(PARTICLE, type="nominal", scale=dash_scale, legend=particle_legend),
        opacity=opacity_cond,
        tooltip=[
            alt.Tooltip(LABEL, type="nominal", title="Particle"),
            alt.Tooltip(PARTICLE, type="nominal", title="Type"),
        ],
    )
    .add_params(highlight)
)

path_layer = (
    alt.Chart(path_df)
    .mark_line(strokeWidth=2.8)
    .encode(
        x=alt.X(X_POS, type="quantitative", scale=x_scale, axis=None),
        y=alt.Y(Y_POS, type="quantitative", scale=y_scale, axis=None),
        color=alt.Color(PARTICLE, type="nominal", scale=color_scale, legend=None),
        detail=alt.Detail(LINE_ID, type="nominal"),
        order=alt.Order(ORDER, type="quantitative"),
        opacity=opacity_cond,
        tooltip=[
            alt.Tooltip(LABEL, type="nominal", title="Particle"),
            alt.Tooltip(PARTICLE, type="nominal", title="Type"),
        ],
    )
    .add_params(highlight)
)

arrow_layer = (
    alt.Chart(arrows_df)
    .mark_point(shape="triangle", size=400, filled=True)
    .encode(
        x=alt.X(X_POS, type="quantitative", scale=x_scale, axis=None),
        y=alt.Y(Y_POS, type="quantitative", scale=y_scale, axis=None),
        angle=alt.Angle(ANGLE, type="quantitative", scale=None),
        color=alt.Color(PARTICLE, type="nominal", scale=color_scale, legend=None),
        opacity=opacity_cond,
    )
    .add_params(highlight)
)

vertex_shadow = (
    alt.Chart(vertex_df)
    .mark_circle(size=700, color=INK, opacity=0.08)
    .encode(
        x=alt.X(X_POS, type="quantitative", scale=x_scale, axis=None),
        y=alt.Y(Y_POS, type="quantitative", scale=y_scale, axis=None),
    )
)

vertex_layer = (
    alt.Chart(vertex_df)
    .mark_circle(size=500, color=INK, stroke=PAGE_BG, strokeWidth=2.5)
    .encode(
        x=alt.X(X_POS, type="quantitative", scale=x_scale, axis=None),
        y=alt.Y(Y_POS, type="quantitative", scale=y_scale, axis=None),
        tooltip=[alt.Tooltip(VERTEX, type="nominal", title="Interaction")],
    )
)

label_layer = (
    alt.Chart(label_df)
    .transform_calculate(description=f"datum.{LABEL} + ' (' + datum.{PARTICLE} + ')'")
    .mark_text(fontSize=26, fontWeight="bold", font="serif", fontStyle="italic")
    .encode(
        x=alt.X(X_POS, type="quantitative", scale=x_scale, axis=None),
        y=alt.Y(Y_POS, type="quantitative", scale=y_scale, axis=None),
        text=alt.Text(LABEL, type="nominal"),
        color=alt.Color(PARTICLE, type="nominal", scale=color_scale, legend=None),
        opacity=opacity_cond,
        tooltip=[alt.Tooltip("description", type="nominal", title="Particle")],
    )
    .add_params(highlight)
)

time_line_layer = (
    alt.Chart(time_line_df)
    .mark_rule(strokeWidth=1.5, color=INK_MUTED, strokeDash=[6, 4])
    .encode(
        x=alt.X(X_POS, type="quantitative", scale=x_scale, axis=None),
        y=alt.Y(Y_POS, type="quantitative", scale=y_scale, axis=None),
        x2=alt.X2(X_END),
        y2=alt.Y2(Y_END),
    )
)

time_arrow_layer = (
    alt.Chart(time_arrow_df)
    .mark_point(shape="triangle-right", size=200, filled=True, color=INK_MUTED)
    .encode(
        x=alt.X(X_POS, type="quantitative", scale=x_scale, axis=None),
        y=alt.Y(Y_POS, type="quantitative", scale=y_scale, axis=None),
    )
)

time_label_layer = (
    alt.Chart(time_label_df)
    .mark_text(fontSize=18, color=INK_MUTED, fontStyle="italic")
    .encode(
        x=alt.X(X_POS, type="quantitative", scale=x_scale, axis=None),
        y=alt.Y(Y_POS, type="quantitative", scale=y_scale, axis=None),
        text=alt.Text(LABEL, type="nominal"),
    )
)

title_str = "feynman-basic · python · altair · anyplot.ai"

chart = (
    alt.layer(
        bg_layer,
        straight_layer,
        path_layer,
        arrow_layer,
        vertex_shadow,
        vertex_layer,
        label_layer,
        time_line_layer,
        time_arrow_layer,
        time_label_layer,
    )
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(title_str, fontSize=16, fontWeight="bold", anchor="middle", color=INK, offset=10),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_axis(
        domainColor=INK_SOFT, tickColor=INK_SOFT, gridColor=INK, gridOpacity=0.15, labelColor=INK_SOFT, titleColor=INK
    )
    .configure_title(color=INK)
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        titleFontSize=10,
        labelFontSize=10,
    )
)

# Save PNG (scale 4 → 3200×1800)
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")
