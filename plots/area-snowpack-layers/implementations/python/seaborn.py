""" anyplot.ai
area-snowpack-layers: Snowpack Layer Evolution over a Winter by Grain Type
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-25
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.dates import DateFormatter, MonthLocator
from matplotlib.patches import Patch


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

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
        "grid.alpha": 0.15,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants: grain types in the order of the international classification,
# colored after its convention as far as the Imprint palette allows
GRAIN_COLORS = {
    "new snow": "#009E73",
    "rounded grains": "#BD8233",
    "faceted crystals": "#2ABCCD",
    "depth hoar": "#4467A3",
    "surface hoar": "#C475FD",
    "melt forms": "#AE3030",
}
GRAIN_CODES = {
    "new snow": "PP",
    "rounded grains": "RG",
    "faceted crystals": "FC",
    "depth hoar": "DH",
    "surface hoar": "SH",
    "melt forms": "MF",
}
WEAK_LAYER = "surface hoar"

# Columns: set these to your table's column names
DATE = "Date"  # role: date
LAYER = "Layer"  # role: layer
LAYER_BOTTOM = "Layer bottom (cm)"  # role: layer_bottom_cm
LAYER_TOP = "Layer top (cm)"  # role: layer_top_cm
GRAIN = "Grain type"  # role: grain_type

# Data: replace this block with your own table, for example df = pd.read_csv("snow_profiles.csv")
# A small layered snowpack model: every layer keeps its mass (kg/m², = mm water) and
# its density rises as it settles; thickness = mass / density, stacked from the ground.
np.random.seed(42)
days = pd.date_range("2024-11-01", "2025-05-31", freq="D")
snowfalls = {  # day index → water equivalent of the snowfall (mm)
    9: 18,
    16: 11,
    24: 26,
    33: 15,
    41: 21,
    50: 13,
    57: 30,
    72: 24,
    80: 17,
    88: 34,
    97: 12,
    105: 28,
    116: 19,
    124: 23,
    138: 16,
    151: 14,
    170: 9,
}
hoar_day = 68  # clear, cold night: surface hoar grows on the snow surface
melt_start = 158
layers = []  # each: mass, density, grain, formation day, height when formed
rows = []
for i, day in enumerate(days):
    if i == hoar_day:
        layers.append({"mass": 1.6, "rho": 95.0, "grain": "surface hoar", "born": i, "base": 0})
    if i in snowfalls:
        swe = snowfalls[i] * np.random.uniform(0.9, 1.1)
        base = sum(lay["mass"] / lay["rho"] * 100 for lay in layers)
        layers.append({"mass": swe, "rho": np.random.uniform(75, 110), "grain": "new snow", "born": i, "base": base})
    # spring melt removes mass from the top of the stack
    if i >= melt_start:
        melt = 3.0 + 0.32 * (i - melt_start) + np.random.uniform(-1.5, 1.5)
        while melt > 0 and layers:
            take = min(melt, layers[-1]["mass"])
            layers[-1]["mass"] -= take
            melt -= take
            if layers[-1]["mass"] <= 0.05:
                layers.pop()
    # settling and metamorphism, from the top down so the overburden is known
    overburden = 0.0
    wet_front = 4.0 * (i - melt_start) if i >= melt_start else -1.0
    depth = 0.0
    for lay in reversed(layers):
        age = i - lay["born"]
        if lay["grain"] == "melt forms" or depth < wet_front:
            lay["grain"] = "melt forms"
            lay["rho"] += 0.06 * (520 - lay["rho"])
        elif lay["grain"] == "surface hoar":
            lay["rho"] += 0.004 * (150 - lay["rho"])
        else:
            lay["rho"] += 0.012 * (420 - lay["rho"]) * (1 + overburden / 120)
            if lay["base"] < 45 and lay["born"] < 60 and age > 12:
                lay["grain"] = "depth hoar" if age > 40 and lay["base"] < 20 else "faceted crystals"
            elif age > 6:
                lay["grain"] = "rounded grains"
        overburden += lay["mass"]
        depth += lay["mass"] / lay["rho"] * 100
    bottom = 0.0
    for lay in layers:
        top = bottom + lay["mass"] / lay["rho"] * 100
        rows.append((day, bottom, top, lay["grain"], lay["born"]))
        bottom = top
born_order = {b: n + 1 for n, b in enumerate(sorted({r[4] for r in rows}))}
df = pd.DataFrame(
    {
        DATE: [r[0] for r in rows],
        LAYER: [born_order[r[4]] for r in rows],
        LAYER_BOTTOM: [r[1] for r in rows],
        LAYER_TOP: [r[2] for r in rows],
        GRAIN: [r[3] for r in rows],
    }
)

# Plot: reads only df and the constants above
plot_df = df.dropna(subset=[DATE, LAYER, LAYER_BOTTOM, LAYER_TOP]).copy()
plot_df[DATE] = pd.to_datetime(plot_df[DATE])
plot_df["thickness"] = plot_df[LAYER_TOP] - plot_df[LAYER_BOTTOM]
plot_df["band"] = plot_df[LAYER].astype(str) + " · " + plot_df[GRAIN].astype(str)
grains = [g for g in GRAIN_COLORS if g in set(plot_df[GRAIN])]
grains += [g for g in plot_df[GRAIN].dropna().unique() if g not in GRAIN_COLORS]
grain_color = {g: GRAIN_COLORS.get(g, IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]) for i, g in enumerate(grains)}
# seaborn stacks the last hue level at the bottom: list the bands from the top layer down
band_order = plot_df.sort_values([LAYER, DATE])["band"].unique().tolist()[::-1]
band_color = dict(zip(plot_df["band"], plot_df[GRAIN].map(grain_color).fillna(INK_SOFT), strict=False))

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)

# Every date is a one-day bin; the layers stack from the ground in order of formation
sns.histplot(
    data=plot_df,
    x=DATE,
    weights="thickness",
    hue="band",
    hue_order=band_order,
    palette=band_color,
    multiple="stack",
    discrete=True,
    element="step",
    fill=True,
    alpha=1,
    linewidth=0.3,
    edgecolor=PAGE_BG,
    legend=False,
    ax=ax,
)

# Snow height: the top edge of the stack, as a neutral-ink outline
height = plot_df.groupby(DATE)[LAYER_TOP].max().rename("height").reset_index()
one_day = pd.Timedelta(days=1)
edges = pd.DataFrame({DATE: [height[DATE].min() - one_day, height[DATE].max() + one_day], "height": [0.0, 0.0]})
height = pd.concat([edges.iloc[:1], height, edges.iloc[1:]], ignore_index=True)
sns.lineplot(data=height, x=DATE, y="height", drawstyle="steps-mid", color=INK, linewidth=1.3, ax=ax)

# Label for the buried weak layer, with a leader line ending on the band
top_height = height["height"].max()
weak = plot_df[plot_df[GRAIN] == WEAK_LAYER]
if not weak.empty:
    weak_layer = weak.groupby(LAYER)[DATE].count().idxmax()
    track = plot_df[plot_df[LAYER] == weak_layer].sort_values(DATE)
    above = plot_df[plot_df[LAYER] > weak_layer].groupby(DATE).size()
    buried = above.index[above.index >= track[DATE].min()]
    if len(buried):
        burial = buried.min()
        target = track[track[DATE] >= burial].iloc[len(track[track[DATE] >= burial]) // 3]
        mid = (target[LAYER_BOTTOM] + target[LAYER_TOP]) / 2
        ax.annotate(
            f"Surface hoar, buried {burial:%-d %b}",
            xy=(target[DATE], mid),
            xytext=(target[DATE] + 18 * one_day, top_height * 1.14),
            ha="left",
            va="center",
            fontsize=9,
            color=INK,
            bbox={"boxstyle": "round,pad=0.3", "facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "linewidth": 0.6},
            arrowprops={"arrowstyle": "-", "color": INK, "linewidth": 0.9, "shrinkA": 0, "shrinkB": 0},
        )
        ax.plot(target[DATE], mid, "o", markersize=2.5, color=INK)

# Style
first, last = plot_df[DATE].min(), plot_df[DATE].max()
winter = f"{first.year}/{last:%y}" if last.year != first.year else f"{first.year}"
title = f"Hochmatt Station, 2,240 m, Winter {winter} · area-snowpack-layers · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=max(8, round(12 * min(1, 67 / len(title)))), fontweight="medium", color=INK)
ax.set_xlim(pd.Timestamp(first.year, first.month, 1), pd.Timestamp(last.year, last.month, 1) + pd.offsets.MonthEnd(1))
ax.set_ylim(0, top_height * 1.25)
ax.xaxis.set_major_locator(MonthLocator())
ax.xaxis.set_major_formatter(DateFormatter("%b %Y"))
ax.set_xlabel(DATE, fontsize=10)
ax.set_ylabel("Height above ground (cm)", fontsize=10)
ax.tick_params(axis="both", labelsize=8, length=0)
ax.yaxis.grid(True, linewidth=0.6)
ax.set_axisbelow(True)
sns.despine(ax=ax)

handles = [
    Patch(
        facecolor=grain_color[g],
        edgecolor=PAGE_BG,
        label=f"{g.capitalize()} ({GRAIN_CODES[g]})" if g in GRAIN_CODES else g.capitalize(),
    )
    for g in grains
]
handles.append(plt.Line2D([], [], color=INK, linewidth=1.3, label="Snow height"))
ax.legend(handles=handles, title=GRAIN, fontsize=8, title_fontsize=8, loc="upper left", ncol=2, frameon=True)

# Save
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
