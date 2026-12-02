""" anyplot.ai
qrcode-basic: Basic QR Code Generator
Library: altair 6.3.0 | Python 3.14.10
Quality: 82/100 | Updated: 2026-12-02
"""

import os

import altair as alt
import numpy as np
import pandas as pd
import qrcode
from PIL import Image


# Theme tokens (Imprint palette)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"

# Imprint palette: all eight positions in canonical order (the code itself is black on white)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# QR code colors: the same black modules on a white tile in both themes, so a reader can scan either render
MODULE_COLOR = "#1A1A17"
TILE_COLOR = "#FFFDF6"

# Constants
QUIET_ZONE = 4  # blank modules on every side, the minimum the QR standard asks for

# Columns: set these to your table's column names
COLUMN = "Column"  # role: extra
ROW = "Row"  # role: extra
DARK = "Dark module"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("modules.csv")
content = "https://anyplot.ai"
qr = qrcode.QRCode(version=1, error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=1, border=QUIET_ZONE)
qr.add_data(content)
qr.make(fit=True)
grid = np.array(qr.get_matrix(), dtype=int)
rows, cols = np.indices(grid.shape)
df = pd.DataFrame({COLUMN: cols.ravel(), ROW: rows.ravel(), DARK: grid.ravel()})

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
TITLE_H = 20  # px the title takes, so the fitted view comes out square and every module is a square
chart = (
    alt.Chart(df)
    .mark_rect(strokeWidth=1)
    .encode(
        x=alt.X(COLUMN.translate(ESCAPE), type="ordinal", axis=None),
        y=alt.Y(ROW.translate(ESCAPE), type="ordinal", axis=None),
        color=alt.Color(
            DARK.translate(ESCAPE),
            type="nominal",
            legend=None,
            scale=alt.Scale(domain=[0, 1], range=[TILE_COLOR, MODULE_COLOR]),
        ),
        stroke=alt.Stroke(
            DARK.translate(ESCAPE),
            type="nominal",
            legend=None,
            scale=alt.Scale(domain=[0, 1], range=[TILE_COLOR, MODULE_COLOR]),
        ),
    )
    .properties(
        width=600 - TITLE_H,
        height=600,
        padding=10,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        background=PAGE_BG,
        title=alt.Title("qrcode-basic · python · altair · anyplot.ai", fontSize=16, color=INK, anchor="middle"),
    )
    .configure_view(strokeWidth=0, fill=PAGE_BG)
)

# Save: square 2400 x 2400 canvas; a view-sized chart is centered on it, never cropped
TW, TH = 2400, 2400
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
chart.save(f"plot-{THEME}.html")
