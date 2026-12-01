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
    geom_line,
    geom_point,
    geom_polygon,
    geom_segment,
    geom_text,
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

DRY_BULB = "Dry-Bulb Temperature (°C)"  # role: dry_bulb_temp
HUMIDITY = "Humidity Ratio (g/kg dry air)"  # role: humidity_ratio
FAMILY = "Property family"  # role: extra
LINE = "Line"  # role: extra
LEVEL = "Level"  # role: extra

# Data: replace this block with your own table of one row per curve point, for example df = pd.read_csv("curves.csv")
# Magnus saturation vapor pressure: psat(t) = 0.61078 * exp(17.27 t / (t + 237.3)); w = 622 pw / (PATM - pw)
t_grid = np.linspace(-10, 50, 300)
psat = 0.61078 * np.exp(17.27 * t_grid / (t_grid + 237.3))
rows = []


def add(family, line, level, t, w):
    keep = (w >= 0) & (w <= W_MAX)
    rows.append(
        pd.DataFrame(
            {FAMILY: family, LINE: line, LEVEL: level, DRY_BULB: np.asarray(t)[keep], HUMIDITY: np.asarray(w)[keep]}
        )
    )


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
    add(ENTHALPY, f"h={h}", h, t_grid, (h - 1.006 * t_grid) / (2.501 + 0.00186 * t_grid))

# Specific-volume lines (m³/kg dry air)
for v in np.arange(0.80, 0.94, 0.02):
    add(
        SPEC_VOLUME,
        f"v={v:.2f}",
        round(v, 2),
        t_grid,
        (v * PATM / (0.287055 * (t_grid + 273.15)) - 1.0) / 1.6078 * 1000.0,
    )


def w_at(rh, t):
    pw = np.minimum(
        rh / 100.0 * 0.61078 * np.exp(17.27 * np.asarray(t, dtype=float) / (np.asarray(t, dtype=float) + 237.3)),
        PATM - 0.01,
    )
    return 622.0 * pw / (PATM - pw)


# Comfort zone (20-26 °C, 30-60 % RH) as one closed polygon: lower edge out, upper edge back
t_edge = np.linspace(20, 26, 50)
add(COMFORT, "Comfort", np.nan, np.r_[t_edge, t_edge[::-1]], np.r_[w_at(30, t_edge), w_at(60, t_edge)[::-1]])

# HVAC process: cooling and dehumidification from A (35 °C, 50 % RH) to B (24 °C, 50 % RH)
add(PROCESS, STATE_A, 35, [35.0], w_at(50, [35.0]))
add(PROCESS, STATE_B, 24, [24.0], w_at(50, [24.0]))

df = pd.concat(rows, ignore_index=True)

# Plot: reads only df and the constants above
curves = df[~df[FAMILY].isin([COMFORT, PROCESS])]
rh_curves = df[df[FAMILY] == REL_HUMIDITY]
sat_curve = df[df[FAMILY] == SATURATION]
comfort = df[df[FAMILY] == COMFORT]
state_a, state_b = (df[df[LINE] == name].iloc[0] for name in (STATE_A, STATE_B))
df_arrow = pd.DataFrame(
    {"x": [state_a[DRY_BULB]], "y": [state_a[HUMIDITY]], "xend": [state_b[DRY_BULB]], "yend": [state_b[HUMIDITY]]}
)
df_states = df[df[FAMILY] == PROCESS]


def end_of(family, level, lowest=False):
    """The lower-right (largest dry-bulb) or upper-left (largest humidity) point of one line."""
    sub = df[(df[FAMILY] == family) & (df[LEVEL] == level)]
    return sub.loc[sub[DRY_BULB].idxmax()] if not lowest else sub.loc[sub[HUMIDITY].idxmax()]


def levels_of(family):
    return sorted(df.loc[df[FAMILY] == family, LEVEL].unique())


# Label spots: each RH and enthalpy label sits where the other line families stay farthest from its text box
others = df[~df[FAMILY].isin([SATURATION, COMFORT, PROCESS])]
t_lo, t_hi = df[DRY_BULB].min(), df[DRY_BULB].max()


