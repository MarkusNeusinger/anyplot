"""anyplot.ai
ternary-density: Ternary Density Plot
Library: bokeh 3.10.1 | Python 3.14.10
Quality: pending | Updated: 2026-11-09
"""

import os
import time
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
from bokeh.io import output_file, save
from bokeh.models import ColorBar, ColumnDataSource, HoverTool, Label, LinearColorMapper
from bokeh.plotting import figure
from scipy.stats import gaussian_kde
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: imprint_seq fields ramp (colored cells fill the plot), stops per theme
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


IMPRINT_SEQ256 = [ramp_color(SEQ_FIELDS, k / 255) for k in range(256)]

# Columns: set these to your table's column names
SAND = "Sand"  # role: component_a
SILT = "Silt"  # role: component_b
CLAY = "Clay"  # role: component_c

# Data: replace this block with your own table, for example df = pd.read_csv("sediments.csv")
np.random.seed(42)
# Sandy sediments (high sand)
sand1 = np.random.beta(5, 2, 200) * 80 + 10
silt1 = np.random.beta(2, 3, 200) * (100 - sand1) * 0.6
# Silty sediments (high silt)
silt2 = np.random.beta(5, 2, 150) * 70 + 20
sand2 = np.random.beta(2, 3, 150) * (100 - silt2) * 0.5
# Clayey sediments (high clay)
clay3 = np.random.beta(5, 2, 150) * 60 + 30
sand3 = np.random.beta(2, 3, 150) * (100 - clay3) * 0.4
df = pd.DataFrame(
    {
        SAND: np.concatenate([sand1, sand2, sand3]),
        SILT: np.concatenate([silt1, silt2, 100 - sand3 - clay3]),
        CLAY: np.concatenate([100 - sand1 - silt1, 100 - sand2 - silt2, clay3]),
    }
)

# Plot: reads only df and the constants above
H_TRI = np.sqrt(3) / 2
comp = df[[SAND, SILT, CLAY]].dropna()
comp = comp.div(comp.sum(axis=1), axis=0)  # closure: each composition sums to 1
x_data = comp[SILT] + comp[CLAY] / 2  # Sand at (0, 0), Silt at (1, 0), Clay at the apex
y_data = comp[CLAY] * H_TRI

# KDE on a grid, masked to the triangle (vectorized barycentric test)
grid_res = 300
xx, yy = np.meshgrid(np.linspace(0, 1, grid_res), np.linspace(0, H_TRI, grid_res))
inside = (yy <= np.sqrt(3) * xx + 1e-9) & (yy <= np.sqrt(3) * (1 - xx) + 1e-9)
kde = gaussian_kde(np.vstack([x_data, y_data]), bw_method="scott")
density = kde(np.vstack([xx.ravel(), yy.ravel()])).reshape(xx.shape)
density = np.where(inside, density / density[inside].max(), np.nan)

# Equal data units per pixel on both axes keep the triangle equilateral and centred in the frame
W, H = 3200, 1800
BORDER_TOP, BORDER_BOTTOM, BORDER_SIDE = 110, 40, 40
FRAME_W, FRAME_H = W - 2 * BORDER_SIDE, H - BORDER_TOP - BORDER_BOTTOM
y_lo, y_hi = -0.12, H_TRI + 0.1
x_half = (y_hi - y_lo) * FRAME_W / FRAME_H / 2

p = figure(
    width=W,
    height=H,
    title="Sediment Composition · ternary-density · python · bokeh · anyplot.ai",
    x_range=(0.5 - x_half, 0.5 + x_half),
    y_range=(y_lo, y_hi),
    tools="",
    toolbar_location=None,
    min_border_top=BORDER_TOP,
    min_border_bottom=BORDER_BOTTOM,
    min_border_left=BORDER_SIDE,
    min_border_right=BORDER_SIDE,
)
p.xaxis.visible = False
p.yaxis.visible = False
p.xgrid.visible = False
p.ygrid.visible = False
p.outline_line_color = None
p.background_fill_color = PAGE_BG
p.border_fill_color = PAGE_BG

color_mapper = LinearColorMapper(palette=IMPRINT_SEQ256, low=0, high=1, nan_color="rgba(0, 0, 0, 0)")
density_img = p.image(image=[density], x=0, y=0, dw=1, dh=H_TRI, color_mapper=color_mapper)

