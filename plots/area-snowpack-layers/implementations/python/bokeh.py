""" anyplot.ai
area-snowpack-layers: Snowpack Layer Evolution over a Winter by Grain Type
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-25
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, DatetimeTickFormatter, Label, MonthsTicker, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, used as fallback for grain types without a convention color
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants: grain types in the order of the international classification, with their codes and the
# Imprint colors closest to its convention (surface hoar lavender, rounded grains ochre)
GRAIN_CODES = {
    "New snow": "PP",
    "Rounded grains": "RG",
    "Faceted crystals": "FC",
    "Depth hoar": "DH",
    "Surface hoar": "SH",
    "Melt forms": "MF",
}
GRAIN_COLORS = {
    "New snow": "#009E73",
    "Rounded grains": "#BD8233",
    "Faceted crystals": "#2ABCCD",
    "Depth hoar": "#4467A3",
    "Surface hoar": "#C475FD",
    "Melt forms": "#AE3030",
}
SURFACE_HOAR = "Surface hoar"
STATION = "Valdurn Gallery Site, 1,980 m"

# Columns: set these to your table's column names
DATE = "Date"  # role: date
LAYER = "Layer"  # role: layer
LAYER_BOTTOM = "Layer bottom (cm)"  # role: layer_bottom_cm
LAYER_TOP = "Layer top (cm)"  # role: layer_top_cm
GRAIN = "Grain type"  # role: grain_type

# Data: replace this block with your own table, for example df = pd.read_csv("snow_profiles.csv")
# A small daily snowpack model: each layer keeps its mass (kg/m²) and densifies as it settles;
# thickness = mass / density. Spring melt removes mass from the top.
snowfalls = {  # date -> water equivalent of the snowfall (kg/m² = mm)
    "2025-11-18": 24,
    "2025-11-27": 16,
    "2025-12-08": 30,
    "2025-12-19": 44,
    "2025-12-28": 22,
    "2026-01-12": 40,
    "2026-01-21": 34,
    "2026-02-02": 55,
    "2026-02-14": 30,
    "2026-02-24": 42,
    "2026-03-06": 38,
    "2026-03-17": 26,
    "2026-03-28": 44,
    "2026-04-09": 20,
    "2026-04-23": 14,
}
hoar_spell = pd.Timestamp("2026-01-05")  # clear nights grow surface hoar on the snow surface
melt_start = pd.Timestamp("2026-04-12")
layers = []  # each: number, mass, density, age, grain
records = []
formed = 0  # layers formed so far: a layer keeps its number after the ones above it melt
wet_front_cm = 0.0
for day in pd.date_range("2025-11-01", "2026-05-31", freq="D"):
    if day.strftime("%Y-%m-%d") in snowfalls:
        formed += 1
        layers.append(
            {"n": formed, "mass": snowfalls[day.strftime("%Y-%m-%d")], "rho": 100.0, "age": 0, "grain": "New snow"}
        )
    if day == hoar_spell:
        formed += 1
        layers.append({"n": formed, "mass": 1.6, "rho": 100.0, "age": 0, "grain": "Surface hoar"})
    # melt from the top, heavier as spring advances
    if day >= melt_start:
        melt = 4.0 + 0.75 * (day - melt_start).days
        while melt > 0 and layers:
            taken = min(melt, layers[-1]["mass"])
            layers[-1]["mass"] -= taken
            melt -= taken
            if layers[-1]["mass"] <= 0.05:
                layers.pop()
        wet_front_cm += 5.0
    # settling and grain metamorphism
    heights = np.cumsum([100 * lay["mass"] / lay["rho"] for lay in layers])
    snow_height = heights[-1] if layers else 0.0
    for k, lay in enumerate(layers):
        overburden = sum(upper["mass"] for upper in layers[k + 1 :])
        rho_max = 160.0 if lay["grain"] == "Surface hoar" else 550.0 if lay["grain"] == "Melt forms" else 450.0
        lay["rho"] += (0.02 + 0.0004 * overburden) * (rho_max - lay["rho"])
        lay["age"] += 1
        if lay["grain"] == "New snow" and (lay["age"] > 6 or lay["rho"] > 170):
            lay["grain"] = "Rounded grains"
        if snow_height < 60 and lay["grain"] in ("New snow", "Rounded grains") and lay["age"] > 8:
            lay["grain"] = "Faceted crystals"
        if snow_height < 75 and lay["grain"] == "Faceted crystals" and lay["age"] > 30:
            lay["grain"] = "Depth hoar"
        if day >= melt_start and heights[k] > snow_height - wet_front_cm:
            lay["grain"] = "Melt forms"
    bottom = 0.0
    for lay in layers:
        top = bottom + 100 * lay["mass"] / lay["rho"]
        records.append((day, lay["n"], round(bottom, 2), round(top, 2), lay["grain"]))
        bottom = top
df = pd.DataFrame(records, columns=[DATE, LAYER, LAYER_BOTTOM, LAYER_TOP, GRAIN])

# Plot: reads only df and the constants above
df = df.sort_values([DATE, LAYER_BOTTOM])
profile_dates = pd.Series(df[DATE].dropna().unique()).sort_values()
step = profile_dates.diff().median() if len(profile_dates) > 1 else pd.Timedelta(days=1)
grains = list(df[GRAIN].dropna().unique())
factors = [g for g in GRAIN_CODES if g in grains] + [g for g in grains if g not in GRAIN_CODES]
labels = [f"{g} ({GRAIN_CODES[g]})" if g in GRAIN_CODES else str(g) for g in factors]
# Grain types outside the classification take free Imprint positions, then the muted "other" anchor
unmapped = [g for g in factors if g not in GRAIN_COLORS]
fallback = IMPRINT_PALETTE + [INK_MUTED] * max(0, len(unmapped) - len(IMPRINT_PALETTE))
colors = [GRAIN_COLORS[g] if g in GRAIN_COLORS else fallback[unmapped.index(g)] for g in factors]
stack = df.assign(day_start=df[DATE] - step / 2, day_end=df[DATE] + step / 2)

# Snow height outline: a step line over each profile's top, dropping to 0 where no snow lies
snow_height = df.groupby(DATE)[LAYER_TOP].max().sort_index()
outline_x, outline_y = [], []
for day, height in snow_height.items():
    if outline_x and day - step / 2 > outline_x[-1] + step / 2:
        outline_x += [outline_x[-1], day - step / 2]
        outline_y += [0, 0]
    if not outline_x:
        outline_x.append(day - step / 2)
        outline_y.append(0)
    outline_x += [day - step / 2, day + step / 2]
    outline_y += [height, height]
outline_x.append(outline_x[-1])
outline_y.append(0)

# Axis span: whole months around the snow season, so snow-free days stay on the axis
season_start = profile_dates.iloc[0].to_period("M").start_time
season_end = profile_dates.iloc[-1].to_period("M").end_time.normalize() + pd.Timedelta(days=1)
height_max = np.nanmax(snow_height.to_numpy())
winter = f"Winter {season_start.year}/{season_end.year % 100:02d}"

title = f"{STATION} · {winter} · area-snowpack-layers · python · bokeh · anyplot.ai"
title_size = f"{max(34, round(50 * min(1.0, 67 / len(title))))}pt"

p = figure(
    width=3200,
    height=1800,
    title=title,
    x_axis_type="datetime",
    x_axis_label=DATE,
    y_axis_label="Height above ground (cm)",
    x_range=Range1d(season_start, season_end),
    y_range=Range1d(0, height_max * 1.22),
    toolbar_location=None,
    min_border_bottom=170,
    min_border_left=200,
    min_border_top=120,
    min_border_right=110,
)

# One quad renderer per grain type, so the legend keeps the classification's order
for grain, label, color in zip(factors, labels, colors, strict=True):
    p.quad(
        left="day_start",
        right="day_end",
        bottom=LAYER_BOTTOM,
        top=LAYER_TOP,
        source=ColumnDataSource(stack[stack[GRAIN] == grain]),
        fill_color=color,
        line_color=color,
        line_width=1,
        legend_label=label,
    )
p.line(outline_x, outline_y, line_color=INK, line_width=4)

# Label the first buried surface hoar layer, with a leader line that ends on the band
hoar = df[df[GRAIN] == SURFACE_HOAR]
if not hoar.empty:
    hoar_layer = hoar.sort_values(DATE)[LAYER].iloc[0]
    band = df[df[LAYER] == hoar_layer].set_index(DATE)[[LAYER_BOTTOM, LAYER_TOP]]
    buried = band[band[LAYER_TOP] < snow_height.reindex(band.index) - 0.5]
    if not buried.empty:
        burial_day = buried.index[0]
        target_day = buried.index[min(len(buried) - 1, len(buried) // 4)]
        target_y = buried.loc[target_day].mean()
        label_x = target_day + 4 * step
        label_y = height_max * 1.08
        p.line(
            [label_x, label_x, target_day],
            [label_y, target_y + 0.08 * height_max, target_y],
            line_color=INK,
            line_width=3,
        )
        p.scatter([target_day], [target_y], size=14, color=INK)
        p.add_layout(
            Label(
                x=label_x,
                y=label_y,
                text=f"Surface hoar, buried {burial_day.day} {burial_day:%b}",
                text_font_size="34pt",
                text_color=INK,
                x_offset=-12,
                y_offset=8,
                text_align="left",
                text_baseline="bottom",
                background_fill_color=PAGE_BG,
                background_fill_alpha=0.85,
            )
        )

# Style
p.title.text_font_size = title_size
p.title.text_color = INK
p.title.text_font_style = "normal"
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

p.xaxis.ticker = MonthsTicker(months=list(range(12)))
p.xaxis.formatter = DatetimeTickFormatter(months="%b", days="%d %b")
for axis in (p.xaxis, p.yaxis):
    axis.axis_label_text_font_size = "42pt"
    axis.axis_label_text_color = INK
    axis.axis_label_text_font_style = "normal"
    axis.major_label_text_font_size = "34pt"
    axis.major_label_text_color = INK_SOFT
    axis.axis_line_color = INK_SOFT
    axis.major_tick_line_color = INK_SOFT
    axis.minor_tick_line_color = None
p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.12

p.legend.title = GRAIN
p.legend.location = "top_left"
p.legend.label_text_font_size = "34pt"
p.legend.title_text_font_size = "34pt"
p.legend.glyph_height = 40
p.legend.glyph_width = 40
p.legend.label_standoff = 16
p.legend.spacing = 12
p.legend.padding = 20
p.legend.margin = 30
p.legend.background_fill_color = ELEVATED_BG
p.legend.background_fill_alpha = 0.92
p.legend.border_line_color = INK_SOFT
p.legend.label_text_color = INK_SOFT
p.legend.title_text_color = INK

# Save: interactive HTML, then a headless Chrome screenshot at the exact canvas size
output_file(f"plot-{THEME}.html", title=title)
save(p)

W, H = 3200, 1800
opts = Options()
for arg in (
    "--headless=new",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    f"--window-size={W},{H}",
    "--hide-scrollbars",
):
    opts.add_argument(arg)
driver = webdriver.Chrome(options=opts)
driver.set_window_size(W, H)
driver.get(f"file://{Path(f'plot-{THEME}.html').resolve()}")
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
