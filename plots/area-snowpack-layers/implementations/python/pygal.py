"""anyplot.ai
area-snowpack-layers: Snowpack Layer Evolution over a Winter by Grain Type
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Created: 2026-12-25
"""

import os
from datetime import datetime

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
STATION = "Tonhorn station, 2,240 m"
# Grain-type colors after the international convention, as close as Imprint allows
GRAIN_COLORS = {
    "New snow (PP)": IMPRINT_PALETTE[0],
    "Rounded grains (RG)": IMPRINT_PALETTE[3],
    "Faceted crystals (FC)": IMPRINT_PALETTE[5],
    "Depth hoar (DH)": IMPRINT_PALETTE[2],
    "Surface hoar (SH)": IMPRINT_PALETTE[1],
    "Melt forms (MF)": IMPRINT_PALETTE[4],
}
SURFACE_HOAR = "Surface hoar (SH)"

# Columns: set these to your table's column names
DATE = "Date"  # role: date
LAYER = "Layer"  # role: layer
LAYER_BOTTOM = "Layer bottom (cm)"  # role: layer_bottom_cm
LAYER_TOP = "Layer top (cm)"  # role: layer_top_cm
GRAIN_TYPE = "Grain type"  # role: grain_type

# Data: replace this block with your own table, for example df = pd.read_csv("snow_profiles.csv")
# A small snowpack model: each layer keeps its mass (kg/m², = mm of water) while its
# density rises as it settles; thickness = mass / density, stacked from the ground.
snowfalls = {  # date: (water equivalent in mm, density of the fresh snow in kg/m³)
    "2024-11-12": (18, 90),
    "2024-11-20": (25, 100),
    "2024-11-29": (14, 85),
    "2024-12-08": (30, 95),
    "2024-12-17": (22, 90),
    "2024-12-26": (35, 100),
    "2025-01-03": (20, 85),
    "2025-01-12": (28, 95),
    "2025-01-24": (32, 100),
    "2025-02-04": (40, 105),
    "2025-02-15": (25, 95),
    "2025-02-27": (30, 100),
    "2025-03-09": (35, 110),
    "2025-03-21": (20, 120),
    "2025-04-05": (15, 130),
}
hoar_day, hoar_mass, hoar_density = pd.Timestamp("2025-01-09"), 2.7, 180  # 1.5 cm of surface hoar
melt_start = pd.Timestamp("2025-03-25")
early_season_end = pd.Timestamp("2024-12-01")

layers = []  # each: number, formed, mass, density, kind ("snow" or "hoar"), wet flag
rows = []
formed_count = 0
for day in pd.date_range("2024-11-01", "2025-05-31", freq="D"):
    key = day.strftime("%Y-%m-%d")
    new_layers = []
    if key in snowfalls:
        new_layers.append((*snowfalls[key], "snow"))
    if day == hoar_day:
        new_layers.append((hoar_mass, hoar_density, "hoar"))
    for mass, rho_new, kind in new_layers:
        formed_count += 1
        layers.append(
            {
                "number": formed_count,
                "formed": day,
                "mass": float(mass),
                "rho": float(rho_new),
                "kind": kind,
                "wet": False,
            }
        )

    spring_days = (day - melt_start).days
    if spring_days >= 0:
        melt = min(1.5 + 0.35 * spring_days, 24.0)  # mm of water lost from the top today
        if layers and layers[-1]["kind"] == "snow" and (day - layers[-1]["formed"]).days < 4:
            melt *= 0.25  # fresh snow reflects most of the sun, so it lasts a few days
        while melt > 0 and layers:
            take = min(melt, layers[-1]["mass"])
            layers[-1]["mass"] -= take
            melt -= take
            if layers[-1]["mass"] <= 0.05:
                layers.pop()

    overburden = 0.0
    for layer in reversed(layers):
        rho_eq = 450.0 if spring_days >= 0 else (260.0 if layer["kind"] == "hoar" else 330.0)
        rate = (0.008 if layer["kind"] == "hoar" else 0.035) + 0.0004 * overburden
        if spring_days >= 0 and not layer["wet"]:
            rate = 0.0  # dry layers stay level until the meltwater reaches them
        layer["rho"] += max(rho_eq - layer["rho"], 0.0) * min(rate, 0.2)
        overburden += layer["mass"]

    bottom = 0.0
    wet_depth = 3.0 * spring_days if spring_days >= 0 else -1.0  # wetting front below the surface (cm)
    surface = sum(100 * layer["mass"] / layer["rho"] for layer in layers)
    for layer in layers:
        thickness = 100 * layer["mass"] / layer["rho"]
        top = bottom + thickness
        age = (day - layer["formed"]).days
        if age >= 4 and surface - top <= wet_depth:
            layer["wet"] = True
        if layer["wet"]:
            grain = "Melt forms (MF)"
        elif layer["kind"] == "hoar":
            grain = "Surface hoar (SH)"
        elif layer["formed"] < early_season_end and age >= 40:
            grain = "Depth hoar (DH)"
        elif layer["formed"] < early_season_end and age >= 12:
            grain = "Faceted crystals (FC)"
        elif age < 6:
            grain = "New snow (PP)"
        else:
            grain = "Rounded grains (RG)"
        rows.append((day, layer["number"], round(bottom, 2), round(top, 2), grain))
        bottom = top

df = pd.DataFrame(rows, columns=[DATE, LAYER, LAYER_BOTTOM, LAYER_TOP, GRAIN_TYPE])