# Hover: the pointer position converts back to the three component shares (closed to 100 %)
HOVER_STEP = 3  # every third grid cell: about 100 x 100 invisible hover cells
hx, hy, hd = xx[::HOVER_STEP, ::HOVER_STEP], yy[::HOVER_STEP, ::HOVER_STEP], density[::HOVER_STEP, ::HOVER_STEP]
keep = np.isfinite(hd)
hover_clay = hy[keep] / H_TRI
hover_silt = hx[keep] - hover_clay / 2
hover_src = ColumnDataSource(
    {
        "x": hx[keep],
        "y": hy[keep],
        SAND: 100 * (1 - hover_silt - hover_clay),
        SILT: 100 * hover_silt,
        CLAY: 100 * hover_clay,
        "density": hd[keep],
    }
)
hover_cells = p.rect(
    "x", "y", width=HOVER_STEP / (grid_res - 1), height=H_TRI * HOVER_STEP / (grid_res - 1), source=hover_src, alpha=0
)
p.add_tools(
    HoverTool(
        renderers=[hover_cells],
        tooltips=[
            (SAND, f"@{SAND}{{0}} %"),
            (SILT, f"@{SILT}{{0}} %"),
            (CLAY, f"@{CLAY}{{0}} %"),
            ("Relative density", "@density{0.00}"),
        ],
    )
)

# Ternary grid at 10 % steps: one line per component level, each kept inside the triangle
levels = np.arange(1, 10) / 10
grid = pd.DataFrame(
    {
        "xs": [[f / 2, 1 - f / 2] for f in levels]  # constant Clay
        + [[f, (1 + f) / 2] for f in levels]  # constant Silt
        + [[1 - f, (1 - f) / 2] for f in levels],  # constant Sand
        "ys": [[f * H_TRI, f * H_TRI] for f in levels]
        + [[0, (1 - f) * H_TRI] for f in levels]
        + [[0, (1 - f) * H_TRI] for f in levels],
    }
)
p.multi_line(xs="xs", ys="ys", source=ColumnDataSource(grid), line_color=INK, line_alpha=0.28, line_width=2)
p.line([0, 1, 0.5, 0], [0, 0, H_TRI, 0], line_width=5, line_color=INK_SOFT)

# Vertex labels
for name, vx, vy, align, base in [
    (SAND, -0.03, -0.03, "right", "top"),
    (SILT, 1.03, -0.03, "left", "top"),
    (CLAY, 0.5, H_TRI + 0.03, "center", "bottom"),
]:
    p.add_layout(
        Label(
            x=vx,
            y=vy,
            text=name,
            text_font_size="44pt",
            text_font_style="bold",
            text_color=INK,
            text_align=align,
            text_baseline=base,
        )
    )

# Edge tick labels: Silt along the base, Clay up the right edge, Sand down the left edge
for f in [0.2, 0.4, 0.6, 0.8]:
    pct = f"{f * 100:.0f}%"
    for tx, ty, align, base in [
        (f, -0.025, "center", "top"),  # Silt share on the base
        (1 - f / 2 + 0.025, f * H_TRI, "left", "middle"),  # Clay share on the right edge
        ((1 - f) / 2 - 0.025, (1 - f) * H_TRI, "right", "middle"),  # Sand share on the left edge
    ]:
        p.add_layout(
            Label(
                x=tx, y=ty, text=pct, text_font_size="34pt", text_color=INK_SOFT, text_align=align, text_baseline=base
            )
        )

color_bar = ColorBar(
    color_mapper=color_mapper,
    width=50,
    height=1100,
    location=(FRAME_W - 560, (FRAME_H - 1100) / 2),
    title="Relative density",
    title_text_font_size="32pt",
    title_text_color=INK,
    title_text_font_style="normal",
    major_label_text_font_size="34pt",
    major_label_text_color=INK_SOFT,
    major_tick_line_color=None,
    bar_line_color=None,
    background_fill_color=PAGE_BG,
    title_standoff=20,
    padding=30,
)
p.add_layout(color_bar)

p.title.text_font_size = "50pt"
p.title.text_color = INK
p.title.text_font_style = "normal"
p.title.align = "center"

# Save
output_file(f"plot-{THEME}.html")
save(p)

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
