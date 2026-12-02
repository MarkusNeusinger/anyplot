"""anyplot.ai
qrcode-basic: Basic QR Code Generator
Library: pygal 3.1.3 | Python 3.13.14
Quality: pending | Updated: 2026-06-24
"""

import os
import sys

import qrcode


# Avoid name collision: pygal.py filename shadows the pygal package
_cwd = sys.path[0] if sys.path[0] else "."
if _cwd in sys.path:
    sys.path.remove(_cwd)

import pygal  # noqa: E402
from pygal.style import Style  # noqa: E402


sys.path.insert(0, _cwd)

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette (the QR modules use the theme ink, not a categorical color)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

MODULE_DARK = INK  # high-contrast QR dark modules, theme-adaptive
MODULE_LIGHT = PAGE_BG  # QR light modules and quiet zone match the page background

# Constants
QUIET_ZONE = 4  # ISO/IEC 18004 quiet zone, in modules
CELL = 1.05  # slight oversize per cell closes SVG sub-pixel gaps between rows

# Data: replace this block with your own content to encode
qr_content = "https://anyplot.ai"
qr_ec_level = "M"
qr = qrcode.QRCode(version=None, error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=1, border=0)
qr.add_data(qr_content)
qr.make(fit=True)
qr_matrix = qr.get_matrix()

# Plot
matrix_size = len(qr_matrix)
total_cells = matrix_size + 2 * QUIET_ZONE
blank_row = [MODULE_LIGHT] * total_cells

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=(MODULE_DARK, MODULE_LIGHT),
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    font_family="'Helvetica Neue', Helvetica, Arial, sans-serif",
    opacity=1.0,
    opacity_hover=1.0,
    transition="0s",
    stroke_width=0,
)

custom_css = (
    "inline:"
    "rect { stroke-width: 0 !important; stroke: none !important;"
    " shape-rendering: crispEdges !important; }"
    " .title { font-weight: 600 !important; }"
)

chart = pygal.StackedBar(
    width=2400,
    height=2400,
    style=custom_style,
    title="qrcode-basic · python · pygal · anyplot.ai",
    show_legend=False,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    spacing=0,
    margin_left=237,
    margin_right=237,
    margin_top=150,
    margin_bottom=220,
    print_values=False,
    range=(0, total_cells * CELL),
    x_title=f"{qr_content} · EC: {qr_ec_level} · {matrix_size}×{matrix_size}",
    css=["file://style.css", "file://graph.css", custom_css],
)

# StackedBar stacks bottom-to-top: quiet zone, matrix rows reversed, quiet zone
rows = [blank_row] * QUIET_ZONE
for matrix_row in reversed(qr_matrix):
    cells = [MODULE_DARK if module else MODULE_LIGHT for module in matrix_row]
    rows.append([MODULE_LIGHT] * QUIET_ZONE + cells + [MODULE_LIGHT] * QUIET_ZONE)
rows += [blank_row] * QUIET_ZONE

for row in rows:
    chart.add("", [{"value": CELL, "color": color} for color in row])

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
