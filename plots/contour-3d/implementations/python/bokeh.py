"""anyplot.ai
contour-3d: 3D Contour Plot
Library: bokeh 3.10.2 | Python 3.14.11
Quality: pending | Updated: 2026-12-26
"""

import os
import time
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.events import DocumentReady
from bokeh.io import curdoc, output_file, save
from bokeh.layouts import column, row
from bokeh.models import (
    Arrow,
    ColorBar,
    ColumnDataSource,
    CustomJS,
    FixedTicker,
    LinearColorMapper,
    PrintfTickFormatter,
    Slider,
    VeeHead,
)
from bokeh.plotting import figure
from contourpy import contour_generator
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp (fields: colored cells fill the surface), as (position, hex) stops
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
# The same ramp for colored lines on the page (marks)
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)


def stops_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    if not np.isfinite(t):
        return "none"  # a missing value draws nothing, never the low end
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


SEQ256 = [stops_color(SEQ_FIELDS, k / 255) for k in range(256)]

# Constants
N_LEVELS = 10  # regular contour levels between the lowest and highest height
VIEW_ELEVATION = 28  # degrees above the base plane
VIEW_AZIMUTH = 45  # degrees of rotation about the vertical axis
Z_SPAN = 0.55  # drawn height of the surface as a share of the x-y extent
LIFT = 0.35  # gap between base plane and surface foot, as a share of the drawn height
N_SLICES = 90  # depth slices that interleave surface, curves and rear edges

# Columns: set these to your table's column names
X = "Easting (km)"  # role: x
Y = "Northing (km)"  # role: y
ELEVATION = "Elevation (km)"  # role: z

# Data: replace this block with your own table, for example df = pd.read_csv("terrain.csv")
grid = np.linspace(-3, 3, 40)
gx, gy = np.meshgrid(grid, grid)
gz = np.exp(-(gx**2 + gy**2) / 1.5) + 0.6 * np.exp(-((gx - 1.5) ** 2 + (gy + 1.2) ** 2) / 0.8)
df = pd.DataFrame({X: gx.ravel(), Y: gy.ravel(), ELEVATION: gz.ravel()})

# Plot: reads only df and the constants above
field = df.dropna(subset=[X, Y]).pivot(index=Y, columns=X, values=ELEVATION)
xs, ys, zgrid = field.columns.to_numpy(), field.index.to_numpy(), field.to_numpy()
ny, nx = zgrid.shape
z_min, z_max = np.nanmin(zgrid), np.nanmax(zgrid)
x_lo, x_hi, y_lo, y_hi = xs.min(), xs.max(), ys.min(), ys.max()
z_scale = Z_SPAN * max(x_hi - x_lo, y_hi - y_lo) / (z_max - z_min)
lift = LIFT * (z_max - z_min) * z_scale
span = max(x_hi - x_lo, y_hi - y_lo)
pad = 0.12 * span
ax_x0, ax_x1, ax_y0, ax_y1 = x_lo - pad, x_hi + pad, y_lo - pad, y_hi + pad
z_top = (z_max - z_min) * z_scale * 1.25 + lift


def ramp_color(value, stops):
    t = np.clip((value - z_min) / (z_max - z_min), 0, 1)
    return [stops_color(stops, float(v)) for v in np.atleast_1d(t)]


def nice_ticks(lo, hi, n=3):
    """Round tick values (1, 2, 2.5 or 5 times a power of ten), about n of them inside [lo, hi]."""
    raw = (hi - lo) / n
    mag = 10 ** np.floor(np.log10(raw))
    step = next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw)
    tol = 0.02 * (hi - lo)
    return (
        np.arange(np.ceil((lo - tol) / step), np.floor((hi + tol) / step) + 1) * step + 0.0
    )  # + 0.0 turns -0.0 into 0.0


levels = np.linspace(z_min, z_max, N_LEVELS + 2)[1:-1]
contours = contour_generator(xs, ys, zgrid)

# Surface: grid nodes lifted to their height, and one quad (four node indices, one color) per grid cell
gxx, gyy = np.meshgrid(xs, ys)
node_h = (zgrid - z_min) * z_scale + lift
node_id = np.arange(ny * nx).reshape(ny, nx)
corners = [node_id[:-1, :-1], node_id[1:, :-1], node_id[1:, 1:], node_id[:-1, 1:]]
quad_nodes = [c.ravel().tolist() for c in corners]
quad_color = ramp_color(
    np.mean([zgrid[:-1, :-1], zgrid[1:, :-1], zgrid[1:, 1:], zgrid[:-1, 1:]], axis=0).ravel(), SEQ_FIELDS
)

