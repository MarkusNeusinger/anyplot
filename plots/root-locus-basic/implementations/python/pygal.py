"""anyplot.ai
root-locus-basic: Root Locus Plot for Control Systems
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-04
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
ZETA_VALUES = [0.2, 0.4, 0.6, 0.8]  # constant damping ratio rays
WN_VALUES = [1, 2, 3, 4, 5]  # constant natural frequency arcs
ZERO_EXCLUSION_RADIUS = 0.35  # the branch is cut this close to the zero it ends in
ARROW_GAINS = [3, 8, 20, 60, 180]  # gains where a direction arrow is drawn
ARROW_SIZE = 0.28
Y_SPAN = 10  # imaginary-axis units shown
X_SPAN = (
    11  # real-axis units shown: the plot area is 1.1 times wider than tall, so one unit is equally long on both axes
)
REAL_ARROW_FRACTION = 0.6  # how far along a real-axis branch its arrow tip sits

# Columns: set these to your table's column names
REAL = "Real part (σ)"  # role: real
IMAGINARY = "Imaginary part (jω)"  # role: imaginary
GAIN = "Gain K"  # role: gain
BRANCH = "Branch"  # role: branch

# Data: root locus of G(s) = (s+3) / [s(s+1)(s+2)(s+4)]; replace with your own table of closed-loop poles per gain
num = np.array([1, 3])
den = np.polymul(np.polymul([1, 0], [1, 1]), np.polymul([1, 2], [1, 4]))
num_padded = np.zeros(len(den))
num_padded[-len(num) :] = num
n_branches = len(den) - 1

# Gain sweep with variable density: finer near the breakaway and the jω crossing
gains = np.concatenate(
    [np.linspace(0, 2, 200), np.linspace(2, 15, 300), np.linspace(15, 80, 200), np.linspace(80, 500, 150)]
)

# Closed-loop poles per gain, tracked branch by branch with nearest-neighbour matching
loci = np.zeros((len(gains), n_branches), dtype=complex)
for i, K in enumerate(gains):
    roots = np.roots(den + K * num_padded)
    if i == 0:
        loci[i] = roots[np.argsort(roots.real)]
    else:
        prev = loci[i - 1]
        available = list(range(n_branches))
        for j in range(n_branches):
            dists = [abs(roots[k] - prev[j]) if k in available else np.inf for k in range(n_branches)]
            best = int(np.argmin(dists))
            loci[i, j] = roots[best]
            available.remove(best)

df = pd.DataFrame(
    {
        REAL: loci.T.real.ravel(),
        IMAGINARY: loci.T.imag.ravel(),
        GAIN: np.tile(gains, n_branches),
        BRANCH: np.repeat([f"Branch {b + 1}" for b in range(n_branches)], len(gains)),
    }
)

# Plot: reads only df and the constants above
branches = [g.dropna().sort_values(GAIN) for _, g in df.groupby(BRANCH, sort=False)]

# Open-loop poles start each branch (lowest gain); the zero is where a branch stays finite as gain grows
ol_poles = np.sort([b[REAL].iloc[0] for b in branches])
end_radius = [abs(complex(b[REAL].iloc[-1], b[IMAGINARY].iloc[-1])) for b in branches]
ol_zeros = [branches[int(np.argmin(end_radius))][REAL].iloc[-1].round(2)]

# Plane limits, equal unit length on both axes
x_lo = np.floor(min(ol_poles.min(), min(ol_zeros))) - 2
x_hi = x_lo + X_SPAN
y_lim = Y_SPAN / 2

# Imaginary axis crossings (stability boundary)
jw_crossings = []
for b in branches:
    re, im, k = b[REAL].to_numpy(), b[IMAGINARY].to_numpy(), b[GAIN].to_numpy()
    for i in range(len(re) - 1):
        if re[i] * re[i + 1] < 0 and abs(im[i]) > 0.1:
            frac = abs(re[i]) / (abs(re[i]) + abs(re[i + 1]))
            jw_crossings.append((im[i] + frac * (im[i + 1] - im[i]), k[i] + frac * (k[i + 1] - k[i])))

# Real-axis locus: left of an odd number of real poles and zeros
critical = sorted([*ol_poles, *ol_zeros], reverse=True)
real_segments = [(critical[i], critical[i + 1] if i + 1 < len(critical) else x_lo) for i in range(0, len(critical), 2)]

# Style: Imprint palette with theme-adaptive chrome, one tick size on both axes
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(
        INK_MUTED,  # ζ/ωn reference lines (muted, background layer)
        IMPRINT_PALETTE[0],  # Root locus: position 1
        IMPRINT_PALETTE[3],  # Real-axis locus: ochre
        IMPRINT_PALETTE[4],  # Poles: semantic red
        IMPRINT_PALETTE[2],  # Zeros: blue
        IMPRINT_PALETTE[5],  # Stability boundary: cyan
        IMPRINT_PALETTE[0],  # Direction arrows: same color as the locus
    ),
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=2.5,
)

# Chart: 2400x2400 square canvas (the complex plane keeps equal axes)
chart = pygal.XY(
    width=2400,
    height=2400,
    style=custom_style,
    title="root-locus-basic · python · pygal · anyplot.ai",
    x_title=REAL,
    y_title=IMAGINARY,
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=3,
    legend_box_size=20,
    stroke=True,
    dots_size=0,
    show_x_guides=True,
    show_y_guides=True,
    x_value_formatter=lambda v: f"{v:.1f}",
    value_formatter=lambda v: f"{v:.1f}",
    margin_bottom=110,
    margin_left=80,
    margin_right=50,
    margin_top=55,
    xrange=(x_lo, x_hi),
    range=(-y_lim, y_lim),
    print_values=False,
    print_zeroes=False,
    js=[],
    truncate_legend=-1,
    include_x_axis=True,
    allow_interruptions=True,
    spacing=18,
    # cairosvg ignores per-series stroke widths, so the PNG takes them from these CSS rules
    css=[
        "file://style.css",
        "file://graph.css",
        "inline:.serie-1 .line{stroke-width:9px !important}.serie-2 .line{stroke-width:14px !important}.serie-3 .line,.serie-4 .line{stroke-width:11px !important}.serie-6 .line{stroke-width:5px !important}",
    ],
)

# Reference guides: ζ rays (kept inside the y range) and ωn arcs in one muted series
ray_len = y_lim - 0.1
guide_pts = []
for zeta in ZETA_VALUES:
    theta = np.arccos(zeta)
    for sign in (1, -1):
        for t in np.linspace(0, ray_len, 25):
            guide_pts.append((round(-t * np.cos(theta), 3), round(sign * t * np.sin(theta), 3)))
        guide_pts.append(None)
for wn in WN_VALUES:
    for a in np.linspace(np.pi / 2, 3 * np.pi / 2, 50):
        guide_pts.append((round(wn * np.cos(a), 3), round(wn * np.sin(a), 3)))
    guide_pts.append(None)
chart.add(
    "ζ/ωn Reference Lines",
    guide_pts,
    stroke_style={"width": 1.0, "dasharray": "5, 5"},
    show_dots=False,
    allow_interruptions=True,
)

# Root locus branches, cut where they run into the zero or leave the plane
locus_pts = []
for b in branches:
    run = []
    for r, im in zip(b[REAL], b[IMAGINARY], strict=True):
        inside = x_lo <= r <= x_hi and abs(im) <= y_lim
        near_zero = any(abs(r - z) < ZERO_EXCLUSION_RADIUS and abs(im) < ZERO_EXCLUSION_RADIUS for z in ol_zeros)
        if inside and not near_zero:
            run.append((round(float(r), 4), round(float(im), 4)))
        elif run:
            locus_pts.extend([*run, None])
            run = []
    locus_pts.extend([*run, None])
chart.add(
    "Root Locus", locus_pts, stroke_style={"width": 9, "linecap": "round"}, show_dots=False, allow_interruptions=True
)

# Real-axis locus segments: one solid thick ochre line on the axis
real_pts = []
for seg_start, seg_end in real_segments:
    for x in np.linspace(seg_start, seg_end, 60):
        real_pts.append((round(float(x), 3), 0.0))
    real_pts.append(None)
chart.add(
    "Real-Axis Locus",
    real_pts,
    stroke_style={"width": 10, "linecap": "round"},
    show_dots=False,
    allow_interruptions=True,
)

# Open-loop poles as x markers: two crossed strokes per pole
cross = 0.17
pole_pts = []
for p in ol_poles:
    p = float(p)
    pole_pts.extend([(p - cross, -cross), (p + cross, cross), None, (p - cross, cross), (p + cross, -cross), None])
chart.add(
    "Poles (×)", pole_pts, stroke_style={"width": 11, "linecap": "round"}, show_dots=False, allow_interruptions=True
)

# Open-loop zeros as o markers: a ring per zero
ring = np.linspace(0, 2 * np.pi, 41)
zero_pts = []
for z in ol_zeros:
    zero_pts.extend([(round(float(z) + 0.16 * np.cos(a), 3), round(0.16 * np.sin(a), 3)) for a in ring])
    zero_pts.append(None)
chart.add(
    "Zero (○)", zero_pts, stroke_style={"width": 9, "linecap": "round"}, show_dots=False, allow_interruptions=True
)

# Stability boundary (jω axis crossings)
jw_pts = [{"value": (0.0, float(im)), "label": f"jω crossing: s = {im:+.3f}j, K = {k:.2f}"} for im, k in jw_crossings]
chart.add("Stability Boundary", jw_pts, stroke=False, dots_size=17)

# Direction arrows: V-shaped marks toward increasing gain
arrow_pts = []

# Real-axis branches that run left to a zero or off the plane: arrow pointing left
for seg_start, seg_end in real_segments:
    if seg_end == x_lo or any(abs(seg_end - z) < 1e-9 for z in ol_zeros):
        tip = seg_start + REAL_ARROW_FRACTION * (seg_end - seg_start)
        back = tip + ARROW_SIZE
        arrow_pts.extend(
            [
                (round(back, 3), round(ARROW_SIZE * 0.55, 3)),
                (round(tip, 3), 0.0),
                (round(back, 3), round(-ARROW_SIZE * 0.55, 3)),
                None,
            ]
        )

# Complex branches
for b in branches:
    re, im = b[REAL].to_numpy(), b[IMAGINARY].to_numpy()
    for target_K in ARROW_GAINS:
        idx = int(np.argmin(np.abs(b[GAIN].to_numpy() - target_K)))
        if idx < 3:
            continue
        x, y = float(re[idx]), float(im[idx])
        if abs(y) < 0.25 or not (x_lo + 0.2 <= x <= x_hi - 0.2 and abs(y) <= y_lim - 0.2):
            continue
        dx, dy = float(re[idx] - re[idx - 3]), float(im[idx] - im[idx - 3])
        length = np.hypot(dx, dy)
        if length < 1e-6:
            continue
        dx, dy = dx / length, dy / length
        px, py = -dy, dx
        bx, by = x - dx * ARROW_SIZE, y - dy * ARROW_SIZE
        arrow_pts.extend(
            [
                (round(bx + px * ARROW_SIZE * 0.55, 3), round(by + py * ARROW_SIZE * 0.55, 3)),
                (round(x, 3), round(y, 3)),
                (round(bx - px * ARROW_SIZE * 0.55, 3), round(by - py * ARROW_SIZE * 0.55, 3)),
                None,
            ]
        )
if arrow_pts:
    chart.add(
        "→ increasing gain",
        arrow_pts,
        stroke_style={"width": 4, "linecap": "round"},
        show_dots=False,
        stroke=True,
        allow_interruptions=True,
    )

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
