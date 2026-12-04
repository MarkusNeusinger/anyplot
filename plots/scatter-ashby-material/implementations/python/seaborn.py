"""anyplot.ai
scatter-ashby-material: Ashby Material Selection Chart
Library: seaborn 0.13.2 | Python 3.13.13
Quality: pending | Updated: 2026-06-03
"""

import os
import sys


# Remove the script's own directory from sys.path so that matplotlib.py (a sibling
# implementation file) does not shadow the installed matplotlib package.
_this_dir = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _this_dir]

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.text import Text
from matplotlib.ticker import FuncFormatter, NullFormatter
from matplotlib.transforms import Bbox


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — canonical order, one position per material family
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

sns.set_theme(
    style="ticks",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
        "grid.color": INK,
        "grid.alpha": 0.15,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants
GUIDE_INDICES = [0.01, 1.0, 100.0]  # lines of constant performance index E/rho (modulus = index x density)

# Columns: set these to your table's column names
MATERIAL = "Material"  # role: material
FAMILY = "Material family"  # role: family
DENSITY = "Density (kg/m³)"  # role: property_x
MODULUS = "Young's Modulus (GPa)"  # role: property_y

# Data: replace this block with your own table, for example df = pd.read_csv("materials.csv")
np.random.seed(42)

families = {
    "Metals": {
        "density": (2700, 8900),
        "modulus": (45, 400),
        "n": 25,
        "materials": [
            (2700, 70),
            (4500, 115),
            (7800, 200),
            (7200, 210),
            (8900, 130),
            (8500, 120),
            (7900, 193),
            (4400, 110),
            (2800, 73),
            (7100, 195),
        ],
    },
    "Polymers": {
        "density": (900, 1500),
        "modulus": (0.2, 4.0),
        "n": 20,
        "materials": [
            (950, 0.8),
            (1050, 2.5),
            (1200, 3.0),
            (1400, 3.5),
            (1140, 2.4),
            (900, 1.3),
            (1300, 2.8),
            (1070, 2.0),
        ],
    },
    "Ceramics": {
        "density": (2200, 6000),
        "modulus": (70, 450),
        "n": 18,
        "materials": [
            (3980, 380),
            (2200, 70),
            (3200, 310),
            (5700, 200),
            (2500, 90),
            (3900, 350),
            (5000, 170),
            (2650, 95),
        ],
    },
    "Composites": {
        "density": (1400, 2200),
        "modulus": (15, 200),
        "n": 15,
        "materials": [
            (1600, 140),
            (1900, 45),
            (1500, 180),
            (2000, 30),
            (1550, 70),
            (1800, 50),
            (1450, 120),
            (1700, 60),
        ],
    },
    "Elastomers": {
        "density": (900, 1300),
        "modulus": (0.002, 0.1),
        "n": 12,
        "materials": [
            (920, 0.005),
            (1100, 0.01),
            (1200, 0.05),
            (1000, 0.003),
            (1050, 0.02),
            (960, 0.008),
            (1150, 0.04),
            (1250, 0.08),
        ],
    },
    "Foams": {
        "density": (25, 300),
        "modulus": (0.001, 0.3),
        "n": 14,
        "materials": [
            (30, 0.001),
            (60, 0.01),
            (120, 0.05),
            (200, 0.2),
            (50, 0.005),
            (100, 0.03),
            (250, 0.25),
            (150, 0.08),
        ],
    },
    "Natural Materials": {
        "density": (150, 1300),
        "modulus": (0.1, 20),
        "n": 12,
        "materials": [(500, 12), (700, 14), (400, 8), (200, 1.0), (600, 10), (1200, 18), (350, 5), (800, 15)],
    },
}

rows = []
for family, props in families.items():
    for d, m in props["materials"]:
        rows.append({MATERIAL: f"{family} {len(rows) + 1}", FAMILY: family, DENSITY: d, MODULUS: m})
    extra_n = props["n"] - len(props["materials"])
    if extra_n > 0:
        log_d_min, log_d_max = np.log10(props["density"][0]), np.log10(props["density"][1])
        log_m_min, log_m_max = np.log10(props["modulus"][0]), np.log10(props["modulus"][1])
        extra_d = 10 ** np.random.uniform(log_d_min, log_d_max, extra_n)
        extra_m = 10 ** np.random.uniform(log_m_min, log_m_max, extra_n)
        for d, m in zip(extra_d, extra_m, strict=True):
            rows.append({MATERIAL: f"{family} {len(rows) + 1}", FAMILY: family, DENSITY: d, MODULUS: m})

df = pd.DataFrame(rows)

# Plot: reads only df and the constants above
family_order = list(df[FAMILY].unique())
palette = {fam: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, fam in enumerate(family_order)}

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

# Family regions: one density envelope per family. The outer contour is drawn at a
# very low density level so that every point of the family sits inside its region.
sns.kdeplot(
    data=df,
    x=DENSITY,
    y=MODULUS,
    hue=FAMILY,
    hue_order=family_order,
    palette=palette,
    log_scale=True,
    levels=[0.01, 1.0],
    bw_adjust=1.0,
    fill=True,
    alpha=0.14,
    linewidths=0,
    ax=ax,
    legend=False,
    zorder=1,
    common_norm=False,
)

sns.scatterplot(
    data=df,
    x=DENSITY,
    y=MODULUS,
    hue=FAMILY,
    hue_order=family_order,
    palette=palette,
    style=FAMILY,
    s=60,
    alpha=0.75,
    edgecolor=PAGE_BG,
    linewidth=0.4,
    ax=ax,
    legend=False,
    zorder=3,
)

# Axis furniture: real values on log axes, decade labels only
ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
ax.xaxis.set_minor_formatter(NullFormatter())
ax.yaxis.set_minor_formatter(NullFormatter())
ax.set_xlabel(DENSITY, fontsize=10, color=INK)
ax.set_ylabel(MODULUS, fontsize=10, color=INK)
ax.set_title("scatter-ashby-material · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", color=INK)
ax.tick_params(axis="both", labelsize=8, colors=INK_SOFT)
ax.grid(True, alpha=0.15, linewidth=0.6, color=INK)
sns.despine(ax=ax)

plt.tight_layout()
fig.canvas.draw()
renderer = fig.canvas.get_renderer()
x_lo, x_hi = ax.get_xlim()
y_lo, y_hi = ax.get_ylim()

# Performance-index guide lines E/rho = const: straight on the log-log axes, labelled on the line
obstacles = [
    ax.transData.transform(p) for p in df[[DENSITY, MODULUS]].to_numpy()
]  # data marks in display pixels: no label may cover one
taken = []  # bounding boxes of the labels placed so far
x_line = np.geomspace(x_lo, x_hi, 200)
for ratio in GUIDE_INDICES:
    y_line = ratio * x_line
    inside = (y_line >= y_lo) & (y_line <= y_hi)
    if inside.sum() < 20:
        continue
    ax.plot(x_line[inside], y_line[inside], color=INK_MUTED, linewidth=0.7, linestyle="--", alpha=0.6, zorder=0)
    xs, ys = x_line[inside], y_line[inside]
    # label near the lower-left end, rotated to the on-screen slope of the line
    k = int(len(xs) * 0.1)
    p0 = ax.transData.transform((xs[k], ys[k]))
    p1 = ax.transData.transform((xs[k + 5], ys[k + 5]))
    angle = np.degrees(np.arctan2(p1[1] - p0[1], p1[0] - p0[0]))
    text = ax.annotate(
        f"E/ρ = {ratio:g}",
        xy=(xs[k], ys[k]),
        xytext=(0, 5),
        textcoords="offset points",
        fontsize=8,
        color=INK_MUTED,
        fontstyle="italic",
        rotation=angle,
        rotation_mode="anchor",
        ha="left",
        va="bottom",
        zorder=2,
    )
    taken.append(text.get_window_extent(renderer))

# Direction callout: top-left of the chart is where low density meets high stiffness
callout = ax.annotate(
    "Lightweight\n& Stiff ↖",
    xy=(0.1, 0.88),
    xycoords="axes fraction",
    fontsize=8,
    fontstyle="italic",
    color=INK_SOFT,
    ha="center",
    va="center",
    zorder=4,
    bbox={"boxstyle": "round,pad=0.4", "facecolor": ELEVATED_BG, "alpha": 0.9, "edgecolor": INK_SOFT, "linewidth": 0.5},
)
taken.append(callout.get_window_extent(renderer))

# Family labels: the nearest spot to the family's centre where the label box covers no data
# mark and no other label; a thin leader line ties a displaced label back to its region
for family in family_order:
    subset = df[df[FAMILY] == family]
    centre = (10 ** np.log10(subset[DENSITY]).mean(), 10 ** np.log10(subset[MODULUS]).mean())
    color = palette[family]
    candidates = [(0.0, 0.0)]
    for radius in range(8, 241, 8):
        for angle in np.arange(0, 360, 15):
            candidates.append((radius * np.cos(np.radians(angle)), radius * np.sin(np.radians(angle))))
    for dx_pt, dy_pt in candidates:
        label = ax.annotate(
            family,
            xy=centre,
            xytext=(dx_pt, dy_pt),
            textcoords="offset points",
            fontsize=8,
            fontweight="bold",
            color=color,
            ha="center",
            va="center",
            zorder=5,
            bbox={
                "boxstyle": "round,pad=0.3",
                "facecolor": ELEVATED_BG,
                "alpha": 0.95,
                "edgecolor": color,
                "linewidth": 0.5,
            },
            arrowprops={"arrowstyle": "-", "color": color, "alpha": 0.6, "linewidth": 0.8} if dx_pt or dy_pt else None,
        )
        size = Text.get_window_extent(label, renderer)
        mid = np.array(ax.transData.transform(centre)) + np.array([dx_pt, dy_pt]) * fig.dpi / 72
        box = Bbox.from_bounds(mid[0] - size.width / 2, mid[1] - size.height / 2, size.width, size.height).padded(40)
        axes_box = ax.get_window_extent(renderer)
        free = (
            axes_box.x0 <= box.x0
            and box.x1 <= axes_box.x1
            and axes_box.y0 <= box.y0
            and box.y1 <= axes_box.y1
            and not any(box.contains(*p) for p in obstacles)
            and not any(box.overlaps(other) for other in taken)
        )
        if free:
            taken.append(box)
            break
        label.remove()

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
