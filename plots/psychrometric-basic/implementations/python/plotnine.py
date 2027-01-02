"""anyplot.ai
psychrometric-basic: Psychrometric Chart for HVAC
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    annotate,
    arrow,
    coord_cartesian,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_label,
    geom_line,
    geom_path,
    geom_point,
    geom_polygon,
    ggplot,
    labs,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme-adaptive chrome (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — one hue family per psychrometric property type.
BRAND = "#009E73"  # ★ first series: relative-humidity / saturation curves
BLUE = "#4467A3"  # wet-bulb temperature (moisture cue)
LAVENDER = "#C475FD"  # enthalpy
OCHRE = "#BD8233"  # specific volume
RED = "#AE3030"  # HVAC process path (semantic emphasis)
CYAN = "#2ABCCD"  # comfort zone

# Constants
PATM = 101.325  # kPa, standard sea-level atmosphere
W_MAX = 30  # top of the chart, g/kg dry air
SATURATION = "Saturation"
REL_HUMIDITY = "Relative humidity"
WET_BULB = "Wet-bulb"
ENTHALPY = "Enthalpy"
SPEC_VOLUME = "Specific volume"
COMFORT = "Comfort zone"
PROCESS = "Process"
STATE_A, STATE_B = "A", "B"  # process end points
PATH = "Coil path"
T_A, RH_A = 35.0, 50.0  # hot return air entering the cooling coil
T_B, RH_B = 13.0, 95.0  # air leaving the coil, close to saturation
LABEL_SIZE = 7.4  # pt; geom_label size is in points
PANEL_ASPECT = 0.48  # panel height / width on the canvas, turns a data slope into the slope on the page

# Where along each line its label sits (0 = saturation end), moved off the comfort zone and the other labels
LABEL_FRAC = {
    REL_HUMIDITY: {20: 0.85, 30: 0.86},
    WET_BULB: {0: 0.55},
    ENTHALPY: {10: 0.12},
    SPEC_VOLUME: {0.84: 0.72, 0.86: 0.66, 0.92: 0.55},
}

DRY_BULB = "Dry-Bulb Temperature (°C)"  # role: dry_bulb_temp
HUMIDITY = "Humidity Ratio (g/kg dry air)"  # role: humidity_ratio
FAMILY = "Property family"  # role: extra
LINE = "Line"  # role: extra
LEVEL = "Level"  # role: extra


def w_at(rh, t):
    """Humidity ratio (g/kg) at relative humidity rh (%) and dry-bulb t (°C), Magnus saturation pressure."""
    t = np.asarray(t, dtype=float)
    pw = np.minimum(rh / 100.0 * 0.61078 * np.exp(17.27 * t / (t + 237.3)), PATM - 0.01)
    return 622.0 * pw / (PATM - pw)


# Data: replace this block with your own table of one row per curve point, for example df = pd.read_csv("curves.csv")
# Magnus saturation vapor pressure: psat(t) = 0.61078 * exp(17.27 t / (t + 237.3)); w = 622 pw / (PATM - pw)
t_grid = np.linspace(-10, 50, 300)
t_fine = np.linspace(-10, 50, 6000)
psat = 0.61078 * np.exp(17.27 * t_grid / (t_grid + 237.3))
rows = []


def add(family, line, level, t, w, clip_sat=False):
    t, w = np.atleast_1d(t).astype(float), np.atleast_1d(w).astype(float)
    keep = (w >= 0) & (w <= W_MAX)
    if clip_sat:  # a property line ends where it meets the saturation curve
        keep &= w <= w_at(100, t)
    rows.append(pd.DataFrame({FAMILY: family, LINE: line, LEVEL: level, DRY_BULB: t[keep], HUMIDITY: w[keep]}))


# Saturation (100 % RH) and relative-humidity curves 10-90 %
for rh in range(10, 101, 10):
    pw = np.minimum(rh / 100.0 * psat, PATM - 0.01)
    add(SATURATION if rh == 100 else REL_HUMIDITY, f"RH {rh}", rh, t_grid, 622.0 * pw / (PATM - pw))

# Wet-bulb lines (°C)
for twb in range(-5, 35, 5):
    pws = 0.61078 * np.exp(17.27 * twb / (twb + 237.3))
    ws = 622.0 * pws / (PATM - pws)
    t_line = np.linspace(twb, min(twb + 30, 50), 150)
    w_line = ((2501.0 - 2.326 * twb) * ws - 1006.0 * (t_line - twb)) / (2501.0 + 1.86 * t_line - 4.186 * twb)
    add(WET_BULB, f"WB {twb}", twb, t_line, w_line)

# Enthalpy lines (kJ/kg dry air)
for h in range(10, 130, 20):
    add(ENTHALPY, f"h={h}", h, t_fine, (h - 1.006 * t_fine) / (2.501 + 0.00186 * t_fine), clip_sat=True)

# Specific-volume lines (m³/kg dry air)
for v in np.arange(0.80, 0.94, 0.02):
    add(
        SPEC_VOLUME,
        f"v={v:.2f}",
        round(v, 2),
        t_fine,
        (v * PATM / (0.287055 * (t_fine + 273.15)) - 1.0) / 1.6078 * 1000.0,
        clip_sat=True,
    )

# Comfort zone (20-26 °C, 30-60 % RH) as one closed polygon: lower edge out, upper edge back
t_edge = np.linspace(20, 26, 50)
add(COMFORT, "Comfort", np.nan, np.r_[t_edge, t_edge[::-1]], np.r_[w_at(30, t_edge), w_at(60, t_edge)[::-1]])

# HVAC cooling coil: A cools at constant humidity ratio to the dew point, then follows the saturation
# curve down to B (the coil surface condenses moisture), ending close to saturation
w_a = float(w_at(RH_A, T_A))
t_dew = float(np.interp(w_a, w_at(100, t_grid), t_grid))
t_coil = np.linspace(t_dew, T_B, 60)
add(PROCESS, PATH, 0, np.r_[T_A, t_coil], np.r_[w_a, w_at(np.linspace(100, RH_B, 60), t_coil)])
add(PROCESS, STATE_A, 0, [T_A], w_at(RH_A, T_A))
add(PROCESS, STATE_B, 0, [T_B], w_at(RH_B, T_B))

df = pd.concat(rows, ignore_index=True)

# Plot: reads only df and the constants above
curves = df[~df[FAMILY].isin([COMFORT, PROCESS])]
rh_curves = df[df[FAMILY] == REL_HUMIDITY]
sat_curve = df[df[FAMILY] == SATURATION]
comfort = df[df[FAMILY] == COMFORT]
coil_path = df[df[LINE] == PATH]
df_states = df[df[LINE].isin([STATE_A, STATE_B])]
state_a, state_b = (df[df[LINE] == name].iloc[0] for name in (STATE_A, STATE_B))
t_lo, t_hi = df[DRY_BULB].min(), df[DRY_BULB].max()
x_span = (t_hi + 6) - (t_lo - 1)


def levels_of(family):
    return sorted(df.loc[df[FAMILY] == family, LEVEL].unique())


def label_on(family, level, frac, text):
    """A label centred on one line, `frac` of the way along it, turned to the line's slope on the page."""
    sub = df[(df[FAMILY] == family) & (df[LEVEL] == level)].sort_values(DRY_BULB)
    i = int(round(frac * (len(sub) - 1)))
    lo, hi = sub.iloc[max(i - 3, 0)], sub.iloc[min(i + 3, len(sub) - 1)]
    dx = (hi[DRY_BULB] - lo[DRY_BULB]) / x_span
    dy = (hi[HUMIDITY] - lo[HUMIDITY]) / W_MAX * PANEL_ASPECT
    return {
        "t": sub.iloc[i][DRY_BULB],
        "w": sub.iloc[i][HUMIDITY],
        "label": text,
        "angle": np.degrees(np.arctan2(dy, dx)),
    }


