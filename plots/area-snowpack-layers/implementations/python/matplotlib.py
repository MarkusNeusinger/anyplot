""" anyplot.ai
area-snowpack-layers: Snowpack Layer Evolution over a Winter by Grain Type
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-25
"""

import os

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Patch
from matplotlib.ticker import MaxNLocator


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Grain types in the order of the international classification, with their two-letter codes
GRAIN_CODES = {
    "new snow": "PP",
    "rounded grains": "RG",
    "faceted crystals": "FC",
    "depth hoar": "DH",
    "surface hoar": "SH",
    "melt forms": "MF",
}
# Convention colors mapped onto the Imprint palette (surface hoar lavender, rounded grains ochre)
GRAIN_COLORS = {
    "new snow": "#009E73",
    "rounded grains": "#BD8233",
    "faceted crystals": "#2ABCCD",
    "depth hoar": "#4467A3",
    "surface hoar": "#C475FD",
    "melt forms": "#AE3030",
}
WEAK_LAYER = "surface hoar"
HEIGHT_LABEL = "Height above ground (cm)"

# Columns: set these to your table's column names
DATE = "Date"  # role: date
LAYER = "Layer"  # role: layer
BOTTOM = "Layer bottom (cm)"  # role: layer_bottom_cm
TOP = "Layer top (cm)"  # role: layer_top_cm
GRAIN = "Grain type"  # role: grain_type

# Data: replace this block with your own table, for example df = pd.read_csv("snow_profiles.csv")
# A small daily snowpack model: each snowfall adds a layer with a mass per area (kg/m², equal to mm
# of water) and a starting density; the density rises as the layer settles, thickness = mass / density.
days = pd.date_range("2024-11-01", "2025-05-31", freq="D")
snowfalls = {  # date: (water equivalent in mm, new-snow density in kg/m³)
    "2024-11-22": (25, 90),
    "2024-11-28": (15, 100),
    "2024-12-05": (30, 85),
    "2024-12-21": (40, 95),
    "2024-12-27": (25, 80),
    "2025-01-03": (20, 90),
    "2025-01-12": (45, 85),
    "2025-01-19": (30, 100),
    "2025-01-28": (50, 90),
    "2025-02-06": (35, 95),
    "2025-02-14": (25, 80),
    "2025-02-26": (40, 110),
    "2025-03-06": (55, 100),
    "2025-03-15": (30, 105),
    "2025-03-24": (35, 120),
    "2025-04-03": (20, 130),
    "2025-04-15": (15, 140),
}
hoar_night = pd.Timestamp("2025-01-08")  # clear, calm night: surface hoar grows on the snow surface
cold_spell = (pd.Timestamp("2024-12-06"), pd.Timestamp("2024-12-20"))  # thin pack, strong gradient
near_surface_facets = (pd.Timestamp("2025-01-04"), pd.Timestamp("2025-01-11"))
crust_day = pd.Timestamp("2025-02-21")  # warm spell wets the surface, refreezes as a crust
melt_onset = pd.Timestamp("2025-04-01")

layer_count = 0  # layer numbers are issued once and never reused
layers = []  # each: number, mass, density, grain, formed
rows = []
wetting_front = 0.0
for day in days:
    key = day.strftime("%Y-%m-%d")
    if day == hoar_night and layers:
        layer_count += 1
        layers.append({"n": layer_count, "mass": 2.4, "rho": 150.0, "grain": "surface hoar", "formed": day})
    if key in snowfalls:
        swe, rho0 = snowfalls[key]
        layer_count += 1
        layers.append({"n": layer_count, "mass": float(swe), "rho": float(rho0), "grain": "new snow", "formed": day})

    # Spring melt removes mass from the top of the stack
    if day >= melt_onset:
        melt = 2.0 + 0.62 * (day - melt_onset).days
        while melt > 0 and layers:
            take = min(melt, layers[-1]["mass"])
            layers[-1]["mass"] -= take
            melt -= take
            if layers[-1]["mass"] <= 0.05:
                layers.pop()
        wetting_front += 4.0

    # Settling: density rises with the load of the snow above, faster for fresh snow
    overburden = 0.0
    depth = 0.0  # snow above the layer's top, in cm
    wet = day >= melt_onset
    for layer in reversed(layers):
        layer_depth = depth
        depth += layer["mass"] / layer["rho"] * 100
        if wet and layer_depth >= wetting_front:
            overburden += layer["mass"]
            continue  # dry bands stay level until the meltwater reaches them
        rho_max = 520.0 if wet else 420.0
        rate = 0.012 + 0.0006 * overburden + (0.05 if layer["rho"] < 150 else 0.0)
        if layer["grain"] == "surface hoar":
            rate *= 0.03  # the hoar crystals resist settling and stay a thin, distinct band
        layer["rho"] += min(rate, 0.12) * (rho_max - layer["rho"])
        overburden += layer["mass"]

    # Grain-type changes (metamorphism)
    height = sum(layer["mass"] / layer["rho"] * 100 for layer in layers)
    edge = 0.0
    for idx, layer in enumerate(layers):
        thick = layer["mass"] / layer["rho"] * 100
        top = edge + thick
        age = (day - layer["formed"]).days
        if layer["grain"] == "new snow" and age >= 7:
            layer["grain"] = "rounded grains"
        if cold_spell[0] <= day <= cold_spell[1] and height < 60 and age >= 7:
            layer["grain"] = "faceted crystals"
        surface_layer = idx == len(layers) - 1 or layers[-1]["grain"] == "surface hoar" and idx == len(layers) - 2
        if (
            near_surface_facets[0] <= day <= near_surface_facets[1]
            and surface_layer
            and age >= 7
            and layer["grain"] != "surface hoar"
        ):
            layer["grain"] = "faceted crystals"
        if layer["grain"] == "faceted crystals" and top < 18 and age >= 40:
            layer["grain"] = "depth hoar"
        if day == crust_day and idx == len(layers) - 1:
            layer["grain"] = "melt forms"
            layer["rho"] = 380.0
        if wet and age >= 2 and top >= height - wetting_front:
            layer["grain"] = "melt forms"
        edge = top

    edge = 0.0
    for layer in layers:
        top = round(edge + layer["mass"] / layer["rho"] * 100, 2)
        rows.append({DATE: day, LAYER: layer["n"], BOTTOM: round(edge, 2), TOP: top, GRAIN: layer["grain"]})
        edge = top

