"""anyplot.ai
phase-diagram-pt: Thermodynamic Phase Diagram (Pressure-Temperature)
Library: plotnine 0.15.5 | Python 3.13.13
Quality: pending | Updated: 2026-06-08
"""

import os
import sys

import numpy as np
import pandas as pd


# Work around naming conflict: plotnine.py script shadows the plotnine package
_script_dir = os.path.dirname(os.path.abspath(__file__))
if _script_dir in sys.path:
    sys.path.remove(_script_dir)
if "" in sys.path:
    sys.path.remove("")
if "." in sys.path:
    sys.path.remove(".")

from plotnine import (  # noqa: E402
    aes,
    annotate,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_line,
    geom_point,
    geom_ribbon,
    geom_vline,
    ggplot,
    guides,
    labs,
    scale_color_manual,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_log10,
    theme,
    theme_minimal,
)


# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint categorical palette (hybrid-v3 sort order)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
ANYPLOT_AMBER = "#DDCC77"  # warning / caution anchor — used for special point markers

# Constants
SOLID, LIQUID, GAS, SUPERCRITICAL = "SOLID", "LIQUID", "GAS", "SUPERCRITICAL"  # the four phase regions
PRESSURE_UNITS = [(1e9, "GPa"), (1e6, "MPa"), (1e3, "kPa"), (1, "Pa")]  # largest unit first


def pressure_label(p):
    """Tick label in the largest unit that keeps the number at 1 or more."""
    scale, unit = next(((s, u) for s, u in PRESSURE_UNITS if p >= s), (1, "Pa"))
    return f"{p / scale:g} {unit}"


# Columns: set these to your table's column names
TEMPERATURE = "Temperature (K)"  # role: temperature
PRESSURE = "Pressure"  # role: pressure
PHASE_BOUNDARY = "Phase boundary"  # role: phase_boundary
TRIPLE_POINT = "Triple point"  # role: triple_point
CRITICAL_POINT = "Critical point"  # role: critical_point

# Data: replace this block with your own table, for example df = pd.read_csv("water.csv")
# One row per point of the three boundary curves; the triple and critical points are where the curves meet and end.
# Water, accurate physical constants. Triple point 273.16 K / 611.73 Pa, critical point 647.1 K / 22.064 MPa.
R = 8.314  # J/(mol·K)
t_triple, p_triple = 273.16, 611.73
t_critical, p_critical = 647.1, 22.064e6
L_sub = 51060  # J/mol, latent heat of sublimation
# Effective latent heat of vaporization (J/mol), chosen so the curve ends exactly at the critical point
L_vap = R * np.log(p_critical / p_triple) / (1 / t_triple - 1 / t_critical)

# Sublimation and vaporization curves via Clausius-Clapeyron
t_sub = np.linspace(180, t_triple, 80)
p_sub = p_triple * np.exp((L_sub / R) * (1 / t_triple - 1 / t_sub))
t_vap = np.linspace(t_triple, t_critical, 100)
p_vap = p_triple * np.exp((L_vap / R) * (1 / t_triple - 1 / t_vap))
# Melting curve: water's anomalous negative slope
p_melt = np.logspace(np.log10(p_triple), np.log10(p_critical * 5), 80)
t_melt = t_triple - 7.4e-8 * (p_melt - p_triple)

df = pd.concat(
    [
        pd.DataFrame({TEMPERATURE: t_sub, PRESSURE: p_sub, PHASE_BOUNDARY: "Solid–Gas"}),
        pd.DataFrame({TEMPERATURE: t_vap, PRESSURE: p_vap, PHASE_BOUNDARY: "Liquid–Gas"}),
        pd.DataFrame({TEMPERATURE: t_melt, PRESSURE: p_melt, PHASE_BOUNDARY: "Solid–Liquid"}),
    ],
    ignore_index=True,
)

# Plot
curve_names = df[PHASE_BOUNDARY].unique().tolist()
curves = df
sub_curve, vap_curve = (df[df[PHASE_BOUNDARY] == curve_names[min(i, len(curve_names) - 1)]] for i in range(2))
# Triple point: where the sublimation curve ends. Critical point: where the vaporization curve ends.
triple, critical = sub_curve.iloc[-1], vap_curve.iloc[-1]
points = pd.DataFrame([triple, critical])
tt, pt = triple[TEMPERATURE], triple[PRESSURE]
tc, pc = critical[TEMPERATURE], critical[PRESSURE]

# Axis ranges from the data: a margin right of the critical point, whole decades of pressure
t_lo, t_hi = df[TEMPERATURE].min(), tc + 100
p_lo, p_hi = 10 ** (np.floor(np.log10(pt)) - 1), 10 ** np.ceil(np.log10(df[PRESSURE].max()))
decades = np.arange(np.log10(p_lo), np.log10(p_hi) + 1)
pressure_breaks = 10**decades
pressure_labels = [pressure_label(p) for p in pressure_breaks]

# Gas upper edge: sublimation curve, vaporization curve, then flat at the critical pressure
edge_t = np.concatenate([sub_curve[TEMPERATURE], vap_curve[TEMPERATURE], [t_hi]])
edge_p = np.concatenate([sub_curve[PRESSURE], vap_curve[PRESSURE], [pc]])