# Every label sits on its own line; a page-coloured box keeps neighbouring lines from striking through the text
df_rh_labels = pd.DataFrame(
    [label_on(REL_HUMIDITY, rh, LABEL_FRAC[REL_HUMIDITY].get(rh, 0.93), f"{rh:g}%") for rh in levels_of(REL_HUMIDITY)]
)
df_wb_labels = pd.DataFrame(
    [label_on(WET_BULB, twb, LABEL_FRAC[WET_BULB].get(twb, 0.78), f"{twb:g}°C wb") for twb in levels_of(WET_BULB)[1:]]
)
df_enth_labels = pd.DataFrame(
    [label_on(ENTHALPY, h, LABEL_FRAC[ENTHALPY].get(h, 0.4), f"{h:g} kJ/kg") for h in levels_of(ENTHALPY)]
)
df_sv_labels = pd.DataFrame(
    [label_on(SPEC_VOLUME, v, LABEL_FRAC[SPEC_VOLUME].get(v, 0.25), f"{v:.2f} m³/kg") for v in levels_of(SPEC_VOLUME)]
)

plot = (
    ggplot()
    # Comfort zone: translucent fill, then its outline
    + geom_polygon(aes(x=DRY_BULB, y=HUMIDITY), data=comfort, fill=CYAN, color="none", alpha=0.15)
    + geom_polygon(aes(x=DRY_BULB, y=HUMIDITY), data=comfort, fill="none", color=CYAN, size=0.7, alpha=0.85)
    # Specific volume — ochre dotted
    + geom_line(
        aes(x=DRY_BULB, y=HUMIDITY, group=LINE),
        data=curves[curves[FAMILY] == SPEC_VOLUME],
        color=OCHRE,
        size=0.7,
        alpha=0.85,
        linetype="dotted",
    )
    # Enthalpy — lavender dashed
    + geom_line(
        aes(x=DRY_BULB, y=HUMIDITY, group=LINE),
        data=curves[curves[FAMILY] == ENTHALPY],
        color=LAVENDER,
        size=0.7,
        alpha=0.8,
        linetype="dashed",
    )
    # Wet-bulb — blue solid, thin
    + geom_line(
        aes(x=DRY_BULB, y=HUMIDITY, group=LINE),
        data=curves[curves[FAMILY] == WET_BULB],
        color=BLUE,
        size=0.6,
        alpha=0.7,
    )
    # Relative-humidity curves — brand green, light
    + geom_line(aes(x=DRY_BULB, y=HUMIDITY, group=LINE), data=rh_curves, color=BRAND, size=0.6, alpha=0.5)
    # Saturation curve (100% RH) — prominent brand-green boundary
    + geom_line(aes(x=DRY_BULB, y=HUMIDITY), data=sat_curve, color=BRAND, size=1.6)
    # HVAC process: constant-humidity cooling to the dew point, then down the saturation curve to B
    + geom_path(
        aes(x=DRY_BULB, y=HUMIDITY), data=coil_path, color=RED, size=1.4, arrow=arrow(length=0.16, type="closed")
    )
    + geom_point(aes(x=DRY_BULB, y=HUMIDITY), data=df_states, color=RED, fill=RED, size=3.2)
    # Direct line labels, each centred on its own line
    + geom_label(
        aes(x="t", y="w", label="label", angle="angle"),
        data=df_rh_labels,
        size=LABEL_SIZE,
        color=BRAND,
        fill=PAGE_BG,
        fontweight="bold",
        label_size=0,
        label_padding=0.06,
    )
    + geom_label(
        aes(x="t", y="w", label="label", angle="angle"),
        data=df_wb_labels,
        size=LABEL_SIZE,
        color=BLUE,
        fill=PAGE_BG,
        label_size=0,
        label_padding=0.06,
    )
    + geom_label(
        aes(x="t", y="w", label="label", angle="angle"),
        data=df_enth_labels,
        size=LABEL_SIZE,
        color=LAVENDER,
        fill=PAGE_BG,
        label_size=0,
        label_padding=0.06,
    )
    + geom_label(
        aes(x="t", y="w", label="label", angle="angle"),
        data=df_sv_labels,
        size=LABEL_SIZE,
        color=OCHRE,
        fill=PAGE_BG,
        label_size=0,
        label_padding=0.06,
    )
    # State-point and comfort annotations
    + annotate(
        "text",
        x=state_a[DRY_BULB] + 1.2,
        y=state_a[HUMIDITY] + 1.3,
        label=f"A · {state_a[DRY_BULB]:.0f}°C",
        size=8,
        color=RED,
        ha="left",
        fontweight="bold",
    )
    + annotate(
        "text",
        x=state_b[DRY_BULB] - 1.2,
        y=state_b[HUMIDITY] + 2.2,
        label=f"B · {state_b[DRY_BULB]:.0f}°C, {RH_B:.0f}% RH",
        size=8,
        color=RED,
        ha="right",
        fontweight="bold",
    )
    + annotate(
        "text",
        x=(comfort[DRY_BULB].min() + comfort[DRY_BULB].max()) / 2,
        y=(comfort[HUMIDITY].min() + comfort[HUMIDITY].max()) / 2,
        label="Comfort\nZone",
        size=3.2,
        color=INK_SOFT,
        fontweight="bold",
        ha="center",
        va="center",
    )
    + labs(x=DRY_BULB, y=HUMIDITY, title="psychrometric-basic · python · plotnine · anyplot.ai")
    + scale_x_continuous(breaks=np.arange(np.floor(t_lo / 5) * 5, t_hi + 1, 5))
    + scale_y_continuous(breaks=range(0, W_MAX + 1, 5))
    + coord_cartesian(xlim=(t_lo - 1, t_hi + 6), ylim=(0, W_MAX))
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_title=element_text(size=12, weight="bold", color=INK),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        panel_grid_major=element_line(color=INK, size=0.3, alpha=0.15),
        panel_grid_minor=element_blank(),
        legend_position="none",
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color="none"),
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in")
