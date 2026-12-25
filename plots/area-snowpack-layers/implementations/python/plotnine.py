""" anyplot.ai
area-snowpack-layers: Snowpack Layer Evolution over a Winter by Grain Type
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-25
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_label,
    geom_path,
    geom_point,
    geom_polygon,
    geom_segment,
    ggplot,
    guide_legend,
    guides,
    labs,
    scale_color_manual,
    scale_fill_manual,
    scale_x_datetime,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constangrain types of the International Classification for Seasonal Snow on the Ground,
# in the classification's order, with their codes and the convention's colors as Imprint allows
GRAIN_CODES = {
    "New snow": "PP",
    "Rounded grains": "RG",
    "Faceted crystals": "FC",
    "Depth hoar": "DH",
    "Surface hoar": "SH",
    "Melt forms": "MF",
}
GRAIN_COLORS = {
    "New snow": "#009E73",  # brand green
    "Rounded grains": "#BD8233",  # ochre, so that the convention's pink stays clear of surface hoar
    "Faceted crystals": "#2ABCCD",  # cyan for the convention's light blue
    "Depth hoar": "#4467A3",  # blue
    "Surface hoar": "#C475FD",  # lavender, the purple that stands out from green and ochre
    "Melt forms": "#AE3030",  # matte red, a grain type here, not danger
}
SURFACE_HOAR = "Surface hoar"

# Columns: set these to your table's column names
DATE = "Date"  # role: date
LAYER = "Layer"  # role: layer
BOTTOM = "Layer bottom (cm)"  # role: layer_bottom_cm
TOP = "Layer top (cm)"  # role: layer_top_cm
GRAIN = "Grain type"  # role: grain_type
STATION = "Station"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("snow_profiles.csv")
# A small snowpack model: each snowfall adds a layer with a mass per area (kg/m²) and a density
# that rises as it settles; thickness = mass / density, stacked from the ground in formation order.
np.random.seed(42)
days = pd.date_range("2025-11-01", "2026-05-31", freq="D")
storms = {  # date: (water equivalent in kg/m², fresh density in kg/m³)
    "2025-11-12": (28, 95),
    "2025-11-19": (18, 90),
    "2025-11-30": (34, 100),
    "2025-12-08": (42, 105),
    "2025-12-17": (26, 85),
    "2025-12-24": (48, 110),
    "2026-01-03": (30, 90),
    "2026-01-12": (52, 105),
    "2026-01-21": (24, 80),
    "2026-02-02": (58, 115),
    "2026-02-14": (36, 95),
    "2026-02-27": (44, 110),
    "2026-03-09": (40, 120),
    "2026-03-20": (30, 125),
    "2026-04-02": (22, 140),
    "2026-04-16": (16, 150),
}
hoar_day = pd.Timestamp("2026-01-10")  # clear, cold night: hoar grows on the surface
layers = []  # each: number, mass, density, grain, age in days, max density
rows = []
formed = 0  # layers formed so far: a layer keeps its number for life
for day in days:
    load = 0.0
    for lay in reversed(layers):  # settle from the top: the overburden speeds compaction
        lay["rho"] += (0.012 + 0.00012 * load) * (lay["rho_max"] - lay["rho"])
        load += lay["mass"]
        lay["age"] += 1
    melt_season = day >= pd.Timestamp("2026-03-28")
    if melt_season and layers:
        melt = min(2.0 + 0.32 * (day - pd.Timestamp("2026-03-28")).days, 26.0) * np.random.uniform(0.6, 1.3)
        while melt > 0 and layers:
            taken = min(melt, layers[-1]["mass"])
            layers[-1]["mass"] -= taken
            melt -= taken
            if layers[-1]["mass"] <= 0.05:
                layers.pop()
    if day == hoar_day and layers:
        formed += 1
        layers.append({"n": formed, "mass": 1.6, "rho": 100.0, "grain": SURFACE_HOAR, "age": 0, "rho_max": 130.0})
    key = day.strftime("%Y-%m-%d")
    if key in storms:
        mass, rho0 = storms[key]
        formed += 1
        layers.append(
            {"n": formed, "mass": float(mass), "rho": float(rho0), "grain": "New snow", "age": 0, "rho_max": 460.0}
        )
    depth_total = sum(lay["mass"] / lay["rho"] for lay in layers)
    wet_front = 0.0
    if melt_season:  # meltwater percolates down from the surface
        wet_front = min(1.0, 0.012 * (day - pd.Timestamp("2026-03-28")).days)
    above = 0.0
    for idx in range(len(layers) - 1, -1, -1):
        lay = layers[idx]
        if lay["grain"] == "New snow" and lay["age"] > 6:
            lay["grain"] = "Rounded grains"
        if idx == 0 and day >= pd.Timestamp("2025-12-05") and lay["grain"] != "Melt forms":
            lay["grain"] = "Depth hoar" if day >= pd.Timestamp("2026-01-05") else "Faceted crystals"
        if idx == 1 and pd.Timestamp("2025-12-12") <= day and lay["grain"] == "Rounded grains":
            lay["grain"] = "Faceted crystals"
        if melt_season and depth_total > 0 and above / depth_total < wet_front and lay["age"] >= 3:
            lay["grain"] = "Melt forms"
            lay["rho_max"] = 540.0
        above += lay["mass"] / lay["rho"]
    base = 0.0
    for lay in layers:
        thickness = lay["mass"] / lay["rho"] * 100
        rows.append((day, lay["n"], base, base + thickness, lay["grain"]))
        base += thickness
df = pd.DataFrame(rows, columns=[DATE, LAYER, BOTTOM, TOP, GRAIN])
df[STATION] = "Brennwald Pass, 1,960 m"

# Plot: reads only df and the constants above
snow = df.dropna(subset=[DATE, LAYER, BOTTOM, TOP]).copy()
snow[DATE] = pd.to_datetime(snow[DATE])
snow = snow.sort_values([LAYER, DATE])
profile_dates = np.sort(snow[DATE].unique())
half_step = pd.Series(profile_dates).diff().median() / 2 if len(profile_dates) > 1 else pd.Timedelta(hours=12)

# Each layer and grain-type run becomes one step polygon: top edge forward, bottom edge back
snow["run"] = (snow[GRAIN] != snow.groupby(LAYER)[GRAIN].shift()).cumsum()
polygons = []
for run_id, run in snow.groupby("run", sort=False):
    left, right = run[DATE] - half_step, run[DATE] + half_step
    forward = np.ravel(np.column_stack([left, right]))
    xs = list(forward) + list(forward[::-1])
    ys = list(np.repeat(run[TOP].to_numpy(), 2)) + list(np.repeat(run[BOTTOM].to_numpy(), 2)[::-1])
    polygons.append(pd.DataFrame({DATE: xs, TOP: ys, GRAIN: run[GRAIN].iloc[0], "run": run_id}))
shapes = pd.concat(polygons, ignore_index=True)
shapes[DATE] = pd.to_datetime(shapes[DATE])

# Thin page-colored lines along each layer's top edge, so single layers can be followed
edges = pd.concat(
    [
        pd.DataFrame(
            {
                DATE: np.ravel(np.column_stack([lay[DATE] - half_step, lay[DATE] + half_step])),
                TOP: np.repeat(lay[TOP].to_numpy(), 2),
                LAYER: number,
            }
        )
        for number, lay in snow.groupby(LAYER)
    ],
    ignore_index=True,
)
edges[DATE] = pd.to_datetime(edges[DATE])

# Snow height: the top of the stack on every date, as one step outline per snowy spell
height = snow.groupby(DATE)[TOP].max().reindex(profile_dates)
spell = np.cumsum(np.r_[True, np.diff(profile_dates) > 2 * half_step])
outline = []
for spell_id in np.unique(spell):
    when = profile_dates[spell == spell_id]
    tops = height.loc[when].to_numpy()
    xs = (
        [when[0] - half_step]
        + list(np.ravel(np.column_stack([when - half_step, when + half_step])))
        + [when[-1] + half_step]
    )
    ys = [0.0] + list(np.repeat(tops, 2)) + [0.0]
    outline.append(pd.DataFrame({DATE: xs, TOP: ys, "spell": spell_id}))
outline = pd.concat(outline, ignore_index=True)
outline[DATE] = pd.to_datetime(outline[DATE])

# Grain types in the classification's order, unknown ones after them with the next free color
present = list(snow[GRAIN].dropna().unique())
grains = [g for g in GRAIN_CODES if g in present] + [g for g in present if g not in GRAIN_CODES]
known = [g for g in grains if g in GRAIN_COLORS]
unknown = [g for g in grains if g not in GRAIN_COLORS]
spare = [c for c in IMPRINT_PALETTE if c not in [GRAIN_COLORS[g] for g in known]]
colors = {**{g: GRAIN_COLORS[g] for g in known}, **{g: spare[i % len(spare)] for i, g in enumerate(unknown)}}
legend_names = [f"{g} ({GRAIN_CODES[g]})" if g in GRAIN_CODES else g for g in grains]

top_cm = snow[TOP].max()
first_day = pd.Timestamp(profile_dates[0]).to_period("M").start_time
last_day = pd.Timestamp(profile_dates[-1]).to_period("M").end_time.normalize()
winter = f"Winter {first_day.year}/{str(last_day.year)[-2:]}"
title = f"{snow[STATION].iloc[0]} · {winter} · area-snowpack-layers · python · plotnine · anyplot.ai"
title_size = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12

plot = (
    ggplot()
    + geom_polygon(shapes, aes(x=DATE, y=TOP, group="run", fill=GRAIN, color=GRAIN), size=0.15)
    + geom_path(edges, aes(x=DATE, y=TOP, group=LAYER), color=PAGE_BG, size=0.15, alpha=0.6)
    + geom_path(outline, aes(x=DATE, y=TOP, group="spell"), color=INK, size=0.7)
)

# Surface hoar label: the band of each buried hoar layer, named by its burial date
hoar = snow[snow[GRAIN] == SURFACE_HOAR]
if not hoar.empty:
    hoar_layer = hoar.groupby(LAYER)[DATE].count().idxmax()
    band = hoar[hoar[LAYER] == hoar_layer].set_index(DATE)
    stack_top = snow.groupby(DATE)[TOP].max()
    buried = band.index[stack_top.loc[band.index].to_numpy() > band[TOP].to_numpy() + 1e-6]
    if len(buried):
        target_day = buried[len(buried) // 3]
        target_y = (band.loc[target_day, BOTTOM] + band.loc[target_day, TOP]) / 2
        label_y = top_cm * 1.13
        label = pd.DataFrame({DATE: [target_day], "y": [label_y], "text": [f"Surface hoar, buried {buried[0]:%-d %b}"]})
        tip = pd.DataFrame({DATE: [target_day], "y": [target_y]})
        plot = (
            plot
            + geom_segment(
                pd.DataFrame({"x": [target_day], "xend": [target_day], "y": [label_y * 0.97], "yend": [target_y]}),
                aes(x="x", xend="xend", y="y", yend="yend"),
                color=INK,
                size=0.35,
            )
            + geom_point(tip, aes(x=DATE, y="y"), color=INK, fill=GRAIN_COLORS[SURFACE_HOAR], size=1.6, stroke=0.4)
            + geom_label(
                label,
                aes(x=DATE, y="y", label="text"),
                size=9,
                color=INK,
                fill=ELEVATED_BG,
                label_size=0.3,
                label_padding=0.3,
            )
        )

plot = (
    plot
    + scale_fill_manual(values=colors, limits=grains, labels=legend_names, name=GRAIN)
    + scale_color_manual(values=colors, limits=grains, guide=None)
    + scale_x_datetime(
        limits=(first_day - pd.Timedelta(days=12), last_day),  # lead-in keeps the first month label off the 0 tick
        breaks=pd.date_range(first_day, last_day, freq="MS"),
        date_labels="%b",
        expand=(0, 0),
    )
    + scale_y_continuous(limits=(0, top_cm * 1.2), expand=(0, 0))
    + guides(fill=guide_legend(ncol=1))
    + labs(title=title, x=DATE, y="Height above ground (cm)")
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        text=element_text(size=7, color=INK),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_grid_major_y=element_line(color=INK, size=0.3, alpha=0.15),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        axis_line=element_line(color=INK_SOFT, size=0.5),
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
        plot_title=element_text(size=title_size, color=INK, weight="medium"),
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_title=element_text(size=9, color=INK),
        legend_position="right",
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
