"""anyplot.ai
skewt-logp-atmospheric: Skew-T Log-P Atmospheric Diagram
Library: seaborn 0.13.2 | Python 3.14.11
Quality: pending | Updated: 2027-01-01
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.lines import Line2D
from matplotlib.ticker import ScalarFormatter


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

IMPRINT = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

sns.set_theme(
    style="ticks",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "grid.color": INK,
        "grid.alpha": 0.10,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants
P_REF = 1000  # hPa, reference pressure of the skew and of the potential temperature
P_BOTTOM, P_TOP = 1050, 45  # hPa, axis range of the diagram
T_LEFT, T_RIGHT = -56, 52  # skewed temperature axis range of the diagram
AX_LEFT, AX_RIGHT, AX_BOTTOM, AX_TOP = 0.075, 0.975, 0.105, 0.925  # axes box in figure fractions
FIG_W, FIG_H = 8, 4.5  # inches
REF_ALPHA = 0.5 if THEME == "light" else 0.7  # opacity of the moist adiabats and mixing ratio lines
CP, RD, LV, EPS = 1005.0, 287.0, 2.501e6, 0.622  # air constants for the moist lapse rate


def sat_mixing_ratio(t_c, p):
    """Saturation mixing ratio (kg/kg) over water, Bolton's vapour pressure formula."""
    es = 6.112 * np.exp(17.67 * t_c / (t_c + 243.5))
    return EPS * es / (p - es)


def slope(t_k, p):
    """Pseudo-adiabatic lapse rate dT/dp (K per hPa) at temperature t_k (K) and pressure p (hPa)."""
    rs = sat_mixing_ratio(t_k - 273.15, p)
    return (RD * t_k + LV * rs) / (p * (CP + LV**2 * rs * EPS / (RD * t_k**2)))


def moist_lapse(t0_c, p_path):
    """Pseudo-adiabatic temperature (°C) along a pressure path that starts at p_path[0] with t0_c."""
    t_k = np.empty(len(p_path))
    t_k[0] = t0_c + 273.15
    for i in range(len(p_path) - 1):
        p0, dp = p_path[i], p_path[i + 1] - p_path[i]
        k1 = slope(t_k[i], p0)
        k2 = slope(t_k[i] + 0.5 * dp * k1, p0 + 0.5 * dp)
        k3 = slope(t_k[i] + 0.5 * dp * k2, p0 + 0.5 * dp)
        k4 = slope(t_k[i] + dp * k3, p0 + dp)
        t_k[i + 1] = t_k[i] + dp * (k1 + 2 * k2 + 2 * k3 + k4) / 6
    return t_k - 273.15


# Columns: set these to your table's column names
PRESSURE = "Pressure (hPa)"  # role: pressure
TEMPERATURE = "Temperature (°C)"  # role: temperature
DEWPOINT = "Dewpoint (°C)"  # role: dewpoint

# Data: replace this block with your own sounding, for example df = pd.read_csv("sounding.csv")
# Tropical atmospheric sounding: 19 levels from the surface (1000 hPa) to the stratosphere (50 hPa)
df = pd.DataFrame(
    {
        PRESSURE: [1000, 950, 925, 900, 850, 800, 750, 700, 650, 600, 500, 400, 300, 250, 200, 150, 100, 70, 50],
        TEMPERATURE: [30, 26, 23, 21, 18, 14, 10, 6, 2, -3, -12, -22, -38, -49, -60, -65, -75, -65, -55],
        DEWPOINT: [26, 22, 18, 15, 10, 4, -2, -10, -18, -25, -38, -52, -60, -70, -75, -80, -85, -90, -90],
    }
)

# Plot: reads only df and the constants above
pressure = df[PRESSURE].to_numpy()
temperature = df[TEMPERATURE].to_numpy()
dewpoint = df[DEWPOINT].to_numpy()