df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
df = df.sort_values([LAYER, DATE]).reset_index(drop=True)
df[DATE] = pd.to_datetime(df[DATE])
profile_dates = np.sort(df[DATE].unique())
step = pd.Series(profile_dates).diff().median() if len(profile_dates) > 1 else pd.Timedelta(days=1)
grains_present = list(pd.unique(df[GRAIN].dropna()))
grain_order = [g for g in GRAIN_CODES if g in grains_present] + [g for g in grains_present if g not in GRAIN_CODES]
grain_color = {g: GRAIN_COLORS.get(g, IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]) for i, g in enumerate(grain_order)}

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Each layer is one band; a new run starts where the grain type changes or the dates break off
for _, band in df.groupby(LAYER, sort=False):
    new_run = (band[GRAIN] != band[GRAIN].shift()) | (band[DATE].diff() > step * 1.5)
    for _, run in band.groupby(new_run.cumsum()):
        x = list(run[DATE]) + [run[DATE].iloc[-1] + step]
        lower = list(run[BOTTOM]) + [run[BOTTOM].iloc[-1]]
        upper = list(run[TOP]) + [run[TOP].iloc[-1]]
        ax.fill_between(
            x, lower, upper, step="post", color=grain_color.get(run[GRAIN].iloc[0], INK_SOFT), linewidth=0, zorder=2
        )

# Snow height outline: the top of the stack on each profile date, rising and falling along vertical edges
snow_height = df.groupby(DATE)[TOP].max()
outline_x = [snow_height.index[0]] + list(snow_height.index) + [snow_height.index[-1] + step] * 2
outline_y = [0.0] + list(snow_height.values) + [snow_height.values[-1], 0.0]
ax.plot(outline_x, outline_y, drawstyle="steps-post", color=INK, linewidth=1.1, zorder=4)

# Label the buried surface hoar layer, with a leader line ending on the band
weak = df[df[GRAIN] == WEAK_LAYER]
peak = np.nanmax(snow_height.values)
if not weak.empty:
    weak_band = df[df[LAYER] == weak[LAYER].iloc[0]].copy()
    weak_band["covered"] = weak_band[TOP] < weak_band[DATE].map(snow_height) - 0.01
    buried = weak_band[weak_band["covered"]]
    if not buried.empty:
        burial_date = buried[DATE].iloc[0]
        target = buried.iloc[min(len(buried) - 1, len(buried) // 2)]
        ax.annotate(
            f"Surface hoar, buried {burial_date.day} {burial_date:%b}",
            xy=(target[DATE] + step / 2, (target[BOTTOM] + target[TOP]) / 2),
            xytext=(target[DATE] + step / 2, peak * 1.13),
            fontsize=8,
            color=INK,
            ha="center",
            va="bottom",
            bbox={"boxstyle": "round,pad=0.3", "facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "linewidth": 0.6},
            arrowprops={"arrowstyle": "-", "color": INK, "linewidth": 0.8, "shrinkA": 0, "shrinkB": 0},
            zorder=5,
        )

# Style
start, end = snow_height.index[0], snow_height.index[-1]
title = (
    f"Kälberalp station, 1,950 m · Winter {start.year}–{end.year % 100:02d}"
    " · area-snowpack-layers · python · matplotlib · anyplot.ai"
)
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
ax.set_title(title, fontsize=title_fontsize, fontweight="medium", color=INK, pad=8)

ax.set_xlim(start.to_period("M").to_timestamp(), (end + step).to_period("M").to_timestamp() + pd.offsets.MonthBegin(1))
ax.xaxis.set_major_locator(mdates.MonthLocator())
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
ax.set_ylim(0, peak * 1.25)
ax.yaxis.set_major_locator(MaxNLocator(nbins=8, integer=True))
ax.set_xlabel(DATE, fontsize=10, color=INK)
ax.set_ylabel(HEIGHT_LABEL, fontsize=10, color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT, labelcolor=INK_SOFT)
for side in ("top", "right"):
    ax.spines[side].set_visible(False)
for side in ("left", "bottom"):
    ax.spines[side].set_color(INK_SOFT)
ax.yaxis.grid(True, alpha=0.15, color=INK, linewidth=0.8)
ax.set_axisbelow(True)

handles = [
    Patch(facecolor=grain_color[g], edgecolor="none", label=f"{g.capitalize()} ({GRAIN_CODES[g]})")
    if g in GRAIN_CODES
    else Patch(facecolor=grain_color[g], edgecolor="none", label=str(g).capitalize())
    for g in grain_order
]
handles.append(plt.Line2D([], [], color=INK, linewidth=1.1, label="Snow height"))
leg = ax.legend(handles=handles, title=GRAIN, fontsize=8, title_fontsize=8, loc="upper left", ncol=2, frameon=True)
leg.get_frame().set_facecolor(ELEVATED_BG)
leg.get_frame().set_edgecolor(INK_SOFT)
plt.setp(leg.get_texts(), color=INK_SOFT)
leg.get_title().set_color(INK)

fig.subplots_adjust(left=0.08, right=0.98, top=0.92, bottom=0.12)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
