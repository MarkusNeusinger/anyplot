"""anyplot.ai
psychrometric-basic: Psychrometric Chart for HVAC
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    arrow,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_label,
    geom_line,
    geom_path,
    geom_point,
    geom_polygon,
    geom_segment,
    geom_text,
    ggplot,
    ggsize,
    labs,
    layer_tooltips,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme-adaptive chrome (only data colors stay constant across themes)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "#E3E0D6" if THEME == "light" else "#33332E"

# Columns: set these to your table's column names
T_DB = "Dry-bulb temperature (°C)"  # role: dry_bulb_temp
W = "Humidity ratio (g/kg)"  # role: humidity_ratio
GROUP = "line"  # role: extra
LABEL = "label"  # role: extra
T_END = "Segment end temperature (°C)"  # role: extra
W_END = "Segment end humidity ratio (g/kg)"  # role: extra
NAME = "Property line"  # role: extra

# Imprint palette — one hue per psychrometric property family
SATURATION = "#009E73"  # brand green — saturation curve & RH family (★ first series)
WET_BULB = "#4467A3"  # blue
WET_BULB_TEXT = "#4467A3" if THEME == "light" else "#8FA9DB"  # lighter tint of the blue for text on the dark page
ENTHALPY = "#BD8233"  # ochre
VOLUME = "#C475FD"  # lavender
COMFORT = "#2ABCCD"  # cyan — comfort-zone region
PROCESS = "#AE3030"  # matte red — HVAC process path (focal point)

# Constants
P_ATM = 101325.0  # Pa, standard sea-level atmospheric pressure (101.325 kPa)


# Psychrometric equations (ASHRAE Fundamentals)
def saturation_pressure(t):
    t_k = t + 273.15
    if t >= 0:
        ln_ps = (
            -5.8002206e3 / t_k
            + 1.3914993
            - 4.8640239e-2 * t_k
            + 4.1764768e-5 * t_k**2
            - 1.4452093e-8 * t_k**3
            + 6.5459673 * np.log(t_k)
        )
    else:
        ln_ps = (
            -5.6745359e3 / t_k
            + 6.3925247
            - 9.677843e-3 * t_k
            + 6.2215701e-7 * t_k**2
            + 2.0747825e-9 * t_k**3
            - 9.484024e-13 * t_k**4
            + 4.1635019 * np.log(t_k)
        )
    return np.exp(ln_ps)


def humidity_ratio(t_db, rh):
    p_s = saturation_pressure(t_db)
    p_w = rh * p_s
    return 0.621945 * p_w / (P_ATM - p_w)


def wet_bulb_line(t_wb, t_db_range):
    w_sat = humidity_ratio(t_wb, 1.0)
    t_db = np.asarray(t_db_range, dtype=float)
    return ((2501.0 - 2.326 * t_wb) * w_sat - 1.006 * (t_db - t_wb)) / (2501.0 + 1.86 * t_db - 4.186 * t_wb)


# Data — relative-humidity curves (10% to 100%)
t_db_fine = np.linspace(-10, 50, 300)
w_sat_fine = np.array([humidity_ratio(t, 1.0) * 1000 for t in t_db_fine])  # g/kg, saturation limit per temperature
rh_frames = []
for rh_val in np.round(np.arange(0.1, 1.05, 0.1), 1):
    w_vals, t_valid = [], []
    for t in t_db_fine:
        w = humidity_ratio(t, rh_val) * 1000  # g/kg
        if 0 <= w <= 30:
            w_vals.append(w)
            t_valid.append(t)
    rh_frames.append(pd.DataFrame({T_DB: t_valid, W: w_vals, GROUP: f"rh{rh_val}"}))
df_rh = pd.concat(rh_frames, ignore_index=True)
# Saturation curve (100% RH) — the prominent upper boundary
df_sat = df_rh[df_rh[GROUP] == "rh1.0"]
df_rh_inner = df_rh[df_rh[GROUP] != "rh1.0"]

# Wet-bulb temperature lines: each runs from the saturation curve until it reaches 0 g/kg
wb_temps = [0, 5, 10, 15, 20, 25, 30, 35]
wb_frames = []
for t_wb in wb_temps:
    t_range = np.linspace(t_wb, min(t_wb + 30, 50), 200)
    w_vals = wet_bulb_line(t_wb, t_range) * 1000
    mask = (w_vals >= 0) & (w_vals <= 30)
    wb_frames.append(pd.DataFrame({T_DB: t_range[mask], W: w_vals[mask], GROUP: f"wb{t_wb}"}))
df_wb = pd.concat(wb_frames, ignore_index=True)

# Constant-enthalpy lines (kJ/kg), cut off at the saturation curve; each label sits at the
# line's saturation end, on the line's own extension above the curve
enthalpy_values = [10, 20, 30, 40, 50, 60, 70, 80, 90, 100]
enth_frames, enth_labels = [], []
for h_target in enthalpy_values:
    w_gkg = (h_target - 1.006 * t_db_fine) / (2501.0 + 1.86 * t_db_fine) * 1000
    keep = (w_gkg >= 0) & (w_gkg <= 30) & (w_gkg <= w_sat_fine)
    enth_frames.append(pd.DataFrame({T_DB: t_db_fine[keep], W: w_gkg[keep], GROUP: f"h{h_target}"}))
    enth_labels.append({T_DB: t_db_fine[keep][0] - 0.7, W: w_gkg[keep][0] + 0.35, LABEL: f"{h_target} kJ/kg"})
df_enth = pd.concat(enth_frames, ignore_index=True)
df_enth_labels = pd.DataFrame(enth_labels)

# Constant specific-volume lines (m3/kg), cut off at the saturation curve; each label sits on
# its line, just above the bottom axis (or at the right edge for the lines that leave the chart)
vol_values = [0.80, 0.82, 0.84, 0.86, 0.88, 0.90, 0.92, 0.94]
vol_frames, vol_labels = [], []
for v_target in vol_values:
    w_gkg = (v_target * (P_ATM / 1000) / (0.287042 * (t_db_fine + 273.15)) - 1) / 1.6078 * 1000
    keep = (w_gkg >= 0) & (w_gkg <= 30) & (w_gkg <= w_sat_fine)
    vol_frames.append(pd.DataFrame({T_DB: t_db_fine[keep], W: w_gkg[keep], GROUP: f"v{v_target}"}))
    anchor = keep & (w_gkg >= 1.8) & (t_db_fine <= 47)
    i_label = np.flatnonzero(anchor)[np.argmin(w_gkg[anchor])]
    vol_labels.append({T_DB: t_db_fine[i_label], W: w_gkg[i_label], LABEL: f"{v_target:.2f} m³/kg"})
df_vol = pd.concat(vol_frames, ignore_index=True)
df_vol_labels = pd.DataFrame(vol_labels)

# Comfort zone polygon (20-26 C, 30-60% RH)
df_comfort = pd.DataFrame(
    {
        T_DB: [20, 26, 26, 20],
        W: [
            humidity_ratio(20, 0.3) * 1000,
            humidity_ratio(26, 0.3) * 1000,
            humidity_ratio(26, 0.6) * 1000,
            humidity_ratio(20, 0.6) * 1000,
        ],
    }
)

# HVAC process path: cooling coil, hot air (32 C / 50% RH) -> coil leaving air (13 C / 95% RH)
s1_t, s1_rh, s2_t, s2_rh = 32, 0.50, 13, 0.95
df_process = pd.DataFrame(
    {T_DB: [s1_t, s2_t], W: [humidity_ratio(s1_t, s1_rh) * 1000, humidity_ratio(s2_t, s2_rh) * 1000]}
)

# Hover points: one sampled point per property line, named for the tooltip
hover_frames = []
for frame, name_of in [
    (df_rh, lambda g: f"RH {round(float(g[2:]) * 100)} %"),
    (df_wb, lambda g: f"Wet-bulb {g[2:]} °C"),
    (df_enth, lambda g: f"Enthalpy {g[1:]} kJ/kg"),
    (df_vol, lambda g: f"Volume {float(g[1:]):.2f} m³/kg"),
]:
    sampled = frame.iloc[::3]
    hover_frames.append(pd.DataFrame({T_DB: sampled[T_DB], W: sampled[W], NAME: sampled[GROUP].map(name_of)}))
df_hover = pd.concat(hover_frames, ignore_index=True)

# Direct labels (all property lines labelled on-chart, not in a legend)
# RH labels — staggered along their curves to avoid the crowded upper-left
rh_label_t = {0.1: 44, 0.2: 44, 0.3: 40, 0.4: 35, 0.5: 36, 0.6: 32, 0.7: 28, 0.8: 24, 0.9: 20, 1.0: 9}
rh_labels = []
for rh_val, t_label in rh_label_t.items():
    w_label = humidity_ratio(t_label, rh_val) * 1000
    if w_label <= 28:
        rh_labels.append({T_DB: t_label, W: w_label, LABEL: f"{int(rh_val * 100)}%"})
df_rh_labels = pd.DataFrame(rh_labels)

# Wet-bulb labels — nudged down each diagonal (off the saturation curve) so they
# don't crowd the RH labels in the dense upper-left convergence zone
wb_label_offset = 8
df_wb_labels = pd.DataFrame(
    [
        {T_DB: t_wb + wb_label_offset, W: w_lbl, LABEL: f"{t_wb}°C wb"}
        for t_wb in wb_temps
        for w_lbl in [wet_bulb_line(t_wb, [t_wb + wb_label_offset])[0] * 1000]
        if 0.8 < w_lbl <= 27
    ]
)

# Plot
LABEL_STYLE = {"fill": PAGE_BG, "alpha": 0.88, "label_size": 0, "label_padding": 0.15}
NO_TIP = {"tooltips": "none"}  # the hover layer below carries the only tooltip
plot = (
    ggplot()
    # Comfort zone region
    + geom_polygon(
        **NO_TIP, data=df_comfort, mapping=aes(x=T_DB, y=W), fill=COMFORT, alpha=0.16, color=COMFORT, size=1.0
    )
    # Specific-volume lines (secondary family)
    + geom_line(**NO_TIP, data=df_vol, mapping=aes(x=T_DB, y=W, group=GROUP), color=VOLUME, size=0.6, alpha=0.7)
    # Enthalpy lines (secondary family)
    + geom_line(**NO_TIP, data=df_enth, mapping=aes(x=T_DB, y=W, group=GROUP), color=ENTHALPY, size=0.6, alpha=0.7)
    # Wet-bulb lines
    + geom_line(**NO_TIP, data=df_wb, mapping=aes(x=T_DB, y=W, group=GROUP), color=WET_BULB, size=0.7, alpha=0.7)
    # Inner RH curves (10-90%)
    + geom_line(**NO_TIP, data=df_rh_inner, mapping=aes(x=T_DB, y=W, group=GROUP), color=INK_MUTED, size=0.7, alpha=0.7)
    # Saturation curve (100% RH) — prominent upper boundary
    + geom_line(**NO_TIP, data=df_sat, mapping=aes(x=T_DB, y=W), color=SATURATION, size=2.4)
    # HVAC process path with arrowhead (focal point)
    + geom_path(
        **NO_TIP,
        data=df_process,
        mapping=aes(x=T_DB, y=W),
        color=PROCESS,
        size=2.6,
        arrow=arrow(type="closed", length=14, angle=20),
    )
    + geom_point(**NO_TIP, data=df_process, mapping=aes(x=T_DB, y=W), color=PROCESS, size=5.5, shape=21, fill=PAGE_BG)
    # Direct labels, each on a page-colored backing so no line runs through its text
    + geom_label(
        **LABEL_STYLE, **NO_TIP, data=df_rh_labels, mapping=aes(x=T_DB, y=W, label=LABEL), size=4.6, color=INK_MUTED
    )
    + geom_label(
        **LABEL_STYLE, **NO_TIP, data=df_wb_labels, mapping=aes(x=T_DB, y=W, label=LABEL), size=4.2, color=WET_BULB_TEXT
    )
    + geom_text(data=df_enth_labels, mapping=aes(x=T_DB, y=W, label=LABEL), size=4.2, color=ENTHALPY, hjust=1)
    + geom_label(
        **LABEL_STYLE, **NO_TIP, data=df_vol_labels, mapping=aes(x=T_DB, y=W, label=LABEL), size=4.2, color=VOLUME
    )
    + geom_label(
        **LABEL_STYLE,
        **NO_TIP,
        data=pd.DataFrame({T_DB: [23], W: [3.3], LABEL: ["Comfort zone"]}),
        mapping=aes(x=T_DB, y=W, label=LABEL),
        size=6.4,
        color=COMFORT,
        fontface="bold",
    )
    + geom_label(
        **LABEL_STYLE,
        **NO_TIP,
        data=pd.DataFrame({T_DB: [40.5], W: [16.5], LABEL: ["Cooling &\ndehumidification"]}),
        mapping=aes(x=T_DB, y=W, label=LABEL),
        size=5.4,
        color=PROCESS,
        fontface="bold",
    )
    + geom_segment(
        data=pd.DataFrame({T_DB: [38.5], T_END: [33.0], W: [16.0], W_END: [14.2]}),
        mapping=aes(x=T_DB, y=W, xend=T_END, yend=W_END),
        color=PROCESS,
        size=0.6,
        alpha=0.7,
    )
    + scale_x_continuous(limits=[-10, 51], breaks=list(range(-10, 55, 5)))
    + scale_y_continuous(limits=[0, 30], breaks=list(range(0, 35, 5)))
    + labs(x=T_DB, y=W, title="psychrometric-basic · python · letsplot · anyplot.ai")
    + theme_minimal()
    + theme(
        plot_title=element_text(size=16, face="bold", color=INK),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        legend_position="none",
        axis_tooltip="blank",
        panel_grid_major=element_line(color=GRID, size=0.4),
        panel_grid_minor=element_blank(),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    )
    + ggsize(800, 450)
)

# Save (3200 × 1800 px at scale=4) + interactive HTML
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)

# Interactive page: one nearly invisible point layer answers every hover with the nearest line
hover_tip = layer_tooltips().format("^x", ".1f").format("^y", ".1f").title(f"@{{{NAME}}}").line("^x °C, ^y g/kg")
plot_html = plot + geom_point(
    data=df_hover, mapping=aes(x=T_DB, y=W), color=PAGE_BG, size=3, alpha=0.01, tooltips=hover_tip
)
ggsave(plot_html, f"plot-{THEME}.html", path=".")