def clearance(curve_t, curve_w, own_family, box_dt=4.0):
    """Distance in axes-scaled units from each candidate label box to the nearest foreign line point."""
    foreign = others[others[FAMILY] != own_family]
    foreign = foreign.assign(dist=np.nan)
    fx, fy = foreign[DRY_BULB].to_numpy(), foreign[HUMIDITY].to_numpy()
    comfort_pts = comfort[[DRY_BULB, HUMIDITY]].to_numpy()
    out = []
    for t, w in zip(curve_t, curve_w, strict=True):
        cx, cy = t + box_dt / 2, w + 0.3
        d = np.hypot((fx - cx) / (t_hi - t_lo), (fy - cy) / W_MAX * 0.56).min()
        dc = np.hypot((comfort_pts[:, 0] - cx) / (t_hi - t_lo), (comfort_pts[:, 1] - cy) / W_MAX * 0.56).min()
        out.append(min(d, dc * 1.5))
    return np.array(out)


rh_levels = levels_of(REL_HUMIDITY)
rh_label_rows = []
taken = []
for rh in rh_levels:
    curve = rh_curves[rh_curves[LEVEL] == rh].sort_values(DRY_BULB)
    cand = np.arange(-8, 47.5, 0.5)
    cw = np.interp(cand, curve[DRY_BULB], curve[HUMIDITY]) + 1.1
    score = clearance(cand, cw, REL_HUMIDITY)
    score[cw > W_MAX - 1] = -1
    for tt in taken:
        score[np.abs(cand - tt) < 4.5] = -1
    best = int(np.argmax(score))
    taken.append(cand[best])
    rh_label_rows.append({"t": cand[best], "w": cw[best], "label": f"{rh:g}%"})
df_rh_labels = pd.DataFrame(rh_label_rows)

# Wet-bulb labels: lower-right end of every other line
wb_label_rows = []
for twb in levels_of(WET_BULB)[1::2]:
    end = end_of(WET_BULB, twb)
    wb_label_rows.append({"t": end[DRY_BULB] + 1.4, "w": max(end[HUMIDITY] - 0.2, 1.7), "label": f"{twb:g}°C wb"})
df_wb_labels = pd.DataFrame(wb_label_rows)

# Enthalpy labels: a clear stretch along each line
enth_label_rows = []
for h in levels_of(ENTHALPY):
    line = df[(df[FAMILY] == ENTHALPY) & (df[LEVEL] == h)].sort_values(DRY_BULB)
    cand = line[DRY_BULB].to_numpy()[::3]
    cw = line[HUMIDITY].to_numpy()[::3] + 0.9
    score = clearance(cand, cw, ENTHALPY)
    score[(cw > W_MAX - 0.8) | (cand > t_hi - 5)] = -1
    best = int(np.argmax(score))
    enth_label_rows.append({"t": cand[best], "w": cw[best], "label": f"{h:g} kJ/kg"})
df_enth_labels = pd.DataFrame(enth_label_rows)

# Specific-volume labels: along the bottom edge, below the wet-bulb labels
sv_label_rows = []
for v in levels_of(SPEC_VOLUME)[1::2]:
    end = end_of(SPEC_VOLUME, v)
    sv_label_rows.append(
        {"t": min(end[DRY_BULB] + 1.2, t_hi), "w": max(end[HUMIDITY] - 0.9, 0.5), "label": f"{v:.2f} m³/kg"}
    )
df_sv_labels = pd.DataFrame(sv_label_rows)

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
    # HVAC process arrow between the two state points
    + geom_segment(
        aes(x="x", y="y", xend="xend", yend="yend"),
        data=df_arrow,
        color=RED,
        size=1.4,
        arrow=arrow(length=0.16, type="closed"),
    )
    + geom_point(aes(x=DRY_BULB, y=HUMIDITY), data=df_states, color=RED, fill=RED, size=3.2)
    # Direct property labels (geom_text size is in mm, not pt)
    + geom_text(aes(x="t", y="w", label="label"), data=df_rh_labels, size=3.8, color=BRAND, fontweight="bold")
    + geom_text(aes(x="t", y="w", label="label"), data=df_wb_labels, size=3.6, color=BLUE, ha="left")
    + geom_text(aes(x="t", y="w", label="label"), data=df_enth_labels, size=3.6, color=LAVENDER, ha="left")
    + geom_text(aes(x="t", y="w", label="label"), data=df_sv_labels, size=3.6, color=OCHRE, ha="left")
    # State-point and comfort annotations
    + annotate(
        "text",
        x=state_a[DRY_BULB] + 1.5,
        y=state_a[HUMIDITY] + 1.6,
        label=f"A · {state_a[DRY_BULB]:.0f}°C",
        size=3.4,
        color=RED,
        ha="left",
        fontweight="bold",
    )
    + annotate(
        "text",
        x=state_b[DRY_BULB] - 2.5,
        y=state_b[HUMIDITY] + 1.7,
        label=f"B · {state_b[DRY_BULB]:.0f}°C",
        size=3.4,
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
