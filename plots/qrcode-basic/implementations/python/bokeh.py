"""anyplot.ai
qrcode-basic: Basic QR Code Generator
Library: bokeh 3.9.1 | Python 3.13.14
Quality: pending | Updated: 2026-06-24
"""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
import qrcode
from bokeh.io import output_file, save
from bokeh.models import ColumnDataSource, Range1d
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"

# Imprint palette neutrals for the code itself: black modules on a white tile in both
# themes, because a scanner needs dark modules on a light ground
TILE_BG = "#FAF8F1"
MODULE_COLOR = "#1A1A17"

# Constants
CONTENT = "https://anyplot.ai"  # role: content
ERROR_CORRECTION = "M"  # role: error_correction
QUIET_ZONE = 4  # modules of blank border on every side, as the QR standard asks
MODULE_X = "Module x"
MODULE_Y = "Module y"

# Data — a real, scannable QR code encoding the content at error correction level M (15%)
qr = qrcode.QRCode(
    version=None, error_correction=getattr(qrcode.constants, f"ERROR_CORRECT_{ERROR_CORRECTION}"), box_size=1, border=0
)
qr.add_data(CONTENT)
qr.make(fit=True)
matrix = np.array(qr.get_matrix(), dtype=bool)
rows, cols = np.nonzero(matrix)
df = pd.DataFrame({MODULE_X: cols + 0.5, MODULE_Y: rows + 0.5})
modules = matrix.shape[0]

# Plot — 2400×2400 square canvas; the frame is a whole number of pixels per module so
# every module has sharp, equal edges
total = modules + 2 * QUIET_ZONE
module_px = 2100 // total
frame = module_px * total
margin = (2400 - frame) // 2

title = "qrcode-basic · python · bokeh · anyplot.ai"
title_fontsize = max(34, round(50 * (67 / len(title) if len(title) > 67 else 1.0)))

p = figure(
    width=2400,
    height=2400,
    title=title,
    x_range=Range1d(-QUIET_ZONE, modules + QUIET_ZONE),
    y_range=Range1d(modules + QUIET_ZONE, -QUIET_ZONE),
    tools="",
    toolbar_location=None,
    min_border_left=margin,
    min_border_right=margin,
    min_border_top=margin + 50,  # room for the title above the tile
    min_border_bottom=margin - 50,
    frame_width=frame,
    frame_height=frame,
)
p.background_fill_color = TILE_BG
p.border_fill_color = PAGE_BG
p.outline_line_color = None
p.xaxis.visible = False
p.yaxis.visible = False
p.xgrid.visible = False
p.ygrid.visible = False

p.title.text_font_size = f"{title_fontsize}pt"
p.title.align = "center"
p.title.text_color = INK
p.title.text_font_style = "normal"

p.rect(
    x=MODULE_X,
    y=MODULE_Y,
    width=1,
    height=1,
    source=ColumnDataSource(df),
    fill_color=MODULE_COLOR,
    line_color=MODULE_COLOR,
    line_width=1,
)

# Save
output_file(f"plot-{THEME}.html", title="QR Code · anyplot.ai")
save(p)

W, H = 2400, 2400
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
# Pin the viewport exactly: the headless window reserves a phantom title-bar height
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
