""" anyplot.ai
phase-diagram-pt: Thermodynamic Phase Diagram (Pressure-Temperature)
Library: letsplot 4.11.0 | Python 3.14.10
Quality: 84/100 | Updated: 2026-11-30
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_line,
    geom_point,
    geom_ribbon,
    geom_text,
    ggplot,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_manual,
    scale_x_continuous,
    scale_y_log10,
    theme,
    theme_minimal,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Imprint palette — canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Phase region fill colors — theme-adaptive subtle backgrounds
FILL_GAS = "#FFF8E1" if THEME == "light" else "#302C00"
FILL_SOLID = "#EDE9F8" if THEME == "light" else "#1E1930"
FILL_LIQUID = "#E0F2F1" if THEME == "light" else "#00302E"
FILL_SUPER = "#F6E6EF" if THEME == "light" else "#2E1A27"

# Columns: set these to your table's column names
TEMPERATURE = "Temperature (K)"  # role: temperature
PRESSURE = "Pressure (Pa)"  # role: pressure
BOUNDARY = "Phase Boundary"  # role: phase_boundary
TRIPLE_POINT = "Triple point"  # role: triple_point
CRITICAL_POINT = "Critical point"  # role: critical_point

# Data: replace this block with your own table, for example df = pd.read_csv("boundaries.csv")
# Water, Clausius-Clapeyron curves. One row per curve point; TRIPLE_POINT and CRITICAL_POINT
# are True on the row that holds that point.
# Triple point: 273.16 K, 611.73 Pa | Critical point: 647.1 K, 22.064 MPa
triple_t, triple_p = 273.16, 611.73
critical_t, critical_p = 647.1, 22.064e6
gas_constant = 8.314

# Solid-gas boundary (sublimation)
t_sub = np.linspace(200, triple_t, 80)
p_sub = triple_p * np.exp((51059.0 / gas_constant) * (1 / triple_t - 1 / t_sub))

# Liquid-gas boundary (vaporization, triple point to critical point)
t_vap = np.linspace(triple_t, critical_t, 100)
# latent heat chosen so the curve ends exactly at the critical point
l_vap = gas_constant * np.log(critical_p / triple_p) / (1 / triple_t - 1 / critical_t)
p_vap = triple_p * np.exp((l_vap / gas_constant) * (1 / triple_t - 1 / t_vap))

# Solid-liquid boundary (melting; negative slope, the water anomaly)
# ends where ice Ih meets ice III (251.16 K, 209.9 MPa); other ice phases lie beyond
melt_end_t, melt_end_p = 251.16, 209.9e6
t_melt = np.linspace(melt_end_t, triple_t, 80)
p_melt = triple_p + (t_melt - triple_t) * (melt_end_p - triple_p) / (melt_end_t - triple_t)

df = pd.DataFrame(
    {
        TEMPERATURE: np.concatenate([t_sub, t_vap, t_melt]),
        PRESSURE: np.concatenate([p_sub, p_vap, p_melt]),
        BOUNDARY: ["Solid–Gas (Sublimation)"] * len(t_sub)
        + ["Liquid–Gas (Vaporization)"] * len(t_vap)
        + ["Solid–Liquid (Melting)"] * len(t_melt),
    }
)
is_vap = df[BOUNDARY] == "Liquid–Gas (Vaporization)"
df[TRIPLE_POINT] = is_vap & (df[TEMPERATURE] == df.loc[is_vap, TEMPERATURE].min())
df[CRITICAL_POINT] = is_vap & (df[TEMPERATURE] == df.loc[is_vap, TEMPERATURE].max())

# Plot: reads only df and the constants above
curves = [g for _, g in df.groupby(BOUNDARY, sort=False)]
vap = max(curves, key=lambda g: g[TEMPERATURE].max())
melt = max((g for g in curves if g is not vap), key=lambda g: g[PRESSURE].max(), default=vap)
triple = pd.concat([df[df[TRIPLE_POINT]], vap.nsmallest(1, TEMPERATURE)]).iloc[0]
critical = pd.concat([df[df[CRITICAL_POINT]], vap.nlargest(1, TEMPERATURE)]).iloc[0]

t_min, t_max = df[TEMPERATURE].min(), df[TEMPERATURE].max()
sub = next((g for g in curves if g is not vap and g is not melt), melt)
p_top = df[PRESSURE].max() * 2
p_low = df[PRESSURE].min() / 2
t_edge = t_max + 0.2 * (t_max - t_min)  # room right of the critical point for the supercritical fluid

# Phase regions as ribbons between their own boundaries (interpolated in log pressure)
xs = np.linspace(t_min, t_edge, 400)
log_top = np.log10(p_top)
sub_p = 10 ** np.interp(xs, sub[TEMPERATURE], np.log10(sub[PRESSURE]))
melt_p = 10 ** np.interp(xs, melt[TEMPERATURE], np.log10(melt[PRESSURE]), left=log_top)
vap_p = 10 ** np.interp(xs, vap[TEMPERATURE], np.log10(vap[PRESSURE]))
solid_mask = xs <= triple[TEMPERATURE]
liquid_mask = (xs >= melt[TEMPERATURE].min()) & (xs <= critical[TEMPERATURE])
liquid_lo = np.where(xs <= triple[TEMPERATURE], melt_p, vap_p)
gas_hi = np.where(xs <= triple[TEMPERATURE], sub_p, np.where(xs <= critical[TEMPERATURE], vap_p, critical[PRESSURE]))
super_mask = xs >= critical[TEMPERATURE]
solid_fill = pd.DataFrame({TEMPERATURE: xs, "ymin": sub_p, "ymax": melt_p})[solid_mask]
liquid_fill = pd.DataFrame({TEMPERATURE: xs, "ymin": liquid_lo, "ymax": p_top})[liquid_mask]
gas_fill = pd.DataFrame({TEMPERATURE: xs, "ymin": p_low, "ymax": gas_hi})
super_fill = pd.DataFrame({TEMPERATURE: xs, "ymin": critical[PRESSURE], "ymax": p_top})[super_mask]

# Special points with coordinate annotations
points = pd.DataFrame(
    {
        TEMPERATURE: [triple[TEMPERATURE], critical[TEMPERATURE]],
        PRESSURE: [triple[PRESSURE], critical[PRESSURE]],
        "label_x": [triple[TEMPERATURE] + 90, critical[TEMPERATURE] - 0.13 * (t_edge - t_min)],
        "label_y": [triple[PRESSURE] / 10**1.6, critical[PRESSURE] * 10**0.55],
        "label": [
            f"Triple Point\n({triple[TEMPERATURE]:.2f} K, {triple[PRESSURE]:.2f} Pa)",
            f"Critical Point\n({critical[TEMPERATURE]:.1f} K, {critical[PRESSURE] / 1e6:.2f} MPa)",
        ],
        "point_type": [TRIPLE_POINT, CRITICAL_POINT],
    }
)

# Phase region labels, placed inside their own areas (pressure in log space)
log_lo, log_hi = np.log10(triple[PRESSURE]), np.log10(df[PRESSURE].max())
phase_labels = pd.DataFrame(
    {
        TEMPERATURE: [
            t_min + 0.45 * (triple[TEMPERATURE] - t_min),
            triple[TEMPERATURE] + 0.4 * (critical[TEMPERATURE] - triple[TEMPERATURE]),
            (triple[TEMPERATURE] + critical[TEMPERATURE]) / 2,
            (critical[TEMPERATURE] + t_edge) / 2,
        ],
        PRESSURE: [
            10 ** (log_lo + 0.85 * (log_hi - log_lo)),
            10 ** ((np.log10(critical[PRESSURE]) + log_hi) / 2),
            triple[PRESSURE],
            10 ** ((np.log10(critical[PRESSURE]) + log_hi) / 2),
        ],
        "text": ["SOLID", "LIQUID", "GAS", "SUPER-\nCRITICAL"],
    }
)

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG),
    panel_grid_major=element_line(color=GRID, size=0.3),
    panel_border=element_blank(),
    panel_grid_minor=element_blank(),
    axis_title=element_text(size=12, color=INK),
    axis_text=element_text(size=10, color=INK_SOFT),
    axis_line=element_line(color=INK_SOFT),
    plot_title=element_text(size=16, color=INK, margin=[0, 0, 8, 0]),
    legend_text=element_text(size=10, color=INK_SOFT),
    legend_title=element_text(size=12, color=INK),
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    legend_position="bottom",
)

x_breaks = list(np.arange(np.ceil(t_min / 100) * 100, t_edge, 100))

plot = (
    ggplot()
    # Phase regions between their own boundaries
    + geom_ribbon(
        data=gas_fill, mapping=aes(x=TEMPERATURE, ymin="ymin", ymax="ymax"), fill=FILL_GAS, size=0, color=PAGE_BG
    )
    + geom_ribbon(
        data=solid_fill, mapping=aes(x=TEMPERATURE, ymin="ymin", ymax="ymax"), fill=FILL_SOLID, size=0, color=PAGE_BG
    )
    + geom_ribbon(
        data=liquid_fill, mapping=aes(x=TEMPERATURE, ymin="ymin", ymax="ymax"), fill=FILL_LIQUID, size=0, color=PAGE_BG
    )
    + geom_ribbon(
        data=super_fill, mapping=aes(x=TEMPERATURE, ymin="ymin", ymax="ymax"), fill=FILL_SUPER, size=0, color=PAGE_BG
    )
    # Phase boundary curves with interactive tooltips (lets-plot distinctive)
    + geom_line(
        data=df,
        mapping=aes(x=TEMPERATURE, y=PRESSURE, color=BOUNDARY),
        size=1.2,
        tooltips=layer_tooltips().line(f"@{{{BOUNDARY}}}").line(f"T = @{{{TEMPERATURE}}}").line(f"P = @{{{PRESSURE}}}"),
    )
    # Special points with diamond markers
    + geom_point(
        data=points,
        mapping=aes(x=TEMPERATURE, y=PRESSURE),
        color=INK,
        size=4,
        shape=18,
        inherit_aes=False,
        tooltips=layer_tooltips().line("@point_type"),
    )
    # Triple point annotation
    + geom_text(
        data=points.iloc[[0]],
        mapping=aes(x="label_x", y="label_y", label="label"),
        color=INK,
        size=6,
        label_padding=0.3,
        inherit_aes=False,
    )
    # Critical point annotation
    + geom_text(
        data=points.iloc[[1]],
        mapping=aes(x="label_x", y="label_y", label="label"),
        color=INK,
        size=6,
        label_padding=0.3,
        inherit_aes=False,
    )
    # Phase region labels — bold, subdued
    + geom_text(
        data=phase_labels,
        mapping=aes(x=TEMPERATURE, y=PRESSURE, label="text"),
        color=INK_MUTED,
        size=9,
        fontface="bold",
        alpha=0.85,
        inherit_aes=False,
    )
    + scale_color_manual(values=IMPRINT_PALETTE)
    + scale_y_log10(limits=[p_low, p_top], expand=[0, 0])
    + scale_x_continuous(breaks=x_breaks, limits=[t_min, t_edge], expand=[0, 0])
    + labs(x=TEMPERATURE, y=PRESSURE, color=BOUNDARY, title="phase-diagram-pt · python · letsplot · anyplot.ai")
    + theme_minimal()
    + anyplot_theme
    + ggsize(800, 450)
)

ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
