"""anyplot.ai
area-snowpack-layers: Snowpack Layer Evolution over a Winter by Grain Type
Library: plotly 7.1.0 | Python 3.14.11
Quality: pending | Created: 2026-12-25
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.12)" if THEME == "light" else "rgba(240,239,232,0.12)"

# Imprint palette: all eight positions
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: grain types in the order of the international classification, with their
# two-letter codes and colors mapped onto the Imprint palette as the convention allows
GRAIN_STYLE = {
    "new snow": ("PP", "#009E73"),
    "rounded grains": ("RG", "#BD8233"),
    "faceted crystals": ("FC", "#2ABCCD"),
    "depth hoar": ("DH", "#4467A3"),
    "surface hoar": ("SH", "#C475FD"),
    "melt forms": ("MF", "#AE3030"),
}
WEAK_LAYER = "surface hoar"
STATION = "Lac Brumaz snow station, 2,350 m"

# Columns: set these to your table's column names
DATE = "Date"  # role: date
LAYER = "Layer"  # role: layer
LAYER_BOTTOM = "Layer bottom (cm)"  # role: layer_bottom_cm
LAYER_TOP = "Layer top (cm)"  # role: layer_top_cm
GRAIN = "Grain type"  # role: grain_type

# Data: replace this block with your own table, for example df = pd.read_csv("snow_profiles.csv")
# A small snowpack model: each snowfall adds a layer with a fixed mass per area (kg/m² = mm water);
# its density rises as it settles, thickness = mass / density, and spring melt removes mass from the top.
days = pd.date_range("2024-11-01", "2025-05-31", freq="D")
snowfalls = {  # date: (water equivalent in mm, new-snow density in kg/m³)
    "2024-11-12": (18, 90),
    "2024-11-21": (24, 100),
    "2024-11-28": (10, 70),
    "2024-12-03": (14, 80),
    "2024-12-15": (26, 95),
    "2024-12-28": (12, 75),
    "2025-01-12": (36, 105),
    "2025-01-24": (20, 85),
    "2025-02-03": (42, 110),
    "2025-02-09": (12, 80),
    "2025-02-15": (18, 80),
    "2025-02-27": (30, 100),
    "2025-03-04": (8, 75),
    "2025-03-09": (26, 95),
    "2025-03-15": (10, 85),
    "2025-03-21": (34, 115),
    "2025-04-04": (20, 120),
    "2025-04-17": (24, 130),
    "2025-05-03": (26, 140),
}
hoar_day, hoar_mass, hoar_density = pd.Timestamp("2025-01-08"), 3.0, 200
melt_start = pd.Timestamp("2025-03-28")
layers, rows = [], []
for i, day in enumerate(days):
    if day.strftime("%Y-%m-%d") in snowfalls:
        swe, rho = snowfalls[day.strftime("%Y-%m-%d")]
        layers.append({"mass": swe, "rho": rho, "born": day, "grain": "new snow"})
    if day == hoar_day:
        layers.append({"mass": hoar_mass, "rho": hoar_density, "born": day, "grain": "surface hoar"})
    # Settlement: densification grows with the load above; density never falls, so no layer thickens
    load = 0.0
    for layer in reversed(layers):
        age = (day - layer["born"]).days
        cap = {"surface hoar": 260, "faceted crystals": 290, "depth hoar": 290, "melt forms": 520}.get(
            layer["grain"], 450
        )
        rate = 0.010 + 0.0003 * load + (0.07 if age < 5 and layer["grain"] == "new snow" else 0)
        layer["rho"] = max(layer["rho"], layer["rho"] + (cap - layer["rho"]) * min(rate, 0.4))
        load += layer["mass"]
    # Spring melt: removes mass from the top and wets the snowpack from the surface down
    if day >= melt_start:
        melt = 1.0 + 0.2 * (day - melt_start).days
        while layers and melt > 0:
            taken = min(melt, layers[-1]["mass"])
            layers[-1]["mass"] -= taken
            melt -= taken
            if layers[-1]["mass"] < 0.3:
                layers.pop()
    wet_depth = 5.0 * max(0, (day - melt_start).days)
    # Grain types: new snow rounds within a week, early layers facet and the base turns to depth hoar
    depth_from_surface = 0.0
    for layer in reversed(layers):
        age = (day - layer["born"]).days
        depth_from_surface += 100 * layer["mass"] / layer["rho"]
        wetted = day >= melt_start and age >= 4 and depth_from_surface - 100 * layer["mass"] / layer["rho"] < wet_depth
        if layer["grain"] == "melt forms":
            pass
        elif wetted:
            layer["grain"] = "melt forms"
        elif layer["grain"] == "surface hoar":
            pass
        elif age >= 6 and layer["born"] < pd.Timestamp("2024-12-10"):
            layer["grain"] = "depth hoar" if age >= 40 and layer is layers[0] else "faceted crystals"
        elif age >= 6:
            layer["grain"] = "rounded grains"
    if i % 2 == 0 and layers:
        bottom = 0.0
        for layer in layers:
            top = bottom + 100 * layer["mass"] / layer["rho"]
            rows.append((day, layer["born"], bottom, top, layer["grain"]))
            bottom = top
df = pd.DataFrame(rows, columns=[DATE, "born", LAYER_BOTTOM, LAYER_TOP, GRAIN])
df[LAYER] = df["born"].rank(method="dense").astype(int)
df = df[[DATE, LAYER, LAYER_BOTTOM, LAYER_TOP, GRAIN]]

# Plot: reads only df and the constants above
profiles = df.dropna(subset=[DATE, LAYER, LAYER_BOTTOM, LAYER_TOP]).copy()
profiles[DATE] = pd.to_datetime(profiles[DATE])
profiles[GRAIN] = profiles[GRAIN].fillna("unknown").astype(str)
profiles = profiles.sort_values([LAYER, DATE])
dates = np.sort(profiles[DATE].unique())
step = pd.Timedelta(np.median(np.diff(dates))) if len(dates) > 1 else pd.Timedelta(days=1)

grains = [g for g in GRAIN_STYLE if g in set(profiles[GRAIN])]
grains += [g for g in profiles[GRAIN].unique() if g not in GRAIN_STYLE]
extra_colors = iter(c for c in IMPRINT_PALETTE if c not in {s[1] for s in GRAIN_STYLE.values()})

# Each run of a layer with one grain type is one step polygon: each profile holds until the next one
polygons = {g: ([], []) for g in grains}
for _, band in profiles.groupby(LAYER, sort=False):
    run_id = (band[GRAIN] != band[GRAIN].shift()).cumsum()
    for _, run in band.groupby(run_id, sort=False):
        starts, ends = run[DATE].tolist(), (run[DATE] + step).tolist()
        xs = [t for pair in zip(starts, ends, strict=True) for t in pair]
        tops = np.repeat(run[LAYER_TOP].to_numpy(), 2)
        bottoms = np.repeat(run[LAYER_BOTTOM].to_numpy(), 2)
        px_, py_ = polygons[run[GRAIN].iloc[0]]
        px_ += xs + xs[::-1] + [xs[0], None]
        py_ += list(tops) + list(bottoms[::-1]) + [tops[0], None]

fig = go.Figure()
for grain in grains:
    code, color = GRAIN_STYLE.get(grain, (None, next(extra_colors, IMPRINT_PALETTE[-1])))
    name = f"{grain[:1].upper()}{grain[1:]} ({code})" if code else grain
    fig.add_trace(
        go.Scatter(
            x=polygons[grain][0],
            y=polygons[grain][1],
            mode="lines",
            fill="toself",
            fillcolor=color,
            line={"width": 0.4, "color": color},
            name=name,
            hoveron="fills",
            hoverinfo="name",
        )
    )

# Snow height: the upper edge of the stack as one step outline, dropping to the ground between snow seasons
surface = profiles.groupby(DATE)[LAYER_TOP].max().sort_index()
outline_x, outline_y, previous_end = [], [], None
for day, height in surface.items():
    if previous_end is None or day > previous_end:
        if previous_end is not None:
            outline_x += [previous_end]
            outline_y += [0]
        outline_x += [day]
        outline_y += [0]
    outline_x += [day, day + step]
    outline_y += [height, height]
    previous_end = day + step
outline_x += [previous_end]
outline_y += [0]
fig.add_trace(
    go.Scatter(
        x=outline_x, y=outline_y, mode="lines", line={"color": INK, "width": 2.5}, name="Snow height", hoverinfo="skip"
    )
)

# Label the buried weak layer: burial is the first profile with a younger layer on top of it
weak = profiles[profiles[GRAIN] == WEAK_LAYER]
top_height = surface.max()
if not weak.empty:
    weak_layer = weak[LAYER].iloc[0]
    weak_band = weak[weak[LAYER] == weak_layer]
    covered = profiles[(profiles[LAYER] > weak_layer) & (profiles[DATE] >= weak_band[DATE].min())]
    buried = covered[DATE].min() if not covered.empty else weak_band[DATE].min()
    # Anchor the leader on a day after burial whose outline has the smallest jumps to its neighbours,
    # so the vertical line crosses the snow-height outline once, on a flat stretch
    heights = surface.reindex(weak_band[DATE]).to_numpy()
    jumps = np.abs(np.diff(heights, prepend=heights[0])) + np.abs(np.diff(heights, append=heights[-1]))
    after_burial = (weak_band[DATE] > buried).to_numpy()
    jumps = np.where(after_burial, jumps, np.inf)
    target = weak_band.iloc[int(np.argmin(jumps)) if after_burial.any() else len(weak_band) // 3]
    target_x = target[DATE] + step / 2
    target_y = (target[LAYER_BOTTOM] + target[LAYER_TOP]) / 2
    fig.add_annotation(
        x=target_x,
        y=target_y,
        ax=target_x,
        ay=top_height * 1.06,
        axref="x",
        ayref="y",
        text=f"<b>Surface hoar</b>, buried {buried:%-d %b}",
        showarrow=True,
        arrowhead=0,
        arrowwidth=1.4,
        arrowcolor=INK,
        font={"size": 12, "color": INK},
        bgcolor=PAGE_BG,
        borderpad=3,
        xanchor="center",
        yanchor="bottom",
    )

# Style
first, last = pd.Timestamp(dates[0]), pd.Timestamp(dates[-1]) + step
x_start = first.to_period("M").to_timestamp()
x_end = last.to_period("M").to_timestamp(how="end").normalize() + pd.Timedelta(days=1)
winter = f"winter {x_start.year}/{x_end.year % 100:02d}" if x_end.year > x_start.year else f"{x_start.year}"
title = f"{STATION}, {winter} · area-snowpack-layers · python · plotly · anyplot.ai"
title_size = max(11, round(16 * 67 / len(title))) if len(title) > 67 else 16

fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    margin={"l": 70, "r": 170, "t": 50, "b": 50},
    title={"text": title, "font": {"size": title_size, "color": INK}, "x": 0.5, "xanchor": "center"},
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK, "family": "Inter, Helvetica, Arial, sans-serif"},
    xaxis={
        "range": [x_start, x_end],
        "dtick": "M1",
        "tickformat": "%b %Y",
        "ticklabelmode": "period",
        "tickfont": {"size": 10, "color": INK_SOFT},
        "title": {"text": DATE, "font": {"size": 12, "color": INK}},
        "showgrid": False,
        "showline": True,
        "linecolor": INK_SOFT,
        "ticks": "outside",
        "ticklen": 6,
        "tickwidth": 1.5,
        "tickcolor": INK_SOFT,
    },
    yaxis={
        "range": [0, top_height * 1.18],
        "tickfont": {"size": 10, "color": INK_SOFT},
        "title": {"text": "Height above ground (cm)", "font": {"size": 12, "color": INK}},
        "gridcolor": GRID,
        "showline": True,
        "linecolor": INK_SOFT,
        "zeroline": False,
        "ticks": "",
    },
    legend={
        "title": {"text": GRAIN, "font": {"size": 11, "color": INK}},
        "font": {"size": 10, "color": INK_SOFT},
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "x": 1.02,
        "xanchor": "left",
        "y": 1,
        "yanchor": "top",
    },
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
