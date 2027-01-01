"""anyplot.ai
root-locus-basic: Root Locus Plot for Control Systems
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-26
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *  # noqa: F403
from lets_plot import aes  # explicit import to satisfy F405 for multi-line calls
from lets_plot.export import ggsave


LetsPlot.setup_html()  # noqa: F405

# Theme-adaptive chrome — Imprint palette
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID_RULE = "rgba(26,26,23,0.18)" if THEME == "light" else "rgba(240,239,232,0.18)"

# Imprint categorical palette — hybrid-v3 canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
REAL = "Real axis (σ)"  # role: real
IMAGINARY = "Imaginary axis (jω)"  # role: imaginary
GAIN = "Gain K"  # role: gain
BRANCH = "Locus branch"  # role: branch

# Data: replace this block with your own table, for example df = pd.read_csv("locus.csv")
# G(s) = (s + 3) / [s(s+1)(s+2)(s+4)] — characteristic polynomial den(s) + K·num(s), swept over K
den_coeffs = np.polymul(np.polymul([1, 0], [1, 1]), np.polymul([1, 2], [1, 4]))
num_coeffs = np.array([0, 0, 0, 1, 3])

# Gain sweep: dense near origin to capture breakaway, sparser at high gain
k_values = np.concatenate(
    [
        np.linspace(0, 0.5, 200),
        np.linspace(0.5, 5, 400),
        np.linspace(5, 30, 400),
        np.linspace(30, 120, 400),
        np.linspace(120, 1000, 400),
    ]
)

rows = []
for k in k_values:
    roots = np.sort_complex(np.roots(np.polyadd(den_coeffs, k * num_coeffs)))
    rows += [
        {REAL: root.real, IMAGINARY: root.imag, GAIN: k, BRANCH: f"Branch {b + 1}"} for b, root in enumerate(roots)
    ]
df = pd.DataFrame(rows).round({REAL: 3, IMAGINARY: 3, GAIN: 2})

# Plot
branches = list(dict.fromkeys(df[BRANCH]))

# Open-loop poles are the roots at zero gain; at the highest gain the real root nearest the origin sits on the zero
poles_df = df[df[GAIN] == df[GAIN].min()][[REAL, IMAGINARY]]
final = df[(df[GAIN] == df[GAIN].max()) & (df[IMAGINARY] == 0)]
zeros_df = pd.DataFrame({REAL: [final[REAL].max()], IMAGINARY: [0.0]})

# Imaginary-axis stability crossings (real ≈ 0, nonzero imaginary part)
crossing_rows = []
for _, path in df.groupby(BRANCH):
    path = path.sort_values(GAIN)
    re_now, re_next = path[REAL].to_numpy()[:-1], path[REAL].to_numpy()[1:]
    im_now, im_next = path[IMAGINARY].to_numpy()[:-1], path[IMAGINARY].to_numpy()[1:]
    k_now, k_next = path[GAIN].to_numpy()[:-1], path[GAIN].to_numpy()[1:]
    for i in np.flatnonzero(
        ((re_now < 0) != (re_next < 0)) & (np.abs(im_now) > 0.3) & (np.abs(im_next - im_now) < 0.5)
    ):
        t = re_now[i] / (re_now[i] - re_next[i])
        crossing_rows.append(
            {
                REAL: 0.0,
                IMAGINARY: im_now[i] + t * (im_next[i] - im_now[i]),
                GAIN: k_now[i] + t * (k_next[i] - k_now[i]),
            }
        )
crossing_pts = pd.DataFrame(crossing_rows, columns=[REAL, IMAGINARY, GAIN])
crossing_pts["tip"] = [f"K ≈ {k:.1f}" for k in crossing_pts[GAIN]]

# Direction arrows toward increasing gain, on every branch
arrow_gains = [3, 15, 60]
arrow_rows = []
for _, path in df.groupby(BRANCH):
    path = path.sort_values(GAIN).reset_index(drop=True)
    for ag in arrow_gains:
        here = path.loc[(path[GAIN] - ag).abs().idxmin()]
        ahead = path.loc[(path[GAIN] - ag * 1.15).abs().idxmin()]
        dx, dy = ahead[REAL] - here[REAL], ahead[IMAGINARY] - here[IMAGINARY]
        mag = np.hypot(dx, dy)
        if mag > 0.01:
            s = 0.25 / mag
            arrow_rows.append(
                {"x": here[REAL], "y": here[IMAGINARY], "xend": here[REAL] + dx * s, "yend": here[IMAGINARY] + dy * s}
            )
arrows_df = pd.DataFrame(arrow_rows, columns=["x", "y", "xend", "yend"])

# Axis window and reference-grid extent follow the locus
left = poles_df[REAL].min()
x_lo = left - 0.375 * abs(left)
x_hi = x_lo + 2.25 * abs(left)
y_half = 1.125 * abs(left)
r_max = 5.8

# Damping ratio guide lines (ζ = constant), radial from origin in LHP
zeta_values = [0.2, 0.4, 0.6, 0.8]
zeta_segs = []
for z in zeta_values:
    theta = np.arccos(z)
    zeta_segs += [
        {"x": 0, "y": 0, "xend": -r_max * np.cos(theta), "yend": r_max * np.sin(theta)},
        {"x": 0, "y": 0, "xend": -r_max * np.cos(theta), "yend": -r_max * np.sin(theta)},
    ]
zeta_df = pd.DataFrame(zeta_segs)

# Zeta labels — staggered radial distances to avoid crowding in upper LHP
zeta_labels = pd.DataFrame(
    [
        {"x": -r_max * (0.40 + i * 0.14) * z, "y": r_max * (0.40 + i * 0.14) * np.sqrt(1 - z**2), "label": f"ζ={z}"}
        for i, z in enumerate(zeta_values)
    ]
)

# Natural frequency arcs (ωn = constant semicircles, LHP only)
wn_rows = []
for wn in [1, 2, 3, 4]:
    theta = np.linspace(np.pi / 2, 3 * np.pi / 2, 120)
    wn_rows += [{"real": wn * np.cos(t), "imaginary": wn * np.sin(t), "wn": str(wn)} for t in theta]
wn_df = pd.DataFrame(wn_rows)

# Critical gain annotation at stability boundary
upper = crossing_pts[crossing_pts[IMAGINARY] > 0]
annot_df = pd.DataFrame(
    {"x": upper[REAL] - 0.25, "y": upper[IMAGINARY] + 0.3, "label": upper["tip"]}, columns=["x", "y", "label"]
).head(1)

plot = (
    ggplot()  # noqa: F405
    # ── Reference overlays (behind data) ───────────────────────────────
    + geom_path(  # noqa: F405
        aes(x="real", y="imaginary", group="wn"),
        data=wn_df,
        color=GRID_RULE,
        size=0.5,
        linetype="dashed",
        tooltips="none",
    )
    + geom_segment(  # noqa: F405
        aes(x="x", y="y", xend="xend", yend="yend"),
        data=zeta_df,
        color=GRID_RULE,
        size=0.5,
        linetype="dashed",
        tooltips="none",
    )
    # ── Axis reference lines ────────────────────────────────────────────
    + geom_vline(xintercept=0, color=INK_SOFT, size=0.7)  # noqa: F405
    + geom_hline(yintercept=0, color=INK_SOFT, size=0.4)  # noqa: F405
    # ── Locus branches (Imprint palette, interactive tooltips) ──────────
    + geom_path(  # noqa: F405
        aes(x=REAL, y=IMAGINARY, color=BRANCH),
        data=df,
        size=2.8,
        alpha=0.9,
        tooltips=layer_tooltips()  # noqa: F405
        .line(f"@{{{BRANCH}}}")
        .line(f"K = @{{{GAIN}}}")
        .line(f"Re = @{{{REAL}}}")
        .line(f"Im = @{{{IMAGINARY}}}"),
    )
    + scale_color_manual(values=dict(zip(branches, IMPRINT_PALETTE, strict=False)), name=BRANCH)  # noqa: F405
    # ── Direction arrows (increasing gain) ─────────────────────────────
    + geom_segment(  # noqa: F405
        aes(x="x", y="y", xend="xend", yend="yend"),
        data=arrows_df,
        color=INK,
        size=1.0,
        inherit_aes=False,
        tooltips="none",
        arrow=arrow(length=10, ends="last", type="open"),  # noqa: F405
    )
    # ── Open-loop poles (×) and zero (○) ───────────────────────────────
    + geom_point(  # noqa: F405
        aes(x=REAL, y=IMAGINARY),
        data=poles_df,
        shape=4,
        size=6,
        color=INK,
        stroke=2.0,
        inherit_aes=False,
        tooltips=layer_tooltips().line(f"Pole: s = @{{{REAL}}}"),  # noqa: F405
    )
    + geom_point(  # noqa: F405
        aes(x=REAL, y=IMAGINARY),
        data=zeros_df,
        shape=1,
        size=6,
        color=INK,
        stroke=2.0,
        inherit_aes=False,
        tooltips=layer_tooltips().line(f"Zero: s = @{{{REAL}}}"),  # noqa: F405
    )
    # ── Stability-boundary crossings ────────────────────────────────────
    + geom_point(  # noqa: F405
        aes(x=REAL, y=IMAGINARY),
        data=crossing_pts,
        shape=18,
        size=6,
        color=IMPRINT_PALETTE[4],
        inherit_aes=False,
        tooltips=layer_tooltips().line("Stability boundary").line("@tip"),  # noqa: F405
    )
    # ── Text annotations ────────────────────────────────────────────────
    # Zeta labels — staggered for legibility
    + geom_text(  # noqa: F405
        aes(x="x", y="y", label="label"),
        data=zeta_labels,
        size=4.0,
        color=INK_MUTED,
        inherit_aes=False,
        family="monospace",
    )
    # Complex-plane axis symbols
    + geom_text(  # noqa: F405
        aes(x="x", y="y", label="label"),
        data=pd.DataFrame({"x": [0.15], "y": [3.95], "label": ["jω"]}),
        size=4.5,
        color=INK_MUTED,
        hjust=0,
        family="serif",
        inherit_aes=False,
    )
    + geom_text(  # noqa: F405
        aes(x="x", y="y", label="label"),
        data=pd.DataFrame({"x": [3.2], "y": [-0.22], "label": ["σ"]}),
        size=4.5,
        color=INK_MUTED,
        hjust=1,
        family="serif",
        inherit_aes=False,
    )
    # Critical gain annotation
    + geom_text(  # noqa: F405
        aes(x="x", y="y", label="label"),
        data=annot_df,
        size=4.0,
        color=IMPRINT_PALETTE[4],
        hjust=1,
        family="monospace",
        fontface="bold",
        inherit_aes=False,
    )
    # ── Title, axis labels, layout ──────────────────────────────────────
    + labs(  # noqa: F405
        x=REAL,
        y=IMAGINARY,
        title="root-locus-basic · python · letsplot · anyplot.ai",
        caption="G(s) = (s+3)/[s(s+1)(s+2)(s+4)]  ·  × = poles  ·  ○ = zero  ·  ◆ = stability crossing",
    )
    # Equal-axis scaling preserves geometry (circles stay circular)
    + coord_fixed(ratio=1, xlim=[x_lo, x_hi], ylim=[-y_half, y_half])  # noqa: F405
    + theme_minimal()  # noqa: F405
    + theme(  # noqa: F405
        axis_text=element_text(size=10, color=INK_SOFT),  # noqa: F405
        axis_title=element_text(size=12, color=INK, face="bold"),  # noqa: F405
        plot_title=element_text(size=16, color=INK, face="bold"),  # noqa: F405
        plot_caption=element_text(size=10, color=INK_MUTED, face="italic"),  # noqa: F405
        legend_text=element_text(size=10, color=INK_SOFT),  # noqa: F405
        legend_title=element_text(size=11, color=INK, face="bold"),  # noqa: F405
        legend_position="bottom",
        panel_grid_major=element_blank(),  # noqa: F405
        panel_grid_minor=element_blank(),  # noqa: F405
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),  # noqa: F405
        panel_background=element_rect(fill=PAGE_BG, size=0),  # noqa: F405
        axis_line=element_line(color=INK_SOFT, size=0.5),  # noqa: F405
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),  # noqa: F405
        plot_margin=[20, 25, 15, 15],
    )
)

# The fixed aspect leaves canvas strips transparent: a one-panel grid paints the whole canvas
plot = (
    gggrid([plot])  # noqa: F405
    + ggsize(600, 600)  # noqa: F405  → 2400 × 2400 at scale=4 (square canvas)
    + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))  # noqa: F405
)

# Save PNG (scale=4 → 2400 × 2400) and interactive HTML
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
