""" anyplot.ai
phase-diagram-pt: Thermodynamic Phase Diagram (Pressure-Temperature)
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-04
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    annotate,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_line,
    geom_point,
    geom_polygon,
    geom_text,
    geom_vline,
    ggplot,
    labs,
    scale_color_manual,
    scale_fill_manual,
    scale_x_continuous,
    scale_y_log10,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette, canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
AMBER = "#DDCC77"  # warning anchor, outside the categorical pool: triple and critical point


# Constants
def si_label(pressure):
    """Pressure tick text with an SI prefix: 1e5 -> '100 k'."""
    exponent = int(round(np.log10(pressure)))
    prefix = {-3: " m", 0: "", 3: " k", 6: " M", 9: " G", 12: " T", 15: " P"}.get(exponent - exponent % 3, "")
    return f"{10 ** (exponent % 3):g}{prefix}"


# Columns: set these to your table's column names
TEMP = "Temperature (K)"  # role: temperature
PRESS = "Pressure (Pa)"  # role: pressure
BOUNDARY = "Phase Boundary"  # role: phase_boundary

# Data: replace this block with your own table, for example df = pd.read_csv("boundaries.csv")
# Water, Clausius-Clapeyron for the two vapour curves, a linear melting curve with the negative slope
R_GAS = 8.314  # J/(mol K)
T_triple, P_triple = 273.16, 611.73  # K, Pa
T_critical, P_critical = 647.1, 22.064e6  # K, Pa

T_sub = np.linspace(215, T_triple, 80)
P_sub = P_triple * np.exp((51060 / R_GAS) * (1 / T_triple - 1 / T_sub))  # sublimation, J/mol

T_vap = np.linspace(T_triple, T_critical, 100)
P_vap = P_triple * np.exp((41250 / R_GAS) * (1 / T_triple - 1 / T_vap))  # vaporization, J/mol

P_melt = np.logspace(np.log10(P_triple), np.log10(P_critical * 5), 80)
T_melt = T_triple - 7.4e-8 * (P_melt - P_triple)  # water melts at lower T under pressure

df = pd.concat(
    [
        pd.DataFrame({TEMP: T_sub, PRESS: P_sub, BOUNDARY: "Solid–Gas"}),
        pd.DataFrame({TEMP: T_vap, PRESS: P_vap, BOUNDARY: "Liquid–Gas"}),
        pd.DataFrame({TEMP: T_melt, PRESS: P_melt, BOUNDARY: "Solid–Liquid"}),
    ],
    ignore_index=True,
)


# Plot
def corners(*points):
    """Polygon corners as a TEMP/PRESS frame."""
    return pd.DataFrame(points, columns=[TEMP, PRESS])


# The three curves in data order; the liquid-gas curve runs from the triple point to the critical point
curves = [curve for _, curve in df.groupby(BOUNDARY, sort=False)]
sub, vap, melt = curves[0], curves[1], curves[-1]
triple, critical = vap.iloc[0], vap.iloc[-1]
points = vap.iloc[[0, -1]]

# Axes: pressure to whole decades, temperature from the curves' start to beyond the critical point
t_lo, t_hi = df[TEMP].min(), critical[TEMP] * 1.25
p_lo, p_hi = 10 ** np.floor(np.log10(df[PRESS].min())), 10 ** np.ceil(np.log10(df[PRESS].max()))
melt_end = melt.iloc[-1]

# Phase regions as polygons that follow the boundary curves
solid = pd.concat([sub, melt, corners((melt_end[TEMP], p_hi), (t_lo, p_hi))])
liquid = pd.concat([vap, corners((critical[TEMP], p_hi), (melt_end[TEMP], p_hi)), melt.iloc[::-1]])
gas = pd.concat([sub, vap, corners((t_hi, critical[PRESS]), (t_hi, p_lo), (t_lo, p_lo))])
supercritical = corners(
    (critical[TEMP], critical[PRESS]), (t_hi, critical[PRESS]), (t_hi, p_hi), (critical[TEMP], p_hi)
)
REGION_COLORS = {
    "Solid": IMPRINT_PALETTE[2],
    "Liquid": IMPRINT_PALETTE[1],
    "Gas": IMPRINT_PALETTE[0],
    "Supercritical": IMPRINT_PALETTE[3],
}
region_shapes = {"Solid": solid, "Liquid": liquid, "Gas": gas, "Supercritical": supercritical}
regions = pd.concat([shape[[TEMP, PRESS]].assign(region=name) for name, shape in region_shapes.items()])

t_mid = (triple[TEMP] + critical[TEMP]) / 2
region_labels = pd.DataFrame(
    {
        TEMP: [(t_lo + melt_end[TEMP]) / 2, t_mid, (critical[TEMP] + t_hi) / 2, (critical[TEMP] + t_hi) / 2],
        PRESS: [p_hi / 20, p_hi / 3, p_hi / 5, p_lo * 30],
        "label": ["SOLID", "LIQUID", "SUPERCRITICAL", "GAS"],
    }
)

title = "phase-diagram-pt · python · plotnine · anyplot.ai"
decades = np.arange(np.log10(p_lo), np.log10(p_hi) + 1)

plot = (
    ggplot()
    + geom_polygon(regions, aes(x=TEMP, y=PRESS, fill="region"), alpha=0.18)
    + geom_line(df, aes(x=TEMP, y=PRESS, color=BOUNDARY), size=1.5)
    + geom_vline(xintercept=critical[TEMP], linetype="dashed", color=INK_MUTED, size=0.4, alpha=0.5)
    + geom_point(points, aes(x=TEMP, y=PRESS), color=INK, fill=AMBER, size=4.5, stroke=1.2, shape="o")
    + geom_text(region_labels, aes(x=TEMP, y=PRESS, label="label"), size=10, color=INK_SOFT, fontweight="bold")
    + annotate(
        "text",
        x=triple[TEMP] + 18,
        y=triple[PRESS] * 0.25,
        label=f"Triple Point\n({triple[TEMP]:.2f} K, {triple[PRESS]:.0f} Pa)",
        size=9,
        color=INK_SOFT,
        ha="left",
        va="top",
    )
    + annotate(
        "text",
        x=critical[TEMP] - 15,
        y=critical[PRESS] * 1.7,
        label=f"Critical Point\n({critical[TEMP]:.1f} K, {critical[PRESS] / 1e6:.1f} MPa)",
        size=9,
        color=INK_SOFT,
        ha="right",
        va="bottom",
    )
    + scale_fill_manual(values=REGION_COLORS, guide=None)
    + scale_color_manual(values=IMPRINT_PALETTE, limits=df[BOUNDARY].unique().tolist())
    + scale_x_continuous(limits=(t_lo, t_hi), expand=(0, 0))
    + scale_y_log10(limits=(p_lo, p_hi), breaks=10**decades, labels=[si_label(p) for p in 10**decades], expand=(0, 0))
    + labs(title=title)
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        text=element_text(size=7, color=INK_SOFT),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        plot_title=element_text(size=12, color=INK),
        legend_title=element_text(size=8, color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        panel_background=element_rect(fill=PAGE_BG),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_grid_major=element_line(color=INK, size=0.3, alpha=0.15),
        panel_grid_minor=element_blank(),
        axis_line=element_line(color=INK_SOFT, size=0.5),
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
