"""anyplot.ai
phase-diagram-pt: Thermodynamic Phase Diagram (Pressure-Temperature)
Library: letsplot 4.10.1 | Python 3.13.13
Quality: pending | Updated: 2026-06-08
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
    flavor_high_contrast_dark,
    flavor_high_contrast_light,
    geom_area,
    geom_line,
    geom_point,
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

# Phase region fill colors — theme-adaptive subtle backgrounds
FILL_GAS = "#FFF8E1" if THEME == "light" else "#302C00"
FILL_SOLID = "#EDE9F8" if THEME == "light" else "#1E1930"
FILL_LIQUID = "#E0F2F1" if THEME == "light" else "#00302E"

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
t_melt = np.linspace(200, triple_t, 80)
p_melt = np.clip(triple_p + (t_melt - triple_t) * (-13.5e6), triple_p, 1e9)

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
melt = max((g for g in curves if g is not vap), key=lambda g: g[PRESSURE].max())
triple = pd.concat([df[df[TRIPLE_POINT]], vap.nsmallest(1, TEMPERATURE)]).iloc[0]
critical = pd.concat([df[df[CRITICAL_POINT]], vap.nlargest(1, TEMPERATURE)]).iloc[0]

t_min, t_max = df[TEMPERATURE].min(), df[TEMPERATURE].max()
p_top = df[PRESSURE].max() * 2

# Phase region fill areas
gas_fill = pd.concat([g for g in curves if g is not melt]).sort_values(TEMPERATURE).rename(columns={PRESSURE: "ymax"})
solid_fill = melt.assign(ymax=p_top)
liquid_fill = vap.assign(ymax=p_top)

# Special points with coordinate annotations
points = pd.DataFrame(
    {
        TEMPERATURE: [triple[TEMPERATURE], critical[TEMPERATURE]],
        PRESSURE: [triple[PRESSURE], critical[PRESSURE]],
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
        TEMPERATURE: [t_min + 0.45 * (triple[TEMPERATURE] - t_min), (triple[TEMPERATURE] + critical[TEMPERATURE]) / 2]
        + [(triple[TEMPERATURE] + critical[TEMPERATURE]) / 2],
        PRESSURE: [10 ** (log_lo + 0.85 * (log_hi - log_lo)), 10 ** ((np.log10(critical[PRESSURE]) + log_hi) / 2)]
        + [triple[PRESSURE]],
        "text": ["SOLID", "LIQUID", "GAS"],
    }
)

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG),
    panel_grid_major=element_line(color=INK_SOFT, size=0.3),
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

x_breaks = list(np.arange(np.floor(t_min / 100) * 100, np.ceil(t_max / 100) * 100 + 1, 100))

plot = (
    ggplot()
    # Subtle phase region fills
    + geom_area(data=gas_fill, mapping=aes(x=TEMPERATURE, y="ymax"), fill=FILL_GAS, alpha=0.6, inherit_aes=False)
    + geom_area(data=solid_fill, mapping=aes(x=TEMPERATURE, y="ymax"), fill=FILL_SOLID, alpha=0.5, inherit_aes=False)
    + geom_area(data=liquid_fill, mapping=aes(x=TEMPERATURE, y="ymax"), fill=FILL_LIQUID, alpha=0.5, inherit_aes=False)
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
        mapping=aes(x=TEMPERATURE, y=PRESSURE, label="label"),
        color=INK,
        size=6,
        nudge_x=50,
        nudge_y=0.5,
        label_padding=0.3,
        inherit_aes=False,
    )
    # Critical point annotation
    + geom_text(
        data=points.iloc[[1]],
        mapping=aes(x=TEMPERATURE, y=PRESSURE, label="label"),
        color=INK,
        size=6,
        nudge_x=-55,
        nudge_y=0.7,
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
    + scale_y_log10()
    + scale_x_continuous(breaks=x_breaks)
    + labs(x=TEMPERATURE, y=PRESSURE, color=BOUNDARY, title="phase-diagram-pt · python · letsplot · anyplot.ai")
    + theme_minimal()
    + (flavor_high_contrast_light() if THEME == "light" else flavor_high_contrast_dark())
    + anyplot_theme
    + ggsize(800, 450)
)

ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
