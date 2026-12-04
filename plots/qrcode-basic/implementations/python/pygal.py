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

# A QR code is dark modules on a light ground in both themes, so a reader scans it
# on the light page and on the dark page alike (the quiet zone is the light tile)
MODULE_DARK = "#1A1A17"
MODULE_LIGHT = "#FAF8F1"

# Constants
QUIET_ZONE = 4  # modules of blank margin on every side, the ISO/IEC 18004 minimum

# Data: replace the content (and the level) to encode something else
content = "https://anyplot.ai"
qr = qrcode.QRCode(version=None, error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=1, border=0)
qr.add_data(content)
qr.make(fit=True)
qr_matrix = qr.get_matrix()

# Plot
matrix_size = len(qr_matrix)
total_cells = matrix_size + 2 * QUIET_ZONE

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=(MODULE_DARK, MODULE_LIGHT),
    title_font_size=66,
    label_font_size=56,
    major_label_font_size=56,
    legend_font_size=44,
    value_font_size=36,
    font_family="'Helvetica Neue', Helvetica, Arial, sans-serif",
    opacity=1.0,
    opacity_hover=1.0,
    transition="0s",
    stroke_width=0,
)

# Sharp module edges: no outline, no anti-aliasing between neighbouring modules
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
    margin=250,
    margin_top=150,
    margin_bottom=220,
    print_values=False,
    range=(0, total_cells),
    x_title=f"{content} · EC: M · {matrix_size}×{matrix_size}",
    css=["file://style.css", "file://graph.css", custom_css],
)
# pygal leaves 6 % of a bar's width empty on each side of a bar; with none, the
# modules of a row touch and the finder squares stay whole
chart._series_margin = 0
chart._serie_margin = 0

# StackedBar stacks series bottom-to-top, so the rows go in from the last one up
blank = [MODULE_LIGHT] * total_cells
quiet_side = [MODULE_LIGHT] * QUIET_ZONE
for _ in range(QUIET_ZONE):
    chart.add("", [{"value": 1, "color": c} for c in blank])
for row in reversed(qr_matrix):
    colors = quiet_side + [MODULE_DARK if module else MODULE_LIGHT for module in row] + quiet_side
    chart.add("", [{"value": 1, "color": c} for c in colors])
for _ in range(QUIET_ZONE):
    chart.add("", [{"value": 1, "color": c} for c in blank])

# Save
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
