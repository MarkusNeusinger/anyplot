"""anyplot.ai
root-locus-basic: Root Locus Plot for Control Systems
Library: altair 6.2.1 | Python 3.13.13
Quality: pending | Updated: 2026-06-18
"""

import os
import sys


# Prevent this file from shadowing the installed altair package when Python
# prepends the script's directory to sys.path (standard `python altair.py` behavior).
_impl_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p if p else ".") != _impl_dir]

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

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
CRITICAL = IMPRINT_PALETTE[4]  # semantic anchor: poles and stability-boundary crossings

# Constants
DENOMINATOR = [1.0, 3.0, 2.0, 0.0]  # open-loop G(s) = 1 / [s(s+1)(s+2)]: s^3 + 3s^2 + 2s
SYSTEM = "G(s) = 1/[s(s+1)(s+2)]  ·  Closed-Loop Poles vs Gain K"
DAMPING_RATIOS = [0.2, 0.4, 0.6, 0.8]
NATURAL_FREQUENCIES = [1.0, 2.0, 3.0, 4.0]
VIEW_W, VIEW_H = 500, 460  # plotting area in px; domains below are sized to the same px per unit on both axes

# Columns: set these to your table's column names
REAL = "Real axis (σ)"  # role: real
IMAG = "Imaginary axis (jω)"  # role: imaginary
GAIN = "Gain K"  # role: gain
BRANCH = "Branch"  # role: branch

# Data: replace this block with your own table, for example df = pd.read_csv("locus.csv")
gains = np.concatenate(
    [
        np.linspace(0.001, 0.5, 150),
        np.linspace(0.5, 2, 200),
        np.linspace(2, 6, 150),
        np.linspace(6, 20, 150),
        np.linspace(20, 80, 100),
    ]
)
roots = np.zeros((len(gains), len(DENOMINATOR) - 1), dtype=complex)
for i, k in enumerate(gains):
    characteristic = np.array(DENOMINATOR)
    characteristic[-1] += k
    roots[i] = np.roots(characteristic)

# Track each closed-loop pole from one gain to the next by nearest-neighbour matching
roots[0] = np.sort(roots[0].real)
for i in range(1, len(gains)):
    free = list(range(roots.shape[1]))
    matched = np.zeros(roots.shape[1], dtype=int)
    for j in range(roots.shape[1]):
        best = min(free, key=lambda m: abs(roots[i - 1, j] - roots[i, m]))
        matched[j] = best
        free.remove(best)
    roots[i] = roots[i][matched]