# Level curves as short segments at their level height; base-plane copies colored by level
seg_ends, seg_h, base_color = [], [], []
for level in levels:
    lines = contours.lines(level)
    seg = np.concatenate([np.stack([line[:-1], line[1:]], axis=1) for line in lines] or [np.empty((0, 2, 2))])
    seg_ends += seg.reshape(-1, 4).tolist()
    seg_h += [(level - z_min) * z_scale + lift] * len(seg)
    base_color += ramp_color(np.array([level]), SEQ_MARKS) * len(seg)
seg_ends = np.array(seg_ends)

# The two rear edges of the base plane, cut into short pieces so the surface can hide them piece by piece
cuts = np.linspace(0, 1, 61)
rear_edges = [
    (np.full(61, ax_x1), ax_y0 + cuts * (ax_y1 - ax_y0)),
    (ax_x0 + cuts * (ax_x1 - ax_x0), np.full(61, ax_y1)),
]
edge_ends = np.concatenate([np.stack([ex[:-1], ey[:-1], ex[1:], ey[1:]], axis=1) for ex, ey in rear_edges])

# Short round-number ticks, each on the outer side of its own axis, with the label just beyond the tick
tick_len, tick_gap, label_pad = 0.3, 0.12, 0.45
x_vals, y_vals, z_vals = nice_ticks(x_lo, x_hi), nice_ticks(y_lo, y_hi), nice_ticks(z_min, z_max)
z_heights = (z_vals - z_min) * z_scale + lift
tick_groups = [
    # anchor, tick end and label position as 3D points, the last two with a screen-space shift added after projection
    {"a": [[v, ax_y0, 0] for v in x_vals], "t": [[v, ax_y0 - tick_len, 0] for v in x_vals], "d": [0, 0]},
    {"a": [[ax_x0, v, 0] for v in y_vals], "t": [[ax_x0 - tick_len, v, 0] for v in y_vals], "d": [0, 0]},
    {"a": [[ax_x0, ax_y1, h] for h in z_heights], "t": [[ax_x0, ax_y1, h] for h in z_heights], "d": [-tick_len, 0]},
]
tick_groups[0]["l"] = [[v, ax_y0 - tick_len - tick_gap, 0] for v in x_vals]
tick_groups[1]["l"] = [[ax_x0 - tick_len - tick_gap, v, 0] for v in y_vals]
tick_groups[2]["l"] = tick_groups[2]["t"]
tick_groups[0]["ld"], tick_groups[1]["ld"], tick_groups[2]["ld"] = [0, 0], [0, 0], [-tick_len - tick_gap, 0]
tick_texts = [[f"{v:g}".replace("-", "−") for v in vals] for vals in (x_vals, y_vals, z_vals)]

# Figure
p = figure(
    width=3200,
    height=1800,
    title="contour-3d · python · bokeh · anyplot.ai",
    toolbar_location=None,
    match_aspect=True,
    min_border_left=60,
    min_border_right=60,
    min_border_top=110,
    min_border_bottom=60,
)
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None
p.outline_line_alpha = 0
p.xaxis.visible = False
p.yaxis.visible = False
p.xgrid.visible = False
p.ygrid.visible = False

# Base-plane contours first, colored by their level
base_src = ColumnDataSource({"xs": [], "ys": [], "color": base_color})
p.multi_line("xs", "ys", source=base_src, line_color="color", line_width=5, line_alpha=0.85)

# Surface, level curves and rear edges are interleaved by depth slice, far to near, so nearer relief hides what is behind it
slices = []
for _ in range(N_SLICES):
    s_edge = ColumnDataSource({"xs": [], "ys": []})
    s_quad = ColumnDataSource({"xs": [], "ys": [], "color": []})
    s_seg = ColumnDataSource({"xs": [], "ys": []})
    p.multi_line("xs", "ys", source=s_edge, line_color=INK_SOFT, line_width=3, line_alpha=0.45)
    p.patches("xs", "ys", source=s_quad, fill_color="color", line_color="color", line_width=1.5)
    p.multi_line("xs", "ys", source=s_seg, line_color=INK, line_width=3.5, line_alpha=0.85)
    slices.append((s_edge, s_quad, s_seg))