# Phase region fills as ribbons over one temperature grid
grid = np.linspace(t_lo, t_hi, 300)
edge = 10 ** np.interp(grid, edge_t, np.log10(edge_p))
fills = pd.concat(
    [
        pd.DataFrame({"t": grid, "lo": np.full(len(grid), p_lo), "hi": np.clip(edge, p_lo, p_hi), "region": GAS}),
        pd.DataFrame({"t": grid[grid < tt], "lo": np.clip(edge[grid < tt], p_lo, p_hi), "hi": p_hi, "region": SOLID}),
        pd.DataFrame(
            {
                "t": grid[(grid >= tt) & (grid <= tc)],
                "lo": np.clip(edge[(grid >= tt) & (grid <= tc)], p_lo, p_hi),
                "hi": p_hi,
                "region": LIQUID,
            }
        ),
        pd.DataFrame({"t": grid[grid >= tc], "lo": pc, "hi": p_hi, "region": SUPERCRITICAL}),
    ],
    ignore_index=True,
)
region_colors = {
    GAS: IMPRINT_PALETTE[0],
    LIQUID: IMPRINT_PALETTE[1],
    SOLID: IMPRINT_PALETTE[2],
    SUPERCRITICAL: IMPRINT_PALETTE[3],
}

# Region label positions from the plot's own extent
solid_t = t_lo + 0.4 * (tt - t_lo)
liquid_t = (tt + tc) / 2
gas_t = tt + 0.58 * (tc - tt)
supercritical_t = (tc + t_hi) / 2
upper_p, lower_p = p_hi * 0.05, p_lo * 5

title = "phase-diagram-pt · python · plotnine · anyplot.ai"
n = len(title)
title_fontsize = round(12 * 67 / n) if n > 67 else 12

plot = (
    ggplot()
    # Phase region fills, colored like the boundary curves they border
    + geom_ribbon(
        data=fills,
        mapping=aes(x="t", ymin="lo", ymax="hi", fill="region"),
        alpha=0.15,
        inherit_aes=False,
        show_legend=False,
    )
    + scale_fill_manual(values=region_colors)
    # Boundary curves in Imprint order, in the data's order
    + geom_line(data=curves, mapping=aes(x=TEMPERATURE, y=PRESSURE, color=PHASE_BOUNDARY), size=1.5)
    + scale_color_manual(values=IMPRINT_PALETTE, limits=curve_names)
    # Triple point and critical point: amber fill, ink border
    + geom_point(
        data=points,
        mapping=aes(x=TEMPERATURE, y=PRESSURE),
        color=INK,
        fill=ANYPLOT_AMBER,
        size=4.5,
        stroke=1.2,
        shape="o",
        inherit_aes=False,
    )
    + scale_y_log10(breaks=pressure_breaks, labels=pressure_labels, limits=(p_lo, p_hi))
    + scale_x_continuous(limits=(t_lo, t_hi))
    # Phase region labels, same color as the fill
    + annotate(
        "text", x=solid_t, y=upper_p, label=SOLID, size=11, color=region_colors[SOLID], alpha=0.8, fontweight="bold"
    )
    + annotate(
        "text", x=liquid_t, y=upper_p, label=LIQUID, size=11, color=region_colors[LIQUID], alpha=0.8, fontweight="bold"
    )
    + annotate("text", x=gas_t, y=lower_p, label=GAS, size=11, color=region_colors[GAS], alpha=0.8, fontweight="bold")
    + annotate(
        "text",
        x=supercritical_t,
        y=p_hi * 0.2,
        label=SUPERCRITICAL,
        size=6.5,
        color=region_colors[SUPERCRITICAL],
        alpha=0.8,
        fontweight="bold",
        ha="center",
    )
    # Triple point and critical point annotations
    + annotate(
        "text",
        x=tt + 18,
        y=pt * 0.25,
        label=f"{TRIPLE_POINT}\n({tt:g} K, {pt:g} Pa)",
        size=9,
        color=INK_SOFT,
        ha="left",
        va="top",
    )
    + annotate(
        "text",
        x=tc - 15,
        y=pc * 0.05,
        label=f"{CRITICAL_POINT}\n({tc:g} K, {pc / 1e6:.1f} MPa)",
        size=9,
        color=INK_SOFT,
        ha="right",
        va="top",
    )
    # Dashed vertical line at the critical temperature
    + geom_vline(xintercept=tc, linetype="dashed", color=INK_MUTED, size=0.4, alpha=0.5)
    + labs(x=TEMPERATURE, y=PRESSURE, title=title, color="Phase Boundary")
    + guides(fill=None)
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        text=element_text(size=7, color=INK_SOFT),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        plot_title=element_text(size=title_fontsize, color=INK),
        legend_title=element_text(size=8, color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_position="right",
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        panel_background=element_rect(fill=PAGE_BG),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_grid_major=element_line(color=INK, size=0.3, alpha=0.15),
        panel_grid_minor=element_blank(),
        axis_line_x=element_line(color=INK_SOFT, size=0.5),
        axis_line_y=element_line(color=INK_SOFT, size=0.5),
        panel_border=element_rect(color=INK_SOFT, fill=None),
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