df = pd.DataFrame(
    {
        REAL: roots.real.T.ravel(),
        IMAG: roots.imag.T.ravel(),
        GAIN: np.tile(gains, roots.shape[1]),
        BRANCH: np.repeat([f"Branch {b + 1}" for b in range(roots.shape[1])], len(gains)),
    }
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
RE, IM, G, B = (name.translate(ESCAPE) for name in (REAL, IMAG, GAIN, BRANCH))
branches = list(df[BRANCH].unique())
df["idx"] = df.groupby(BRANCH, sort=False).cumcount()

# Equal axis scaling: one px-per-unit value for both axes, domains centred on the data
half_height = max(df[IMAG].abs().max() * 1.1, max(NATURAL_FREQUENCIES) * 1.05)
x_lo, x_hi = min(df[REAL].min(), 0.0), max(df[REAL].max(), 0.0)
units_per_px = max((x_hi - x_lo) * 1.1 / VIEW_W, 2 * half_height / VIEW_H)
x_mid = (x_lo + x_hi) / 2
x_domain = [x_mid - VIEW_W * units_per_px / 2, x_mid + VIEW_W * units_per_px / 2]
y_domain = [-VIEW_H * units_per_px / 2, VIEW_H * units_per_px / 2]
x_scale = alt.Scale(domain=x_domain, nice=False)
y_scale = alt.Scale(domain=y_domain, nice=False)
branch_scale = alt.Scale(domain=branches, range=IMPRINT_PALETTE)


# Open-loop poles
open_loop = np.sort(np.roots(DENOMINATOR).real)[::-1]
poles = pd.DataFrame({REAL: open_loop, IMAG: 0.0, "label": [f"Pole (s = {p:g})" for p in open_loop]})

# Real-axis segments of the locus: left of an odd number of real poles
pairs = [
    (open_loop[i], open_loop[i + 1] if i + 1 < len(open_loop) else x_domain[0]) for i in range(0, len(open_loop), 2)
]
real_axis = pd.DataFrame(
    [{REAL: x, IMAG: 0.0, "seg": n, "ord": o} for n, pair in enumerate(pairs) for o, x in enumerate(pair)]
)

# Imaginary-axis crossings: where a branch changes the sign of its real part (interpolated)
crossings = []
for _, branch in df.groupby(BRANCH, sort=False):
    re, im, k = branch[REAL].to_numpy(), branch[IMAG].to_numpy(), branch[GAIN].to_numpy()
    for i in np.flatnonzero(re[:-1] * re[1:] < 0):
        t = re[i] / (re[i] - re[i + 1])
        crossings.append({REAL: 0.0, IMAG: im[i] + t * (im[i + 1] - im[i]), "k": k[i] + t * (k[i + 1] - k[i])})
crossing = pd.DataFrame(crossings, columns=[REAL, IMAG, "k"])
crossing["label"] = [f"s = {w:+.2f}j, K = {k:.1f}" for w, k in zip(crossing[IMAG], crossing["k"], strict=True)]

# Breakaway point: real stationary point of K(s) = -den(s) with positive gain
stationary = np.roots(np.polyder(DENOMINATOR))
stationary = stationary[(abs(stationary.imag) < 1e-9) & (-np.polyval(DENOMINATOR, stationary.real) > 0)].real
breakaway = pd.DataFrame(
    {REAL: stationary, IMAG: 0.0, "label": [f"Breakaway (s ≈ {s:.2f})".replace("-", "−") for s in stationary]}
)

# Constant damping-ratio rays and natural-frequency arcs (left half-plane)
ray_length = max(NATURAL_FREQUENCIES) * 1.3
rays = pd.DataFrame(
    [
        {
            REAL: r * np.cos(np.pi - np.arccos(z)),
            IMAG: sign * r * np.sin(np.pi - np.arccos(z)),
            "seg": f"{z}{sign}",
            "ord": o,
        }
        for z in DAMPING_RATIOS
        for sign in (1, -1)
        for o, r in enumerate((0.0, ray_length))
    ]
)
ray_labels = pd.DataFrame(
    {
        REAL: [0.88 * max(NATURAL_FREQUENCIES) * -z for z in DAMPING_RATIOS],
        IMAG: [0.88 * max(NATURAL_FREQUENCIES) * np.sqrt(1 - z**2) for z in DAMPING_RATIOS],
        "label": [f"ζ={z}" for z in DAMPING_RATIOS],
    }
)
theta = np.linspace(np.pi / 2, 3 * np.pi / 2, 60)
arcs = pd.DataFrame(
    [
        {REAL: w * np.cos(t), IMAG: w * np.sin(t), "seg": f"ωn={w:g}", "ord": o}
        for w in NATURAL_FREQUENCIES
        for o, t in enumerate(theta)
    ]
)

# Direction arrows: two points along each complex branch, rotated to the local direction of increasing gain
arrow_rows = []
for name, branch in df.groupby(BRANCH, sort=False):
    complex_part = branch[branch[IMAG].abs() > 0.3].reset_index(drop=True)
    for share in (0.2, 0.55):
        if len(complex_part) > 10:
            i = int(share * (len(complex_part) - 1))
            dx = complex_part[REAL][i + 4] - complex_part[REAL][i]
            dy = complex_part[IMAG][i + 4] - complex_part[IMAG][i]
            arrow_rows.append(
                {
                    REAL: complex_part[REAL][i],
                    IMAG: complex_part[IMAG][i],
                    BRANCH: name,
                    "angle": np.degrees(np.arctan2(dx, dy)),
                }
            )
arrows = pd.DataFrame(arrow_rows, columns=[REAL, IMAG, BRANCH, "angle"])

# Stability boundary
boundary = pd.DataFrame({REAL: [0.0, 0.0], IMAG: y_domain, "ord": [0, 1]})
boundary_label = pd.DataFrame({REAL: [0.0], IMAG: [0.8 * y_domain[0]], "label": ["Stability boundary"]})

# Layers
title = "root-locus-basic · python · altair · anyplot.ai"
ax_cfg = {"labelFontSize": 10, "titleFontSize": 12, "grid": False, "titlePadding": 10}


def pos():
    axis = alt.Axis(**ax_cfg)
    return {
        "x": alt.X(RE, type="quantitative", scale=x_scale, title=REAL, axis=axis),
        "y": alt.Y(IM, type="quantitative", scale=y_scale, title=IMAG, axis=axis),
    }


guide_line = {"strokeWidth": 0.7, "color": INK_MUTED, "opacity": 0.55, "clip": True}

locus_layer = (
    alt.Chart(df)
    .mark_line(strokeWidth=2.5, opacity=0.92)
    .encode(
        **pos(),
        color=alt.Color(
            B,
            type="nominal",
            title=BRANCH,
            scale=branch_scale,
            legend=alt.Legend(
                titleFontSize=10,
                labelFontSize=10,
                symbolSize=150,
                symbolStrokeWidth=2.5,
                orient="bottom-left",
                offset=4,
            ),
        ),
        order=alt.Order("idx:Q"),
        tooltip=[
            alt.Tooltip(B, type="nominal", title=BRANCH),
            alt.Tooltip(RE, type="quantitative", title="σ", format=".3f"),
            alt.Tooltip(IM, type="quantitative", title="jω", format=".3f"),
            alt.Tooltip(G, type="quantitative", title=GAIN, format=".2f"),
        ],
    )
)
boundary_layer = (
    alt.Chart(boundary)
    .mark_line(strokeWidth=1.3, strokeDash=[7, 4], color=INK_SOFT, opacity=0.65)
    .encode(**pos(), order="ord:Q")
)
boundary_text = (
    alt.Chart(boundary_label)
    .mark_text(fontSize=10, color=INK_SOFT, align="right", fontStyle="italic", dx=-6)
    .encode(**pos(), text="label:N")
)
rays_layer = alt.Chart(rays).mark_line(strokeDash=[5, 4], **guide_line).encode(**pos(), detail="seg:N", order="ord:Q")
ray_text = (
    alt.Chart(ray_labels)
    .mark_text(fontSize=11, color=INK_MUTED, fontStyle="italic", align="center")
    .encode(**pos(), text="label:N")
)
arcs_layer = alt.Chart(arcs).mark_line(strokeDash=[3, 4], **guide_line).encode(**pos(), detail="seg:N", order="ord:Q")
real_axis_layer = (
    alt.Chart(real_axis)
    .mark_line(strokeWidth=4, color=IMPRINT_PALETTE[0], opacity=0.2)
    .encode(**pos(), detail="seg:N", order="ord:Q")
)
poles_layer = (
    alt.Chart(poles)
    .mark_point(shape="cross", size=420, strokeWidth=3, color=CRITICAL, filled=False)
    .encode(**pos(), tooltip=[alt.Tooltip("label:N", title="")])
)
crossing_layer = (
    alt.Chart(crossing)
    .mark_point(shape="diamond", size=360, strokeWidth=2, color=CRITICAL, filled=True)
    .encode(**pos(), tooltip=[alt.Tooltip("label:N", title="Crossing")])
)
crossing_text = (
    alt.Chart(crossing)
    .mark_text(fontSize=10, fontWeight="bold", color=CRITICAL, align="left", dx=18)
    .encode(**pos(), text="label:N")
)
breakaway_layer = (
    alt.Chart(breakaway)
    .mark_point(shape="square", size=280, color=INK_SOFT, filled=True, opacity=0.7)
    .encode(**pos(), tooltip=[alt.Tooltip("label:N", title="Point")])
)
arrow_layer = (
    alt.Chart(arrows)
    .mark_point(shape="triangle-up", size=200, filled=True, opacity=0.9)
    .encode(
        **pos(),
        angle=alt.Angle("angle:Q", scale=None),
        color=alt.Color(B, type="nominal", scale=branch_scale, legend=None),
    )
)

chart = (
    (
        boundary_layer
        + boundary_text
        + locus_layer
        + rays_layer
        + ray_text
        + arcs_layer
        + real_axis_layer
        + poles_layer
        + crossing_layer
        + crossing_text
        + breakaway_layer
        + arrow_layer
    )
    .properties(
        width=VIEW_W,
        height=VIEW_H,
        background=PAGE_BG,
        title=alt.Title(
            title,
            fontSize=16,
            fontWeight="bold",
            color=INK,
            subtitle=SYSTEM,
            subtitleFontSize=11,
            subtitleColor=INK_SOFT,
            subtitlePadding=8,
            anchor="start",
            offset=8,
        ),
    )
    .configure_view(fill=PAGE_BG, stroke=None, strokeWidth=0)
    .configure_axis(domain=False, tickColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK)
    .configure_title(color=INK)
    .configure_legend(fillColor=ELEVATED_BG, strokeColor=INK_SOFT, labelColor=INK_SOFT, titleColor=INK)
    .interactive()
)

# Save PNG
chart.save(f"plot-{THEME}.png", scale_factor=4.0)

# Pad to exact 2400×2400 (square target for root locus); never crop
TW, TH = 2400, 2400
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

# Save HTML (interactive)
chart.save(f"plot-{THEME}.html")
