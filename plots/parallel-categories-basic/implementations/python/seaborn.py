""" anyplot.ai
parallel-categories-basic: Basic Parallel Categories Plot
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 88/100 | Updated: 2027-01-01
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import to_rgb
from matplotlib.patches import PathPatch
from matplotlib.path import Path


# Theme tokens (prompts/default-style-guide.md "Background" and "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette, in its canonical order: the levels of the first dimension take the first positions
IMPRINT = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

sns.set_theme(style="white", rc={"figure.facecolor": PAGE_BG, "axes.facecolor": PAGE_BG, "text.color": INK})

# Constants
BAR_WIDTH = 0.46  # width of an axis bar, as a share of the spacing between two axes; wide enough to hold the labels
RIBBON_ALPHA = 0.65 if THEME == "light" else 0.8  # the dark page needs denser ribbons to keep their hue

# Columns: set these to your table's column names; the first one colors the ribbons
DIMENSIONS = ["Route", "Departure", "Sea state", "Visibility", "Whales"]  # role: dimension_

# Data: replace this block with your own table, for example df = pd.read_csv("trips.csv")
# 500 invented whale-watching trips: whales are seen most often at the shelf edge and less in fog.
rng = np.random.default_rng(42)
n_trips = 500
route = rng.choice(["Bay", "Open sea", "Shelf edge"], n_trips, p=[0.35, 0.35, 0.30])
departure = rng.choice(["Morning", "Midday", "Evening"], n_trips, p=[0.40, 0.35, 0.25])
sea_state = rng.choice(["Calm", "Moderate", "Rough"], n_trips, p=[0.35, 0.40, 0.25])
visibility = rng.choice(["Clear", "Hazy", "Foggy"], n_trips, p=[0.45, 0.35, 0.20])
seen_chance = np.select([route == "Shelf edge", route == "Open sea"], [0.85, 0.66], default=0.50)
seen_chance = seen_chance + 0.05 * (visibility == "Clear") - 0.10 * (visibility == "Foggy")
whales = np.where(rng.random(n_trips) < seen_chance, "Seen", "Not seen")
df = pd.DataFrame(dict(zip(DIMENSIONS, [route, departure, sea_state, visibility, whales], strict=True)))

# Plot: reads only df and the constants above
data = df[DIMENSIONS].dropna().astype(str)
total = len(data)
color_dim = DIMENSIONS[0]
pairs = list(zip(DIMENSIONS[:-1], DIMENSIONS[1:], strict=True))

# Category order per axis: the first axis sorted, every later one by the mean position its observations
# hold on the axis before it (the barycenter heuristic), which keeps ribbon crossings low
orders = {color_dim: sorted(data[color_dim].unique())}
for left, right in pairs:
    share = data[left].value_counts().reindex(orders[left])
    center = share.cumsum() - share / 2
    orders[right] = list(data[left].map(center).groupby(data[right]).mean().sort_values().index)
counts = {dim: data[dim].value_counts().reindex(orders[dim]) for dim in DIMENSIONS}
above = {dim: counts[dim].cumsum() - counts[dim] for dim in DIMENSIONS}  # observations above each segment
rank = {dim: pd.Series(range(len(orders[dim])), index=orders[dim]) for dim in DIMENSIONS}

levels = orders[color_dim]
ribbon_colors = {level: IMPRINT[i % len(IMPRINT)] for i, level in enumerate(levels)}

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)

# Axis bars: one stacked count bar per dimension, one segment per category, top to bottom in layout order;
# the first dimension's segments carry the ribbon colors and so name them
segments = data.melt(value_vars=DIMENSIONS, var_name="dimension", value_name="category")
segments["segment"] = segments["dimension"] + " · " + segments["category"]
segment_colors = {
    f"{dim} · {cat}": ribbon_colors[cat] if dim == color_dim else INK_SOFT for dim in DIMENSIONS for cat in orders[dim]
}
sns.histplot(
    data=segments,
    x="dimension",
    hue="segment",
    hue_order=list(segment_colors),
    palette=segment_colors,
    multiple="stack",
    shrink=BAR_WIDTH,
    alpha=1,
    edgecolor=PAGE_BG,
    linewidth=1.2,
    legend=False,
    zorder=2,
    ax=ax,
)

# Ribbons: one closed band per combination of neighboring categories and ribbon color, its width the
# number of observations it carries, stacked inside each segment by color so every color keeps its place
codes = [Path.MOVETO, *[Path.CURVE4] * 3, Path.LINETO, *[Path.CURVE4] * 3, Path.CLOSEPOLY]
for i, (left, right) in enumerate(pairs):
    keys = list(dict.fromkeys([color_dim, left, right]))
    flows = data.groupby(keys).size().rename("n").reset_index()
    for dim in keys:
        flows[f"rank {dim}"] = flows[dim].map(rank[dim])
    flows = flows.sort_values([f"rank {left}", f"rank {color_dim}", f"rank {right}"])
    flows["start"] = flows[left].map(above[left]) + flows.groupby(left)["n"].cumsum() - flows["n"]
    flows = flows.sort_values([f"rank {right}", f"rank {color_dim}", f"rank {left}"])
    flows["end"] = flows[right].map(above[right]) + flows.groupby(right)["n"].cumsum() - flows["n"]
    x0, x1 = i + BAR_WIDTH / 2, i + 1 - BAR_WIDTH / 2
    mid = (x0 + x1) / 2
    for start, end, n, level in zip(flows["start"], flows["end"], flows["n"], flows[color_dim], strict=True):
        top0, top1 = total - start, total - end
        vertices = [(x0, top0), (mid, top0), (mid, top1), (x1, top1)]
        vertices += [(x1, top1 - n), (mid, top1 - n), (mid, top0 - n), (x0, top0 - n), (x0, top0)]
        band = PathPatch(Path(vertices, codes), facecolor=ribbon_colors[level], edgecolor="none", alpha=RIBBON_ALPHA)
        ax.add_patch(band)

# Category labels inside their segments, where no ribbon runs: page-colored on the soft-ink bars; on the
# ribbon colors, which are the same in both themes, dark ink on light fills and light ink on dark fills
for i, dim in enumerate(DIMENSIONS):
    for cat, y in (total - above[dim] - counts[dim] / 2).items():
        if dim == color_dim:
            red, green, blue = to_rgb(ribbon_colors[cat])
            label_color = "#1A1A17" if 0.2126 * red + 0.7152 * green + 0.0722 * blue > 0.42 else "#FAF8F1"
        else:
            label_color = PAGE_BG
        ax.text(i, y, cat, ha="center", va="center", fontsize=7.5, color=label_color, zorder=5)

# Style: dimension names head their axes; only segment lengths and ribbon widths carry counts
ax.set_title(
    "Whale-Watching Trips · parallel-categories-basic · python · seaborn · anyplot.ai",
    fontsize=12,
    fontweight="medium",
    pad=10,
)
ax.xaxis.set_ticks_position("top")
ax.tick_params(axis="x", length=0, labelsize=10, labelcolor=INK, pad=4)
ax.set_xlabel("")
ax.set_yticks([])
ax.set_ylabel("")
ax.set_xlim(-BAR_WIDTH, len(DIMENSIONS) - 1 + BAR_WIDTH)
ax.set_ylim(0, total)
sns.despine(ax=ax, left=True, bottom=True)

fig.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