# Figure with logarithmic inverted pressure axis
fig, ax = plt.subplots(figsize=(FIG_W, FIG_H), dpi=400)
fig.subplots_adjust(left=AX_LEFT, right=AX_RIGHT, bottom=AX_BOTTOM, top=AX_TOP)

ax.set_yscale("log")
ax.set_ylim(P_BOTTOM, P_TOP)
ax.set_xlim(T_LEFT, T_RIGHT)

# Skew-T transform: x_plot = T + skew_slope * ln(p0/p). The slope (°C per unit of ln p) makes an
# isotherm rise at 45° on screen: one unit of ln p spans as many pixels up as skew_slope °C spans across.
ax_w_in = (AX_RIGHT - AX_LEFT) * FIG_W
ax_h_in = (AX_TOP - AX_BOTTOM) * FIG_H
skew_slope = (T_RIGHT - T_LEFT) * ax_h_in / (ax_w_in * np.log(P_BOTTOM / P_TOP))
p_bg = np.logspace(np.log10(P_TOP), np.log10(P_BOTTOM), 150)

# Isotherms — seaborn lineplot with units for multi-line rendering (seaborn-idiomatic)
iso_frames = []
for t in np.arange(-150, 65, 10):
    x_iso = t + skew_slope * np.log(P_REF / p_bg)
    iso_frames.append(pd.DataFrame({"x": x_iso, "pressure": p_bg, "T": t}))
df_iso = pd.concat(iso_frames, ignore_index=True)
sns.lineplot(
    data=df_iso,
    x="x",
    y="pressure",
    units="T",
    estimator=None,
    color=INK_SOFT,
    linewidth=0.4,
    alpha=0.30,
    ax=ax,
    zorder=1,
    legend=False,
)

# Dry adiabats (potential temperature θ = const) — seaborn lineplot
dry_frames = []
for theta in np.arange(250, 450, 20):
    t_dry = theta * (p_bg / P_REF) ** 0.286 - 273.15
    x_dry = t_dry + skew_slope * np.log(P_REF / p_bg)
    dry_frames.append(pd.DataFrame({"x": x_dry, "pressure": p_bg, "theta": theta}))
df_dry = pd.concat(dry_frames, ignore_index=True)
sns.lineplot(
    data=df_dry,
    x="x",
    y="pressure",
    units="theta",
    estimator=None,
    color=IMPRINT[4],
    linewidth=0.5,
    alpha=0.50,
    ax=ax,
    zorder=1,
    legend=False,
)

# Moist adiabats (equivalent potential temperature θ_e = const) — seaborn lineplot
moist_frames = []
p_up = np.geomspace(P_REF, P_TOP, 150)
p_down = np.geomspace(P_REF, P_BOTTOM, 12)
p_moist = np.concatenate([p_up[::-1], p_down[1:]])
for t_start in np.arange(-10, 41, 5):  # temperature (°C) where the adiabat crosses 1000 hPa
    t_moist = np.concatenate([moist_lapse(t_start, p_up)[::-1], moist_lapse(t_start, p_down)[1:]])
    x_moist = t_moist + skew_slope * np.log(P_REF / p_moist)
    moist_frames.append(pd.DataFrame({"x": x_moist, "pressure": p_moist, "t_start": t_start}))
df_moist = pd.concat(moist_frames, ignore_index=True)
sns.lineplot(
    data=df_moist,
    x="x",
    y="pressure",
    units="t_start",
    estimator=None,
    sort=False,
    color=IMPRINT[2],
    linewidth=0.7,
    alpha=REF_ALPHA,
    linestyle="--",
    ax=ax,
    zorder=1,
    legend=False,
)

# Mixing ratio lines (w = const, g/kg) — lower troposphere only — seaborn lineplot
p_mix = np.logspace(np.log10(400), np.log10(P_BOTTOM), 60)
mix_frames = []
for w in [1, 2, 4, 7, 10, 16, 24]:
    e_vapour = p_mix * (w / 1000) / (EPS + w / 1000)  # hPa, from w in g/kg
    ln_e = np.log(e_vapour / 6.112)
    t_mix = 243.5 * ln_e / (17.67 - ln_e)  # dewpoint of that vapour pressure, inverse of Bolton
    x_mix = t_mix + skew_slope * np.log(P_REF / p_mix)
    mix_frames.append(pd.DataFrame({"x": x_mix, "pressure": p_mix, "w": w}))
