"""anyplot.ai
area-snowpack-layers: Snowpack Layer Evolution over a Winter by Grain Type
Library: letsplot 4.11.0 | Python 3.14.11
Quality: pending | Created: 2026-12-25
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_label,
    geom_path,
    geom_rect,
    geom_segment,
    ggplot,
    ggsave,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_manual,
    scale_fill_manual,
    scale_x_datetime,
    scale_y_continuous,
    theme,
)


LetsPlot.setup_html()

# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: grain types in the order of the international classification, with their
# codes and the Imprint colors closest to its convention (appendix A.2)
GRAIN_CODES = {
    "new snow": "PP",
    "rounded grains": "RG",
    "faceted crystals": "FC",
    "depth hoar": "DH",
    "surface hoar": "SH",
    "melt forms": "MF",
}
GRAIN_COLORS = {
    "new snow": "#009E73",  # brand green
    "rounded grains": "#BD8233",  # ochre: the convention's pink would clash with surface hoar
    "faceted crystals": "#2ABCCD",  # cyan for the convention's light blue
    "depth hoar": "#4467A3",  # blue
    "surface hoar": "#C475FD",  # lavender stands out from ochre, green and cyan around it
    "melt forms": "#AE3030",  # matte red names a grain type here, not danger
}
WEAK_LAYER = "surface hoar"

# Columns: set these to your table's column names
DATE = "Date"  # role: date
LAYER = "Layer"  # role: layer
BOTTOM = "Layer bottom (cm)"  # role: layer_bottom_cm
TOP = "Layer top (cm)"  # role: layer_top_cm
GRAIN = "Grain type"  # role: grain_type

# Data: replace this block with your own table, for example df = pd.read_csv("snow_profiles.csv")
# A small snowpack model of an invented coastal ridge station: each snowfall adds a layer of fixed
# mass (kg/m² = mm water); its density rises as it settles, so thickness = mass / density.
days = pd.date_range("2024-11-01", "2025-05-31", freq="D")
snowfalls = {  # date: water equivalent of the snowfall (mm)
    "2024-11-14": 30, "2024-11-26": 24, "2024-12-08": 48, "2024-12-20": 64, "2025-01-02": 40,
    "2025-01-15": 74, "2025-01-27": 55, "2025-02-07": 92, "2025-02-18": 42, "2025-03-01": 70,
    "2025-03-13": 50, "2025-03-26": 58, "2025-04-10": 32, "2025-04-25": 26,
}  # fmt: skip
hoar_forms, cold_spell, melt_onset = pd.Timestamp("2025-01-11"), pd.Timestamp("2025-01-08"), pd.Timestamp("2025-04-01")
layers, rows = [], []  # each layer: number, mass, density, grain, day it formed
formed = 0  # layers formed so far; a melted layer's number is never reused
for day in days:
    snowfall = snowfalls.get(day.strftime("%Y-%m-%d"), 0)
    if snowfall:
        formed += 1
        layers.append({"n": formed, "mass": snowfall, "rho": 95.0, "grain": "new snow", "born": day})
    if day == hoar_forms and layers:  # clear cold night: 1.5 cm of surface hoar grows on the surface
        formed += 1
        layers.append({"n": formed, "mass": 2.4, "rho": 160.0, "grain": WEAK_LAYER, "born": day})
    # Spring melt removes mass from the top, faster as the days lengthen
    melt = 0.0 if snowfall or day < melt_onset else 2.0 + 0.8 * (day - melt_onset).days
    while melt > 0 and layers:
        taken = min(melt, layers[-1]["mass"])
        layers[-1]["mass"] -= taken
        melt -= taken
        if layers[-1]["mass"] < 0.3:
            layers.pop()
    # Settling: the more snow lies above a layer, the faster it densifies; it never gets thicker
    masses = np.array([lay["mass"] for lay in layers])
    overburden = masses.sum() - np.cumsum(masses)
    height = 0.0
    wet_depth = 5.0 * max((day - melt_onset).days, 0)
    total = sum(lay["mass"] / lay["rho"] * 100 for lay in layers)
    for lay, load in zip(layers, overburden, strict=True):
        age = (day - lay["born"]).days
        rho_max = 520.0 if lay["grain"] == "melt forms" else 430.0
        rate = 0.004 if lay["grain"] == WEAK_LAYER else min(0.012 + 0.0004 * load, 0.07)
        lay["rho"] += rate * (rho_max - lay["rho"])
        thickness = lay["mass"] / lay["rho"] * 100
        if lay["grain"] == "new snow" and age >= 6:
            lay["grain"] = "rounded grains"
        if (
            lay["grain"] in ("new snow", "rounded grains")
            and age >= 7
            and day.month in (11, 12)
            and height + thickness < 40
        ):
            lay["grain"] = "faceted crystals"  # thin early snowpack over cold ground
        if lay["grain"] == "faceted crystals" and height == 0 and age > 50:
            lay["grain"] = "depth hoar"
        near_surface = lay is layers[-1] or (layers[-1]["grain"] == WEAK_LAYER and lay is layers[-2:][0])
        if cold_spell <= day and lay["born"] < cold_spell and near_surface and lay["grain"] != WEAK_LAYER:
            lay["grain"] = "faceted crystals"  # the clear spell faceted the old surface
        if wet_depth and age >= 3 and total - (height + thickness) <= wet_depth:
            lay["grain"] = "melt forms"
        rows.append((day, lay["n"], height, height + thickness, lay["grain"]))
        height += thickness
df = pd.DataFrame(rows, columns=[DATE, LAYER, BOTTOM, TOP, GRAIN]).round({BOTTOM: 2, TOP: 2})
df[BOTTOM] = df.groupby(DATE)[TOP].shift(fill_value=0.0)  # each layer starts where the one below ends

# Plot: reads only df and the constants above
df = df.sort_values([DATE, BOTTOM]).reset_index(drop=True)
profile_dates = pd.Series(df[DATE].unique())
step = profile_dates.diff().median() if len(profile_dates) > 1 else pd.Timedelta(days=1)
bands = df.assign(profile_end=df[DATE] + step, Day=df[DATE].dt.strftime("%d %b %Y"))  # Day: full date for the hover

# Snow height outline: the top of the stack, with vertical edges where snow starts and ends
snow_height = df.groupby(DATE)[TOP].max()
outline = []
for run, run_dates in profile_dates.groupby((profile_dates.diff() > step).cumsum()):
    starts = run_dates.reset_index(drop=True)
    edges = pd.concat([starts, starts + step]).sort_index(kind="stable").tolist()  # start and end of each date
    run_heights = np.repeat(snow_height.loc[starts].to_numpy(), 2)
    outline.append(pd.DataFrame({DATE: [edges[0], *edges, edges[-1]], TOP: [0.0, *run_heights, 0.0], "run": run}))
outline = pd.concat(outline, ignore_index=True)

# Grain types: the classification's order first, then any other type in the data's order
present = df[GRAIN].dropna().unique().tolist()
grains = [g for g in GRAIN_CODES if g in present] + [g for g in present if g not in GRAIN_CODES]
fills = {g: GRAIN_COLORS.get(g, IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]) for i, g in enumerate(grains)}
legend_labels = [f"{g[:1].upper()}{g[1:]} ({GRAIN_CODES[g]})" if g in GRAIN_CODES else str(g) for g in grains]

# Axes: month ticks over the whole winter, from the month of the first snow to the month after the melt
winter_start = profile_dates.min().to_period("M").to_timestamp()
winter_end = (profile_dates.max() + step).to_period("M").to_timestamp() + pd.offsets.MonthBegin(1)
month_ticks = list(pd.date_range(winter_start, winter_end, freq="MS"))
y_top = float(np.nanmax(snow_height)) * 1.15

plot = (
    ggplot()
    + geom_rect(
        aes(xmin=DATE, xmax="profile_end", ymin=BOTTOM, ymax=TOP, fill=GRAIN, color=GRAIN),
        data=bands,
        size=0.2,
        tooltips=layer_tooltips()
        .title(f"@{{{GRAIN}}}")
        .line("@|@{Day}")
        .line(f"@|@{{{LAYER}}}")
        .line(f"@|@{{{BOTTOM}}}")
        .line(f"@|@{{{TOP}}}"),
    )
    + geom_path(aes(x=DATE, y=TOP, group="run"), data=outline, color=INK, size=0.9, tooltips="none")
)

# Label the first buried weak layer, with a leader line that ends on the band itself
weak = df[df[GRAIN] == WEAK_LAYER]
if not weak.empty:
    weak_layer = df[df[LAYER] == weak[LAYER].iloc[0]].join(snow_height.rename("surface"), on=DATE)
    buried = weak_layer[weak_layer[TOP] < weak_layer["surface"] - 1e-6]
    if not buried.empty:
        burial = buried[DATE].iloc[0]
        target = buried.iloc[len(buried) // 10]
        # The label sits in the open sky before the burial, the leader runs down to the band
        callout = pd.DataFrame(
            {
                DATE: [winter_start + (burial - winter_start) / 2],
                "label_y": [y_top * 0.86],
                "band_x": [target[DATE] + step / 2],
                "band_y": [(target[BOTTOM] + target[TOP]) / 2],
            }
        )
        plot = (
            plot
            + geom_segment(
                aes(x=DATE, y="label_y", xend="band_x", yend="band_y"),
                data=callout,
                color=INK,
                size=0.6,
                tooltips="none",
            )
            + geom_label(
                aes(x=DATE, y="label_y"),
                data=callout,
                label=f"Surface hoar, buried {burial.day} {burial:%b}",
                size=6,
                color=INK,
                fill=ELEVATED_BG,
                label_size=0.6,
                label_padding=0.45,
            )
        )

title = "Havbrekka Ridge, 1,080 m · winter 2024/25 · area-snowpack-layers · python · letsplot · anyplot.ai"
plot = (
    plot
    + scale_fill_manual(values=fills, breaks=grains, labels=legend_labels, name=GRAIN)
    + scale_color_manual(values=fills, breaks=grains, labels=legend_labels, name=GRAIN)
    + scale_x_datetime(limits=[winter_start, winter_end], breaks=month_ticks, format="%b", expand=[0.025, 0])
    + scale_y_continuous(limits=[0, y_top], expand=[0, 0])
    + labs(title=title, y="Height above ground (cm)")
    + ggsize(800, 450)
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid_major_y=element_line(color=GRID, size=0.3),
        panel_grid_major_x=element_blank(),
        panel_grid_minor=element_blank(),
        axis_title=element_text(color=INK, size=12),
        axis_title_x=element_blank(),
        axis_text=element_text(color=INK_SOFT, size=10),
        axis_line=element_line(color=INK_SOFT),
        axis_ticks=element_blank(),
        plot_title=element_text(color=INK, size=max(11, round(16 * 67 / len(title)))),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_text=element_text(color=INK_SOFT, size=10),
        legend_title=element_text(color=INK, size=11),
        legend_position="right",
    )
)

# Save
ggsave(plot, f"plot-{THEME}.png", scale=4, path=".")
ggsave(plot, f"plot-{THEME}.html", path=".")
