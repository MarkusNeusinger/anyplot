""" anyplot.ai
qrcode-basic: Basic QR Code Generator
Library: bokeh 3.10.2 | Python 3.14.10
Quality: 82/100 | Updated: 2026-12-04
"""

import os
import time
from pathlib import Path

import numpy as np
import qrcode
from bokeh.io import output_file, save
from bokeh.plotting import figure
from selenium import webdriver
from selenium.webdriver.chrome.options import Options


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"

# Imprint palette (the code itself is drawn near-black on the light tile, as scanners need)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
TILE_BG = "#FAF8F1"  # light tile behind the code in both themes, so the code stays scannable
MODULE_COLOR = "#1A1A17"

# Constants
QUIET_ZONE = 4  # modules of blank border the QR standard requires

# Data: replace content and error correction with your own input
content = "https://anyplot.ai"
error_correction = qrcode.constants.ERROR_CORRECT_M
qr = qrcode.QRCode(version=None, error_correction=error_correction, box_size=1, border=0)
qr.add_data(content)
qr.make(fit=True)
matrix = np.array(qr.get_matrix(), dtype=bool)

# Plot
size = matrix.shape[0]
total = size + 2 * QUIET_ZONE
rows, cols = np.nonzero(matrix)
xs = cols + QUIET_ZONE + 0.5
ys = size - rows - 1 + QUIET_ZONE + 0.5

title = "qrcode-basic · python · bokeh · anyplot.ai"
title_fontsize = max(34, round(50 * (67 / len(title) if len(title) > 67 else 1.0)))

# Square canvas: a frame of whole pixels per module keeps every module crisp and square
module_px = 2000 // total
frame = module_px * total
p = figure(
    width=2400,
    height=2400,
    frame_width=frame,
    frame_height=frame,
    title=title,
    x_range=(0, total),
    y_range=(0, total),
    tools="",
    toolbar_location=None,
    min_border_left=(2400 - frame) // 2,
    min_border_right=(2400 - frame) // 2,
    min_border_top=2400 - frame - 150,
    min_border_bottom=150,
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
p.title.standoff = 50

p.rect(x=xs, y=ys, width=1, height=1, fill_color=MODULE_COLOR, line_color=MODULE_COLOR, line_width=0.5)

# Save interactive HTML
output_file(f"plot-{THEME}.html", title="QR Code · anyplot.ai")
save(p)

# Screenshot via headless Chrome at exactly the canvas size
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
driver.execute_cdp_cmd(
    "Emulation.setDeviceMetricsOverride", {"width": W, "height": H, "deviceScaleFactor": 1, "mobile": False}
)
driver.execute_script(
    "document.documentElement.style.background = arguments[0]; document.body.style.background = arguments[0];", PAGE_BG
)
time.sleep(3)
driver.save_screenshot(f"plot-{THEME}.png")
driver.quit()
