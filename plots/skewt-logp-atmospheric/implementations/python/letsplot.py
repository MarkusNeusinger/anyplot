""" anyplot.ai
skewt-logp-atmospheric: Skew-T Log-P Atmospheric Diagram
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 84/100 | Updated: 2027-01-01
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    coord_fixed,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_path,
    geom_point,
    geom_segment,
    gggrid,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_manual,
    scale_linetype_manual,
    scale_x_continuous,
    scale_y_reverse,
    theme,
)


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (all eight positions, canonical order)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
C_TEMP = IMPRINT_PALETTE[0]  # temperature profile (primary series)
C_DEWPT = IMPRINT_PALETTE[1]  # dewpoint profile
C_DRY = IMPRINT_PALETTE[4]  # dry adiabats (background reference)
C_MOIST = IMPRINT_PALETTE[3]  # moist adiabats (background reference)
C_MIX = IMPRINT_PALETTE[5]  # mixing ratio lines (background reference)

# Constants
SKEW_FACTOR = 50  # x shift (degC) per decade of pressure: with coord_fixed(ratio=SKEW_FACTOR) this is 45 degrees
ISOTHERM_TEMPS = np.arange(-100, 60, 10)  # degC
DRY_ADIABAT_THETAS = np.arange(250, 450, 20)  # K
MOIST_ADIABAT_T0 = np.arange(-8, 40, 4)  # degC at 1000 hPa
MIXING_RATIOS = [1, 2, 4, 7, 10, 15, 20]  # g/kg
MIXING_P_BOTTOM_LIMIT = 400  # hPa, mixing ratio lines stop here
X_LIMITS = (-45, 50)  # degC along the bottom edge
PRESSURE_TICKS = np.array([1000, 900, 800, 700, 600, 500, 400, 300, 200, 100])  # hPa

# Columns: set these to your table's column names
PRESSURE = "Pressure (hPa)"  # role: pressure
TEMPERATURE = "Temperature (°C)"  # role: temperature
DEWPOINT = "Dewpoint (°C)"  # role: dewpoint

# Data: replace this block with your own table, for example df = pd.read_csv("sounding.csv")
df = pd.DataFrame(
    {
        PRESSURE: [1000, 950, 900, 850, 800, 750, 700, 650, 600, 550, 500, 450, 400, 350, 300, 250, 200, 150, 100],
        TEMPERATURE: [25, 22, 18, 14, 10, 6, 2, -3, -8, -14, -20, -27, -34, -42, -51, -58, -56, -55, -56],
        DEWPOINT: [18, 16, 12, 8, 4, 0, -5, -12, -20, -28, -35, -42, -50, -58, -65, -70, -72, -75, -78],
    }
)

# Plot: reads only df and the constants above
# Skew-T coordinates: y = log10(p), x = T + SKEW_FACTOR * log10(p0 / p), so a level sits on the isotherm of its temperature
p0 = df[PRESSURE].max()
p_top = df[PRESSURE].min()
p_levels = np.geomspace(p0, p_top, 120)
theta_const = 0.285614  # Rd / cp for dry air
names = {
    "temp": "Temperature",
    "dew": "Dewpoint",
    "dry": "Dry Adiabat",
    "moist": "Moist Adiabat",
    "mix": "Mixing Ratio",
}


def skew(t, p):
    return t + SKEW_FACTOR * np.log10(p0 / p)


def saturation_mixing_ratio(t_c, p):
    """Saturation mixing ratio (kg/kg) from the Bolton (1980) vapour pressure."""
    e_s = 6.112 * np.exp(17.67 * t_c / (t_c + 243.5))
    return 0.622 * e_s / (p - e_s)


def moist_lapse(t_k, p):
    """dT/dp (K/hPa) of a saturated parcel: standard pseudo-adiabatic lapse rate."""
    rs = saturation_mixing_ratio(t_k - 273.15, p)
    num = 287.04 * t_k + 2.501e6 * rs
    den = 1005.7 + 2.501e6**2 * rs * 0.622 / (287.04 * t_k**2)
    return num / (den * p)


df_temp = pd.DataFrame(
    {
        "pressure": df[PRESSURE],
        "y": np.log10(df[PRESSURE]),
        "temp": df[TEMPERATURE],
        "x": skew(df[TEMPERATURE], df[PRESSURE]),
        "series": names["temp"],
    }
)
df_dewpoint = pd.DataFrame(
    {
        "pressure": df[PRESSURE],
        "y": np.log10(df[PRESSURE]),
        "dewpt": df[DEWPOINT],
        "x": skew(df[DEWPOINT], df[PRESSURE]),
        "series": names["dew"],
    }
)

# Isotherms: straight lines from the bottom to the top of the diagram
df_isotherms = pd.DataFrame(
    {
        "x_start": skew(ISOTHERM_TEMPS, p0),
        "x_end": skew(ISOTHERM_TEMPS, p_top),
        "y_start": np.log10(p0),
        "y_end": np.log10(p_top),
    }
)

# Isobars: faint horizontal lines at the pressure ticks, spreading apart toward the top
df_isobars = pd.DataFrame(
    {"x_start": X_LIMITS[0] - SKEW_FACTOR, "x_end": X_LIMITS[1] + SKEW_FACTOR, "y": np.log10(PRESSURE_TICKS)}
)

reference_rows = []

# Dry adiabats: constant potential temperature (Poisson's equation)
for theta in DRY_ADIABAT_THETAS:
    temps = theta * (p_levels / p0) ** theta_const - 273.15
    reference_rows.append(
        pd.DataFrame(
            {"x": skew(temps, p_levels), "y": np.log10(p_levels), "group": f"dry{theta}", "series": names["dry"]}
        )
    )

# Moist adiabats: integrate the pseudo-adiabatic lapse rate upward from each 1000 hPa temperature
for t0 in MOIST_ADIABAT_T0:
    t_k = t0 + 273.15
    temps = [t0]
    for p_from, p_to in zip(p_levels[:-1], p_levels[1:], strict=True):
        p_mid = 0.5 * (p_from + p_to)
        k1 = moist_lapse(t_k, p_from)
        k2 = moist_lapse(t_k + 0.5 * k1 * (p_to - p_from), p_mid)
        k3 = moist_lapse(t_k + 0.5 * k2 * (p_to - p_from), p_mid)
        k4 = moist_lapse(t_k + k3 * (p_to - p_from), p_to)
        t_k += (p_to - p_from) * (k1 + 2 * k2 + 2 * k3 + k4) / 6
        temps.append(t_k - 273.15)
    reference_rows.append(
        pd.DataFrame(
            {
                "x": skew(np.array(temps), p_levels),
                "y": np.log10(p_levels),
                "group": f"moist{t0}",
                "series": names["moist"],
            }
        )
    )

# Mixing ratio lines: dewpoint of air holding w g/kg at each pressure
p_mix = np.geomspace(p0, MIXING_P_BOTTOM_LIMIT, 30)
for w in MIXING_RATIOS:
    e = w * p_mix / (622 + w)
    ln_e = np.log(e / 6.112)
    temps = 243.5 * ln_e / (17.67 - ln_e)
    reference_rows.append(
        pd.DataFrame({"x": skew(temps, p_mix), "y": np.log10(p_mix), "group": f"mix{w}", "series": names["mix"]})
    )
df_reference = pd.concat(reference_rows, ignore_index=True)

legend_order = [names["temp"], names["dew"], names["dry"], names["moist"], names["mix"]]
line_colors = {
    names["temp"]: C_TEMP,
    names["dew"]: C_DEWPT,
    names["dry"]: C_DRY,
    names["moist"]: C_MOIST,
    names["mix"]: C_MIX,
}
line_types = {
    names["temp"]: "solid",
    names["dew"]: "dashed",
    names["dry"]: "dashed",
    names["moist"]: "dotdash",
    names["mix"]: "dotted",
}

# Theme-adaptive chrome
anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_border=element_blank(),
    panel_grid_major=element_blank(),
    panel_grid_minor=element_blank(),
    axis_title=element_text(color=INK, size=12),
    axis_text=element_text(color=INK_SOFT, size=10),
    axis_line=element_line(color=INK_SOFT),
    axis_ticks=element_line(color=INK_SOFT),
    plot_title=element_text(color=INK, size=16, face="bold"),
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    legend_text=element_text(color=INK_SOFT, size=10),
    legend_title=element_blank(),
    legend_position="bottom",
    plot_margin=[8, 8, 8, 8],
)

plot = (
    ggplot()
    # Isobars: faint horizontal lines at the pressure ticks
    + geom_segment(
        aes(x="x_start", xend="x_end", y="y", yend="y"),
        data=df_isobars,
        color=INK_SOFT,
        size=0.3,
        alpha=0.3,
        tooltips="none",
    )
    # Isotherms: straight 45-degree lines
    + geom_segment(
        aes(x="x_start", xend="x_end", y="y_start", yend="y_end"),
        data=df_isotherms,
        color=INK_SOFT,
        size=0.4,
        alpha=0.5,
        tooltips="none",
    )
    # Dry adiabats, moist adiabats and mixing ratio lines
    + geom_path(
        aes(x="x", y="y", group="group", color="series", linetype="series"),
        data=df_reference,
        size=0.7,
        alpha=0.75,
        tooltips="none",
    )
    # Temperature profile (solid) and dewpoint profile (dashed)
    + geom_path(
        aes(x="x", y="y", color="series", linetype="series"),
        data=df_temp,
        size=2.0,
        tooltips=layer_tooltips().line("Temperature: @temp°C").line("Pressure: @pressure hPa"),
    )
    + geom_path(
        aes(x="x", y="y", color="series", linetype="series"),
        data=df_dewpoint,
        size=2.0,
        tooltips=layer_tooltips().line("Dewpoint: @dewpt°C").line("Pressure: @pressure hPa"),
    )
    # Data points on the profiles
    + geom_point(
        aes(x="x", y="y", color="series"),
        data=df_temp,
        size=3.0,
        show_legend=False,
        tooltips=layer_tooltips().line("Temperature: @temp°C").line("Pressure: @pressure hPa"),
    )
    + geom_point(
        aes(x="x", y="y", color="series"),
        data=df_dewpoint,
        size=3.0,
        show_legend=False,
        tooltips=layer_tooltips().line("Dewpoint: @dewpt°C").line("Pressure: @pressure hPa"),
    )
    + scale_color_manual(values=[line_colors[n] for n in legend_order], limits=legend_order)
    + scale_linetype_manual(values=[line_types[n] for n in legend_order], limits=legend_order)
    # Logarithmic, inverted pressure axis: y is log10(p), labelled in hPa
    + scale_y_reverse(breaks=np.log10(PRESSURE_TICKS).tolist(), labels=[str(p) for p in PRESSURE_TICKS])
    + scale_x_continuous(breaks=list(range(X_LIMITS[0] + 5, X_LIMITS[1] + 1, 10)))
    + coord_fixed(ratio=SKEW_FACTOR, xlim=X_LIMITS, ylim=(np.log10(p_top), np.log10(p0)))
    + labs(x=TEMPERATURE, y=PRESSURE, title="skewt-logp-atmospheric · python · letsplot · anyplot.ai")
    + anyplot_theme
)

# The fixed aspect leaves transparent strips: a one-panel grid paints the whole canvas
plot = gggrid([plot]) + ggsize(800, 450) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save PNG and HTML for both themes
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
