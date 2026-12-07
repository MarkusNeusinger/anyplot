""" anyplot.ai
cartogram-area-distortion: Cartogram with Area Distortion by Data Value
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 81/100 | Updated: 2026-12-07
"""

import os

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.cm import ScalarMappable
from matplotlib.collections import PatchCollection
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Circle


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for filled cells (fields stops, per theme)
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)

# Constants
LABEL_SHARE = 0.012  # regions with a smaller share of the largest value stay unlabeled
SPACING = 1.12  # gap between neighbouring circles, as a factor of their radii

# Columns: set these to your table's column names
COUNTRY = "Country"  # role: region
LON = "Longitude"  # role: geometry
LAT = "Latitude"  # role: geometry
GDP = "GDP (billion USD)"  # role: value
GDP_PC = "GDP per capita (thousand USD)"  # role: extra
CODE = "Code"  # role: label

# Data: replace this block with your own table, for example df = pd.read_csv("regions.csv")
# European economies, 2023 nominal GDP and GDP per capita (rounded), country centroids
df = pd.DataFrame(
    [
        ("Germany", "DE", 10.4, 51.1, 4456, 53.6),
        ("United Kingdom", "UK", -2.0, 53.0, 3340, 49.0),
        ("France", "FR", 2.5, 46.6, 3031, 44.4),
        ("Italy", "IT", 12.5, 42.8, 2255, 38.3),
        ("Spain", "ES", -3.7, 40.2, 1581, 33.0),
        ("Netherlands", "NL", 5.3, 52.2, 1118, 62.4),
        ("Switzerland", "CH", 8.2, 46.8, 905, 103.0),
        ("Poland", "PL", 19.1, 52.1, 811, 22.1),
        ("Belgium", "BE", 4.6, 50.6, 633, 54.0),
        ("Sweden", "SE", 16.0, 62.0, 585, 55.4),
        ("Ireland", "IE", -8.0, 53.3, 551, 103.0),
        ("Austria", "AT", 14.5, 47.6, 516, 56.5),
        ("Norway", "NO", 9.0, 61.0, 485, 88.2),
        ("Denmark", "DK", 9.5, 56.0, 404, 68.0),
        ("Romania", "RO", 25.0, 45.9, 351, 18.5),
        ("Czechia", "CZ", 15.5, 49.8, 330, 30.8),
        ("Finland", "FI", 26.0, 63.5, 300, 54.0),
        ("Portugal", "PT", -8.0, 39.6, 288, 27.5),
        ("Greece", "GR", 22.0, 39.5, 219, 21.0),
        ("Hungary", "HU", 19.5, 47.1, 212, 22.0),
        ("Slovakia", "SK", 19.7, 48.7, 127, 23.3),
        ("Bulgaria", "BG", 25.2, 42.7, 103, 16.0),
        ("Croatia", "HR", 16.0, 45.1, 82, 21.2),
        ("Lithuania", "LT", 23.9, 55.3, 78, 27.7),
        ("Slovenia", "SI", 14.8, 46.1, 68, 32.2),
        ("Latvia", "LV", 24.9, 56.9, 43, 22.8),
        ("Estonia", "EE", 25.5, 58.7, 41, 30.4),
    ],
    columns=[COUNTRY, CODE, LON, LAT, GDP, GDP_PC],
)

# Plot: reads only df and the constants above
# Dorling layout: circle area proportional to GDP, centred near the true position
# (longitude scaled by cos(latitude) so degrees are comparable on both axes)
radii = np.sqrt(df[GDP].to_numpy() / df[GDP].max()) * 3.0
x0 = df[LON].to_numpy() * np.cos(np.radians(df[LAT].mean()))
y0 = df[LAT].to_numpy()
x, y = x0.copy(), y0.copy()
for _ in range(400):
    for i in range(len(df)):
        for j in range(i + 1, len(df)):
            dx, dy = x[j] - x[i], y[j] - y[i]
            dist = np.hypot(dx, dy)
            gap = (radii[i] + radii[j]) * SPACING - dist
            if gap > 0 and dist > 0:
                x[i] -= dx / dist * gap / 2
                y[i] -= dy / dist * gap / 2
                x[j] += dx / dist * gap / 2
                y[j] += dy / dist * gap / 2
    # a light pull back to the true position keeps neighbours close
    x += (x0 - x) * 0.01
    y += (y0 - y) * 0.01

norm = Normalize(vmin=df[GDP_PC].min(), vmax=df[GDP_PC].max())
face_colors = imprint_seq(norm(df[GDP_PC].to_numpy()))

