""" anyplot.ai
psychrometric-basic: Psychrometric Chart for HVAC
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 86/100 | Updated: 2027-01-02
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.lines import Line2D
from matplotlib.patheffects import withStroke


# Theme-adaptive chrome (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — first family is brand green, then canonical order; line styles
# reinforce colour for colourblind safety.
RH_COLOR = "#009E73"  # brand green — relative-humidity curves (most prominent family)
WB_COLOR = "#4467A3"  # blue — wet-bulb isotherms
ENTH_COLOR = "#AE3030"  # matte red — constant enthalpy (energy)
SV_COLOR = "#BD8233"  # ochre — constant specific volume
COMFORT_COLOR = "#2ABCCD"  # cyan — comfort-zone region
PROCESS_COLOR = "#C475FD"  # lavender — HVAC process path

# Constants
P_ATM = 101325  # Pa, standard sea-level pressure
W_MAX = 30  # g/kg, top of the chart's humidity-ratio axis
FAM_RH = "Relative humidity"
FAM_WB = "Wet-bulb temp (°C)"
FAM_ENTH = "Enthalpy (kJ/kg)"
FAM_SV = "Specific volume (m³/kg)"
FAM_COMFORT = "Comfort zone"
FAM_STATE = "HVAC process path"

# Columns: set these to your table's column names
TEMP = "Dry-bulb temperature (°C)"  # role: dry_bulb_temp
HUMIDITY = "Humidity ratio (g/kg dry air)"  # role: humidity_ratio
FAMILY = "Property family"  # role: extra
LEVEL = "Level"  # role: extra

# Data: moist-air properties at standard sea-level pressure (101.325 kPa), one row per
# polyline vertex; replace this block with your own table of the same four columns.
T_GRID = np.linspace(-10, 50, 600)


def w_of(p_v):
    """Humidity ratio (g/kg dry air) for a water-vapour partial pressure (Pa)."""
    return 0.62198 * p_v / (P_ATM - p_v) * 1000


# Saturation vapour pressure (Pa) over water (ASHRAE) — one continuous relation keeps
# the curves smooth (no kink at 0 °C).
P_SAT = np.exp(23.196 - 3816.44 / (T_GRID + 227.02))
W_SAT = w_of(P_SAT)
parts = []


def add(family, level, t, w):
    parts.append(pd.DataFrame({FAMILY: family, LEVEL: level, TEMP: t, HUMIDITY: w}))


# Constant relative-humidity curves (10% – 100%)
for rh in np.arange(10, 101, 10):
    w = w_of((rh / 100) * P_SAT)
    keep = (w >= 0) & (w <= W_MAX)
    add(FAM_RH, f"{rh}%", T_GRID[keep], w[keep])

# Constant wet-bulb isotherms (line slope ≈ -0.402 g/kg per °C)
for t_wb in np.arange(2, 31, 4):
    t_line = np.linspace(t_wb, 50, 160)
    w_line = np.interp(t_wb, T_GRID, W_SAT) - 0.402 * (t_line - t_wb)
    cap = np.minimum(np.interp(t_line, T_GRID, W_SAT), W_MAX)
    keep = (w_line >= 0) & (w_line <= cap)
    add(FAM_WB, f"{t_wb}", t_line[keep], w_line[keep])

# Constant enthalpy lines (kJ/kg dry air)
for h in np.arange(20, 101, 20):
    w_line = (h - 1.006 * T_GRID) / (2.501 + 0.00186 * T_GRID)
    keep = (w_line >= 0) & (w_line <= np.minimum(W_SAT, W_MAX))
    add(FAM_ENTH, f"{h}", T_GRID[keep], w_line[keep])

# Constant specific-volume lines (m³/kg dry air)
for v in np.arange(0.80, 0.93, 0.04):
    w_line = ((v * P_ATM / 1000) / (0.287042 * (T_GRID + 273.15)) - 1) / 1.6078 * 1000
    keep = (w_line >= 0) & (w_line <= np.minimum(W_SAT, W_MAX))
    add(FAM_SV, f"{v:.2f}", T_GRID[keep], w_line[keep])

# Comfort zone (≈20–26 °C, 30–60% RH) as a closed polygon
comfort_t = [20, 26, 26, 20, 20]
comfort_rh = [0.30, 0.30, 0.60, 0.60, 0.30]
comfort_w = [w_of(r * np.interp(t, T_GRID, P_SAT)) for t, r in zip(comfort_t, comfort_rh, strict=True)]
add(FAM_COMFORT, "20–26 °C, 30–60%", comfort_t, comfort_w)

# HVAC process path: A supply 34 °C/45% → B cooled 13 °C/100% → C room 24 °C/50%
state_t = [34.0, 13.0, 24.0]
state_rh = [0.45, 1.00, 0.50]
state_w = [w_of(r * np.interp(t, T_GRID, P_SAT)) for t, r in zip(state_t, state_rh, strict=True)]
add(FAM_STATE, ["A · outdoor 34°C/45%", "B · supply 13°C/100%", "C · room 24°C/50%"], state_t, state_w)

df = pd.concat(parts, ignore_index=True)

# Plot — 16:9 canvas (8 × 4.5 in @ dpi=400 → 3200 × 1800 px)
sns.set_theme(
    style="whitegrid",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "grid.color": INK,
        "grid.alpha": 0.12,
        "grid.linewidth": 0.6,
        "font.family": "sans-serif",
    },
)
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)

# Families, split out of the one table
rh_df, wb_df, enth_df, sv_df, comfort_df, state_df = (
    df[df[FAMILY] == f].reset_index(drop=True) for f in (FAM_RH, FAM_WB, FAM_ENTH, FAM_SV, FAM_COMFORT, FAM_STATE)
)

# Comfort zone sits behind the property lines
ax.fill(comfort_df[TEMP], comfort_df[HUMIDITY], color=COMFORT_COLOR, alpha=0.16, zorder=1)
ax.plot(comfort_df[TEMP], comfort_df[HUMIDITY], color=COMFORT_COLOR, linewidth=1.2, alpha=0.7, zorder=1)

# Property-line families, each drawn as one seaborn lineplot (units → one line per level)
for fam_df, color, lw, ls, alpha in (
    (sv_df, SV_COLOR, 0.8, ":", 0.7),
    (enth_df, ENTH_COLOR, 0.9, "-.", 0.65),
    (wb_df, WB_COLOR, 0.9, "--", 0.7),
    (rh_df, RH_COLOR, 1.2, "-", 0.85),
):
    sns.lineplot(
        data=fam_df,
        x=TEMP,
        y=HUMIDITY,
        units=LEVEL,
        estimator=None,
        color=color,
        linewidth=lw,
        linestyle=ls,
        alpha=alpha,
        ax=ax,
        legend=False,
    )

# Saturation curve (100% RH, the last level) — prominent upper boundary
sat = rh_df[rh_df[LEVEL] == rh_df[LEVEL].iloc[-1]]
ax.plot(sat[TEMP], sat[HUMIDITY], color=RH_COLOR, linewidth=2.6, zorder=4)

# HVAC process path: cooling + dehumidification (A→B), then sensible reheat (B→C)
for i in range(len(state_df) - 1):
    ax.annotate(
        "",
        xy=(state_df[TEMP][i + 1], state_df[HUMIDITY][i + 1]),
        xytext=(state_df[TEMP][i], state_df[HUMIDITY][i]),
        arrowprops={"arrowstyle": "-|>", "color": PROCESS_COLOR, "lw": 2.6},
        zorder=5,
    )
sns.scatterplot(
    data=state_df,
    x=TEMP,
    y=HUMIDITY,
    color=PROCESS_COLOR,
    s=130,
    edgecolor=PAGE_BG,
    linewidth=1.6,
    zorder=6,
    legend=False,
    ax=ax,
)

# Direct labels (spec: label property lines on the chart) — spread to edges to avoid crowding
for level, seg in rh_df.groupby(LEVEL, sort=False):
    at_top = seg[HUMIDITY].iloc[-1] >= W_MAX - 0.5  # curves leaving through the top edge converge: stand labels upright
    ax.text(
        seg[TEMP].iloc[-1] + 0.3,
        seg[HUMIDITY].iloc[-1] - (0.3 if at_top else 0),
        level,
        fontsize=8,
        color=RH_COLOR,
        ha="left",
        va="top" if at_top else "center",
        rotation=90 if at_top else 0,
        fontweight="bold",
    )
for level, seg in wb_df.groupby(LEVEL, sort=False):
    ax.text(
        seg[TEMP].iloc[-1] + 0.3,
        seg[HUMIDITY].iloc[-1] - 0.2,
        f"{level}°",
        fontsize=8,
        color=WB_COLOR,
        ha="left",
        va="top",
    )
for level, seg in enth_df.groupby(LEVEL, sort=False):
    ax.text(
        seg[TEMP].iloc[0] - 0.3,
        seg[HUMIDITY].iloc[0] + 0.2,
        level,
        fontsize=8,
        color=ENTH_COLOR,
        ha="right",
        va="bottom",
        rotation=-38,
    )
for level, seg in sv_df.groupby(LEVEL, sort=False):
    # a line entering through the top edge is labelled a few units lower, clear of the RH labels
    first = (
        seg.iloc[(seg[HUMIDITY] <= W_MAX - 4).to_numpy().argmax()]
        if seg[HUMIDITY].iloc[0] >= W_MAX - 0.5
        else seg.iloc[0]
    )
    ax.text(first[TEMP] + 0.2, first[HUMIDITY] - 0.2, level, fontsize=8, color=SV_COLOR, ha="left", va="top")

ax.text(
    comfort_df[TEMP].mean(),
    comfort_df[HUMIDITY].mean(),
    "Comfort\nzone",
    fontsize=8,
    color=COMFORT_COLOR,
    ha="center",
    va="center",
    fontweight="bold",
    path_effects=[withStroke(linewidth=5, foreground=PAGE_BG)],
    zorder=7,
)
for _, row in state_df.iterrows():
    left = row[LEVEL].startswith("B")
    beside = row[LEVEL].startswith("C")  # C sits inside the chart's busiest area: label it right of the zone edge
    ax.text(
        row[TEMP] + (-0.8 if left else 2.9 if beside else 0.8),
        row[HUMIDITY] + (-1.2 if beside else 0.7),
        row[LEVEL],
        fontsize=7.5,
        color=PROCESS_COLOR,
        ha="right" if left else "left",
        va="center" if beside else "bottom",
        fontweight="bold",
        path_effects=[withStroke(linewidth=5, foreground=PAGE_BG)],
        zorder=7,
    )

# Legend — sits in the empty upper-left zone (cold + humid is physically unreachable)
legend_handles = [
    Line2D([0], [0], color=RH_COLOR, lw=2.2, label="Relative humidity"),
    Line2D([0], [0], color=WB_COLOR, lw=1.4, ls="--", label="Wet-bulb temp (°C)"),
    Line2D([0], [0], color=ENTH_COLOR, lw=1.4, ls="-.", label="Enthalpy (kJ/kg)"),
    Line2D([0], [0], color=SV_COLOR, lw=1.4, ls=":", label="Specific volume (m³/kg)"),
    Line2D(
        [0],
        [0],
        color=PROCESS_COLOR,
        lw=2.4,
        marker="o",
        markersize=6,
        markeredgecolor=PAGE_BG,
        label="HVAC process path",
    ),
]
legend = ax.legend(
    handles=legend_handles, loc="upper left", fontsize=8, framealpha=0.95, facecolor=ELEVATED_BG, edgecolor=INK_SOFT
)
legend.get_title().set_color(INK)
for text in legend.get_texts():
    text.set_color(INK_SOFT)

# Style
ax.set_xlim(df[TEMP].min(), df[TEMP].max())
ax.set_ylim(0, W_MAX)
ax.set_xlabel(TEMP, fontsize=11, color=INK)
ax.set_ylabel(HUMIDITY, fontsize=11, color=INK)
ax.set_title("psychrometric-basic · python · seaborn · anyplot.ai", fontsize=13, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=9, colors=INK_SOFT)
sns.despine(ax=ax)

# Save
fig.subplots_adjust(left=0.07, right=0.95, top=0.93, bottom=0.1)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
