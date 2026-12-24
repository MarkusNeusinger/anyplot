""" anyplot.ai
dot-stacked: Stacked Dot Plot (Wilkinson Dot Plot) for Small Samples
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 85/100 | Created: 2026-12-24
"""

import os
import re
import textwrap

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.ticker import MaxNLocator


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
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
MAX_STACK_CELLS = 40  # a recording step finer than this many cells across the range is binned instead
TARGET_BINS = 20  # roughly this many bins when values are grouped
GROUP_HEADROOM = 1.6  # free rows (in dot diameters) above each group's tallest stack
OBSERVATION_NOTE = "One dot is one day"


def nice_step(x):
    """Smallest 1-2-2.5-5 x 10^k step that is at least x."""
    base = 10 ** np.floor(np.log10(x))
    return base * next(m for m in (1, 2, 2.5, 5, 10) if m * base >= x * (1 - 1e-9))


# Columns: set these to your table's column names
WAVE_HEIGHT = "Daily significant wave height (m)"  # role: value
BUOY = "Buoy"  # role: group

# Data: replace this block with your own table, for example df = pd.read_csv("buoys.csv")
# January readings of two invented buoys, recorded in half metres
np.random.seed(42)
offshore = np.clip(np.round(np.random.gamma(6.0, 0.55, 31) * 2) / 2, 0.5, None)
offshore[17] = 9.0  # the one winter storm day
bay = np.clip(np.round(np.random.normal(1.6, 0.55, 31) * 2) / 2, 0.5, None)
df = pd.DataFrame(
    {
        BUOY: ["Kestrel Bank (offshore)"] * len(offshore) + ["Gull Point (bay)"] * len(bay),
        WAVE_HEIGHT: np.concatenate([offshore, bay]),
    }
)

# Plot: reads only df and the constants above
data = df.dropna(subset=[WAVE_HEIGHT]).copy()
data[WAVE_HEIGHT] = data[WAVE_HEIGHT].astype(float)
groups = list(data[BUOY].dropna().unique())
data = data[data[BUOY].isin(groups)]

values = data[WAVE_HEIGHT].to_numpy()
lo, hi = float(values.min()), float(values.max())
span = max(hi - lo, 1e-9)
gaps = np.diff(np.unique(values))
gaps = gaps[gaps > span * 1e-6]
step = float(gaps.min()) if len(gaps) else 1.0

# Coarse values get one stack per recorded value; fine values go into equal bins
coarse = span / step + 1 <= MAX_STACK_CELLS
if coarse:
    bin_width = step
    origin = lo - step / 2
else:
    bin_width = float(nice_step(span / TARGET_BINS))
    origin = np.floor(lo / bin_width) * bin_width

# A value on the border of two bins belongs to the bin on the right
data["bin"] = np.floor((data[WAVE_HEIGHT] - origin) / bin_width + 1e-9).astype(int)
data["center"] = origin + (data["bin"] + 0.5) * bin_width
data["row"] = data.groupby([BUOY, "bin"], sort=False).cumcount()
tallest = data.groupby(BUOY, sort=False)["row"].max().reindex(groups) + 1

# Baselines: first group on top, each with room for its tallest stack
block = tallest + GROUP_HEADROOM
baseline = block[::-1].cumsum()[::-1] - block
total_rows = float(block.sum())

# Figure with fixed margins, so data units map to known inches and the dots stay round
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)
left, right, bottom, top = 0.17, 0.975, 0.15, 0.89
fig.subplots_adjust(left=left, right=right, bottom=bottom, top=top)
ax_w_in = 8 * (right - left)
ax_h_in = 4.5 * (top - bottom)

x_min = data["center"].min() - bin_width
x_max = data["center"].max() + bin_width
in_per_unit = ax_w_in / (x_max - x_min)

# A dot is as wide as its bin, or narrower when the tallest stacks would not fit
dot_in = min(bin_width * in_per_unit, ax_h_in / total_rows)
y_span = ax_h_in / dot_in  # y is measured in dot diameters
data["y"] = data[BUOY].map(baseline) + data["row"] + 0.5

palette = IMPRINT_PALETTE[: len(groups)]
sns.scatterplot(
    data=data,
    x="center",
    y="y",
    hue=BUOY,
    hue_order=groups,
    palette=palette,
    s=(dot_in * 72) ** 2,
    edgecolor=PAGE_BG,
    linewidth=0.5,
    legend=False,
    clip_on=False,
    ax=ax,
)

ax.set_xlim(x_min, x_max)
ax.set_ylim(0, y_span)

# Baselines and group labels (name with n) at each baseline
counts = data.groupby(BUOY, sort=False).size().reindex(groups)
for i, group in enumerate(groups):
    base = baseline[group]
    if i < len(groups) - 1:
        ax.axhline(base, color=INK_SOFT, linewidth=0.8, zorder=0)
    ax.text(
        -0.012,
        base + 0.15,
        f"{textwrap.fill(str(group), 15)}\n(n = {counts[group]})",
        transform=ax.get_yaxis_transform(),
        ha="right",
        va="bottom",
        fontsize=9,
        color=palette[i],
        fontweight="bold",
        linespacing=1.25,
    )

# Note on what a dot means, plus the bin width where values were grouped
unit_match = re.search(r"\(([^)]*)\)", WAVE_HEIGHT)
unit = f" {unit_match.group(1)}" if unit_match else ""
note = OBSERVATION_NOTE if coarse else f"{OBSERVATION_NOTE} · Bin width: {bin_width:g}{unit}"
ax.text(0.99, 0.985, note, transform=ax.transAxes, ha="right", va="top", fontsize=9, color=INK_SOFT, style="italic")

# Style
ax.set_title(
    "Winter Wave Heights · dot-stacked · python · seaborn · anyplot.ai",
    fontsize=12,
    fontweight="medium",
    color=INK,
    pad=12,
)
ax.set_xlabel(WAVE_HEIGHT, fontsize=10, color=INK)
ax.set_ylabel("")
ax.xaxis.set_major_locator(MaxNLocator(nbins=12, steps=[1, 2, 2.5, 5, 10]))
ax.tick_params(axis="x", labelsize=8, colors=INK_SOFT)
ax.set_yticks([])
sns.despine(ax=ax, left=True)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)  # bbox_inches stays default: the canvas is exact