fig = plt.figure(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax = fig.add_axes([0.29, 0.04, 0.44, 0.86])
ax.set_facecolor(PAGE_BG)
circles = PatchCollection(
    [Circle((px, py), r) for px, py, r in zip(x, y, radii, strict=True)],
    facecolors=face_colors,
    edgecolors=PAGE_BG,
    linewidths=1.0,
    zorder=2,
)
ax.add_collection(circles)

# Abbreviations on every region that is large enough to carry one
for i in range(len(df)):
    if df[GDP].iloc[i] >= LABEL_SHARE * df[GDP].max():
        fontsize = 5 + 4 * np.sqrt(df[GDP].iloc[i] / df[GDP].max())
        ax.text(
            x[i],
            y[i],
            df[CODE].iloc[i],
            ha="center",
            va="center",
            fontsize=fontsize,
            fontweight="bold",
            color=INK,
            zorder=4,
            path_effects=[pe.withStroke(linewidth=2.2, foreground=PAGE_BG), pe.Normal()],
        )

ax.set_xlim(x.min() - radii[x.argmin()] - 0.8, x.max() + radii[x.argmax()] + 0.8)
ax.set_ylim(y.min() - radii[y.argmin()] - 0.8, y.max() + radii[y.argmax()] + 0.8)
ax.set_aspect("equal")
ax.axis("off")

# Colorbar for the secondary variable
sm = ScalarMappable(cmap=imprint_seq, norm=norm)
sm.set_array([])
cbar_ax = fig.add_axes([0.80, 0.08, 0.016, 0.40])
cbar = fig.colorbar(sm, cax=cbar_ax)
cbar.set_label(GDP_PC, fontsize=9, labelpad=10, color=INK)
cbar.ax.tick_params(labelsize=9, length=0, pad=5, labelcolor=INK_SOFT)
cbar.outline.set_edgecolor(INK_SOFT)
cbar.outline.set_linewidth(0.4)

# Size legend: reference circles at the same scale as the map (equal data units per inch)
legend_ax = fig.add_axes([0.765, 0.58, 0.225, 0.34])
legend_ax.axis("off")
units_per_inch = np.diff(ax.get_xlim())[0] / (ax.get_position().width * fig.get_figwidth())
legend_w = legend_ax.get_position().width * fig.get_figwidth() * units_per_inch
legend_h = legend_ax.get_position().height * fig.get_figheight() * units_per_inch
legend_ax.set_xlim(0, legend_w)
legend_ax.set_ylim(0, legend_h)
legend_ax.text(0, legend_h, f"Circle area = {GDP.split(' (')[0]}", fontsize=9, fontweight="bold", color=INK, va="top")
cx = 0.0
for value in [df[GDP].max(), df[GDP].max() / 4, df[GDP].max() / 16]:  # full, quarter, sixteenth of the largest
    r = np.sqrt(value / df[GDP].max()) * 3.0
    legend_ax.add_patch(
        Circle((cx + r, legend_h * 0.45), r, facecolor=ELEVATED_BG, edgecolor=INK_SOFT, linewidth=0.8, clip_on=False)
    )
    legend_ax.text(
        cx + r, legend_h * 0.45 - r - 0.3, f"${value:,.0f}B", fontsize=8, color=INK_SOFT, ha="center", va="top"
    )
    cx += 2 * r + 0.8

# Reference inset: the same countries as equal dots at their true positions
inset_ax = fig.add_axes([0.02, 0.10, 0.22, 0.52])
inset_ax.set_facecolor(ELEVATED_BG)
inset_ax.scatter(x0, y0, s=14, color=face_colors, edgecolors=INK_SOFT, linewidths=0.3, zorder=2)
for i in range(len(df)):
    if df[GDP].iloc[i] >= 0.05 * df[GDP].max():
        inset_ax.text(x0[i], y0[i] + 0.7, df[CODE].iloc[i], fontsize=5, color=INK_SOFT, ha="center", va="bottom")
inset_ax.set_xlim(x0.min() - 1.5, x0.max() + 1.5)
inset_ax.set_ylim(y0.min() - 1.5, y0.max() + 1.5)
inset_ax.set_aspect("equal")
inset_ax.set_title("Actual geography (equal dots)", fontsize=8, color=INK_MUTED, pad=4)
inset_ax.set_xticks([])
inset_ax.set_yticks([])
for spine in inset_ax.spines.values():
    spine.set_edgecolor(INK_SOFT)
    spine.set_linewidth(0.5)

# Title: {Descriptive} · {spec-id} · {language} · {library} · anyplot.ai
title = "European Economies by GDP · cartogram-area-distortion · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
fig.text(0.5, 0.96, title, fontsize=title_fontsize, fontweight="medium", ha="center", va="center", color=INK)
fig.text(
    0.5,
    0.015,
    f"Circle area ∝ {GDP.split(' (')[0]}  |  Color encodes {GDP_PC.split(' (')[0]}",
    fontsize=8,
    ha="center",
    va="center",
    color=INK_MUTED,
    style="italic",
)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
