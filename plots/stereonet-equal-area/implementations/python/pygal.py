"""anyplot.ai
stereonet-equal-area: Structural Geology Stereonet (Equal-Area Projection)
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os
import sys


# Remove this file's directory from sys.path so `import pygal` resolves to the
# installed package, not this script (which shares the same name).
_this_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _this_dir]

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme-adaptive chrome (Imprint palette) ------------------------------------
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per feature type in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
DENSITY = "#AE3030"  # matte red - pole-concentration "hotspot" emphasis

# Constants
SIGMA_LEVELS = (2, 4, 6)  # Kamb contour levels in standard deviations above the expected count
KAMB_SIGMAS = 3  # counting circle sized so that 3 sigma of count is significant (Kamb 1959)


def clip_to_circle(x, y):
    """Clip a point to the primitive circle (r <= 1)."""
    r = np.hypot(x, y)
    return (x / r, y / r) if r > 1.0 else (x, y)


# Columns: set these to your table's column names
STRIKE = "strike"  # role: strike
DIP = "dip"  # role: dip
DIP_DIRECTION = "dip_direction"  # role: dip_direction
FEATURE_TYPE = "feature_type"  # role: feature_type

# Data: replace this block with your own table, for example df = pd.read_csv("measurements.csv")
# Field measurements from a geological mapping campaign (strike/dip, right-hand rule)
rng = np.random.default_rng(42)
sets = [
    # name, count, mean strike, strike sd, mean dip, dip sd, min dip, max dip
    ("Bedding", 25, 40, 8, 30, 5, 5, 85),  # consistent NE strike, moderate SE dip
    ("Faults", 15, 120, 12, 65, 8, 10, 89),  # steeper, striking ESE
    ("Joints", 20, 350, 10, 80, 6, 15, 89),  # sub-vertical, roughly N-S
]
parts = []
for name, n, s_mu, s_sd, d_mu, d_sd, d_lo, d_hi in sets:
    strike = rng.normal(s_mu, s_sd, n) % 360
    parts.append(
        pd.DataFrame(
            {
                STRIKE: strike,
                DIP: np.clip(rng.normal(d_mu, d_sd, n), d_lo, d_hi),
                DIP_DIRECTION: (strike + 90) % 360,
                FEATURE_TYPE: name,
            }
        )
    )
df = pd.concat(parts, ignore_index=True)

# Plot: reads only df and the constants above
# Equal-area (Schmidt net) lower-hemisphere projection: a line of plunge p lies at
# radius r = sqrt(2) * sin((90 - p) / 2). The pole to a plane trends opposite its
# dip direction and plunges 90 deg - dip.
alphas = np.linspace(0, np.pi, 91)
types = list(dict.fromkeys(df[FEATURE_TYPE]))

gc_series, pole_series = {}, {}
for name in types:
    sub = df[df[FEATURE_TYPE] == name]
    gc_data = []
    for s, d in zip(sub[STRIKE], sub[DIP], strict=True):
        d_rad = np.radians(d)
        plunges = np.degrees(np.arcsin(np.sin(d_rad) * np.sin(alphas)))
        trends = s + np.degrees(np.arctan2(np.sin(alphas) * np.cos(d_rad), np.cos(alphas)))
        r = np.sqrt(2) * np.sin(np.radians((90 - plunges) / 2))
        x = r * np.sin(np.radians(trends))
        y = r * np.cos(np.radians(trends))
        if gc_data:
            gc_data.append(None)
        for xi, yi in zip(x, y, strict=True):
            cx, cy = clip_to_circle(float(xi), float(yi))
            gc_data.append((round(cx, 4), round(cy, 4)))
    gc_series[name] = gc_data

    pole_trend = np.radians((sub[DIP_DIRECTION].to_numpy() + 180) % 360)
    pole_r = np.sqrt(2) * np.sin(np.radians(sub[DIP].to_numpy() / 2))
    pole_series[name] = [
        (round(float(a), 4), round(float(b), 4))
        for a, b in zip(pole_r * np.sin(pole_trend), pole_r * np.cos(pole_trend), strict=True)
    ]

# Kamb pole-density estimate + contour extraction
# Counting circle of hemisphere fraction a = k^2 / (N + k^2) (k = 3 sigma); each grid
# node counts the poles inside it (axial data, so the antipode counts too). Expected
# count E = N a, sigma = sqrt(N a (1 - a)); contours sit at E + 2, 4, 6 sigma. pygal has
# no contour primitive, so a small marching-squares pass emits the iso-level crossing
# segments directly - pygal's allow_interruptions then strings them together.
all_poles = np.array([p for name in types for p in pole_series[name]])
n_poles = len(all_poles)
area = KAMB_SIGMAS**2 / (n_poles + KAMB_SIGMAS**2)
expected = n_poles * area
sigma = np.sqrt(n_poles * area * (1 - area))


def net_vectors(x, y):
    """Unit vectors (east, north, down) of net points; poles and grid share this."""
    psi = 2 * np.arcsin(np.clip(np.hypot(x, y) / np.sqrt(2), 0, 1))
    r = np.maximum(np.hypot(x, y), 1e-12)
    return np.stack([np.sin(psi) * x / r, np.sin(psi) * y / r, np.cos(psi)], axis=-1)


gx = gy = np.linspace(-1, 1, 260)
gxx, gyy = np.meshgrid(gx, gy)
cosines = np.abs(net_vectors(gxx, gyy) @ net_vectors(all_poles[:, 0], all_poles[:, 1]).T)
density = (cosines >= 1 - area).sum(axis=-1).astype(float)
density[gxx**2 + gyy**2 > 1.0] = 0.0  # mask outside the primitive circle


def contour_segments(d, level):
    """Marching-squares iso-line segments at `level` (no polyline chaining)."""
    segs = []
    corners = ((0, 1), (1, 2), (2, 3), (3, 0))  # cell edges as corner index pairs
    for j in range(d.shape[0] - 1):
        for i in range(d.shape[1] - 1):
            v = (d[j, i], d[j, i + 1], d[j + 1, i + 1], d[j + 1, i])
            above = tuple(val >= level for val in v)
            if all(above) or not any(above):
                continue
            pos = ((gx[i], gy[j]), (gx[i + 1], gy[j]), (gx[i + 1], gy[j + 1]), (gx[i], gy[j + 1]))
            cross = {}
            for a, b in corners:
                if above[a] != above[b]:
                    t = 0.5 if abs(v[b] - v[a]) < 1e-12 else (level - v[a]) / (v[b] - v[a])
                    cross[(a, b)] = (pos[a][0] + t * (pos[b][0] - pos[a][0]), pos[a][1] + t * (pos[b][1] - pos[a][1]))
            pts = list(cross.values())
            if len(pts) == 2:
                segs.append((pts[0], pts[1]))
            elif len(pts) == 4:  # saddle - pair edges by the cell-centre value
                pairs = [(0, 1), (2, 3)] if sum(v) / 4 >= level else [(0, 3), (1, 2)]
                keys = list(cross)
                segs += [(cross[keys[a]], cross[keys[b]]) for a, b in pairs]
    return segs


contour_data = []
for k in SIGMA_LEVELS:
    for p0, p1 in contour_segments(density, expected + k * sigma):
        if contour_data:
            contour_data.append(None)
        x0, y0 = clip_to_circle(*p0)
        x1, y1 = clip_to_circle(*p1)
        contour_data.append((round(x0, 4), round(y0, 4)))
        contour_data.append((round(x1, 4), round(y1, 4)))

# Equal-area net grid (subtle)
grid_data = []
for dip_grid in (30, 60):  # small circles at 30 / 60 deg dip
    rg = np.sqrt(2) * np.sin(np.radians(dip_grid / 2))
    for t in np.linspace(0, 2 * np.pi, 181):
        grid_data.append((round(float(rg * np.sin(t)), 4), round(float(rg * np.cos(t)), 4)))
    grid_data.append(None)
for az in range(0, 180, 30):  # diametral lines every 30 deg
    rad = np.radians(az)
    grid_data.append((round(-np.sin(rad), 4), round(-np.cos(rad), 4)))
    grid_data.append((round(np.sin(rad), 4), round(np.cos(rad), 4)))
    grid_data.append(None)

# Primitive circle + perimeter ticks + cardinal letters
boundary_data = []
for t in np.linspace(0, 2 * np.pi, 361):  # primitive circle
    boundary_data.append((round(float(np.sin(t)), 4), round(float(np.cos(t)), 4)))
boundary_data.append(None)
for deg in range(0, 360, 10):  # ticks every 10 deg
    rad = np.radians(deg)
    inner, outer = (0.97, 1.05) if deg % 30 == 0 else (0.99, 1.03)
    boundary_data.append((round(inner * np.sin(rad), 4), round(inner * np.cos(rad), 4)))
    boundary_data.append((round(outer * np.sin(rad), 4), round(outer * np.cos(rad), 4)))
    boundary_data.append(None)

# Cardinal labels (N/E/S/W) drawn as polyline letters just outside the circle
LETTER_STROKES = {
    "N": [[(-1, -1), (-1, 1), (1, -1), (1, 1)]],
    "E": [[(1, 1), (-1, 1), (-1, -1), (1, -1)], [(-1, 0), (0.6, 0)]],
    "S": [[(1, 1), (-1, 1), (-1, 0), (1, 0), (1, -1), (-1, -1)]],
    "W": [[(-1, 1), (-0.5, -1), (0, 0.25), (0.5, -1), (1, 1)]],
}
for letter, (cx, cy) in {"N": (0, 1.16), "E": (1.16, 0), "S": (0, -1.16), "W": (-1.16, 0)}.items():
    for stroke in LETTER_STROKES[letter]:
        boundary_data.append(None)
        for lx, ly in stroke:
            boundary_data.append((round(cx + lx * 0.055, 4), round(cy + ly * 0.055, 4)))

# Style - colors follow the series add-order (poles reuse their feature color)
series_colors = [IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(len(types)) for _ in range(2)]
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_SOFT,
    colors=(*series_colors, DENSITY, INK_MUTED, INK),
    title_font_size=66,
    label_font_size=56,
    major_label_font_size=56,
    legend_font_size=44,
    value_font_size=36,
    opacity=0.78,
    opacity_hover=0.95,
)

chart = pygal.XY(
    width=2400,
    height=2400,
    style=custom_style,
    title="stereonet-equal-area · python · pygal · anyplot.ai",
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=len(types) + 1,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    xrange=(-1.28, 1.28),
    range=(-1.28, 1.28),
    dots_size=0,
    allow_interruptions=True,
    margin_top=20,
    margin_bottom=30,
    margin_left=120,
    margin_right=120,
)

# Great circles (planes) - legend entry per feature type; line weight = hierarchy.
# Poles reuse the feature color and carry title=None so the legend stays to one key per type.
for i, name in enumerate(types):
    chart.add(name, gc_series[name], stroke=True, show_dots=False, stroke_style={"width": max(1.6, 3.0 - 0.7 * i)})
    chart.add(None, pole_series[name], stroke=False, show_dots=True, dots_size=max(9, 16 - 3.5 * i))

# Pole density contours - solid red, distinct from the dotted muted grid
chart.add("Pole density", contour_data, stroke=True, show_dots=False, stroke_style={"width": 2.2})

# Equal-area net grid (hidden from legend) - light, dotted, recedes
chart.add(None, grid_data, stroke=True, show_dots=False, stroke_style={"width": 1.0, "dasharray": "1,6"})

# Primitive circle + ticks + cardinal letters (hidden from legend)
chart.add(None, boundary_data, stroke=True, show_dots=False, stroke_style={"width": 3.2})

# Save (theme-suffixed PNG + interactive HTML)
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
