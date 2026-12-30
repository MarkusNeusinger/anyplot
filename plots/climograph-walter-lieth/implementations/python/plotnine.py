""" anyplot.ai
climograph-walter-lieth: Walter-Lieth Climate Diagram
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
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
    geom_hline,
    geom_line,
    geom_ribbon,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    scale_color_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — semantic override: temperature=red (heat), precipitation=blue (water)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
TEMP_COLOR = IMPRINT_PALETTE[4]
PRECIP_COLOR = IMPRINT_PALETTE[2]

# Fill alpha — higher in dark mode to keep fills visible on near-black background
FILL_ALPHA = 0.35 if THEME == "light" else 0.60

# Constants
WL_RATIO = 2.0  # Walter-Lieth scaling: 10 °C on the temperature axis ≡ 20 mm of precipitation
PRECIP_TICKS = [0, 20, 40, 60, 100]  # conventional right-axis ticks (mm)

# Columns: set these to your table's column names
MONTH = "Month"  # role: month
TEMPERATURE = "Temperature (°C)"  # role: temperature
PRECIPITATION = "Precipitation (mm)"  # role: precipitation
STATION = "Station"  # role: station_name
ELEVATION = "Elevation (m)"  # role: elevation

# Data: replace this block with your own table, for example df = pd.read_csv("climate_normals.csv")
# Altovarra — an invented station with invented Mediterranean-style 1991–2020 climate normals
df = pd.DataFrame(
    {
        MONTH: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        TEMPERATURE: [9.9, 10.9, 13.2, 17.2, 22.3, 27.0, 29.5, 29.4, 24.7, 19.7, 15.0, 11.6],
        PRECIPITATION: [57, 37, 38, 24, 17, 8, 6, 7, 15, 52, 58, 71],
        STATION: "Altovarra",
        ELEVATION: 107,
    }
)

# Plot: reads only df and the constants above
n_months = len(df)
month_pos = np.arange(1, n_months + 1)
temperature = df[TEMPERATURE].to_numpy(dtype=float)
precip_scaled = df[PRECIPITATION].to_numpy(dtype=float) / WL_RATIO  # precipitation on the temperature axis

temp_annual = round(float(np.nanmean(temperature)), 1)
precip_annual = int(np.nansum(df[PRECIPITATION]))
station = df[STATION].iloc[0]
elevation = df[ELEVATION].iloc[0]

# Both curves on a fine grid, so the fills switch exactly where the curves cross
grid = np.linspace(month_pos.min(), month_pos.max(), 40 * n_months)
temp_grid = np.interp(grid, month_pos, temperature)
precip_grid = np.interp(grid, month_pos, precip_scaled)
ribbons = pd.DataFrame(
    {
        "pos": grid,
        "hum_lo": temp_grid,
        "hum_hi": np.maximum(temp_grid, precip_grid),  # humid: precipitation above temperature
        "ari_lo": np.minimum(temp_grid, precip_grid),  # arid: temperature above precipitation
        "ari_hi": temp_grid,
    }
)

# Long-format curves — enables a legend via the color aesthetic
curves = pd.DataFrame(
    {
        "pos": np.tile(month_pos, 2),
        "value": np.concatenate([temperature, precip_scaled]),
        "variable": [TEMPERATURE] * n_months + [PRECIPITATION] * n_months,
    }
)

# Axis extents: the highest precipitation tick (100 mm ≡ 50 °C) sets the top
y_top = max(PRECIP_TICKS) / WL_RATIO
y_bottom = min(0.0, np.floor(np.nanmin(temperature) / 5) * 5) - 5
x_axis = n_months + 0.65  # manual right-hand precipitation axis, drawn in data units
y_ticks = np.arange(0, y_top, 10)

prec_axis_line = pd.DataFrame({"x": [x_axis], "xend": [x_axis], "y": [0], "yend": [y_top]})
prec_ticks = pd.DataFrame(
    {
        "x": x_axis,
        "xend": x_axis + 0.3,
        "y": [t / WL_RATIO for t in PRECIP_TICKS],
        "yend": [t / WL_RATIO for t in PRECIP_TICKS],
        "lx": x_axis + 0.5,
        "label": [str(t) for t in PRECIP_TICKS],
    }
)

plot_title = f"{station} · climograph-walter-lieth · python · plotnine · anyplot.ai"
title_size = max(8, round(12 * 67 / len(plot_title)))
subtitle = f"{station}  ·  {elevation} m a.s.l.  ·  T̅ = {temp_annual} °C  ·  ΣP = {precip_annual} mm  ·  1991–2020"

anyplot_theme = theme(
    figure_size=(8, 4.5),
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG),
    panel_grid_major_y=element_line(color=INK_SOFT, size=0.3, alpha=0.18),
    panel_grid_major_x=element_blank(),
    panel_grid_minor=element_blank(),
    panel_border=element_blank(),
    axis_title=element_text(size=10, color=INK),
    axis_text=element_text(size=8, color=INK_SOFT),
    axis_line=element_line(color=INK_SOFT, size=0.5),
    axis_ticks=element_line(color=INK_SOFT, size=0.3),
    plot_title=element_text(size=title_size, color=INK, face="bold"),
    plot_subtitle=element_text(size=8, color=INK_SOFT),
    legend_position="bottom",
    legend_background=element_rect(fill=PAGE_BG, color="none"),
    legend_key=element_rect(fill=PAGE_BG),
    legend_text=element_text(size=8, color=INK_SOFT),
    legend_title=element_blank(),
)

plot = (
    ggplot(ribbons, aes(x="pos"))
    # Humid fill (blue — wet periods where precipitation is above the temperature curve)
    + geom_ribbon(aes(ymin="hum_lo", ymax="hum_hi"), fill=PRECIP_COLOR, alpha=FILL_ALPHA)
    # Arid fill (red — dry periods where temperature is above the precipitation curve)
    + geom_ribbon(aes(ymin="ari_lo", ymax="ari_hi"), fill=TEMP_COLOR, alpha=FILL_ALPHA)
    # 0 °C frost reference line
    + geom_hline(yintercept=0, color=INK_SOFT, size=0.5, linetype="dashed", alpha=0.55)
    # Temperature first, precipitation second — legend follows the limits order
    + geom_line(data=curves, mapping=aes(x="pos", y="value", group="variable", color="variable"), size=1.1)
    + scale_color_manual(
        values={TEMPERATURE: TEMP_COLOR, PRECIPITATION: PRECIP_COLOR}, limits=[TEMPERATURE, PRECIPITATION], name=""
    )
    # Right-side precipitation axis: line, ticks, tick labels, rotated title
    + geom_segment(data=prec_axis_line, mapping=aes(x="x", xend="xend", y="y", yend="yend"), color=INK_SOFT, size=0.5)
    + geom_segment(data=prec_ticks, mapping=aes(x="x", xend="xend", y="y", yend="yend"), color=INK_SOFT, size=0.3)
    + geom_text(
        data=prec_ticks, mapping=aes(x="lx", y="y", label="label"), size=8, color=INK_SOFT, ha="left", va="center"
    )
    + annotate(
        "text",
        x=x_axis + 1.45,
        y=y_top / 2,
        label=PRECIPITATION,
        angle=90,
        size=10,
        color=INK,
        ha="center",
        va="bottom",
    )
    + scale_x_continuous(
        breaks=month_pos.tolist(), labels=[m[0] for m in df[MONTH]], limits=(0.5, x_axis + 1.85), expand=(0, 0)
    )
    + scale_y_continuous(name=TEMPERATURE, breaks=y_ticks.tolist(), limits=(y_bottom, y_top))
    + labs(title=plot_title, subtitle=subtitle, x=MONTH)
    + anyplot_theme
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in")
