"""anyplot.ai
skewt-logp-atmospheric: Skew-T Log-P Atmospheric Diagram
Library: matplotlib 3.10.9 | Python 3.13.13
Quality: pending | Updated: 2026-05-21
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import ScalarFormatter


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
P_STD = 1000.0  # hPa, reference pressure of potential temperature and the moist adiabats
PRESSURE_TICKS = [1000, 850, 700, 500, 400, 300, 250, 200, 150, 100]  # standard levels, hPa
DRY_THETA = np.arange(-30, 160, 10)  # potential temperatures of the dry adiabats, °C
MOIST_START = np.arange(-12, 41, 4)  # temperatures at P_STD where the moist adiabats start, °C
MIXING_RATIOS = [0.5, 1, 2, 4, 7, 10, 15, 20]  # g/kg
MIXING_TOP = 400  # hPa, mixing ratio lines stop here
RD, CP, LV, EPS = 287.0, 1005.0, 2.5e6, 0.622  # gas constant, heat capacity, latent heat, mass ratio


def sat_vapour_pressure(t):
    """Bolton (1980) saturation vapour pressure in hPa for t in °C."""
    return 6.112 * np.exp(17.67 * t / (t + 243.5))


def moist_lapse(p, t0):
    """Temperatures (°C) of saturated parcels that start at p[0] with t0, lifted through the decreasing levels p."""
    t = np.empty((len(p), len(np.atleast_1d(t0))))
    t[0] = t0
    for k in range(1, len(p)):
        tk = t[k - 1] + 273.15
        rs = EPS * sat_vapour_pressure(t[k - 1]) / (p[k - 1] - sat_vapour_pressure(t[k - 1]))
        slope = (RD * tk + LV * rs) / (p[k - 1] * (CP + LV**2 * rs * EPS / (RD * tk**2)))
        t[k] = t[k - 1] + slope * (p[k] - p[k - 1])
    return t


# Columns: set these to your table's column names
PRESSURE = "Pressure (hPa)"  # role: pressure
TEMPERATURE = "Temperature (°C)"  # role: temperature
DEWPOINT = "Dewpoint (°C)"  # role: dewpoint

# Data: replace this block with your own table, for example df = pd.read_csv("sounding.csv")
# Simulated mid-latitude radiosonde sounding, surface to upper troposphere
df = pd.DataFrame(
    {
        PRESSURE: [1000, 950, 900, 850, 800, 750, 700, 650, 600, 550, 500, 450, 400, 350, 300, 250, 200, 150, 100],
        TEMPERATURE: [25, 22, 19, 15, 12, 8, 5, 1, -3, -8, -14, -21, -28, -37, -45, -52, -56, -58, -56],
        DEWPOINT: [18, 16, 14, 10, 6, 2, -2, -8, -15, -22, -28, -35, -42, -50, -55, -60, -65, -70, -75],
    }
)

# Plot: reads only df and the constants above
TEMP_COLOR = IMPRINT_PALETTE[0]
DEWPOINT_COLOR = IMPRINT_PALETTE[1]
CIN_COLOR = IMPRINT_PALETTE[2]
CAPE_COLOR = IMPRINT_PALETTE[4]
REFS = {
    "isotherm": {"color": INK_MUTED, "linestyle": "-", "alpha": 0.40, "linewidth": 0.8},
    "dry": {"color": IMPRINT_PALETTE[3], "linestyle": "--", "alpha": 0.60, "linewidth": 0.9},
    "moist": {"color": IMPRINT_PALETTE[5], "linestyle": "-.", "alpha": 0.65, "linewidth": 0.9},
    "mixing": {"color": IMPRINT_PALETTE[6], "linestyle": ":", "alpha": 0.70, "linewidth": 1.1},
}

df = df.sort_values(PRESSURE, ascending=False).reset_index(drop=True)
p_bot = df[PRESSURE].max() * 1.05
p_top = df[PRESSURE].min()
p_grid = np.geomspace(p_bot, p_top, 400)
x_lo = df[TEMPERATURE].min() * 0.7
x_hi = x_lo + (df[TEMPERATURE].max() - df[DEWPOINT].min()) * 1.3

# Square canvas for a symmetric atmospheric profile
fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
fig.subplots_adjust(left=0.13, right=0.97, top=0.93, bottom=0.10)
ax.set_facecolor(PAGE_BG)
ax.set_yscale("log")
ax.set_ylim(p_bot, p_top)
ax.set_xlim(x_lo, x_hi)

# Skew in °C per unit of ln(p), measured from the axes box so isotherms rise at exactly 45° on screen
box = ax.get_position()
box_w, box_h = box.width * fig.get_size_inches()[0], box.height * fig.get_size_inches()[1]
skew = (box_h / np.log(p_bot / p_top)) / (box_w / (x_hi - x_lo))


def skew_x(t, p):
    """Screen x position (°C at the bottom edge) of temperature t at pressure p."""
    return t + skew * np.log(p_bot / p)


# Reference lines behind the sounding
for t in np.arange(np.floor((x_lo - skew * np.log(p_bot / p_top)) / 10) * 10, x_hi, 10):
    ax.plot(skew_x(t, p_grid), p_grid, **REFS["isotherm"])

for theta in DRY_THETA:
    t_dry = (theta + 273.15) * (p_grid / P_STD) ** (RD / CP) - 273.15
    ax.plot(skew_x(t_dry, p_grid), p_grid, **REFS["dry"])

p_up = np.geomspace(P_STD, p_top, 400)
for t_moist in moist_lapse(p_up, MOIST_START).T:
    ax.plot(skew_x(t_moist, p_up), p_up, **REFS["moist"])

for w in MIXING_RATIOS:
    e = (w * p_grid) / (622 + w)
    t_w = 243.5 * np.log(e / 6.112) / (17.67 - np.log(e / 6.112))
    keep = p_grid >= MIXING_TOP
    ax.plot(skew_x(t_w[keep], p_grid[keep]), p_grid[keep], **REFS["mixing"])

# Lifted parcel from the surface: dry adiabat to the LCL (Bolton 1980), saturated adiabat above
t_sfc, td_sfc, p_sfc = df[TEMPERATURE][0] + 273.15, df[DEWPOINT][0] + 273.15, df[PRESSURE][0]
t_lcl = 1.0 / (1.0 / (td_sfc - 56.0) + np.log(t_sfc / td_sfc) / 800.0) + 56.0
p_lcl = p_sfc * (t_lcl / t_sfc) ** (CP / RD)
above = p_grid < p_lcl
parcel = np.empty_like(p_grid)
parcel[~above] = t_sfc * (p_grid[~above] / p_sfc) ** (RD / CP) - 273.15
parcel[above] = moist_lapse(np.r_[p_lcl, p_grid[above]], t_lcl - 273.15)[1:, 0]

# CAPE where the parcel is warmer than the environment above the LFC (up to the equilibrium level);
# CIN where it is colder below the LFC
env = np.interp(np.log(p_grid), np.log(df[PRESSURE][::-1]), df[TEMPERATURE][::-1])
warm = above & (parcel > env)
idx = np.arange(len(p_grid))
lfc = idx[warm][0] if warm.any() else len(p_grid)
cool_after = idx[(idx > lfc) & (parcel <= env)]
eq_level = cool_after[0] if len(cool_after) else len(p_grid)
cape_mask = warm & (idx >= lfc) & (idx < eq_level)
cin_mask = (parcel < env) & (idx < lfc) & (p_grid <= p_sfc)
for mask, color, alpha in ((cin_mask, CIN_COLOR, 0.40), (cape_mask, CAPE_COLOR, 0.45)):
    ax.fill_betweenx(
        p_grid, skew_x(env, p_grid), skew_x(parcel, p_grid), where=mask, color=color, alpha=alpha, zorder=2, linewidth=0
    )

ax.plot(skew_x(parcel, p_grid), p_grid, color=INK_MUTED, linewidth=1.2, linestyle=":", zorder=3.5)

# Lifting condensation level
ax.axhline(p_lcl, color=INK_MUTED, linewidth=0.8, alpha=0.7, linestyle=":", zorder=3)
ax.text(
    0.02,
    p_lcl,
    f"LCL {p_lcl:.0f} hPa",
    transform=ax.get_yaxis_transform(),
    fontsize=8,
    color=INK_SOFT,
    va="bottom",
    ha="left",
    bbox={"facecolor": PAGE_BG, "edgecolor": "none", "pad": 1.0, "alpha": 0.85},
)

# Sounding: temperature solid, dewpoint dashed
for column, color, style in ((TEMPERATURE, TEMP_COLOR, "-"), (DEWPOINT, DEWPOINT_COLOR, "--")):
    x = skew_x(df[column], df[PRESSURE])
    ax.plot(x, df[PRESSURE], color=color, linewidth=2.5, linestyle=style, solid_capstyle="round", zorder=4)
    ax.scatter(x, df[PRESSURE], color=color, s=60, zorder=5, edgecolors=PAGE_BG, linewidth=0.8)

# Style
ax.yaxis.set_major_formatter(ScalarFormatter())
ax.yaxis.set_minor_formatter(plt.NullFormatter())
ax.set_yticks(PRESSURE_TICKS)
ax.set_xticks(np.arange(np.ceil(x_lo / 10) * 10, x_hi, 10))
ax.set_xlabel(TEMPERATURE, fontsize=10, color=INK)
ax.set_ylabel(PRESSURE, fontsize=10, color=INK)
ax.set_title(
    "skewt-logp-atmospheric · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=10
)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
for spine in ("left", "bottom"):
    ax.spines[spine].set_color(INK_SOFT)
ax.yaxis.grid(True, alpha=0.12, linewidth=0.5, color=INK)

# Legend
legend_elements = [
    Line2D([0], [0], color=TEMP_COLOR, linewidth=2.5, label="Temperature"),
    Line2D([0], [0], color=DEWPOINT_COLOR, linewidth=2.5, linestyle="--", label="Dewpoint"),
    Line2D([0], [0], color=INK_MUTED, linewidth=1.2, linestyle=":", label="Lifted parcel"),
    Patch(facecolor=CAPE_COLOR, alpha=0.6, label="CAPE"),
    Patch(facecolor=CIN_COLOR, alpha=0.6, label="CIN"),
    Line2D([0], [0], label="Isotherms", **REFS["isotherm"]),
    Line2D([0], [0], label="Dry adiabats", **REFS["dry"]),
    Line2D([0], [0], label="Moist adiabats", **REFS["moist"]),
    Line2D([0], [0], label="Mixing ratio", **REFS["mixing"]),
]
leg = ax.legend(handles=legend_elements, loc="lower right", fontsize=8, framealpha=0.95)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
