""" anyplot.ai
heatmap-missingness: Missing Data Matrix (Nullity Matrix)
Library: seaborn 0.13.2 | Python 3.14.11
Quality: 88/100 | Created: 2026-12-23
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch
from matplotlib.transforms import blended_transform_factory


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: present cells take the brand green, missing cells stay empty (page colour)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
BRAND = IMPRINT_PALETTE[0]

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
        "legend.facecolor": ELEVATED_BG,
        "legend.edgecolor": INK_SOFT,
    },
)

# Constants
COMPLETE_SHARE = 100  # a variable with this share of present values (%) has no gaps

# Columns: set these to your table's column names
RECORD = "Catalogue record"  # role: record
VARIABLES = [
    "Accession no.",
    "Object type",
    "Material",
    "Period",
    "Findspot",
    "Excavation year",
    "Stratigraphic layer",
    "Height (cm)",
    "Weight (g)",
    "Condition grade",
    "Last inspected",
]  # role: variable_

# Data: replace this block with your own table, for example df = pd.read_csv("collection.csv")
np.random.seed(42)
n_records = 200
object_types = ["Amphora sherd", "Coin", "Fibula", "Oil lamp", "Loom weight", "Spindle whorl", "Figurine"]
materials = ["Ceramic", "Bronze", "Silver", "Bone", "Glass", "Iron"]
periods = ["Iron Age", "Roman", "Late Roman", "Early Medieval"]
trenches = ["Trench A", "Trench B", "Trench C", "Trench D", "Surface find"]
df = pd.DataFrame(
    {
        RECORD: np.arange(1, n_records + 1),
        VARIABLES[0]: [f"MUS-{1987 + i // 40}-{i % 40 + 1:03d}" for i in range(n_records)],
        VARIABLES[1]: np.random.choice(object_types, n_records),
        VARIABLES[2]: np.random.choice(materials, n_records),
        VARIABLES[3]: np.random.choice(periods, n_records),
        VARIABLES[4]: np.random.choice(trenches, n_records),
        VARIABLES[5]: np.random.randint(1961, 2019, n_records).astype(float),
        VARIABLES[6]: np.random.randint(1, 14, n_records).astype(float),
        VARIABLES[7]: np.round(np.random.lognormal(1.6, 0.6, n_records), 1),
        VARIABLES[8]: np.round(np.random.lognormal(3.5, 1.0, n_records), 0),
        VARIABLES[9]: np.random.randint(0, 5, n_records).astype(float),  # grade 0 is a value, not a gap
        VARIABLES[10]: pd.date_range("2021-01-04", periods=n_records, freq="3D"),
    }
).astype({VARIABLES[10]: object})
# Scattered gaps: each variable loses a few records at random; the accession number stays complete
gap_rates = [0.0, 0.02, 0.06, 0.12, 0.05, 0.08, 0.15, 0.10, 0.18, 0.04, 0.22]
for variable, rate in zip(VARIABLES, gap_rates, strict=True):
    df.loc[np.random.rand(n_records) < rate, variable] = np.nan
# One block of records entered from a legacy card index without the excavation context
df.loc[118:143, [VARIABLES[4], VARIABLES[5], VARIABLES[6], VARIABLES[8]]] = np.nan

# Plot: reads only df and the constants above
presence = df[VARIABLES].notna().astype(int)
present_share = presence.mean() * 100
present_per_record = presence.sum(axis=1)
n_rows, n_cols = presence.shape
row_centres = np.arange(n_rows) + 0.5

fig, (ax, ax_spark) = plt.subplots(
    1, 2, figsize=(8, 4.5), dpi=400, sharey=True, gridspec_kw={"width_ratios": [12, 1.3]}
)

sns.heatmap(
    presence,
    cmap=ListedColormap([PAGE_BG, BRAND]),
    vmin=0,
    vmax=1,
    cbar=False,
    xticklabels=True,
    yticklabels=False,
    ax=ax,
)

# Thin page-coloured rules keep neighbouring variables apart
for boundary in range(1, n_cols):
    ax.axvline(boundary, color=PAGE_BG, linewidth=2.2)
for spine in ax.spines.values():
    spine.set_visible(True)
    spine.set_color(INK_SOFT)
    spine.set_linewidth(0.8)

# Share of present values printed above each column
top_edge = blended_transform_factory(ax.transData, ax.transAxes)
for j, share in enumerate(present_share):
    ax.text(
        j + 0.5,
        1.015,
        f"{share:.0f}%",
        transform=top_edge,
        ha="center",
        va="bottom",
        fontsize=8,
        fontweight="bold" if share >= COMPLETE_SHARE else "normal",
        color=INK if share >= COMPLETE_SHARE else INK_SOFT,
    )

# Record ticks in table order, thinned by a step that comes from the row count
tick_step = max(1, int(round(n_rows / 8, -1)))
tick_rows = np.arange(0, n_rows, tick_step)
ax.set_yticks(tick_rows + 0.5, df[RECORD].iloc[tick_rows].to_numpy())
ax.tick_params(axis="y", labelsize=8, length=0)
ax.tick_params(axis="x", labelsize=8, length=0, rotation=30)
plt.setp(ax.get_xticklabels(), ha="right", rotation_mode="anchor", color=INK)
ax.set_xlabel("")
ax.set_ylabel(f"{RECORD} (table order)", fontsize=10)

# Sparkline: how many variables each record has filled in
sns.lineplot(
    x=present_per_record.to_numpy(),
    y=row_centres,
    orient="y",
    sort=False,
    estimator=None,
    color=BRAND,
    linewidth=1.2,
    ax=ax_spark,
)
ax_spark.set_xlim(0, n_cols + 0.5)
ax_spark.set_xticks([0, n_cols])
ax_spark.tick_params(axis="x", labelsize=8, length=0)
ax_spark.tick_params(axis="y", length=0)
ax_spark.set_xlabel("Filled\nper record", fontsize=8, color=INK_SOFT)
ax_spark.xaxis.grid(True, color=INK, alpha=0.12, linewidth=0.6)
sns.despine(ax=ax_spark, left=True, top=True, right=True)
ax_spark.spines["bottom"].set(color=INK_SOFT, linewidth=0.8)

# Legend naming both states
fig.legend(
    handles=[
        Patch(facecolor=BRAND, edgecolor=INK_SOFT, linewidth=0.6, label="Present"),
        Patch(facecolor=PAGE_BG, edgecolor=INK_SOFT, linewidth=0.6, label="Missing"),
    ],
    title="Cell state",
    title_fontsize=8,
    loc="upper left",
    bbox_to_anchor=(0.865, 0.86),
    fontsize=8,
    frameon=False,
    handlelength=1.4,
    alignment="left",
)

title = "Museum Object Catalogue · heatmap-missingness · python · seaborn · anyplot.ai"
ax.set_title(
    title, fontsize=max(8, round(12 * min(1, 67 / len(title)))), fontweight="medium", color=INK, loc="left", pad=22
)

# Save: fixed margins, because tight_layout cannot lay out the shared-axis pair
fig.subplots_adjust(left=0.075, right=0.855, top=0.865, bottom=0.2, wspace=0.04)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
