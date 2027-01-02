""" anyplot.ai
contour-basic: Basic Contour Plot
Library: altair 6.3.0 | Python 3.14.11
Quality: 86/100 | Updated: 2027-01-02
"""

import importlib
import math
import os
import sys

from PIL import Image


# Drop this script's dir so `altair` resolves to the installed package, not this file
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != os.path.dirname(os.path.abspath(__file__))]
alt = importlib.import_module("altair")
np = importlib.import_module("numpy")
pd = importlib.import_module("pandas")

# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp for filled fields: (position, hex) stops, low → high
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
TARGET_LEVELS = 10  # about this many isolines across the data's range
MAJOR_EVERY = 2  # every second isoline is a labeled key level
FIELD_SIDE = 425  # chart units (x4 = 1700 px) of the longer side of the field at equal scale
LABEL_BOX_W, LABEL_BOX_H = 40, 13  # chart units of the room one key-level label needs
PAD = 10  # chart units around the chart

# Columns: set these to your table's column names
EAST = "Distance East (km)"  # role: x
NORTH = "Distance North (km)"  # role: y
ELEVATION = "Elevation (m)"  # role: z

# Data: replace this block with your own table, for example df = pd.read_csv("terrain.csv")
gx, gy = np.meshgrid(np.linspace(0, 10, 100), np.linspace(0, 10, 100))
df = pd.DataFrame(
    {
        EAST: gx.ravel(),
        NORTH: gy.ravel(),
        ELEVATION: (
            850 * np.exp(-((gx - 7) ** 2 + (gy - 7) ** 2) / 4.0)
            + 550 * np.exp(-((gx - 2.5) ** 2 + (gy - 3) ** 2) / 3.0)
            - 180 * np.exp(-((gx - 5) ** 2 + (gy - 5) ** 2) / 8.0)
            + 12 * gx
            + 350
        ).ravel(),
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
fx, fy, fz = EAST.translate(ESCAPE), NORTH.translate(ESCAPE), ELEVATION.translate(ESCAPE)

grid = df.pivot_table(index=NORTH, columns=EAST, values=ELEVATION)
x = grid.columns.to_numpy(dtype=float)
y = grid.index.to_numpy(dtype=float)
elevation = grid.to_numpy()
half_x = np.diff(x).mean() / 2
half_y = np.diff(y).mean() / 2

# Cell edges of the filled field, one rectangle per grid cell
cells = df.assign(x_lo=df[EAST] - half_x, x_hi=df[EAST] + half_x, y_lo=df[NORTH] - half_y, y_hi=df[NORTH] + half_y)

# Isoline levels at an even step across the data's range; every MAJOR_EVERY-th is a key level
raw_step = (np.nanmax(elevation) - np.nanmin(elevation)) / TARGET_LEVELS
magnitude = 10 ** math.floor(math.log10(raw_step))
MINOR_STEP = next(m * magnitude for m in (1, 2, 5, 10) if m * magnitude >= raw_step)
first = math.ceil(np.nanmin(elevation) / MINOR_STEP)
last = math.floor(np.nanmax(elevation) / MINOR_STEP)
levels = [k * MINOR_STEP for k in range(first, last + 1)]
major_levels = [k * MINOR_STEP for k in range(first, last + 1) if k % MAJOR_EVERY == 0]

# Contour line segments by marching squares, with the midpoint of each key-level segment
corner_min = np.minimum.reduce([elevation[:-1, :-1], elevation[1:, :-1], elevation[:-1, 1:], elevation[1:, 1:]])
corner_max = np.maximum.reduce([elevation[:-1, :-1], elevation[1:, :-1], elevation[:-1, 1:], elevation[1:, 1:]])
segments = []
level_midpts = {lv: [] for lv in major_levels}
for lv in levels:
    crossing = (corner_min < lv) & (corner_max >= lv)
    for i, j in np.argwhere(crossing):
        z00, z10, z01, z11 = elevation[i, j], elevation[i + 1, j], elevation[i, j + 1], elevation[i + 1, j + 1]
        case = int(z00 >= lv) | (int(z10 >= lv) << 1) | (int(z01 >= lv) << 2) | (int(z11 >= lv) << 3)
        x0, x1, y0, y1 = x[j], x[j + 1], y[i], y[i + 1]
        edges = []
        if (case & 1) != ((case >> 1) & 1):
            t = (lv - z00) / (z10 - z00) if z10 != z00 else 0.5
            edges.append((x0, y0 + t * (y1 - y0)))
        if ((case >> 1) & 1) != ((case >> 3) & 1):
            t = (lv - z10) / (z11 - z10) if z11 != z10 else 0.5
            edges.append((x0 + t * (x1 - x0), y1))
        if ((case >> 2) & 1) != ((case >> 3) & 1):
            t = (lv - z01) / (z11 - z01) if z11 != z01 else 0.5
            edges.append((x1, y0 + t * (y1 - y0)))
        if (case & 1) != ((case >> 2) & 1):
            t = (lv - z00) / (z01 - z00) if z01 != z00 else 0.5
            edges.append((x0 + t * (x1 - x0), y0))
        if len(edges) >= 2:
            segments.append(
                {"x1": edges[0][0], "y1": edges[0][1], "x2": edges[1][0], "y2": edges[1][1], "level": float(lv)}
            )
            if lv in level_midpts:
                level_midpts[lv].append(((edges[0][0] + edges[1][0]) / 2, (edges[0][1] + edges[1][1]) / 2))
            if len(edges) == 4:
                segments.append(
                    {"x1": edges[2][0], "y1": edges[2][1], "x2": edges[3][0], "y2": edges[3][1], "level": float(lv)}
                )

df_lines = pd.DataFrame(segments, columns=["x1", "y1", "x2", "y2", "level"])
df_major = df_lines[df_lines["level"].isin(major_levels)]

# Scale of the field: one data unit is as long in both directions when both axis names end in the
# same unit in parentheses, so round hills stay round; otherwise the field fills the plot area
span_x, span_y = x[-1] - x[0] + 2 * half_x, y[-1] - y[0] + 2 * half_y
same_unit = EAST.endswith(")") and NORTH.endswith(")") and EAST.split("(")[-1] == NORTH.split("(")[-1]
if same_unit:
    px_per_unit = FIELD_SIDE / max(span_x, span_y)
    view_w, view_h = span_x * px_per_unit, span_y * px_per_unit
else:
    view_w = view_h = 450  # plot area after the fit; only sizes the label boxes below
    px_per_unit = min(view_w / span_x, view_h / span_y)

# Key-level labels: each sits where its line runs level under the text and no other line comes
# near the label box; the first is on the ray east of the peak, each next one as far as possible
# from those already placed
seg_xy = df_lines[["x1", "y1", "x2", "y2"]].to_numpy()
seg_level = df_lines["level"].to_numpy()
box_w, box_h = 0.5 * LABEL_BOX_W / px_per_unit, 0.5 * LABEL_BOX_H / px_per_unit
gap = 1 / px_per_unit


def fits(p, lv):
    """True when the label box at p is on a level stretch of line lv and clear of other lines."""
    edge = 1.5 * box_w
    if not (x[0] + edge < p[0] < x[-1] - edge and y[0] + edge < p[1] < y[-1] - edge):
        return False
    ends = np.vstack([seg_xy[:, :2], seg_xy[:, 2:]])
    ends_level = np.concatenate([seg_level, seg_level])
    dx, dy = np.abs(ends[:, 0] - p[0]), np.abs(ends[:, 1] - p[1])
    own = ends_level == lv
    if np.any(~own & (dx < box_w + gap) & (dy < box_h + gap)):
        return False
    return not np.any(own & (dx < box_w) & (dy > box_h) & (dx**2 + dy**2 < (2 * box_w) ** 2))


peak = df.loc[df[ELEVATION].idxmax()]
placed = []
for lv in major_levels:
    pts = [p for p in level_midpts[lv] if fits(p, lv)]
    pts = [
        p
        for p in pts
        if all(abs(p[0] - q[0]) > 2 * box_w + gap or abs(p[1] - q[1]) > 2 * box_h + gap for q, _ in placed)
    ]
    if not pts:
        continue
    if not placed:
        pick = min(pts, key=lambda p: abs(math.atan2(p[1] - peak[NORTH], p[0] - peak[EAST])))
    else:
        pick = max(pts, key=lambda p: min(math.hypot(p[0] - q[0], p[1] - q[1]) for q, _ in placed))
    placed.append((pick, lv))
df_labels = pd.DataFrame([{"x": p[0], "y": p[1], "label": f"{lv} m"} for p, lv in placed])

# Plot title — 64 chars, sized to fit the square canvas
title_str = "Mountain Terrain · contour-basic · python · altair · anyplot.ai"

x_scale = alt.Scale(domain=[x[0] - half_x, x[-1] + half_x], nice=False, zero=False)
y_scale = alt.Scale(domain=[y[0] - half_y, y[-1] + half_y], nice=False, zero=False)
lo, hi = np.nanmin(elevation), np.nanmax(elevation)
seq_scale = alt.Scale(
    domain=[lo + p * (hi - lo) for p, _ in SEQ_FIELDS], range=[c for _, c in SEQ_FIELDS], interpolate="rgb"
)

# Filled contour: one rectangle per grid cell, colored by the Imprint sequential ramp
filled = (
    alt.Chart(cells)
    .mark_rect()
    .encode(
        x=alt.X("x_lo", type="quantitative", scale=x_scale, title=EAST),
        x2="x_hi",
        y=alt.Y("y_lo", type="quantitative", scale=y_scale, title=NORTH),
        y2="y_hi",
        color=alt.Color(
            fz,
            type="quantitative",
            title=ELEVATION,
            scale=seq_scale,
            legend=alt.Legend(titleFontSize=12, labelFontSize=10, gradientLength=200, gradientThickness=16),
        ),
        tooltip=[
            alt.Tooltip(fx, title=EAST, format=".1f"),
            alt.Tooltip(fy, title=NORTH, format=".1f"),
            alt.Tooltip(fz, title=ELEVATION, format=".0f"),
        ],
    )
)

# Isolines: a page-colored halo under an ink line keeps them visible on every part of the ramp
line_x = alt.X("x1:Q", scale=x_scale)
line_y = alt.Y("y1:Q", scale=y_scale)
minor_halo = (
    alt.Chart(df_lines)
    .mark_rule(strokeWidth=3.0, opacity=0.35, color=PAGE_BG)
    .encode(x=line_x, y=line_y, x2="x2:Q", y2="y2:Q")
)
minor_lines = (
    alt.Chart(df_lines)
    .mark_rule(strokeWidth=1.0, opacity=0.55, color=INK)
    .encode(x=line_x, y=line_y, x2="x2:Q", y2="y2:Q")
)
major_halo = (
    alt.Chart(df_major)
    .mark_rule(strokeWidth=4.4, opacity=0.6, color=PAGE_BG)
    .encode(x=line_x, y=line_y, x2="x2:Q", y2="y2:Q")
)
major_lines = (
    alt.Chart(df_major)
    .mark_rule(strokeWidth=2.0, opacity=0.95, color=INK)
    .encode(x=line_x, y=line_y, x2="x2:Q", y2="y2:Q")
)

# Key-level labels with a page-colored outline for contrast on any fill
label_enc = {"x": alt.X("x:Q", scale=x_scale), "y": alt.Y("y:Q", scale=y_scale), "text": "label:N"}
label_halo = (
    alt.Chart(df_labels)
    .mark_text(fontSize=12, fontWeight="bold", color=PAGE_BG, stroke=PAGE_BG, strokeWidth=5, strokeJoin="round")
    .encode(**label_enc)
)
label_text = alt.Chart(df_labels).mark_text(fontSize=12, fontWeight="bold", color=INK).encode(**label_enc)

# Equal scale: the plot area itself is the field's size; otherwise the chart fits the canvas
# (fit makes the view what is left of the canvas, so the padding gives a square field the same room
# around it in both directions: about 150 units of axes, legend, title and padding each way)
padding = {"left": PAD, "right": PAD, "top": PAD + 51, "bottom": PAD + 50} if same_unit else PAD
chart = (
    alt.layer(filled, minor_halo, minor_lines, major_halo, major_lines, label_halo, label_text)
    .properties(
        width=600,
        height=600,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=padding,
        title=alt.Title(title_str, fontSize=16, anchor="middle", color=INK),
        background=PAGE_BG,
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.10,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=12,
        tickSize=6,
    )
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK, padding=8)
)

# Save PNG, then bring any size drift to exactly 3200 × 1800 without cropping
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
TW, TH = 2400, 2400
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

# Save interactive HTML
chart.save(f"plot-{THEME}.html")
