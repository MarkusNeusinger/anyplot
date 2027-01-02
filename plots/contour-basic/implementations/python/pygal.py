""" anyplot.ai
contour-basic: Basic Contour Plot
Library: pygal 3.1.3 | Python 3.14.11
Quality: 85/100 | Updated: 2027-01-02
"""

import os
import re

import cairosvg
import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint sequential ramp for fields (filled contours), low -> high
if THEME == "light":
    SEQ_FIELDS = [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
else:
    SEQ_FIELDS = [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]

# Constants
TARGET_LEVELS = 18  # about this many evenly stepped isolines over the field's range
# marching squares: corner bit mask (bottom-left 1, bottom-right 2, top-right 4, top-left 8) -> edge pairs
CELL_SEGMENTS = {
    1: [("l", "b")], 14: [("l", "b")],
    2: [("b", "r")], 13: [("b", "r")],
    3: [("l", "r")], 12: [("l", "r")],
    4: [("r", "t")], 11: [("r", "t")],
    5: [("l", "t"), ("b", "r")],
    6: [("b", "t")], 9: [("b", "t")],
    7: [("l", "t")], 8: [("l", "t")],
    10: [("l", "b"), ("r", "t")],
}  # fmt: skip
CANVAS_W, CANVAS_H = 2400, 2400
MARGIN_L, BOX_W, BOX_H = 230, 1750, 1750  # left margin and the box the field fits into
BOX_TOP = 290
FONT = "DejaVu Sans, Helvetica, Arial, sans-serif"


def hex_rgb(h):
    return np.array([int(h[i : i + 2], 16) for i in (1, 3, 5)], dtype=float)


def ramp_rgb(stops, t):
    pos = [p for p, _ in stops]
    return np.array([np.interp(t, pos, [hex_rgb(c)[k] for _, c in stops]) for k in range(3)])


def rgb_hex(rgb):
    r, g, b = np.clip(np.round(rgb), 0, 255).astype(int)
    return f"#{r:02x}{g:02x}{b:02x}"


def luminance(rgb):
    lin = np.where(rgb / 255 <= 0.03928, rgb / 255 / 12.92, ((rgb / 255 + 0.055) / 1.055) ** 2.4)
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


# Columns: set these to your table's column names
EAST = "Distance East (km)"  # role: x
NORTH = "Distance North (km)"  # role: y
ELEVATION = "Elevation (m)"  # role: z

# Data: replace this block with your own table, for example df = pd.read_csv("terrain.csv")
grid_x, grid_y = np.meshgrid(np.linspace(0, 10, 80), np.linspace(0, 10, 80))
elevation = (
    850 * np.exp(-((grid_x - 7) ** 2 + (grid_y - 7) ** 2) / 4.0)
    + 550 * np.exp(-((grid_x - 2.5) ** 2 + (grid_y - 3) ** 2) / 3.0)
    - 180 * np.exp(-((grid_x - 5) ** 2 + (grid_y - 5) ** 2) / 8.0)
    + 12 * grid_x
    + 350
)
df = pd.DataFrame({EAST: grid_x.ravel(), NORTH: grid_y.ravel(), ELEVATION: elevation.ravel()})

# Plot: reads only df and the constants above
field = df.dropna(subset=[EAST, NORTH]).pivot(index=NORTH, columns=EAST, values=ELEVATION)
xs, ys, z = field.columns.to_numpy(), field.index.to_numpy(), field.to_numpy()
z_min, z_max = float(np.nanmin(z)), float(np.nanmax(z))
n_rows, n_cols = z.shape


def nice_ticks(lo, hi, target=6):
    """Round tick values (1, 2 or 5 times a power of ten) over [lo, hi]."""
    raw = (hi - lo) / (target - 1)
    base = 10 ** np.floor(np.log10(raw))
    tick_step = base * next(m for m in (1, 2, 5, 10) if raw <= base * m)
    return np.arange(np.ceil(lo / tick_step - 1e-9) * tick_step, hi + tick_step * 1e-9, tick_step) + 0.0


# Equal scale when both axis names end in the same unit; otherwise the field fills its box
x_unit, y_unit = (re.search(r"\(([^)]*)\)\s*$", name) for name in (EAST, NORTH))
x_span, y_span = float(xs.max() - xs.min()), float(ys.max() - ys.min())
same_unit = bool(x_unit and y_unit and x_unit.group(1) == y_unit.group(1))
scale = min(BOX_W / x_span, BOX_H / y_span) if same_unit else None
fit_w, fit_h = (x_span * scale, y_span * scale) if same_unit else (BOX_W, BOX_H)
MARGIN_T = int(round(BOX_TOP + (BOX_H - fit_h) / 2))
MARGIN_R = int(round(CANVAS_W - MARGIN_L - fit_w))
MARGIN_B = int(round(CANVAS_H - MARGIN_T - fit_h))

span = z_max - z_min
step = 10 ** np.floor(np.log10(span / TARGET_LEVELS))
step *= next(m for m in (1, 2, 5, 10) if span / (step * m) <= TARGET_LEVELS)
major_step = step * 4  # every fourth isoline is a labelled major line
levels = np.arange(np.ceil(z_min / step) * step, z_max, step)
major_levels = {v for v in levels if np.isclose(v / major_step, round(v / major_step))}
level_t = {lvl: (lvl - z_min) / span for lvl in levels}

# Marching squares: segments per level in data coordinates, chained into polylines
polylines = {}
for lvl in levels:
    segs = []
    for i in range(n_rows - 1):
        for j in range(n_cols - 1):
            z00, z01, z10, z11 = z[i, j], z[i, j + 1], z[i + 1, j], z[i + 1, j + 1]
            if np.isnan([z00, z01, z10, z11]).any():
                continue
            case = (z00 >= lvl) | ((z01 >= lvl) << 1) | ((z11 >= lvl) << 2) | ((z10 >= lvl) << 3)
            x0, x1, y0, y1 = xs[j], xs[j + 1], ys[i], ys[i + 1]
            edge = {
                "l": (x0, y0 + (y1 - y0) * (lvl - z00) / (z10 - z00)) if z10 != z00 else (x0, (y0 + y1) / 2),
                "r": (x1, y0 + (y1 - y0) * (lvl - z01) / (z11 - z01)) if z11 != z01 else (x1, (y0 + y1) / 2),
                "t": (x0 + (x1 - x0) * (lvl - z10) / (z11 - z10), y1) if z11 != z10 else ((x0 + x1) / 2, y1),
                "b": (x0 + (x1 - x0) * (lvl - z00) / (z01 - z00), y0) if z01 != z00 else ((x0 + x1) / 2, y0),
            }
            segs += [(edge[p], edge[q]) for p, q in CELL_SEGMENTS.get(int(case), [])]

    # chain segments that share an endpoint into polylines
    ends = {}
    for k, (a, b) in enumerate(segs):
        for p in (a, b):
            ends.setdefault((round(p[0], 6), round(p[1], 6)), []).append(k)
    used = [False] * len(segs)
    lines = []
    for k in range(len(segs)):
        if used[k]:
            continue
        used[k] = True
        chain = [segs[k][0], segs[k][1]]
        for forward in (True, False):
            while True:
                tip = chain[-1] if forward else chain[0]
                nxt = next((m for m in ends[(round(tip[0], 6), round(tip[1], 6))] if not used[m]), None)
                if nxt is None:
                    break
                used[nxt] = True
                a, b = segs[nxt]
                far = b if (round(a[0], 6), round(a[1], 6)) == (round(tip[0], 6), round(tip[1], 6)) else a
                chain = chain + [far] if forward else [far] + chain
        lines.append(chain)
    polylines[lvl] = lines

# Isoline colors: the level's own fill color, pushed toward ink or page by contrast, so lines
# stay visible on both the pale and the dark end of the ramp
line_colors = {}
for lvl in levels:
    fill = ramp_rgb(SEQ_FIELDS, level_t[lvl])
    target = hex_rgb("#FAF8F1") if luminance(fill) < 0.3 else hex_rgb("#1A1A17")
    major = lvl in major_levels
    line_colors[lvl] = rgb_hex(fill + (target - fill) * (1.0 if major else 0.75))

# pygal draws the isolines: one XY series per polyline, drawn in the level's color
series = [(lvl, chain) for lvl in levels for chain in polylines[lvl]]
style = Style(
    background=PAGE_BG,
    plot_background="transparent",
    foreground=INK_SOFT,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=tuple(line_colors[lvl] for lvl, _ in series),
    font_family=FONT,
    title_font_family=FONT,
    label_font_family=FONT,
    major_label_font_family=FONT,
    tooltip_font_family=FONT,
    tooltip_font_size=28,
    legend_font_size=32,
    opacity="1",
    opacity_hover="1",
    dot_opacity="0",
)
chart = pygal.XY(
    width=CANVAS_W,
    height=CANVAS_H,
    style=style,
    show_legend=False,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    show_dots=False,
    margin_left=MARGIN_L,
    margin_right=MARGIN_R,
    margin_top=MARGIN_T,
    margin_bottom=MARGIN_B,
    xrange=(float(xs.min()), float(xs.max())),
    range=(float(ys.min()), float(ys.max())),
    truncate_label=-1,
)
for lvl, chain in series:
    width = 4 if lvl in major_levels else 2
    unit = ELEVATION.split("(")[-1].rstrip(")")
    # invisible dots on every third point carry the hover text; the picture stays the same
    dots = [{"value": p, "node": {"r": 9}} if k % 3 == 0 else p for k, p in enumerate(chain)]
    chart.add(
        f"{lvl:.0f} {unit}",
        dots,
        stroke_style={"width": width},
        show_dots=True,
        formatter=lambda p, lvl=lvl, unit=unit: f"{lvl:.0f} {unit} isoline at {p[0]:.1f} km E, {p[1]:.1f} km N",
    )
base_svg = chart.render(is_unicode=True)

# Read pygal's own data -> pixel mapping back from the first drawn path
first = re.search(r'<path d="M([^"]+)" class="line', base_svg).group(1).replace("L", " ").split()
pts_px = np.array(first, dtype=float).reshape(-1, 2)
pts_data = np.array(series[0][1], dtype=float)
ax_, bx_ = np.polyfit(pts_data[:, 0], pts_px[:, 0], 1)
ay_, by_ = np.polyfit(pts_data[:, 1], pts_px[:, 1], 1)


def to_px(x, y):
    return ax_ * x + bx_ + MARGIN_L, ay_ * y + by_ + MARGIN_T


left_px, bottom_px = to_px(xs.min(), ys.min())
right_px, top_px = to_px(xs.max(), ys.max())
plot_w, plot_h = right_px - left_px, bottom_px - top_px

# Filled contour: one rect per grid cell, colored by the ramp at the cell mean
below = []
cell_mean = (z[:-1, :-1] + z[:-1, 1:] + z[1:, :-1] + z[1:, 1:]) / 4
cell_t = np.clip((cell_mean - z_min) / (z_max - z_min), 0.0, 1.0)
for i in range(n_rows - 1):
    for j in range(n_cols - 1):
        if np.isnan(cell_t[i, j]):
            continue
        x_a, y_a = to_px(xs[j], ys[i + 1])
        x_b, y_b = to_px(xs[j + 1], ys[i])
        below.append(
            f'<rect x="{x_a:.2f}" y="{y_a:.2f}" width="{x_b - x_a + 0.6:.2f}" height="{y_b - y_a + 0.6:.2f}" '
            f'fill="{rgb_hex(ramp_rgb(SEQ_FIELDS, cell_t[i, j]))}" stroke="none"/>'
        )

above = []

# Level labels on the major isolines, each placed as far as possible from the others
top_i, top_j = np.unravel_index(np.nanargmax(z), z.shape)
peak_px = to_px(xs[top_j], ys[top_i])
# ghost ring around the summit keeps its crowded isolines free of labels
placed = [(peak_px[0] + 150 * np.cos(a), peak_px[1] + 150 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 9)]
for lvl in [v for v in levels if v in major_levels]:
    best, best_score = None, -1.0
    for max_slope in (0.2, 0.5, 100.0):  # prefer where the line runs level, relax only if none does
        for chain in polylines[lvl]:
            for k in range(2, len(chain) - 3):
                # direction over a few neighbours, so a label sits where the line itself is level
                (ax, ay), (bx, by) = to_px(*chain[k - 2]), to_px(*chain[k + 3])
                if abs(by - ay) > max_slope * abs(bx - ax):
                    continue
                mx, my = to_px((chain[k][0] + chain[k + 1][0]) / 2, (chain[k][1] + chain[k + 1][1]) / 2)
                if not (left_px + 90 < mx < right_px - 90 and top_px + 40 < my < bottom_px - 40):
                    continue
                score = min((mx - px) ** 2 + (my - py) ** 2 for px, py in placed)
                if score > best_score:
                    best, best_score = (mx, my), score
        if best is not None:
            break
    if best is None:
        continue
    placed.append(best)
    label = f"{lvl:.0f} m"
    above.append(
        f'<rect x="{best[0] - 11 * len(label) - 10:.2f}" y="{best[1] - 25:.2f}" width="{22 * len(label) + 20}" '
        f'height="50" rx="10" fill="{PAGE_BG}" fill-opacity="0.88"/>'
        f'<text x="{best[0]:.2f}" y="{best[1] + 13:.2f}" text-anchor="middle" fill="{INK}" '
        f'style="font-size:38px;font-family:{FONT};font-weight:600">{label}</text>'
    )

# L-shaped frame
above.append(
    f'<path d="M{left_px:.2f} {top_px:.2f} L{left_px:.2f} {bottom_px:.2f} L{right_px:.2f} {bottom_px:.2f}" '
    f'fill="none" stroke="{INK_SOFT}" stroke-width="2"/>'
)

# Axis ticks and titles
for x_val in nice_ticks(xs.min(), xs.max()):
    tx = left_px + (x_val - xs.min()) / x_span * plot_w
    above.append(
        f'<line x1="{tx:.2f}" y1="{bottom_px:.2f}" x2="{tx:.2f}" y2="{bottom_px + 10:.2f}" '
        f'stroke="{INK_SOFT}" stroke-width="1.5"/>'
        f'<text x="{tx:.2f}" y="{bottom_px + 44:.2f}" text-anchor="middle" fill="{INK_SOFT}" '
        f'style="font-size:38px;font-family:{FONT}">{x_val:g}</text>'
    )
for y_val in nice_ticks(ys.min(), ys.max()):
    ty = bottom_px - (y_val - ys.min()) / y_span * plot_h
    above.append(
        f'<line x1="{left_px - 10:.2f}" y1="{ty:.2f}" x2="{left_px:.2f}" y2="{ty:.2f}" '
        f'stroke="{INK_SOFT}" stroke-width="1.5"/>'
        f'<text x="{left_px - 18:.2f}" y="{ty + 13:.2f}" text-anchor="end" fill="{INK_SOFT}" '
        f'style="font-size:38px;font-family:{FONT}">{y_val:g}</text>'
    )
y_title_x, y_title_y = left_px - 130, top_px + plot_h / 2
above.append(
    f'<text x="{left_px + plot_w / 2:.2f}" y="{bottom_px + 110:.2f}" text-anchor="middle" fill="{INK}" '
    f'style="font-size:44px;font-weight:500;font-family:{FONT}">{EAST}</text>'
    f'<text x="{y_title_x:.2f}" y="{y_title_y:.2f}" text-anchor="middle" fill="{INK}" '
    f'style="font-size:44px;font-weight:500;font-family:{FONT}" '
    f'transform="rotate(-90, {y_title_x:.2f}, {y_title_y:.2f})">{NORTH}</text>'
)

# Colorbar: the same ramp, high values on top
cb_w, cb_h = 48, plot_h * 0.80
cb_x, cb_y = right_px + 80, top_px + (plot_h - cb_h) / 2
n_cb = 120
for i in range(n_cb):
    color = rgb_hex(ramp_rgb(SEQ_FIELDS, 1.0 - i / (n_cb - 1)))
    above.append(
        f'<rect x="{cb_x:.2f}" y="{cb_y + i * cb_h / n_cb:.2f}" width="{cb_w}" '
        f'height="{cb_h / n_cb + 0.6:.2f}" fill="{color}" stroke="none"/>'
    )
above.append(
    f'<rect x="{cb_x:.2f}" y="{cb_y:.2f}" width="{cb_w}" height="{cb_h:.2f}" '
    f'fill="none" stroke="{INK_SOFT}" stroke-width="1.2"/>'
)
for tick in sorted(major_levels):
    tick_y = cb_y + (1 - (tick - z_min) / span) * cb_h
    above.append(
        f'<line x1="{cb_x + cb_w:.2f}" y1="{tick_y:.2f}" x2="{cb_x + cb_w + 10:.2f}" y2="{tick_y:.2f}" '
        f'stroke="{INK_SOFT}" stroke-width="1.5"/>'
        f'<text x="{cb_x + cb_w + 16:.2f}" y="{tick_y + 13:.2f}" fill="{INK_SOFT}" '
        f'style="font-size:38px;font-family:{FONT}">{tick:.0f}</text>'
    )
cb_title_x, cb_title_y = cb_x + cb_w + 160, cb_y + cb_h / 2
above.append(
    f'<text x="{cb_title_x:.2f}" y="{cb_title_y:.2f}" text-anchor="middle" fill="{INK}" '
    f'style="font-size:40px;font-weight:500;font-family:{FONT}" '
    f'transform="rotate(90, {cb_title_x:.2f}, {cb_title_y:.2f})">{ELEVATION}</text>'
)

# Title
above.append(
    f'<text x="{CANVAS_W / 2:.2f}" y="105" text-anchor="middle" fill="{INK}" '
    f'style="font-size:66px;font-weight:600;font-family:{FONT}">contour-basic · python · pygal · anyplot.ai</text>'
)

# Assemble: fills under pygal's isolines, labels and chrome on top
plot_idx = base_svg.rfind("<g", 0, base_svg.find('class="plot"'))
output_svg = base_svg[:plot_idx] + "\n".join(below) + "\n" + base_svg[plot_idx:]
output_svg = output_svg.replace("</svg>", "\n".join(above) + "\n</svg>")

# Save
cairosvg.svg2png(bytestring=output_svg.encode("utf-8"), write_to=f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "w", encoding="utf-8") as f:
    f.write(
        f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>contour-basic · python · pygal · anyplot.ai</title>"
        f"<style>body{{margin:0;background:{PAGE_BG};display:flex;justify-content:center;align-items:center;"
        f"min-height:100vh}}svg{{max-width:100%;height:auto}}</style></head><body>{output_svg}</body></html>"
    )
