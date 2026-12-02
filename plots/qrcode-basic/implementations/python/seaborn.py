"""anyplot.ai
qrcode-basic: Basic QR Code Generator
Library: seaborn 0.13.2 | Python 3.13.14
Quality: pending | Updated: 2026-06-24
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import qrcode
import seaborn as sns
from matplotlib.colors import ListedColormap


# Theme tokens — Imprint palette chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"

# Imprint palette (the code itself is black on white so that a reader scans it in both themes)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
MODULE_DARK = "#1A1A17"
TILE_LIGHT = "#FFFDF6"

sns.set_theme(style="white", rc={"figure.facecolor": PAGE_BG, "axes.facecolor": PAGE_BG, "text.color": INK})

# Columns: set these to your own content and error correction level
CONTENT = "content"  # role: content
ERROR_CORRECTION = "error_correction"  # role: error_correction

# Constants
QUIET_ZONE = 4  # modules of blank border the QR standard requires

# Data: replace the values below with your own text or URL and level (L 7%, M 15%, Q 25%, H 30%)
params = {CONTENT: "WIFI:S:AnyPlotLab;T:WPA2;P:OpenDataViz2024!;;", ERROR_CORRECTION: "M"}

levels = {
    "L": qrcode.constants.ERROR_CORRECT_L,
    "M": qrcode.constants.ERROR_CORRECT_M,
    "Q": qrcode.constants.ERROR_CORRECT_Q,
    "H": qrcode.constants.ERROR_CORRECT_H,
}
qr = qrcode.QRCode(error_correction=levels[params[ERROR_CORRECTION]], box_size=1, border=QUIET_ZONE)
qr.add_data(params[CONTENT])
qr.make(fit=True)
matrix = np.array(qr.get_matrix(), dtype=np.uint8)

# Plot
fig, ax = plt.subplots(figsize=(6, 6), dpi=400)

sns.heatmap(
    matrix,
    ax=ax,
    cmap=ListedColormap([TILE_LIGHT, MODULE_DARK]),
    vmin=0,
    vmax=1,
    square=True,
    cbar=False,
    xticklabels=False,
    yticklabels=False,
    linewidths=0,
)
sns.despine(ax=ax, left=True, bottom=True)
ax.tick_params(left=False, bottom=False)

n_modules = matrix.shape[0] - 2 * QUIET_ZONE
title = "qrcode-basic · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=12, fontweight="bold", pad=12, color=INK)
fig.text(
    0.5,
    0.03,
    f"Version {qr.version} · {n_modules}×{n_modules} modules · error correction {params[ERROR_CORRECTION]}",
    ha="center",
    fontsize=10,
    color=INK,
)

plt.subplots_adjust(bottom=0.08, top=0.92, left=0.04, right=0.96)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