# Plot: reads only df and the constants above
dates = pd.to_datetime(df[DATE])
snow_dates = np.sort(dates.unique())
date_index = pd.Series(np.arange(len(snow_dates)), index=snow_dates)
profiles = df.copy()
profiles[DATE] = dates
profiles = profiles.sort_values([LAYER, DATE])
profiles["step"] = date_index.loc[profiles[DATE]].to_numpy()

# Layers are painted from the highest down: each fills from the ground to its top,
# so the layer below covers everything under its own top edge and only its band shows.
series = []
for _, layer in sorted(profiles.groupby(LAYER), key=lambda item: -item[0]):
    run_id = (layer[GRAIN_TYPE] != layer[GRAIN_TYPE].shift()).cumsum()
    runs = [run for _, run in layer.groupby(run_id, sort=False)]
    for i, run in enumerate(runs):
        points = list(zip(run[DATE].dt.date, run[LAYER_TOP], strict=True))
        if i + 1 < len(runs):  # carry the band to the date the grain type changes, so no seam opens
            points.append((runs[i + 1][DATE].iloc[0].date(), runs[i + 1][LAYER_TOP].iloc[0]))
        series.append((run[GRAIN_TYPE].iloc[0], points))

# Snow height outline: rises vertically where a layer starts and drops where one ends
by_date = profiles.groupby(DATE)
height = by_date[LAYER_TOP].max()
outline = []
for day, group in by_date:
    step = date_index[day]
    prev_layers = set(profiles.loc[profiles["step"] == step - 1, LAYER])
    next_layers = set(profiles.loc[profiles["step"] == step + 1, LAYER])
    left = group.loc[group[LAYER].isin(prev_layers), LAYER_TOP].max() if prev_layers else 0.0
    right = group.loc[group[LAYER].isin(next_layers), LAYER_TOP].max() if next_layers else 0.0
    for value in (left, height[day], right):
        value = 0.0 if pd.isna(value) else value
        if not outline or outline[-1] != (day.date(), value):
            outline.append((day.date(), value))

# Surface hoar label: the band four weeks after its burial, with a leader line from above
hoar = profiles[profiles[GRAIN_TYPE] == SURFACE_HOAR]
leader = []
label = ""
if not hoar.empty:
    hoar_layer = hoar[LAYER].iloc[0]
    buried_on = profiles.loc[profiles[LAYER] > hoar_layer, DATE].min()
    target = hoar[hoar[DATE] >= buried_on + pd.Timedelta(days=28)]
    target = target.iloc[0] if not target.empty else hoar.iloc[-1]
    band_mid = (target[LAYER_BOTTOM] + target[LAYER_TOP]) / 2
    label = f"Surface hoar, buried {buried_on.day} {buried_on:%b}"
    label_day = (target[DATE] + pd.Timedelta(days=4)).date()
    leader = [{"value": (target[DATE].date(), band_mid)}, {"value": (label_day, height.max() * 1.12), "label": label}]

month_span = pd.date_range(
    pd.Timestamp(snow_dates[0]).to_period("M").start_time,
    pd.Timestamp(snow_dates[-1]) + pd.offsets.MonthBegin(),
    freq="MS",
)
months = [m.date() for m in month_span]
winter = f"Winter {months[0].year}/{str(months[-1].year)[2:]}"

title = f"{STATION} · {winter} · area-snowpack-layers · python · pygal · anyplot.ai"
title_size = max(44, round(66 * min(1.0, 67 / len(title))))

colors = [GRAIN_COLORS.get(grain, INK_MUTED) for grain, _ in series] + [INK, INK_SOFT]
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=colors,
    opacity="1",
    opacity_hover="1",
    stroke_opacity="1",
    stroke_opacity_hover="1",
    title_font_size=title_size,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=40,
    value_font_size=40,
    value_label_font_size=40,
    tooltip_font_size=32,
)

chart = pygal.DateLine(
    width=3200,
    height=1800,
    style=custom_style,
    title=title,
    x_title=DATE,
    y_title="Height above ground (cm)",
    range=(0, height.max() * 1.25),
    xrange=(months[0], months[-1]),
    x_labels=months,
    x_value_formatter=lambda d: d.strftime("%b %Y"),
    show_x_guides=False,
    show_y_guides=True,
    show_dots=False,
    print_labels=True,
    legend_box_size=36,
    truncate_legend=-1,
    margin=50,
    margin_right=130,
    spacing=40,
    css=[
        "file://style.css",
        "file://graph.css",
        "inline:.axis.x text { transform: translate(0, 26px); }",
        "inline:.axis.y text { transform: translate(-14px, 0); }",
        # pygal's .reactive rule sets every path to the style's stroke width; widen the two lines
        f"inline:.series.serie-{len(series)} .line {{ stroke-width: 10px !important; }}",
        f"inline:.series.serie-{len(series) + 1} .line {{ stroke-width: 4px !important; }}",
        f"inline:.series.serie-{len(series) + 1} text {{ fill: {INK} !important; }}",
        # On the web page the legend is a plain key and only the snow height answers the pointer
        "inline:.legends { pointer-events: none; }",
        "inline:.series { pointer-events: none; }",
        f"inline:.series.serie-{len(series)} {{ pointer-events: auto; }}",
    ],
)

shown = set()
for grain, points in series:
    title_for_legend = None if grain in shown else grain
    shown.add(grain)
    chart.add(title_for_legend, points, fill=True)
chart.add(
    "Snow height",
    outline,
    show_dots=True,
    dots_size=5,
    formatter=lambda p: f"{datetime.fromtimestamp(p[0]):%d %b %Y}: {p[1]:.0f} cm",
)
chart.add(None, leader, show_dots=True, dots_size=8)

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
