"""anyplot.ai
line-supply-demand: Supply and Demand Diagram with Market Equilibrium and Surplus Areas
Library: bokeh 3.10.2 | Python 3.14.11
Quality: pending | Created: 2026-12-24
"""

import os
import re
import time
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, HoverTool, Label, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: demand takes position 1, supply position 2
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
SURPLUS_UNIT = "thousand dollars per month"  # quantity unit × price unit
SURPLUS_ALPHA = 0.28


def unit_of(name):
    """The unit in the last parentheses of a column name, or an empty string."""
    found = re.findall(r"\(([^()]*)\)", name)
    return found[-1] if found else ""


def crossing(q, a, b):
    """First (quantity, price) where curve a falls through curve b, interpolated linearly."""
    gap = a - b
    hits = np.flatnonzero((gap[:-1] > 0) & (gap[1:] <= 0))
    if len(hits) == 0:
        return None
    i = hits[0]
    t = gap[i] / (gap[i] - gap[i + 1])
    return q[i] + t * (q[i + 1] - q[i]), a[i] + t * (a[i + 1] - a[i])


# Columns: set these to your table's column names
CURVE = "Curve"  # role: curve
QUANTITY = "Quantity (thousand records per month)"  # role: quantity
PRICE = "Price (dollars per record)"  # role: price

# Data: replace this block with your own table, for example df = pd.read_csv("market.csv")
# An independent pressing plant's market for new vinyl LPs; a lacquer-supply backlog raises costs
q = np.linspace(0, 70, 141)
df = pd.concat(
    [
        pd.DataFrame({CURVE: "Demand", QUANTITY: q, PRICE: 48 - 0.6 * q}),
        pd.DataFrame({CURVE: "Supply", QUANTITY: q, PRICE: 8 + 0.4 * q}),
        pd.DataFrame({CURVE: "Supply after lacquer backlog", QUANTITY: q, PRICE: 16 + 0.4 * q}),
    ],
    ignore_index=True,
)

# Plot: reads only df and the constants above
table = df.pivot_table(index=QUANTITY, columns=CURVE, values=PRICE, sort=False).sort_index()
quantities = table.index.to_numpy(dtype=float)
# A curve is demand when its price falls from its first to its last row, supply when it rises;
# the first of each kind is the original, any later one a shifted curve in its original's color
ends = df.dropna(subset=[CURVE, QUANTITY, PRICE]).sort_values(QUANTITY, kind="stable").groupby(CURVE, sort=False)[PRICE]
slopes = (ends.last() - ends.first()).to_dict()
curves = list(slopes)
falling = [c for c in curves if slopes[c] < 0]
rising = [c for c in curves if slopes[c] >= 0]
demand = falling[0] if falling else None
supply = rising[0] if rising else None
role_color = {c: IMPRINT_PALETTE[0] if c in falling else IMPRINT_PALETTE[1] for c in curves}
shifted = [c for c in curves if c not in (demand, supply)]

price_unit = unit_of(PRICE)
quantity_unit = unit_of(QUANTITY)
equilibrium = None
if demand is not None and supply is not None:
    dem = table[demand].to_numpy(dtype=float)
    sup = table[supply].to_numpy(dtype=float)
    both = np.isfinite(dem) & np.isfinite(sup)
    equilibrium = crossing(quantities[both], dem[both], sup[both])

q_max = np.nanmax(quantities)
p_max = np.nanmax(table.to_numpy(dtype=float))

title = "Vinyl LP Market · line-supply-demand · python · bokeh · anyplot.ai"
title_size = f"{max(34, round(50 * min(1.0, 67 / len(title))))}pt"

p = figure(
    width=3200,
    height=1800,
    title=title,
    x_axis_label=QUANTITY,
    y_axis_label=PRICE,
    x_range=Range1d(0, q_max * 1.32),
    y_range=Range1d(0, p_max * 1.08),
    toolbar_location=None,
    min_border_bottom=160,
    min_border_left=180,
    min_border_top=150,
    min_border_right=60,
)

# Curves, each named at its right end
curve_renderers = []
for c in curves:
    rows = df[df[CURVE] == c].dropna(subset=[QUANTITY, PRICE]).sort_values(QUANTITY)
    dashed = c in shifted
    line = p.line(
        x=QUANTITY,
        y=PRICE,
        source=ColumnDataSource(rows),
        line_color=role_color[c],
        line_width=7 if not dashed else 6,
        line_dash=[28, 16] if dashed else "solid",
        line_alpha=0.75 if dashed else 1.0,
        name=str(c),
    )
    curve_renderers.append(line)
    end = rows.iloc[-1]
    p.add_layout(
        Label(
            x=end[QUANTITY],
            y=end[PRICE],
            text=str(c),
            x_offset=24,
            text_baseline="middle",
            text_font_size="32pt",
            text_font_style="bold",
            text_color=role_color[c],
        )
    )

