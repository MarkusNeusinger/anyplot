"""anyplot.ai
heatmap-clustered: Clustered Heatmap
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: pending | Updated: 2026-12-19
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from matplotlib.patches import Patch
from matplotlib.ticker import FixedLocator, FuncFormatter
from scipy.cluster.hierarchy import dendrogram, linkage


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint sequential ramp for fields (cells that fill the plot), stops per theme
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)

# in the order the groups appear in the data, matching Imprint positions 2, 4, 5, 6; the rest of the palette follows
GROUP_PALETTE = ["#C475FD", "#BD8233", "#AE3030", "#2ABCCD", "#4467A3", "#954477", "#99B314", "#009E73"]

# Columns: set these to the columns of your long table, one row per species and site cell
SPECIES = "species"  # role: y
SITE = "site"  # role: x
COUNT = "Birds counted"  # role: value
FEEDING_GROUP = "Feeding group"  # role: row_group

# Data: replace this block with your own long table, for example df = pd.read_csv("counts.csv")
rng = np.random.default_rng(7)
species_by_group = {
    "Surface feeder": ["Teal", "Mallard", "Wigeon", "Gadwall", "Shoveler", "Pintail", "Mute Swan"],
    "Diving duck": ["Pochard", "Tufted Duck", "Goldeneye", "Scaup", "Ring-necked Duck", "Ruddy Duck", "Common Scoter"],
    "Wader": ["Dunlin", "Redshank", "Lapwing", "Curlew", "Snipe", "Avocet", "Knot"],
    "Fish eater": ["Cormorant", "Grey Heron", "Little Egret", "Great Crested Grebe", "Goosander", "Smew", "Merganser"],
}
sites_by_habitat = {
    "lake": ["Alder Mere", "Brindle Water", "Corran Loch", "Dunmore Pit"],
    "mudflat": ["Eastry Flats", "Foxholm Sands", "Gull Bay", "Harrow Estuary"],
    "marsh": ["Ivel Fen", "Juniper Carr", "Kettle Marsh", "Linnet Levels"],
    "river": ["Marlow Weir", "Netley Reach", "Orrin Bend", "Pellam Ford"],
}
# Mean log10(count + 1) of each feeding group in each habitat, plus a shared habitat pull between groups
affinity = {
    "Surface feeder": {"lake": 1.6, "mudflat": 0.9, "marsh": 2.4, "river": 1.2},
    "Diving duck": {"lake": 2.4, "mudflat": 0.4, "marsh": 1.2, "river": 0.8},
    "Wader": {"lake": 0.5, "mudflat": 2.5, "marsh": 1.4, "river": 0.3},
    "Fish eater": {"lake": 1.8, "mudflat": 0.9, "marsh": 0.6, "river": 2.0},
}
site_names = [s for names in sites_by_habitat.values() for s in names]
site_habitat = [h for h, names in sites_by_habitat.items() for _ in names]
site_effect = rng.normal(0, 0.25, len(site_names))
rows = []
for group, names in species_by_group.items():
    for name in names:
        species_effect = rng.normal(0, 0.3)
        habitat_noise = {h: rng.normal(0, 0.35) for h in sites_by_habitat}
        for site, habitat, effect in zip(site_names, site_habitat, site_effect, strict=True):
            log_count = affinity[group][habitat] + habitat_noise[habitat] + species_effect + effect
            log_count += rng.normal(0, 0.3)
            count = int(round(10**log_count - 1)) if log_count > 0.35 else 0
            rows.append({SPECIES: name, SITE: site, COUNT: min(count, 1500), FEEDING_GROUP: group})
df = pd.DataFrame(rows)

# Plot: Ward linkage on log(count + 1), rows and columns reordered by the dendrograms
df["log_count"] = np.log1p(df[COUNT])
table = df.pivot_table(index=SPECIES, columns=SITE, values="log_count", sort=False, dropna=False)
group_of = df.drop_duplicates(SPECIES).set_index(SPECIES)[FEEDING_GROUP]
matrix = table.to_numpy(dtype=float)
filled = np.where(np.isnan(matrix), np.nanmean(matrix), matrix)
row_linkage = linkage(filled, method="ward", metric="euclidean")
col_linkage = linkage(filled.T, method="ward", metric="euclidean")
row_order = dendrogram(row_linkage, no_plot=True)["leaves"]
col_order = dendrogram(col_linkage, no_plot=True)["leaves"]
clustered = table.iloc[row_order, col_order]
group_order = group_of.loc[clustered.index]
GROUP_COLORS = {name: GROUP_PALETTE[i] for i, name in enumerate(group_of.unique())}
vmax = np.nanmax(clustered.to_numpy(dtype=float))

fig = plt.figure(figsize=(6, 6), dpi=400, facecolor=PAGE_BG)
gs = fig.add_gridspec(
    2,
    3,
    width_ratios=[0.2, 0.025, 1],
    height_ratios=[0.17, 1],
    wspace=0.01,
    hspace=0.01,
    left=0.03,
    right=0.66,
    top=0.92,
    bottom=0.17,
)

# Column dendrogram (top) — dendrogram leaves sit at 5, 15, 25, … in its own units
ax_col = fig.add_subplot(gs[0, 2])
dendrogram(col_linkage, ax=ax_col, color_threshold=0, above_threshold_color=INK_SOFT)
ax_col.set_xlim(0, 10 * len(col_order))

# Row dendrogram (left) — leaf order flipped so it reads top-down like the heatmap rows
ax_row = fig.add_subplot(gs[1, 0])
dendrogram(row_linkage, ax=ax_row, orientation="left", color_threshold=0, above_threshold_color=INK_SOFT)
ax_row.set_ylim(10 * len(row_order), 0)

for ax in (ax_col, ax_row):
    ax.set_facecolor(PAGE_BG)
    ax.set_xticks([])
    ax.set_yticks([])
    for line in ax.collections:
        line.set_linewidth(0.9)
    for spine in ax.spines.values():
        spine.set_visible(False)

# Feeding-group strip between the row tree and the matrix, one cell per row
ax_strip = fig.add_subplot(gs[1, 1])
ax_strip.imshow([[to_rgb(c)] for c in group_order.map(GROUP_COLORS)], aspect="auto", interpolation="nearest")
ax_strip.set_xticks([])
ax_strip.set_yticks(np.arange(len(group_order) + 1) - 0.5, minor=True)
ax_strip.grid(which="minor", axis="y", color=PAGE_BG, linewidth=1.0)
ax_strip.tick_params(which="both", length=0, labelleft=False)
for spine in ax_strip.spines.values():
    spine.set_visible(False)

# Heatmap (center): color on log(count + 1)
ax_heat = fig.add_subplot(gs[1, 2])
ax_heat.set_facecolor(PAGE_BG)
im = ax_heat.imshow(clustered.to_numpy(dtype=float), cmap=imprint_seq, aspect="auto", vmin=0, vmax=vmax)
ax_heat.set_xticks(np.arange(clustered.shape[1]), clustered.columns, rotation=45, ha="right")
ax_heat.set_yticks(np.arange(clustered.shape[0]), clustered.index)
ax_heat.yaxis.tick_right()
ax_heat.tick_params(axis="both", length=0, labelsize=8, colors=INK_SOFT, pad=3)
ax_heat.set_xticks(np.arange(clustered.shape[1] + 1) - 0.5, minor=True)
ax_heat.set_yticks(np.arange(clustered.shape[0] + 1) - 0.5, minor=True)
ax_heat.grid(which="minor", color=PAGE_BG, linewidth=1.0)
ax_heat.tick_params(which="minor", length=0)
for spine in ax_heat.spines.values():
    spine.set_visible(False)

# Colorbar — right of the species labels, spanning the heatmap height; ticks at counts 0, 10, 100, 1,000
heat_box = ax_heat.get_position()
ax_cbar = fig.add_axes([0.91, heat_box.y0, 0.025, heat_box.height])
cbar = fig.colorbar(im, cax=ax_cbar)
cbar.set_label(f"{COUNT} (log scale)", fontsize=10, color=INK)
cbar.ax.yaxis.set_major_locator(FixedLocator(np.log1p([0, 10, 100, 1000])))
cbar.ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{np.expm1(v):,.0f}"))
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT, length=0)
cbar.outline.set_visible(False)

# Legend for the strip, beside the column tree and above the species labels
fig.legend(
    handles=[Patch(facecolor=color, edgecolor="none", label=name) for name, color in GROUP_COLORS.items()],
    title=FEEDING_GROUP,
    loc="upper left",
    bbox_to_anchor=(heat_box.x1 + 0.03, heat_box.y1 + 0.15),
    fontsize=8,
    title_fontsize=9,
    frameon=False,
    labelspacing=0.3,
    labelcolor=INK_SOFT,
    alignment="left",
).get_title().set_color(INK)

# Title
fig.suptitle(
    "heatmap-clustered · python · matplotlib · anyplot.ai", fontsize=12, fontweight="medium", color=INK, y=0.97
)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
