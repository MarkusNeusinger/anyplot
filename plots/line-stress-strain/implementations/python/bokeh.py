""" anyplot.ai
line-stress-strain: Engineering Stress-Strain Curve
Library: bokeh 3.10.2 | Python 3.14.11
Quality: 89/100 | Updated: 2026-12-31
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import Arrow, BoxAnnotation, ColumnDataSource, HoverTool, Label, Legend, LegendItem, Span, VeeHead
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — first series always brand green
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
color_main = IMPRINT_PALETTE[0]  # brand green — main stress-strain curve
color_yield = "#DDCC77"  # amber anchor — yield point / offset line (warning/threshold semantics)
color_uts = IMPRINT_PALETTE[1]  # lavender — ultimate tensile strength
color_fracture = IMPRINT_PALETTE[4]  # matte red — fracture point (failure semantics)
color_region = INK_SOFT
# Amber and lavender text fall under 3:1 on the light page, so those labels use soft ink there
label_yield = color_yield if THEME == "dark" else INK_SOFT
label_uts = color_uts if THEME == "dark" else INK_SOFT

# Constants
OFFSET = 0.002  # strain offset of the yield-point construction

# Columns: set these to your table's column names
STRAIN = "Engineering Strain (mm/mm)"  # role: strain
STRESS = "Engineering Stress (MPa)"  # role: stress_mpa

# Data: replace this block with your own table, for example df = pd.read_csv("tensile_test.csv")
# Mild steel tensile test simulation
modulus, yield_stress, plateau_stress, peak_stress, end_stress = 210000, 260, 262, 400, 320  # MPa
strain_plateau, strain_uts, strain_end = 0.015, 0.22, 0.35
strain_y = yield_stress / modulus

strain_elastic = np.linspace(0, strain_y, 60)
strain_flat = np.linspace(strain_y, strain_plateau, 100)[1:]
strain_plastic = np.linspace(strain_plateau, strain_uts, 200)[1:]
strain_necking = np.linspace(strain_uts, strain_end, 80)[1:]
flat = (strain_flat - strain_y) / (strain_plateau - strain_y)
hardening = (strain_plastic - strain_plateau) / (strain_uts - strain_plateau)
necking = (strain_necking - strain_uts) / (strain_end - strain_uts)
df = pd.DataFrame(
    {
        STRAIN: np.concatenate([strain_elastic, strain_flat, strain_plastic, strain_necking]),
        STRESS: np.concatenate(
            [
                modulus * strain_elastic,
                yield_stress + (plateau_stress - yield_stress) * flat,
                plateau_stress + (peak_stress - plateau_stress) * (1 - (1 - hardening) ** 3),
                peak_stress - (peak_stress - end_stress) * necking**2,
            ]
        ),
    }
)

# Plot
strain = df[STRAIN].to_numpy()
stress = df[STRESS].to_numpy()
strain_max = np.nanmax(strain)
stress_max = np.nanmax(stress)

# Young's modulus: least-squares slope through the origin over the low-stress start of the curve
low = stress <= 0.2 * stress_max
youngs_modulus = np.sum(strain[low] * stress[low]) / np.sum(strain[low] ** 2)

# Yield point: where the curve first falls to the line of slope E shifted by OFFSET
gap = stress - youngs_modulus * (strain - OFFSET)
crossings = np.flatnonzero((strain > OFFSET) & (gap <= 0))
# Without a crossing (too few rows), take the sample closest to the offset line
after = crossings[0] if len(crossings) else int(np.nanargmin(np.where(strain > OFFSET, np.abs(gap), np.inf)))
after = max(after, 1)
share = np.clip(gap[after - 1] / (gap[after - 1] - gap[after]), 0, 1) if gap[after - 1] != gap[after] else 0.0
yield_x = strain[after - 1] + share * (strain[after] - strain[after - 1])
yield_y = stress[after - 1] + share * (stress[after] - stress[after - 1])

# Ultimate tensile strength and fracture point
uts_idx = int(np.nanargmax(stress))
uts_x, uts_y = strain[uts_idx], stress[uts_idx]
fracture_x, fracture_y = strain[-1], stress[-1]

# Region of every sample, for the hover tooltip
region = np.where(strain <= yield_x, "Elastic", np.where(strain <= uts_x, "Strain Hardening", "Necking"))

# 0.2% offset line from the strain axis up past the yield point
offset_end = yield_y * 1.12
offset_x = np.array([OFFSET, OFFSET + offset_end / youngs_modulus])
offset_y = np.array([0.0, offset_end])

# Elastic-slope reference: the ideal E * strain line, drawn up to the UTS level so it separates from the curve
elastic_x = np.array([0.0, uts_y / youngs_modulus])
elastic_y = np.array([0.0, uts_y])

title = "line-stress-strain · python · bokeh · anyplot.ai"
p = figure(
    width=3200,
    height=1800,
    title=title,
    x_axis_label=STRAIN,
    y_axis_label=STRESS,
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=50,
)

# Necking zone — lightly shaded background band (underlay, behind the curve)
# so the fracture-bound region reads as the visual focal point of the story
p.add_layout(
    BoxAnnotation(
        left=uts_x, right=fracture_x, fill_color=color_fracture, fill_alpha=0.07, line_color=None, level="underlay"
    )
)

# Subtle horizontal reference lines at yield and UTS
p.add_layout(
    Span(location=yield_y, dimension="width", line_color=color_yield, line_alpha=0.3, line_dash="dotted", line_width=2)
)
p.add_layout(
    Span(location=uts_y, dimension="width", line_color=color_uts, line_alpha=0.3, line_dash="dotted", line_width=2)
)

# Main curve with region data for HoverTool
source = ColumnDataSource(data={STRAIN: strain, STRESS: stress, "region": region})
main_line = p.line(x=STRAIN, y=STRESS, source=source, line_width=6, color=color_main)

# HoverTool — Bokeh-distinctive interactive feature
hover = HoverTool(
    renderers=[main_line],
    tooltips=[("Strain", f"@{{{STRAIN}}}{{0.0000}}"), ("Stress", f"@{{{STRESS}}}{{0.1}} MPa"), ("Region", "@region")],
    mode="vline",
    line_policy="nearest",
)
p.add_tools(hover)

# 0.2% offset line
if THEME == "light":
    # Amber is 1.5:1 on the light page: a wider ink stroke of the same dash sits under it
    p.line(x=offset_x, y=offset_y, line_width=7, line_dash="dashed", color=INK_SOFT)
offset_line = p.line(x=offset_x, y=offset_y, line_width=4, line_dash="dashed", color=color_yield)

# Elastic-slope reference line
elastic_ref_line = p.line(x=elastic_x, y=elastic_y, line_width=3, line_dash="dashed", line_alpha=0.55, color=color_main)

# Key points — sized for 3200x1800 canvas
yield_glyph = p.scatter(
    x=[yield_x],
    y=[yield_y],
    size=26,
    color=color_yield,
    marker="circle",
    line_color=INK_SOFT if THEME == "light" else PAGE_BG,
    line_width=3,
)
uts_glyph = p.scatter(
    x=[uts_x], y=[uts_y], size=26, color=color_uts, marker="triangle", line_color=PAGE_BG, line_width=3
)
fracture_glyph = p.scatter(
    x=[fracture_x], y=[fracture_y], size=26, color=color_fracture, marker="square", line_color=PAGE_BG, line_width=3
)

# Region labels, placed as fractions of the data extent. "Elastic" gets a short leader arrow
# that points at the near-vertical elastic segment
p.add_layout(
    Label(
        x=0.063 * strain_max,
        y=1.02 * stress_max,
        text="Elastic",
        text_font_size="30pt",
        text_color=color_region,
        text_font_style="italic",
    )
)
p.add_layout(
    Arrow(
        end=VeeHead(size=14, fill_color=color_region, line_color=color_region),
        x_start=0.057 * strain_max,
        y_start=1.0 * stress_max,
        x_end=yield_x * 0.5,
        y_end=0.9 * yield_y,
        line_color=color_region,
        line_alpha=0.7,
        line_width=2,
    )
)
p.add_layout(
    Label(
        x=0.286 * strain_max,
        y=0.75 * stress_max,
        text="Strain Hardening",
        text_font_size="30pt",
        text_color=color_region,
        text_font_style="italic",
    )
)
p.add_layout(
    Label(
        x=0.80 * strain_max,
        y=1.02 * stress_max,
        text="Necking",
        text_font_size="30pt",
        text_color=color_region,
        text_font_style="italic",
    )
)

# Key point annotations
p.add_layout(
    Label(
        x=yield_x + 0.03 * strain_max,
        y=yield_y - 0.1 * stress_max,
        text=f"Yield Point ({yield_y:.0f} MPa)",
        text_font_size="30pt",
        text_color=label_yield,
        text_font_style="bold",
    )
)
p.add_layout(
    Label(
        x=uts_x - 0.1 * strain_max,
        y=uts_y + 0.035 * stress_max,
        text=f"UTS ({uts_y:.0f} MPa)",
        text_font_size="30pt",
        text_color=label_uts,
        text_font_style="bold",
    )
)
p.add_layout(
    Label(
        x=fracture_x - 0.08 * strain_max,
        y=fracture_y - 0.09 * stress_max,
        text="Fracture",
        text_font_size="30pt",
        text_color=INK,
        text_font_style="bold",
    )
)

# Young's modulus annotation, stacked below the "Elastic" label
p.add_layout(
    Label(
        x=0.063 * strain_max,
        y=0.85 * stress_max,
        text=f"E = {youngs_modulus / 1000:.0f} GPa",
        text_font_size="30pt",
        text_color=color_main,
        text_font_style="bold",
    )
)

# Legend — elevated box, positioned lower-right away from curve congestion
legend = Legend(
    items=[
        LegendItem(label="Stress-Strain Curve", renderers=[main_line]),
        LegendItem(label="Elastic Slope (E)", renderers=[elastic_ref_line]),
        LegendItem(label="0.2% Offset Line", renderers=[offset_line]),
        LegendItem(label="Yield Point", renderers=[yield_glyph]),
        LegendItem(label="Ultimate Tensile Strength", renderers=[uts_glyph]),
        LegendItem(label="Fracture Point", renderers=[fracture_glyph]),
    ],
    location=(1150, 178),
)
legend.label_text_font_size = "34pt"
legend.label_text_color = INK_SOFT
legend.glyph_height = 60
legend.glyph_width = 60
legend.label_standoff = 16
legend.spacing = 12
legend.padding = 24
legend.margin = 24
legend.background_fill_color = ELEVATED_BG
legend.background_fill_alpha = 0.95
legend.border_line_color = INK_SOFT
legend.border_line_alpha = 0.4
legend.border_line_width = 2
p.add_layout(legend, "center")

# Theme-adaptive chrome
p.title.text_font_size = "50pt"
p.title.text_font_style = "normal"
p.title.text_color = INK
p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.major_label_text_font_size = "34pt"
p.yaxis.major_label_text_font_size = "34pt"
p.xaxis.axis_label_text_color = INK
p.yaxis.axis_label_text_color = INK
p.xaxis.major_label_text_color = INK_SOFT
p.yaxis.major_label_text_color = INK_SOFT
p.xaxis.axis_line_color = INK_SOFT
p.yaxis.axis_line_color = INK_SOFT
p.xaxis.major_tick_line_color = INK_SOFT
p.yaxis.major_tick_line_color = INK_SOFT
p.xaxis.minor_tick_line_color = None
p.yaxis.minor_tick_line_color = None

p.xgrid.grid_line_alpha = 0.15
p.ygrid.grid_line_alpha = 0.15
p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = INK

p.outline_line_color = None
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG

p.y_range.start = -0.025 * stress_max
p.y_range.end = 1.125 * stress_max
p.x_range.start = -0.014 * strain_max
p.x_range.end = 1.086 * strain_max

# Save — write HTML, then screenshot with headless Chrome (export_png's chromedriver
# probe fails on this box; see prompts/library/bokeh.md)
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
