"""anyplot.ai
root-locus-basic: Root Locus Plot for Control Systems
Library: pygal 3.1.0 | Python 3.13.13
Quality: pending | Updated: 2026-06-18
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

# Imprint palette: all eight positions in canonical order; amber is the caution anchor outside the pool
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
AMBER = "#DDCC77"

# Constants
ZETA_VALUES = [0.2, 0.4, 0.6, 0.8]  # constant damping-ratio rays
WN_VALUES = [1, 2, 3, 4, 5]  # constant natural-frequency arcs
ARROW_GAIN_SHARES = [0.006, 0.016, 0.04, 0.12, 0.36]  # where along the gain sweep arrows sit
MARKER_SIZE = 0.17  # half-width of the pole cross and radius of the zero ring, in plane units

# Columns: set these to your table's column names
REAL = "Real Axis (σ)"  # role: real
IMAG = "Imaginary Axis (jω)"  # role: imaginary
GAIN = "Gain K"  # role: gain
BRANCH = "Branch"  # role: branch

# Data: replace this block with your own table, for example df = pd.read_csv("locus.csv")
# Root locus of G(s) = (s+3) / [s(s+1)(s+2)(s+4)]: closed-loop poles for each gain K
num = np.array([1, 3])
den = np.polymul(np.polymul([1, 0], [1, 1]), np.polymul([1, 2], [1, 4]))
n_branches = len(den) - 1
num_padded = np.zeros(len(den))
num_padded[-len(num) :] = num
# Variable-density gain sweep: finer near the breakaway and the jω crossing
gains = np.concatenate(
    [np.linspace(0, 2, 200), np.linspace(2, 15, 300), np.linspace(15, 80, 200), np.linspace(80, 500, 150)]
)
# Nearest-neighbour tracking keeps each root on its own branch
loci = np.zeros((len(gains), n_branches), dtype=complex)
for i, K in enumerate(gains):
    roots = np.roots(den + K * num_padded)
    if i == 0:
        loci[i] = roots[np.argsort(roots.real)]
    else:
        available = list(range(n_branches))
        for j in range(n_branches):
            dists = [abs(roots[k] - loci[i - 1, j]) if k in available else np.inf for k in range(n_branches)]
            best = int(np.argmin(dists))
            loci[i, j] = roots[best]
            available.remove(best)
df = pd.DataFrame(
    {
        REAL: loci.T.real.ravel(),
        IMAG: loci.T.imag.ravel(),
        GAIN: np.tile(gains, n_branches),
        BRANCH: np.repeat([f"Branch {b + 1}" for b in range(n_branches)], len(gains)),
    }
)

# Plot: reads only df and the constants above
groups = [g.reset_index(drop=True) for _, g in df.groupby(BRANCH, sort=False)]

# Open-loop poles are the roots at the lowest gain; zeros are the branch ends that have stopped moving
ol_poles = [(float(g[REAL][0]), float(g[IMAG][0])) for g in groups]
ol_zeros = [
    (float(g[REAL].iloc[-1]), float(g[IMAG].iloc[-1]))
    for g in groups
    if abs(complex(g[REAL].iloc[-1], g[IMAG].iloc[-1]) - complex(g[REAL].iloc[-2], g[IMAG].iloc[-2])) < 0.01
]

# Imaginary-axis crossings: a branch whose real part changes sign away from the real axis
jw_crossings = []
for g in groups:
    re, im, k = g[REAL].to_numpy(), g[IMAG].to_numpy(), g[GAIN].to_numpy()
    for i in range(len(re) - 1):
        if re[i] * re[i + 1] < 0 and abs(im[i]) > 0.1:
            frac = abs(re[i]) / (abs(re[i]) + abs(re[i + 1]))
            jw_crossings.append((im[i] + frac * (im[i + 1] - im[i]), k[i] + frac * (k[i + 1] - k[i])))

# Breakaway point: where the first branches leave the real axis
off_axis = df[df[IMAG].abs() > 1e-6]
breakaway_s = float(off_axis.loc[off_axis[GAIN].idxmin(), REAL]) if len(off_axis) else None

# Real-axis locus: left of an odd number of real poles and zeros
critical = sorted([p[0] for p in ol_poles + ol_zeros if abs(p[1]) < 1e-9], reverse=True) or [float(df[REAL].min())]

# Plane framing: origin at the right, real axis and imaginary axis spans equal
x_lo = np.floor(min(critical)) - 2
span = 2 * (abs(np.floor(min(critical))) + 1)
x_hi = x_lo + span
y_lim = span / 2
real_segments = [(critical[i], critical[i + 1] if i + 1 < len(critical) else x_lo) for i in range(0, len(critical), 2)]

# Style: Imprint palette with theme-adaptive chrome; one color per series in the order they are added
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=(
        INK_MUTED,  # damping / frequency reference lines
        IMPRINT_PALETTE[0],  # root locus
        IMPRINT_PALETTE[3],  # real-axis locus
        IMPRINT_PALETTE[4],  # poles
        IMPRINT_PALETTE[2],  # zeros
        AMBER,  # breakaway
        IMPRINT_PALETTE[5],  # stability boundary
        IMPRINT_PALETTE[0],  # direction arrows
    ),
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=2.5,
)


chart = pygal.XY(
    width=2400,
    height=2400,
    style=custom_style,
    title="root-locus-basic · python · pygal · anyplot.ai",
    x_title=REAL,
    y_title=IMAG,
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
    margin_bottom=150,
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
)

# Reference lines: damping-ratio rays and natural-frequency arcs in one muted series
guide_extent = y_lim * 1.1
guide_pts = []
for zeta in ZETA_VALUES:
    theta = np.arccos(zeta)
    for sign in (1, -1):
        for t in np.linspace(0, guide_extent, 25):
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

# Root locus branches; points near a zero are dropped so the branch ends at its marker
locus_pts = []
for g in groups:
    run = []
    for r, im, k in zip(g[REAL], g[IMAG], g[GAIN], strict=True):
        if not (x_lo <= r <= x_hi and -y_lim <= im <= y_lim):
            continue
        if any(abs(r - zr) < 2 * MARKER_SIZE and abs(im - zi) < 2 * MARKER_SIZE for zr, zi in ol_zeros):
            if run:
                locus_pts.extend(run + [None])
                run = []
        else:
            run.append({"value": (round(float(r), 4), round(float(im), 4)), "label": f"K = {k:.2f}"})
    locus_pts.extend(run + [None])
chart.add(
    "Root Locus", locus_pts, stroke_style={"width": 9, "linecap": "round"}, show_dots=False, allow_interruptions=True
)

# Real-axis locus segments
real_pts = []
for seg_start, seg_end in real_segments:
    real_pts.extend([(round(float(x), 3), 0.0) for x in np.linspace(seg_start, seg_end, 60)] + [None])
chart.add(
    "Real-Axis Locus",
    real_pts,
    stroke_style={"width": 10, "linecap": "round"},
    show_dots=False,
    allow_interruptions=True,
)

# Open-loop poles as x markers: two crossing strokes per pole
h = MARKER_SIZE
pole_pts = []
for pr, pi in ol_poles:
    pole_pts += [(pr - h, pi - h), (pr + h, pi + h), None, (pr - h, pi + h), (pr + h, pi - h), None]
chart.add(
    "Poles (×)", pole_pts, stroke_style={"width": 12, "linecap": "round"}, show_dots=False, allow_interruptions=True
)

# Open-loop zeros as o markers: one ring per zero
ring = np.linspace(0, 2 * np.pi, 41)
zero_pts = []
for zr, zi in ol_zeros:
    zero_pts += [(round(zr + h * np.cos(a), 3), round(zi + h * np.sin(a), 3)) for a in ring] + [None]
chart.add(
    "Zero (○)", zero_pts, stroke_style={"width": 12, "linecap": "round"}, show_dots=False, allow_interruptions=True
)

# Breakaway point
chart.add(
    "Breakaway",
    [{"value": (round(breakaway_s, 3), 0.0), "label": f"Breakaway: s ≈ {breakaway_s:.2f}"}]
    if breakaway_s is not None
    else [],
    stroke=False,
    dots_size=20,
)

# Stability boundary: where the locus crosses the imaginary axis
jw_pts = [
    {"value": (0.0, round(float(im), 3)), "label": f"jω crossing: {im:+.2f}j, K = {k:.1f}"} for im, k in jw_crossings
]
chart.add("Stability Boundary", jw_pts, stroke=False, dots_size=17)

# Direction arrows: V-shaped heads pointing along increasing gain on the complex branches
arrow_size = 0.28
arrow_pts = []
for g in groups:
    for share in ARROW_GAIN_SHARES:
        idx = int(np.argmin(np.abs(g[GAIN] - share * df[GAIN].max())))
        x, y = float(g[REAL][idx]), float(g[IMAG][idx])
        if idx < 3 or abs(y) < 0.25 or not (x_lo + 0.2 <= x <= x_hi - 0.2 and abs(y) <= y_lim - 0.2):
            continue
        dx, dy = x - float(g[REAL][idx - 3]), y - float(g[IMAG][idx - 3])
        length = np.hypot(dx, dy)
        if length < 1e-6:
            continue
        dx, dy = dx / length, dy / length
        bx, by = x - dx * arrow_size, y - dy * arrow_size
        arrow_pts += [
            (round(bx - dy * arrow_size * 0.55, 3), round(by + dx * arrow_size * 0.55, 3)),
            (round(x, 3), round(y, 3)),
            (round(bx + dy * arrow_size * 0.55, 3), round(by - dx * arrow_size * 0.55, 3)),
            None,
        ]
chart.add(
    "→ increasing gain",
    arrow_pts,
    stroke_style={"width": 4, "linecap": "round"},
    show_dots=False,
    allow_interruptions=True,
)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
