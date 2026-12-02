"""anyplot.ai
qrcode-basic: Basic QR Code Generator
Library: matplotlib 3.11.0 | Python 3.13.14
Quality: pending | Updated: 2026-06-24
"""

import os
import sys


# This file is named matplotlib.py. Remove its directory from sys.path to
# prevent it from shadowing the matplotlib package during import.
_this_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _this_dir]

import matplotlib.pyplot as plt
import pandas as pd
import qrcode
from matplotlib.colors import ListedColormap


# Theme-adaptive chrome tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — first categorical series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
QUIET_ZONE = 4  # modules of blank border the QR standard requires
QR_TILE = "#FAF8F1"  # light tile behind the code, so it scans in both themes
QR_MODULE = "#1A1A17"  # dark modules, high contrast

# Data: replace this block with your own text, for example CONTENT = "BEGIN:VCARD..."
CONTENT = "https://anyplot.ai"
qr = qrcode.QRCode(version=1, error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=1, border=QUIET_ZONE)
qr.add_data(CONTENT)
qr.make(fit=True)
df = pd.DataFrame(qr.get_matrix()).astype(int)  # one row per module row, 1 = dark module, quiet zone included

# Plot
fig, ax = plt.subplots(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
fig.subplots_adjust(left=0.1, right=0.9, top=0.88, bottom=0.12)
ax.imshow(df.to_numpy(), cmap=ListedColormap([QR_TILE, QR_MODULE]), interpolation="nearest", vmin=0, vmax=1)
ax.set_axis_off()

ax.set_title("qrcode-basic · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK, pad=14)
fig.text(0.5, 0.06, f"Encoded: {CONTENT}  ·  Error Correction M (15%)", ha="center", fontsize=10, color=INK_SOFT)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
