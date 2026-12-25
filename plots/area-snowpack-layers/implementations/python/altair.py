""" anyplot.ai
area-snowpack-layers: Snowpack Layer Evolution over a Winter by Grain Type
Library: altair 6.3.0 | Python 3.14.11
Quality: 87/100 | Created: 2026-12-25
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: grain types in the order of the international classification, with its codes,
# and their colors after the convention as far as the Imprint palette allows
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
    "Rounded grains": "#BD8233",  # ochre: the conventional pink would blur with surface hoar
    "Faceted crystals": "#2ABCCD",  # cyan for the convention's light blue
    "Depth hoar": "#4467A3",  # blue
    "Surface hoar": "#954477",  # rose: darker than every neighbour, so the thin band stands out
    "Melt forms": "#AE3030",  # matte red names a grain type here, not danger
}
SURFACE_HOAR = "Surface hoar"
STATION = "Grauwand Dam Snow Station, 2,240 m"

# Columns: set these to your table's column names
DATE = "Date"  # role: date
LAYER = "Layer"  # role: layer
BOTTOM = "Layer bottom (cm)"  # role: layer_bottom_cm
TOP = "Layer top (cm)"  # role: layer_top_cm
GRAIN = "Grain type"  # role: grain_type

# Data: replace this block with your own table, for example df = pd.read_csv("snow_profiles.csv")
# A small snowpack model: each layer keeps its mass per area (kg/m², i.e. mm of water) until it
# melts, its density rises as it settles, and its thickness is mass / density.
np.random.seed(42)
days = pd.date_range("2024-11-01", "2025-05-31", freq="D")
snowfalls = {  # day of the snowfall: (water equivalent in mm, fresh density in kg/m³)
    "2024-11-14": (28, 90),
    "2024-11-22": (35, 100),
    "2024-11-30": (14, 75),
    "2024-12-03": (22, 80),
    "2024-12-15": (45, 95),
    "2024-12-27": (30, 85),
    "2025-01-05": (38, 100),
    "2025-01-12": (52, 90),
    "2025-01-18": (16, 80),
    "2025-01-24": (40, 95),
    "2025-02-02": (60, 105),
    "2025-02-08": (15, 85),
    "2025-02-14": (33, 85),
    "2025-02-25": (48, 100),
    "2025-03-08": (55, 110),
    "2025-03-14": (18, 100),
    "2025-03-19": (36, 115),
    "2025-03-30": (30, 120),
    "2025-04-12": (25, 130),
    "2025-04-26": (38, 140),
}
hoar_night = pd.Timestamp("2025-01-09")  # clear, cold night: surface hoar grows on the snow
melt_start = pd.Timestamp("2025-04-02")
formed = 0  # layers formed so far: a layer keeps its number for life
layers = []  # each: number, mass (kg/m²), density (kg/m³), grain type, formation day
rows = []
for day_index, day in enumerate(days):
    key = day.strftime("%Y-%m-%d")
    if day == hoar_night and layers:
        formed += 1
        layers.append({"n": formed, "mass": 2.6, "rho": 150.0, "grain": "Surface hoar", "born": day})
    melting = day >= melt_start
    if melting and layers:
        melt_mm = 3.0 + 0.32 * (day - melt_start).days + np.random.uniform(-1.5, 1.5)
        while melt_mm > 0 and layers:
            removed = min(melt_mm, layers[-1]["mass"])
            layers[-1]["mass"] -= removed
            melt_mm -= removed
            if layers[-1]["mass"] < 0.3:
                layers.pop()
    # Snow that falls in spring arrives dry and whole, and melts from the next day on
    if key in snowfalls:
        swe, rho0 = snowfalls[key]
        swe *= np.random.uniform(0.9, 1.1)
        formed += 1
        layers.append({"n": formed, "mass": swe, "rho": float(rho0), "grain": "New snow", "born": day})
    # Settling and metamorphism, from the top down so each layer knows the load above it
    load = 0.0
    total_cm = sum(layer["mass"] / layer["rho"] * 100 for layer in layers)
    height = total_cm
    wet_depth = 4.0 * (day - melt_start).days if melting else 0.0
    for layer in reversed(layers):
        thickness = layer["mass"] / layer["rho"] * 100
        top_cm, height = height, height - thickness
        age = (day - layer["born"]).days
        # The meltwater front moves down from the surface; fresh snow of the last days stays dry
        wet = melting and (layer["grain"] == "Melt forms" or (total_cm - top_cm <= wet_depth and age >= 3))
        rho_max = 520.0 if wet else 380.0
        if layer["grain"] == "Surface hoar":
            rho_max = 230.0
        rate = min(0.18, 0.025 + 0.0007 * load)
        if wet:
            rate = min(0.45, rate * 2.5)  # wet snow settles fast
        elif melting:
            rate = 0.0  # dry layers keep their thickness until the meltwater reaches them
        layer["rho"] += (rho_max - layer["rho"]) * rate
        if wet:
            layer["grain"] = "Melt forms"
        elif layer["grain"] == "New snow" and age >= 6:
            layer["grain"] = "Rounded grains"
        if layer["grain"] in ("Rounded grains", "Faceted crystals") and height < 22 and total_cm < 95 and age > 10:
            layer["grain"] = "Faceted crystals" if age < 45 or height > 10 else "Depth hoar"
        load += layer["mass"]
    if layers and day_index % 2 == 0:
        bottom = 0.0
        for layer in layers:
            top = bottom + layer["mass"] / layer["rho"] * 100
            rows.append((day, layer["n"], round(bottom, 2), round(top, 2), layer["grain"]))
            bottom = top
df = pd.DataFrame(rows, columns=[DATE, LAYER, BOTTOM, TOP, GRAIN])

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
GRAIN_LABEL = "Grain"
SEGMENT = "Segment"
GRID_STEP = 20  # height gridlines every 20 cm; the label sits halfway between two of them

# Each layer is one band whose edges run straight from profile to profile. Where its grain type
# changes, the earlier colour runs up to that date and the new colour starts there, so no seam opens.
bands = df.sort_values([LAYER, DATE]).reset_index(drop=True)
same_layer = bands[LAYER].eq(bands[LAYER].shift())
bands[SEGMENT] = (~same_layer | bands[GRAIN].ne(bands[GRAIN].shift())).cumsum()
upcoming = bands.shift(-1)
changes = upcoming[LAYER].eq(bands[LAYER]) & upcoming[GRAIN].ne(bands[GRAIN])
bridge = upcoming[changes].copy()
bridge[GRAIN] = bands.loc[changes, GRAIN]
bridge[SEGMENT] = bands.loc[changes, SEGMENT]
bands = pd.concat([bands, bridge], ignore_index=True).sort_values([SEGMENT, DATE])

# Grain types in the classification's order, then any other type in the data's order
found = list(bands[GRAIN].dropna().unique())
grain_order = [g for g in GRAIN_CODES if g in found] + [g for g in found if g not in GRAIN_CODES]
grain_labels = [f"{g} ({GRAIN_CODES[g]})" if g in GRAIN_CODES else str(g) for g in grain_order]
grain_colors = [GRAIN_COLORS[g] if g in GRAIN_COLORS else IMPRINT_PALETTE[i % 8] for i, g in enumerate(grain_order)]
bands[GRAIN_LABEL] = bands[GRAIN].map(dict(zip(grain_order, grain_labels, strict=True)))

# Snow height outline: between two profiles it follows the highest layer present on both, and on a
# profile date it rises along the edge of a new layer or drops along the edge of a melted one
profiles = {day: group.groupby(LAYER)[TOP].max() for day, group in df.groupby(DATE, sort=True)}
profile_dates = list(profiles)
outline_points = [(profile_dates[0], 0.0)]
for day, next_day in zip(profile_dates[:-1], profile_dates[1:], strict=True):
    shared = profiles[day].index.intersection(profiles[next_day].index)
    if shared.empty:
        outline_points += [(day, 0.0), (next_day, 0.0)]
    else:
        outline_points += [(day, profiles[day][shared.max()]), (next_day, profiles[next_day][shared.max()])]
outline_points.append((profile_dates[-1], 0.0))
outline = pd.DataFrame(outline_points, columns=[DATE, TOP])
outline["order"] = range(len(outline))
top_cm = np.nanmax(df[TOP])

# The buried surface hoar layer: the first one that a later layer covers
hoar = df[df[GRAIN] == SURFACE_HOAR]
annotation = None
if not hoar.empty:
    hoar_layer = hoar[LAYER].min()
    covered = df[(df[LAYER] > hoar_layer) & (df[DATE] >= hoar[hoar[LAYER] == hoar_layer][DATE].min())]
    if not covered.empty:
        buried = covered[DATE].min()
        track = df[(df[LAYER] == hoar_layer) & (df[DATE] >= buried)].sort_values(DATE)
        target = track.iloc[min(len(track) - 1, len(track) // 3)]
        annotation = pd.DataFrame(
            {
                DATE: [target[DATE]],
                "band_mid": [(target[BOTTOM] + target[TOP]) / 2],
                "label_y": [GRID_STEP * np.ceil(top_cm / GRID_STEP) + GRID_STEP / 2],
                "text": [f"Surface hoar, buried {buried.day} {buried.strftime('%b')}"],
            }
        )

x_domain = [
    df[DATE].min().to_period("M").start_time.isoformat(),
    (df[DATE].max().to_period("M").end_time + pd.Timedelta(seconds=1)).isoformat(),
]
x_enc = alt.X(
    DATE.translate(ESCAPE),
    type="temporal",
    title=None,
    scale=alt.Scale(domain=x_domain),
    axis=alt.Axis(format="%b %Y", tickCount="month", labelAngle=0, grid=False),
)
y_scale = alt.Scale(domain=[0, top_cm * 1.18], nice=False)

layer_bands = (
    alt.Chart(bands)
    .mark_area(interpolate="linear", opacity=1, stroke=PAGE_BG, strokeWidth=0.3, strokeOpacity=0.7)
    .encode(
        x=x_enc,
        y=alt.Y(BOTTOM.translate(ESCAPE), type="quantitative", title="Height above ground (cm)", scale=y_scale),
        y2=alt.Y2(TOP.translate(ESCAPE)),
        color=alt.Color(
            GRAIN_LABEL,
            type="nominal",
            title=GRAIN,
            scale=alt.Scale(domain=grain_labels, range=grain_colors),
            legend=alt.Legend(symbolType="square", symbolSize=260, orient="right"),
        ),
        detail=alt.Detail(SEGMENT, type="nominal"),
        tooltip=[
            alt.Tooltip(DATE.translate(ESCAPE), type="temporal", title=DATE, format="%d %b %Y"),
            alt.Tooltip(LAYER.translate(ESCAPE), type="quantitative", title=LAYER),
            alt.Tooltip(GRAIN.translate(ESCAPE), type="nominal", title=GRAIN),
            alt.Tooltip(BOTTOM.translate(ESCAPE), type="quantitative", title=BOTTOM, format=".1f"),
            alt.Tooltip(TOP.translate(ESCAPE), type="quantitative", title=TOP, format=".1f"),
        ],
    )
)

snow_height = (
    alt.Chart(outline)
    .mark_line(color=INK, strokeWidth=1.6, interpolate="linear")
    .encode(
        x=alt.X(DATE.translate(ESCAPE), type="temporal"),
        y=alt.Y(TOP.translate(ESCAPE), type="quantitative", scale=y_scale),
        order=alt.Order("order", type="quantitative"),
    )
)

parts = [layer_bands, snow_height]
if annotation is not None:
    leader = (
        alt.Chart(annotation)
        .mark_rule(color=INK, strokeWidth=1.0)
        .encode(x=alt.X(DATE.translate(ESCAPE), type="temporal"), y="label_y:Q", y2="band_mid:Q")
    )
    leader_end = (
        alt.Chart(annotation)
        .mark_point(shape="circle", size=45, filled=False, color=INK, strokeWidth=1.2)
        .encode(x=alt.X(DATE.translate(ESCAPE), type="temporal"), y=alt.Y("band_mid:Q", scale=y_scale))
    )
    label = (
        alt.Chart(annotation)
        .mark_text(align="left", baseline="middle", dx=5, fontSize=11, fontWeight="bold", color=INK)
        .encode(x=alt.X(DATE.translate(ESCAPE), type="temporal"), y=alt.Y("label_y:Q", scale=y_scale), text="text:N")
    )
    parts += [leader, leader_end, label]

first, last = df[DATE].min(), df[DATE].max()
title = f"{STATION} · Winter {first.year}/{str(last.year)[-2:]} · area-snowpack-layers · python · altair · anyplot.ai"
title_size = max(11, round(16 * 67 / len(title))) if len(title) > 67 else 16

chart = (
    alt.layer(*parts)
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(title, fontSize=title_size, fontWeight=500, anchor="start", offset=12),
    )
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.12,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=12,
        titleFontWeight="normal",
    )
    .configure_axisX(ticks=False, domain=True)
    .configure_axisY(ticks=False, domain=False)
    .configure_title(color=INK)
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=11,
        padding=8,
        cornerRadius=3,
    )
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