# 3D axes along the base-plane edges, with a vertical axis rising from the left corner
axes = [
    ([ax_x0, ax_y0, 0], [ax_x1, ax_y0, 0]),
    ([ax_x0, ax_y0, 0], [ax_x0, ax_y1, 0]),
    ([ax_x0, ax_y1, 0], [ax_x0, ax_y1, z_top]),
]
arrows = [
    Arrow(
        end=VeeHead(size=38, fill_color=INK_SOFT, line_color=INK_SOFT),
        x_start=0,
        y_start=0,
        x_end=0,
        y_end=0,
        line_color=INK_SOFT,
        line_width=7,
    )
    for _ in axes
]
for arrow in arrows:
    p.add_layout(arrow)

tick_line_srcs, tick_text_srcs = [], []
for texts, align, baseline in zip(tick_texts, ["left", "right", "right"], ["top", "top", "middle"], strict=True):
    tick_line_srcs.append(ColumnDataSource({"xs": [], "ys": []}))
    tick_text_srcs.append(ColumnDataSource({"x": [], "y": [], "text": texts}))
    p.multi_line("xs", "ys", source=tick_line_srcs[-1], line_color=INK_SOFT, line_width=5)
    p.text(
        "x",
        "y",
        text="text",
        source=tick_text_srcs[-1],
        text_color=INK_SOFT,
        text_font_size="34pt",
        text_align=align,
        text_baseline=baseline,
    )

# Axis names at the ends of the axes; an invisible scatter keeps the automatic range around axes and names
name_src = ColumnDataSource({"x": [], "y": [], "text": [X, Y, ELEVATION]})
p.text(
    "x",
    "y",
    text="text",
    source=name_src,
    text_color=INK,
    text_font_size="40pt",
    text_font_style="italic",
    text_align="center",
    text_baseline="middle",
)
extent_src = ColumnDataSource({"x": [], "y": []})
p.scatter("x", "y", source=extent_src, alpha=0)

# Color bar covering the contour range, ticked at the contour levels
color_mapper = LinearColorMapper(palette=SEQ256, low=z_min, high=z_max)
color_bar = ColorBar(
    color_mapper=color_mapper,
    ticker=FixedTicker(ticks=[float(v) for v in levels]),
    formatter=PrintfTickFormatter(format="%.2f"),
    title=ELEVATION,
    title_text_font_size="40pt",
    title_text_color=INK,
    title_text_font_style="normal",
    title_standoff=30,
    major_label_text_font_size="34pt",
    major_label_text_color=INK_SOFT,
    major_tick_line_color=INK_SOFT,
    major_tick_line_width=3,
    bar_line_color=None,
    background_fill_color=PAGE_BG,
    width=70,
    padding=30,
    margin=40,
)
p.add_layout(color_bar, "right")

