"""anyplot.ai
line-reaction-coordinate: Reaction Coordinate Energy Diagram
Library: bokeh 3.10.2 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os
import sys
import time
from pathlib import Path


# Prevent this file's directory from shadowing the installed bokeh package
sys.path = [p for p in sys.path if os.path.abspath(p) != os.path.dirname(os.path.abspath(__file__))]

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import Arrow, ColumnDataSource, Label, NormalHead, Span
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette (canonical order)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]  # main energy curve
DH_COLOR = IMPRINT_PALETTE[2]  # enthalpy change arrow
EA_COLOR = IMPRINT_PALETTE[3]  # activation energy arrow

# Column constants
REACTION_COORDINATE = "Reaction Coordinate"  # role: reaction_coordinate
ENERGY = "Potential Energy (kJ/mol)"  # role: energy

# Data: replace this block with your own table, for example df = pd.read_csv("profile.csv")
# Single-step exothermic reaction: reactants 50, transition state 120, products 20 kJ/mol
coordinate = np.linspace(0, 1, 400)
shape = np.exp(-((coordinate - 0.45) ** 2) / (2 * 0.12**2))
sigmoid = 1 / (1 + np.exp(30 * (coordinate - 0.55)))
levels = 50.0 * sigmoid + 20.0 * (1 - sigmoid)
top = np.argmax(levels + 70.0 * shape)
barrier = (70.0 + (120.0 - levels[top] - 70.0 * shape[top]) / shape[top]) * shape  # peak lands on 120 kJ/mol
df = pd.DataFrame({REACTION_COORDINATE: coordinate, ENERGY: levels + barrier})

# Plot
TITLE = "line-reaction-coordinate · python · bokeh · anyplot.ai"
x_min, x_max = df[REACTION_COORDINATE].min(), df[REACTION_COORDINATE].max()
x_span = x_max - x_min
reactant_energy = df[ENERGY].iloc[0]
product_energy = df[ENERGY].iloc[-1]
peak_row = df.loc[df[ENERGY].idxmax()]
peak_x, transition_energy = peak_row[REACTION_COORDINATE], peak_row[ENERGY]
activation_energy = transition_energy - reactant_energy
enthalpy_change = product_energy - reactant_energy

source = ColumnDataSource(df)
p = figure(
    width=3200,
    height=1800,
    title=TITLE,
    x_axis_label=REACTION_COORDINATE,
    y_axis_label=ENERGY,
    x_range=(x_min - 0.08 * x_span, x_max + 0.15 * x_span),
    y_range=(-0.04 * transition_energy, 1.29 * transition_energy),
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=110,
    min_border_right=60,
)

# Area fill under the energy curve, slightly stronger in dark mode for visibility
fill_alpha = 0.08 if THEME == "light" else 0.14
p.varea(x=REACTION_COORDINATE, y1=0, y2=ENERGY, source=source, fill_color=BRAND, fill_alpha=fill_alpha)

# Main energy curve
p.line(REACTION_COORDINATE, ENERGY, source=source, line_width=6, color=BRAND)

# Transition state emphasis
p.scatter([peak_x], [transition_energy], size=34, color=BRAND, alpha=0.18, line_color=None)
p.scatter([peak_x], [transition_energy], size=18, color=BRAND, alpha=0.9, line_color=PAGE_BG, line_width=2)

# Horizontal dashed reference lines at reactant and product levels
p.add_layout(Span(location=reactant_energy, dimension="width", line_color=INK_SOFT, line_width=2, line_dash="dashed"))
p.add_layout(Span(location=product_energy, dimension="width", line_color=INK_SOFT, line_width=2, line_dash="dashed"))

# State labels
state_kwargs = {"text_font_size": "34pt", "text_color": INK, "text_font_style": "bold"}
p.add_layout(Label(x=x_min, y=reactant_energy, text="Reactants", x_offset=-10, y_offset=14, **state_kwargs))
p.add_layout(
    Label(x=x_min + 0.88 * x_span, y=product_energy, text="Products", x_offset=-10, y_offset=14, **state_kwargs)
)
p.add_layout(Label(x=peak_x, y=transition_energy, text="Transition State", x_offset=-120, y_offset=16, **state_kwargs))

# Double-headed arrows: activation energy (Ea) and enthalpy change (ΔH)
head_size = 20
ea_x = x_min + 0.18 * x_span
dh_x = x_min + 0.85 * x_span
arrows = [
    (ea_x, reactant_energy, transition_energy, EA_COLOR, f"Ea = {activation_energy:.0f} kJ/mol"),
    (dh_x, product_energy, reactant_energy, DH_COLOR, f"ΔH = {enthalpy_change:.0f} kJ/mol".replace("-", "−")),
]
for x_arrow, y_low, y_high, color, text in arrows:
    p.add_layout(
        Arrow(
            start=NormalHead(size=head_size, fill_color=color, line_color=color),
            end=NormalHead(size=head_size, fill_color=color, line_color=color),
            x_start=x_arrow,
            y_start=y_low,
            x_end=x_arrow,
            y_end=y_high,
            line_color=color,
            line_width=3,
        )
    )
    p.add_layout(
        Label(
            x=x_arrow,
            y=(y_low + y_high) / 2,
            text=text,
            text_font_size="34pt",
            text_color=color,
            text_font_style="bold",
            text_align="left" if y_high == reactant_energy else "right",
            x_offset=14 if y_high == reactant_energy else -14,
            y_offset=-10,
        )
    )

# Theme-adaptive chrome
p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.text_font_style = "normal"

p.xaxis.axis_label_text_font_size = "42pt"
p.yaxis.axis_label_text_font_size = "42pt"
p.xaxis.axis_label_text_font_style = "normal"
p.yaxis.axis_label_text_font_style = "normal"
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

p.xgrid.grid_line_color = None
p.ygrid.grid_line_color = INK
p.ygrid.grid_line_alpha = 0.15

p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None

# Save HTML (interactive catalog artifact)
output_file(f"plot-{THEME}.html")
save(p)

# Screenshot with headless Chrome (Selenium Manager resolves the driver)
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
# Headless --window-size sets the outer window; pin the viewport exactly via CDP
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
# Paint the page in the theme's page color so the anti-aliased canvas edge shows no white line
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
