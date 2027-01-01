"""anyplot.ai
surface-basic: Basic 3D Surface Plot
Library: altair 6.3.0 | Python 3.14.11
Quality: pending | Updated: 2027-01-01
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

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for fields (cells that fill the plot), as (position, hex) stops
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
ELEVATION = 25  # camera elevation in degrees
AZIMUTH = 45  # camera azimuth in degrees
BOX_HEIGHT = 0.4  # half height of the box relative to its half width
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})


def nice_ticks(lo, hi):
    """Round tick values (steps of 1, 2 or 5 times a power of ten) that cover [lo, hi]."""
    raw = (hi - lo) / 6
    mag = 10 ** np.floor(np.log10(raw))
    step = min(m for m in (1, 2, 5, 10) if m * mag >= raw) * mag
    return np.arange(np.floor(lo / step + 1e-9), np.ceil(hi / step - 1e-9) + 1) * step


# Columns: set these to your table's column names
X = "x"  # role: x
Y = "y"  # role: y
Z = "z"  # role: z

# Axis and colour bar titles that name the quantities
X_TITLE = "x (rad)"
Y_TITLE = "y (rad)"
Z_TITLE = "z = sin(x)·cos(y)"
Z_AXIS_TITLE = "z (height)"

# Data: replace this block with your own long table of x, y, z, for example df = pd.read_csv("surface.csv")
grid = np.linspace(-3, 3, 50)
gx, gy = np.meshgrid(grid, grid)
df = pd.DataFrame({X: gx.ravel(), Y: gy.ravel(), Z: (np.sin(gx) * np.cos(gy)).ravel()})

# Plot: reads only df and the constants above
xs = np.sort(df[X].dropna().unique())
ys = np.sort(df[Y].dropna().unique())
surface = df.pivot_table(index=Y, columns=X, values=Z).reindex(index=ys, columns=xs).to_numpy()
gx, gy = np.meshgrid(xs, ys)

# Axis ticks are values of x, y and z; their outer ticks bound the box that holds the surface
x_ticks, y_ticks = nice_ticks(df[X].min(), df[X].max()), nice_ticks(df[Y].min(), df[Y].max())
z_ticks = nice_ticks(df[Z].min(), df[Z].max())
x0, x1, y0, y1, z0, z1 = x_ticks[0], x_ticks[-1], y_ticks[0], y_ticks[-1], z_ticks[0], z_ticks[-1]

# Oblique projection of the box [-1, 1] x [-1, 1] x [-BOX_HEIGHT, BOX_HEIGHT]: rotate about the
# vertical axis, then tilt towards the viewer; a larger depth is farther from the viewer
elev, azim = np.radians(ELEVATION), np.radians(AZIMUTH)


def project(x, y, z):
    """Data values to (screen x, screen y, depth)."""
    x, y, z = np.broadcast_arrays(*(np.asarray(a, dtype=float) for a in (x, y, z)))
    u = 2 * (x - x0) / (x1 - x0) - 1
    v = 2 * (y - y0) / (y1 - y0) - 1
    w = (2 * (z - z0) / (z1 - z0) - 1) * BOX_HEIGHT
    depth = u * np.sin(azim) + v * np.cos(azim)
    return u * np.cos(azim) - v * np.sin(azim), depth * np.sin(elev) + w * np.cos(elev), depth


screen_x, screen_y, depth = project(gx, gy, surface)

# One tilted quadrilateral per grid cell, its four corners in drawing order
quad = (slice(None, -1), slice(None, -1)), (slice(None, -1), slice(1, None)), (slice(1, None), slice(1, None))
quad += ((slice(1, None), slice(None, -1)),)
corner_x = np.stack([screen_x[c] for c in quad]).reshape(4, -1)
corner_y = np.stack([screen_y[c] for c in quad]).reshape(4, -1)
cell_x = np.stack([gx[c] for c in quad]).mean(axis=0).ravel()
cell_y = np.stack([gy[c] for c in quad]).mean(axis=0).ravel()
cell_z = np.stack([surface[c] for c in quad]).mean(axis=0).ravel()
cell_depth = np.stack([depth[c] for c in quad]).mean(axis=0).ravel()

# Painter's algorithm: far cells first, so nearer cells paint over them
order = np.argsort(-cell_depth, kind="stable")
order = order[np.isfinite(cell_depth[order]) & np.isfinite(cell_z[order])]
cells = alt.Data(
    values={
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {"cx": float(cell_x[i]), "cy": float(cell_y[i]), "cz": float(cell_z[i])},
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [[[float(corner_x[k, i]), float(corner_y[k, i])] for k in (0, 1, 2, 3, 0)]],
                },
            }
            for i in order
        ],
    },
    format=alt.DataFormat(property="features"),
)


# Axes of the box: x along the front right edge, y along the front left edge, z up the left corner
tick_len = 0.06
x_edge = project(x_ticks, y0, z0)
y_edge = project(x0, y_ticks, z0)
z_edge = project(x0, y1, z_ticks)
x_out = project(x_ticks, y0 - tick_len * (y1 - y0), z0)
y_out = project(x0 - tick_len * (x1 - x0), y_ticks, z0)
z_out = project(x0, y1, z_ticks)
segments = []
for name, edge, out in (("right", x_edge, x_out), ("left", y_edge, y_out)):
    segments.append((f"{name}-axis", [edge[0][0], edge[0][-1]], [edge[1][0], edge[1][-1]]))
    segments += [(f"{name}-{i}", [edge[0][i], out[0][i]], [edge[1][i], out[1][i]]) for i in range(len(edge[0]))]
segments.append(("up-axis", [z_edge[0][0], z_edge[0][-1]], [z_edge[1][0], z_edge[1][-1]]))
segments += [(f"up-{i}", [z_edge[0][i], z_edge[0][i] - 0.05], [z_edge[1][i]] * 2) for i in range(len(z_ticks))]
axis_lines = pd.DataFrame(
    [(name, k, sx[k], sy[k]) for name, sx, sy in segments for k in range(2)], columns=["_seg", "_end", "_sx", "_sy"]
)

# Tick values and axis names, pushed outwards from the box
x_lab = project(x_ticks, y0 - 2.2 * tick_len * (y1 - y0), z0)
y_lab = project(x0 - 2.2 * tick_len * (x1 - x0), y_ticks, z0)
x_title = project((x0 + x1) / 2, y0 - 7 * tick_len * (y1 - y0), z0)
y_title = project(x0 - 7 * tick_len * (x1 - x0), (y0 + y1) / 2, z0)
z_top = project(x0, y1, z1)
x_angle = np.degrees(np.arctan2(x_edge[1][-1] - x_edge[1][0], x_edge[0][-1] - x_edge[0][0]))
y_angle = np.degrees(np.arctan2(y_edge[1][0] - y_edge[1][-1], y_edge[0][0] - y_edge[0][-1]))
tick_labels = [
    pd.DataFrame({"_sx": lab[0], "_sy": lab[1], "_text": [f"{t:,.6g}" for t in ticks]})
    for lab, ticks in ((x_lab, x_ticks), (y_lab, y_ticks), ((z_edge[0] - 0.08, z_edge[1]), z_ticks))
]
titles = pd.DataFrame(
    {
        "_sx": [x_title[0], y_title[0], z_top[0] - 0.1],
        "_sy": [x_title[1], y_title[1], z_top[1] + 0.22],
        "_text": [X_TITLE, Y_TITLE, Z_AXIS_TITLE],
        "_angle": [-x_angle, -y_angle, 0],
    }
)

# Everything drawn lives in one identity projection, which keeps the aspect ratio and fits the
# view to the extent of the drawn points: the corner markers below add room for the text
all_sx = np.concatenate([corner_x.ravel(), axis_lines["_sx"], [x_title[0], y_title[0], z_top[0] - 0.35]])
all_sy = np.concatenate([corner_y.ravel(), axis_lines["_sy"], [x_title[1], y_title[1], z_top[1] + 0.5]])
bounds = pd.DataFrame(
    {"_sx": [np.nanmin(all_sx) - 0.1, np.nanmax(all_sx) + 0.1], "_sy": [np.nanmin(all_sy), np.nanmax(all_sy)]}
)
geo = {"longitude": "_sx:Q", "latitude": "_sy:Q"}

lo, hi = df[Z].min(), df[Z].max()
surface_layer = (
    alt.Chart(cells)
    .mark_geoshape(strokeWidth=0.4, stroke=INK, strokeOpacity=0.18)
    .encode(
        color=alt.Color(
            "properties.cz:Q",
            title=Z_TITLE,
            scale=alt.Scale(
                domain=[lo + p * (hi - lo) for p, _ in SEQ_FIELDS], range=[c for _, c in SEQ_FIELDS], interpolate="rgb"
            ),
            legend=alt.Legend(
                orient="right",
                direction="vertical",
                titleFontSize=20,
                labelFontSize=16,
                labelColor=INK_SOFT,
                titleColor=INK,
                gradientLength=240,
                gradientThickness=22,
            ),
        ),
        tooltip=[
            alt.Tooltip("properties.cx:Q", title=X, format=".4~g"),
            alt.Tooltip("properties.cy:Q", title=Y, format=".4~g"),
            alt.Tooltip("properties.cz:Q", title=Z, format=".4~g"),
        ],
    )
)
bounds_layer = alt.Chart(bounds).mark_point(opacity=0).encode(**geo)
axis_layer = (
    alt.Chart(axis_lines)
    .mark_line(color=INK_SOFT, strokeWidth=1.2)
    .encode(**geo, detail="_seg:N", order=alt.Order("_end", type="quantitative"))
)
label_layers = [
    alt.Chart(frame)
    .mark_text(fontSize=18, color=INK_SOFT, align=align, baseline="middle")
    .encode(**geo, text="_text:N")
    for frame, align in zip(tick_labels, ("center", "center", "right"), strict=True)
]
title_layer = (
    alt.Chart(titles)
    .mark_text(fontSize=22, color=INK, align="center", baseline="bottom", dy=-4)
    .encode(**geo, text="_text:N", angle=alt.Angle("_angle", type="quantitative", scale=None))
)

chart = (
    alt.layer(surface_layer, bounds_layer, axis_layer, *label_layers, title_layer)
    .project(type="identity", reflectY=True)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        title=alt.Title("surface-basic · python · altair · anyplot.ai", fontSize=24, color=INK),
        background=PAGE_BG,
    )
    .configure_view(strokeWidth=0, fill=PAGE_BG)
)

# Save outputs, padded (never cropped) to the 3200 x 1800 target
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")
TW, TH = 3200, 1800
img = Image.open(f"plot-{THEME}.png").convert("RGB")
if img.size != (TW, TH):
    scale = min(1.0, TW / img.width, TH / img.height)
    img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    canvas.paste(img, ((TW - img.width) // 2, (TH - img.height) // 2))
    canvas.save(f"plot-{THEME}.png")