# Rotation: the sliders re-project the 3D geometry and refill the sources; the first draw runs the same code
azimuth = Slider(start=20, end=70, value=VIEW_AZIMUTH, step=1, title="Azimuth (°)", width=500)
elevation = Slider(start=10, end=60, value=VIEW_ELEVATION, step=1, title="Elevation angle (°)", width=500)
geometry = {
    "nx": nx,
    "node_x": gxx.ravel().tolist(),
    "node_y": gyy.ravel().tolist(),
    "node_h": node_h.ravel().tolist(),
    "quad_nodes": quad_nodes,
    "quad_color": quad_color,
    "seg": seg_ends.tolist(),
    "seg_h": seg_h,
    "edge": edge_ends.tolist(),
    "axes": axes,
    "tick_groups": tick_groups,
    "names": [
        [ax_x1, ax_y0, 0, 2.6 * label_pad, -0.3 * label_pad],
        [ax_x0, ax_y1, 0, -2.9 * label_pad, 0.2 * label_pad],
        [ax_x0, ax_y1, z_top, 0.2 * label_pad, 0.9 * label_pad],
    ],
    "corner": [ax_x1, ax_y1, 0],
    "pad2": 3.4 * label_pad,
    "n_slices": N_SLICES,
}
redraw = CustomJS(
    args={
        "geo": geometry,
        "az": azimuth,
        "el": elevation,
        "base": base_src,
        "slices": slices,
        "arrows": arrows,
        "tick_lines": tick_line_srcs,
        "tick_texts": tick_text_srcs,
        "names": name_src,
        "extent": extent_src,
    },
    code="""
const a = az.value * Math.PI / 180, e = el.value * Math.PI / 180;
const ca = Math.cos(a), sa = Math.sin(a), ce = Math.cos(e), se = Math.sin(e);
// orthographic oblique view: screen x, screen y and depth (larger = farther from the viewer)
const proj = (x, y, h) => {
  const rx = x * ca - y * sa, ry = x * sa + y * ca;
  return [rx, ry * se + h * ce, ry * ce - h * se];
};
const n = geo.n_slices;
const nodes = geo.node_x.map((x, i) => proj(x, geo.node_y[i], geo.node_h[i]));
const quads = geo.quad_color.map((color, q) => {
  const c = geo.quad_nodes.map((ids) => nodes[ids[q]]);
  return {
    xs: c.map((v) => v[0]), ys: c.map((v) => v[1]), color,
    depth: c.reduce((s, v) => s + v[2], 0) / 4,
  };
});
// level curves sit slightly toward the viewer so they stay on the surface
const segs = geo.seg.map((s, i) => {
  const u = proj(s[0], s[1], geo.seg_h[i]), v = proj(s[2], s[3], geo.seg_h[i]);
  return {xs: [u[0], v[0]], ys: [u[1], v[1]], depth: (u[2] + v[2]) / 2 - 0.04};
});
const edges = geo.edge.map((s) => {
  const u = proj(s[0], s[1], 0), v = proj(s[2], s[3], 0);
  return {xs: [u[0], v[0]], ys: [u[1], v[1]], depth: (u[2] + v[2]) / 2};
});
const depths = [...quads, ...segs, ...edges].map((o) => o.depth);
const lo = Math.min(...depths), hi = Math.max(...depths);
const bin = (o) => Math.min(Math.floor((o.depth - lo) / (hi - lo) * n), n - 1);
const bins = Array.from({length: n}, () => ({quad: [], seg: [], edge: []}));
quads.forEach((o) => bins[bin(o)].quad.push(o));
segs.forEach((o) => bins[bin(o)].seg.push(o));
edges.forEach((o) => bins[bin(o)].edge.push(o));
const lines = (list) => ({xs: list.map((o) => o.xs), ys: list.map((o) => o.ys)});
bins.forEach((b, k) => {
  const i = n - 1 - k;  // glyphs are added far (high depth) to near
  b.quad.sort((u, v) => v.depth - u.depth);
  slices[i][0].data = lines(b.edge);
  slices[i][1].data = {...lines(b.quad), color: b.quad.map((o) => o.color)};
  slices[i][2].data = lines(b.seg);
});
// base-plane contours: the same segments at height 0
const flat = geo.seg.map((s) => [proj(s[0], s[1], 0), proj(s[2], s[3], 0)]);
base.data = {
  xs: flat.map((f) => [f[0][0], f[1][0]]), ys: flat.map((f) => [f[0][1], f[1][1]]), color: base.data.color,
};
// axes, ticks and names
const ends = geo.axes.map(([s, t]) => [proj(...s), proj(...t)]);
ends.forEach(([s, t], i) => {
  arrows[i].x_start = s[0]; arrows[i].y_start = s[1]; arrows[i].x_end = t[0]; arrows[i].y_end = t[1];
});
geo.tick_groups.forEach((g, k) => {
  const at = g.a.map((v) => proj(...v)), tip = g.t.map((v) => proj(...v)), lab = g.l.map((v) => proj(...v));
  tick_lines[k].data = {
    xs: at.map((v, i) => [v[0] + 0, tip[i][0] + g.d[0]]), ys: at.map((v, i) => [v[1], tip[i][1] + g.d[1]]),
  };
  tick_texts[k].data = {x: lab.map((v) => v[0] + g.ld[0]), y: lab.map((v) => v[1] + g.ld[1]), text: tick_texts[k].data.text};
});
const nm = geo.names.map((r) => { const v = proj(r[0], r[1], r[2]); return [v[0] + r[3], v[1] + r[4]]; });
names.data = {x: nm.map((v) => v[0]), y: nm.map((v) => v[1]), text: names.data.text};
const pts = [...ends.map((t) => t[0]), ...ends.map((t) => t[1]), proj(...geo.corner)];
const top = ends[2][1], right = ends[0][1];
extent.data = {
  x: [...pts.map((v) => v[0]), right[0] + geo.pad2, top[0] - geo.pad2],
  y: [...pts.map((v) => v[1]), top[1] + geo.pad2, top[1] + geo.pad2],
};
""",
)
azimuth.js_on_change("value", redraw)
elevation.js_on_change("value", redraw)
curdoc().js_on_event(DocumentReady, redraw)

# Output
output_file(f"plot-{THEME}.html")
save(column(p, row(azimuth, elevation)))

W, H = 3200, 1800
opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={W},{H}",
    "--hide-scrollbars",
):
    opts.add_argument(arg)
driver = webdriver.Chrome(options=opts)
driver.set_window_size(W, H)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
