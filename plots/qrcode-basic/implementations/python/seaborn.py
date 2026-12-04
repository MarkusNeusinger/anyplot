""" anyplot.ai
qrcode-basic: Basic QR Code Generator
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 83/100 | Updated: 2026-12-04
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
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# The code itself is black on white in both themes so that readers can scan it
MODULE_COLOR = "#1A1A17"
TILE_COLOR = "#FFFDF6"

sns.set_theme(style="white", rc={"figure.facecolor": PAGE_BG, "axes.facecolor": PAGE_BG, "text.color": INK})

# Data: replace this block with your own text, for example CONTENT = "https://example.com"
CONTENT = "WIFI:S:AnyPlotLab;T:WPA2;P:OpenDataViz2024!;;"
ERROR_CORRECTION = qrcode.constants.ERROR_CORRECT_M  # level M (15%)
QUIET_ZONE = 4  # modules of blank border the QR standard asks for
qr = qrcode.QRCode(version=7, error_correction=ERROR_CORRECTION, box_size=1, border=QUIET_ZONE)
qr.add_data(CONTENT)
qr.make(fit=True)  # fit=True grows the version when a longer text needs it
qr_matrix = np.array(qr.get_matrix(), dtype=np.uint8)

# Plot: reads only the matrix above
n_modules = qr_matrix.shape[0] - 2 * QUIET_ZONE

fig, ax = plt.subplots(figsize=(6, 6), dpi=400)
sns.heatmap(
    qr_matrix,
    ax=ax,
    cmap=ListedColormap([TILE_COLOR, MODULE_COLOR]),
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

ax.set_title("qrcode-basic · python · seaborn · anyplot.ai", fontsize=12, fontweight="bold", pad=10, color=INK)
fig.text(
    0.5,
    0.03,
    f"WiFi credentials · Error correction M (15%) · Version {qr.version} · {n_modules}×{n_modules} modules",
    ha="center",
    va="bottom",
    fontsize=8,
    color=INK_MUTED,
    fontstyle="italic",
)

plt.subplots_adjust(bottom=0.07, top=0.93, left=0.03, right=0.97)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
