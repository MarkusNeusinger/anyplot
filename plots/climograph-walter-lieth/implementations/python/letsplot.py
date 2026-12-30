""" anyplot.ai
climograph-walter-lieth: Walter-Lieth Climate Diagram
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 85/100 | Updated: 2026-12-30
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
    geom_segment,
    geom_text,
    ggplot,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_manual,
    scale_linetype_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
# Semantic exception: temperature = red (pos 5), precipitation = blue (pos 3)
TEMP_COLOR = IMPRINT_PALETTE[4]
PRECIP_COLOR = IMPRINT_PALETTE[2]

# Constants
MM_PER_DEGREE = 2.0  # Walter-Lieth scale: 10 °C on the left axis lines up with 20 mm on the right
RIGHT_TICKS_MM = [0, 20, 40, 60, 100]  # conventional precipitation ticks
FREEZING_C = 0  # frost reference line
RIBBON_ALPHA = 0.28 if THEME == "light" else 0.50  # stronger fills on the near-black page

# Columns: set these to your table's column names
STATION = "Station"  # role: station_name
ELEVATION = "Elevation (m)"  # role: elevation
PERIOD = "Normals period"  # role: extra
MONTH = "Month"  # role: month
TEMPERATURE = "Temperature (°C)"  # role: temperature
PRECIPITATION = "Precipitation (mm)"  # role: precipitation

# Data: Calavessa is an invented station; its elevation, normals period and monthly values are invented too.
# Replace this block with your own table, for example df = pd.read_csv("climate.csv")
df = pd.DataFrame(
    {
        STATION: "Calavessa",
        ELEVATION: 107,
        PERIOD: "1991–2020",
        MONTH: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        TEMPERATURE: [9.3, 10.2, 12.5, 16.4, 21.4, 26.1, 29.0, 28.8, 24.4, 19.3, 14.4, 10.7],
        PRECIPITATION: [57, 37, 37, 23, 15, 7, 6, 7, 15, 51, 56, 71],
    }
)

# Plot: reads only df and the constants above
n_months = len(df)
month_pos = np.arange(1, n_months + 1)
temp = df[TEMPERATURE].to_numpy(dtype=float)
precip_scaled = df[PRECIPITATION].to_numpy(dtype=float) / MM_PER_DEGREE

# Humid / arid fills on a fine grid so they switch exactly where the two curves cross
x_fine = np.linspace(1, n_months, n_months * 60)
t_fine = np.interp(x_fine, month_pos, temp)
p_fine = np.interp(x_fine, month_pos, precip_scaled)
df_fill = pd.DataFrame(
    {"x": x_fine, "temp": t_fine, "humid_top": np.maximum(t_fine, p_fine), "arid_bottom": np.minimum(t_fine, p_fine)}
)

# Hover text per month: both real values, never the scaled precipitation position
tip_temp = [f"{m}: {t:.1f} °C" for m, t in zip(df[MONTH], temp, strict=True)]
tip_precip = [f"{m}: {p:.0f} mm" for m, p in zip(df[MONTH], df[PRECIPITATION], strict=True)]

# Long format so the two lines share one color + linetype legend
df_lines = pd.concat(
    [
        pd.DataFrame({"x": month_pos, "y": temp, "series": TEMPERATURE}),
        pd.DataFrame({"x": month_pos, "y": precip_scaled, "series": PRECIPITATION}),
    ],
    ignore_index=True,
)
df_lines["tip_temp"] = tip_temp * 2
df_lines["tip_precip"] = tip_precip * 2

# Left axis spans the data (and the frost line); ticks every 10 °C
y_low = min(np.nanmin(temp), np.nanmin(precip_scaled), FREEZING_C) - 4
right_pos = [mm / MM_PER_DEGREE for mm in RIGHT_TICKS_MM]
y_high = max(np.nanmax(temp), max(right_pos)) * 1.06
left_breaks = list(np.arange(np.floor(min(np.nanmin(temp), FREEZING_C) / 10) * 10, np.nanmax(temp) + 10, 10))

# Manual right axis (lets-plot has no secondary axis)
x_rax = n_months + 0.55
df_rax_line = pd.DataFrame({"x": [x_rax], "xend": [x_rax], "y": [y_low], "yend": [max(right_pos) + 1]})
df_rtick_marks = pd.DataFrame(
    {"x": [x_rax] * len(right_pos), "xend": [x_rax + 0.13] * len(right_pos), "y": right_pos, "yend": right_pos}
)
df_rtick_labels = pd.DataFrame(
    {"x": [x_rax + 0.2] * len(right_pos), "y": right_pos, "label": [str(mm) for mm in RIGHT_TICKS_MM]}
)
df_rax_title = pd.DataFrame({"x": [x_rax + 1.15], "y": [(y_low + max(right_pos)) / 2], "label": [PRECIPITATION]})

# Title and header computed from the table
station = df[STATION].iloc[0]
title_text = f"{station} · climograph-walter-lieth · python · letsplot · anyplot.ai"
title_fs = max(11, round(16 * 67 / len(title_text)))
subtitle_text = (
    f"{df[ELEVATION].iloc[0]} m a.s.l. │ Tmean = {np.nanmean(temp):.1f}°C │ "
    f"P = {df[PRECIPITATION].sum():.0f} mm yr⁻¹ │ {df[PERIOD].iloc[0]} normals"
)

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_border=element_blank(),
    panel_grid_major=element_line(color=GRID, size=0.3),
    panel_grid_minor=element_blank(),
    axis_title=element_text(color=INK, size=12),
    axis_text=element_text(color=INK_SOFT, size=10),
    axis_line=element_line(color=INK_SOFT),
    plot_title=element_text(color=INK, size=title_fs),
    plot_subtitle=element_text(color=INK_SOFT, size=9),
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    legend_text=element_text(color=INK_SOFT, size=10),
    legend_title=element_blank(),
    legend_position="bottom",
    axis_tooltip=element_blank(),
)

plot = (
    ggplot(df_fill, aes(x="x"))
    # Humid fill (blue): precipitation curve above temperature curve
    + geom_ribbon(aes(ymin="temp", ymax="humid_top"), fill=PRECIP_COLOR, alpha=RIBBON_ALPHA, size=0, tooltips="none")
    # Arid fill (red): temperature curve above precipitation curve
    + geom_ribbon(aes(ymin="arid_bottom", ymax="temp"), fill=TEMP_COLOR, alpha=RIBBON_ALPHA, size=0, tooltips="none")
    + geom_segment(
        data=pd.DataFrame({"x": [0.4], "xend": [x_rax], "y": [FREEZING_C], "yend": [FREEZING_C]}),
        mapping=aes(x="x", xend="xend", y="y", yend="yend"),
        color=INK_SOFT,
        size=0.5,
        linetype="dashed",
        tooltips="none",
    )
    # Curves: color + linetype keep the legend readable without hue alone
    + geom_line(data=df_lines, mapping=aes(x="x", y="y", color="series", linetype="series"), size=1.2, tooltips="none")
    + geom_point(
        data=df_lines,
        mapping=aes(x="x", y="y", color="series"),
        size=2.2,
        tooltips=layer_tooltips().line("@tip_temp").line("@tip_precip"),
    )
    + scale_color_manual(values={TEMPERATURE: TEMP_COLOR, PRECIPITATION: PRECIP_COLOR}, name=" ")
    + scale_linetype_manual(values={TEMPERATURE: "solid", PRECIPITATION: "dashed"}, name=" ")
    + scale_x_continuous(breaks=list(month_pos), labels=list(df[MONTH]), limits=(0.4, n_months + 2.1))
    + scale_y_continuous(name=TEMPERATURE, breaks=left_breaks, limits=(y_low, y_high))
    + geom_segment(data=df_rax_line, mapping=aes(x="x", xend="xend", y="y", yend="yend"), color=INK_SOFT, size=0.4)
    + geom_segment(data=df_rtick_marks, mapping=aes(x="x", xend="xend", y="y", yend="yend"), color=INK_SOFT, size=0.4)
    + geom_text(data=df_rtick_labels, mapping=aes(x="x", y="y", label="label"), color=PRECIP_COLOR, size=5, hjust=0)
    + geom_text(
        data=df_rax_title, mapping=aes(x="x", y="y", label="label"), color=PRECIP_COLOR, size=6, angle=270, hjust=0.5
    )
    + labs(x="", title=title_text, subtitle=subtitle_text)
    + anyplot_theme
    + ggsize(800, 450)
)

ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