if equilibrium is not None:
    q_eq, p_eq = equilibrium

    # Surplus areas: from the price axis to the equilibrium quantity, meeting along the price guide
    inside = both & (quantities < q_eq)
    q_area = np.append(quantities[inside], q_eq)
    dem_area = np.append(dem[inside], p_eq)
    sup_area = np.append(sup[inside], p_eq)
    guide = np.full_like(q_area, p_eq)
    p.varea(x=q_area, y1=guide, y2=dem_area, fill_color=role_color[demand], fill_alpha=SURPLUS_ALPHA, level="underlay")
    p.varea(x=q_area, y1=sup_area, y2=guide, fill_color=role_color[supply], fill_alpha=SURPLUS_ALPHA, level="underlay")

    # Area names and sizes (trapezoidal rule over the drawn curves); consumer surplus at its
    # triangle's centroid, producer surplus below the supply curve with a leader into its area,
    # so no shifted supply curve runs through the label
    consumer = np.trapezoid(dem_area - p_eq, q_area)
    producer = np.trapezoid(p_eq - sup_area, q_area)
    q_mid = q_eq / 2
    anchor_y = (np.interp(q_mid, q_area, sup_area) + p_eq) / 2
    below_y = 0.75 * np.interp(q_mid / 2, q_area, sup_area)
    p.line(x=[q_mid, q_mid], y=[below_y, anchor_y], line_color=INK_SOFT, line_width=3)
    p.scatter(x=[q_mid], y=[anchor_y], size=12, fill_color=INK_SOFT, line_color=None)
    for name, value, x, y, baseline in (
        ("Consumer surplus", consumer, q_eq / 3, (dem_area[0] + 2 * p_eq) / 3, "middle"),
        ("Producer surplus", producer, q_mid, below_y, "top"),
    ):
        p.add_layout(
            Label(
                x=x,
                y=y,
                text=f"{name}\n{value:,.3g} {SURPLUS_UNIT}",
                text_align="center",
                text_baseline=baseline,
                text_font_size="28pt",
                text_font_style="bold",
                text_color=INK,
                text_line_height=1.25,
                background_fill_color=PAGE_BG,
                background_fill_alpha=0.6,
                padding=10,
            )
        )

    # Equilibrium guides down to the quantity axis and left to the price axis
    p.line(x=[q_eq, q_eq], y=[0, p_eq], line_color=INK, line_width=3.5, line_dash=[14, 10])
    p.line(x=[0, q_eq], y=[p_eq, p_eq], line_color=INK, line_width=3.5, line_dash=[14, 10])
    p.scatter(x=[q_eq], y=[p_eq], size=34, fill_color=INK, line_color=PAGE_BG, line_width=4)
    p.add_layout(
        Label(
            x=q_eq,
            y=0,
            text=f"Equilibrium\n{p_eq:.3g} {price_unit}\n{q_eq:.3g} {quantity_unit}",
            x_offset=30,
            y_offset=36,
            text_baseline="bottom",
            text_font_size="28pt",
            text_color=INK,
            text_line_height=1.25,
        )
    )

    # Shifted curves: their own equilibrium with the other original curve, no shading
    for c in shifted:
        other = table[supply if c in falling else demand].to_numpy(dtype=float)
        own = table[c].to_numpy(dtype=float)
        ok = np.isfinite(own) & np.isfinite(other)
        a, b = (other, own) if c in rising else (own, other)
        point = crossing(quantities[ok], a[ok], b[ok])
        if point is None:
            continue
        q_new, p_new = point
        label_x, label_y = q_new + 0.03 * q_max, p_new + 0.17 * p_max
        # The leader runs to the ring's center and the ring's page-colored fill, drawn after it, hides that part
        p.line(x=[q_new, label_x], y=[p_new, label_y], line_color=role_color[c], line_width=3)
        p.scatter(
            x=[q_new], y=[p_new], size=30, fill_color=PAGE_BG, fill_alpha=1.0, line_color=role_color[c], line_width=6
        )
        p.add_layout(
            Label(
                x=label_x,
                y=label_y,
                text=f"After the shift\n{p_new:.3g} {price_unit}\n{q_new:.3g} {quantity_unit}",
                x_offset=8,
                y_offset=8,
                text_baseline="bottom",
                text_font_size="26pt",
                text_color=INK_SOFT,
                text_line_height=1.25,
            )
        )

p.add_tools(
    HoverTool(
        tooltips=[(CURVE, "$name"), (QUANTITY, "$x{0.0}"), (PRICE, "$y{0.00}")], renderers=curve_renderers, mode="mouse"
    )
)

# Style
p.title.text_font_size = title_size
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
p.xaxis.axis_line_width = 2
p.yaxis.axis_line_width = 2
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None
p.xgrid.grid_line_color = INK
p.ygrid.grid_line_color = INK
p.xgrid.grid_line_alpha = 0.15
p.ygrid.grid_line_alpha = 0.15

# Save
output_file(f"plot-{THEME}.html")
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