df_mix = pd.concat(mix_frames, ignore_index=True)
sns.lineplot(
    data=df_mix,
    x="x",
    y="pressure",
    units="w",
    estimator=None,
    color=IMPRINT[3],
    linewidth=0.8,
    alpha=REF_ALPHA,
    linestyle=":",
    ax=ax,
    zorder=1,
    legend=False,
)

# Apply skew transform to sounding data
x_temp = temperature + skew_slope * np.log(P_REF / pressure)
x_dew = dewpoint + skew_slope * np.log(P_REF / pressure)

df_prof = pd.DataFrame(
    {
        "x": np.concatenate([x_temp, x_dew]),
        "pressure": np.concatenate([pressure, pressure]),
        "profile": ["Temperature"] * len(pressure) + ["Dewpoint"] * len(pressure),
    }
)

# Plot sounding profiles with seaborn lineplot (hue + style + markers = seaborn-idiomatic)
sns.lineplot(
    data=df_prof,
    x="x",
    y="pressure",
    hue="profile",
    style="profile",
    markers={"Temperature": "o", "Dewpoint": "s"},
    dashes={"Temperature": "", "Dewpoint": (5, 2)},
    palette={"Temperature": IMPRINT[0], "Dewpoint": IMPRINT[1]},
    linewidth=3,
    markersize=6,
    sort=False,  # join the levels in the order of pressure, not of x
    ax=ax,
    zorder=5,
    legend=False,
)

# Pressure axis ticks and formatting
ax.yaxis.set_major_formatter(ScalarFormatter())
display_ticks = [1000, 850, 700, 500, 400, 300, 250, 200, 150, 100, 70, 50]
ax.set_yticks(display_ticks)
ax.set_yticklabels([str(p) for p in display_ticks])

# Temperature ticks sit where each isotherm meets the bottom edge of the axes
t_ticks = np.arange(-40, 51, 10)
ax.set_xticks(t_ticks + skew_slope * np.log(P_REF / P_BOTTOM))
ax.set_xticklabels([str(t) for t in t_ticks])

# Labels and title
ax.set_xlabel(TEMPERATURE, fontsize=10, color=INK)
ax.set_ylabel(PRESSURE, fontsize=10, color=INK)
ax.set_title("skewt-logp-atmospheric · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)

sns.despine(ax=ax, top=True, right=True)
ax.spines["left"].set_color(INK_SOFT)
ax.spines["bottom"].set_color(INK_SOFT)
ax.yaxis.grid(True, alpha=0.10, linewidth=0.5, color=INK)

# Legend — upper-left where 100-200 hPa data is sparse (reduces crowding with mixing ratio lines)
legend_handles = [
    Line2D([0], [0], color=IMPRINT[0], lw=2.5, marker="o", markersize=5, label="Temperature"),
    Line2D([0], [0], color=IMPRINT[1], lw=2.5, linestyle=(0, (5, 2)), marker="s", markersize=5, label="Dewpoint"),
    Line2D([0], [0], color=INK_SOFT, lw=0.8, alpha=0.6, label="Isotherms"),
    Line2D([0], [0], color=IMPRINT[4], lw=0.8, alpha=0.7, label="Dry Adiabats"),
    Line2D([0], [0], color=IMPRINT[2], lw=0.8, alpha=0.9, linestyle="--", label="Moist Adiabats"),
    Line2D([0], [0], color=IMPRINT[3], lw=0.8, alpha=0.9, linestyle=":", label="Mixing Ratio"),
]
ax.legend(
    handles=legend_handles, loc="upper right", fontsize=8, framealpha=0.92, facecolor=ELEVATED_BG, edgecolor=INK_SOFT
)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
