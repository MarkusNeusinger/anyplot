""" anyplot.ai
stem-leaf-basic: Stem-and-Leaf Plot for Small Numeric Samples
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-23
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint palette position 1 — a single sample uses it alone

sns.set_theme(
    style="ticks",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK,
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Columns: set these to your table's column names
MUON_COUNT = "Muon counts per minute"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("muon_counts.csv")
np.random.seed(42)
df = pd.DataFrame({MUON_COUNT: np.random.poisson(lam=64, size=48)})

# Plot: reads only df and the constants above
values = df[MUON_COUNT].dropna().to_numpy(dtype=float)
span = (values.max() - values.min()) or abs(values.max()) or 1.0
leaf_unit = 10.0 ** (np.floor(np.log10(span)) - 1)
in_units = np.sort(np.round(values / leaf_unit).astype(int))  # values finer than the leaf unit are rounded

leaves = pd.DataFrame({"Stem": in_units // 10, "Leaf": (in_units % 10).astype(str)})
leaves["Position"] = leaves.groupby("Stem").cumcount()  # sorted outward, smallest leaf first
stems = np.arange(leaves["Stem"].min(), leaves["Stem"].max() + 1)  # empty stems keep their row
longest = int(leaves["Position"].max()) + 1

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)
sns.scatterplot(
    data=leaves,
    x="Position",
    y="Stem",
    style="Leaf",
    markers={str(d): f"${d}$" for d in range(10)},
    color=BRAND,
    s=260,
    linewidth=0,
    legend=False,
    ax=ax,
)

# Style: the left spine is the vertical line between stems and leaves
ax.set_yticks(stems, [str(s) for s in stems])
ax.set_ylim(stems[-1] + 0.7, stems[0] - 0.7)
ax.set_xlim(-0.9, max(longest, 8) + 0.4)
ax.set_xticks([])
ax.tick_params(axis="y", length=0, labelsize=16, pad=14)
sns.despine(ax=ax, top=True, right=True, bottom=True)
ax.spines["left"].set_color(INK)
ax.spines["left"].set_linewidth(2.2)
ax.set_xlabel(f"Leaves (leaf unit = {leaf_unit:g}), one digit per value", fontsize=10, color=INK)
ax.set_ylabel(f"Stem (units of {10 * leaf_unit:g})", fontsize=10, color=INK)

key_units = int(in_units[len(in_units) // 2])
ax.text(
    0.99,
    0.03,
    f"Key: {key_units // 10} | {key_units % 10} = {key_units * leaf_unit:g} ({MUON_COUNT.lower()})",
    transform=ax.transAxes,
    ha="right",
    va="bottom",
    fontsize=10,
    color=INK_SOFT,
    bbox={"boxstyle": "round,pad=0.5", "facecolor": ELEVATED_BG, "edgecolor": INK_SOFT, "linewidth": 0.8},
)

title = f"{MUON_COUNT} · stem-leaf-basic · python · seaborn · anyplot.ai"
ax.set_title(title, fontsize=max(8, round(12 * min(1.0, 67 / len(title)))), fontweight="medium", color=INK)

# Save
plt.tight_layout()
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
