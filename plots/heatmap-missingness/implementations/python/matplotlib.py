""" anyplot.ai
heatmap-missingness: Missing Data Matrix (Nullity Matrix)
Library: matplotlib 3.11.2 | Python 3.14.11
Quality: 90/100 | Created: 2026-12-23
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import ListedColormap, to_rgba
from matplotlib.patches import Patch
from matplotlib.ticker import MaxNLocator


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint palette position 1 — the single "present" state
MISSING = to_rgba(INK, 0.10)  # an empty cell: a faint ink track, so the column stays readable

# Columns: set these to your table's column names
RECORD = "Survey record"  # role: record
VARIABLES = [
    "Inspection date",
    "Year built",
    "Floor area (m²)",
    "Basement",
    "Wall type",
    "Roof condition",
    "Insulation (cm)",
    "Heating system",
    "Energy rating",
    "Last renovation",
]  # role: variable_

# Data: replace this block with your own table, for example df = pd.read_csv("building_survey.csv")
np.random.seed(42)
n_records = 200
dates = pd.date_range("2026-03-02", periods=n_records, freq="8h").normalize()
year_built = np.random.randint(1928, 2024, n_records).astype(float)
survey = pd.DataFrame(
    {
        "Inspection date": dates,
        "Year built": year_built,
        "Floor area (m²)": np.round(np.random.lognormal(4.7, 0.3, n_records)),
        "Basement": np.random.rand(n_records) < 0.45,
        "Wall type": np.random.choice(["Brick", "Timber frame", "Concrete block", "Stone"], n_records),
        "Roof condition": np.random.choice(["Good", "Fair", "Poor"], n_records, p=[0.5, 0.35, 0.15]),
        "Insulation (cm)": np.random.choice([0, 5, 10, 15, 20, 25], n_records).astype(float),
        "Heating system": np.random.choice(["Gas boiler", "Heat pump", "District heat", "Oil"], n_records),
        "Energy rating": np.random.choice(list("ABCDEFG"), n_records),
        "Last renovation": np.clip(year_built + np.random.randint(5, 60, n_records), None, 2026),
    }
).astype(object)
scattered_rate = {
    "Year built": 0.03,
    "Floor area (m²)": 0.02,
    "Basement": 0.04,
    "Wall type": 0.05,
    "Roof condition": 0.04,
    "Insulation (cm)": 0.06,
    "Heating system": 0.03,
    "Energy rating": 0.07,
    "Last renovation": 0.30,
}
for column, rate in scattered_rate.items():
    survey.loc[np.random.rand(n_records) < rate, column] = None
# A crew whose tablet lost its energy-audit form: records 121–146 miss four fields at once
survey.loc[120:145, ["Roof condition", "Insulation (cm)", "Heating system", "Energy rating"]] = None
survey.insert(0, RECORD, np.arange(1, n_records + 1))
df = survey[[RECORD, *VARIABLES]]

# Plot: reads only df and the constants above
present = df[VARIABLES].notna().to_numpy()
present_share = present.mean(axis=0)
present_per_record = present.sum(axis=1)
records = df[RECORD].to_numpy()
n_vars = len(VARIABLES)

# Cell edges: records keep table order from top to bottom, one column per variable
x_edges = np.arange(n_vars + 1)
y_edges = np.concatenate([records - 0.5, [records[-1] + 0.5]]) if len(records) else np.array([0.0, 1.0])

fig, (ax, ax_spark) = plt.subplots(
    1,
    2,
    figsize=(8, 4.5),
    dpi=400,
    facecolor=PAGE_BG,
    sharey=True,
    gridspec_kw={"width_ratios": [8.6, 1.0], "wspace": 0.04},
)
ax.set_facecolor(PAGE_BG)
ax_spark.set_facecolor(PAGE_BG)

ax.pcolormesh(
    x_edges, y_edges, present.astype(float), cmap=ListedColormap([MISSING, BRAND]), vmin=0, vmax=1, shading="flat"
)
# Thin page-coloured gutters keep neighbouring variables apart
ax.vlines(x_edges[1:-1], y_edges[0], y_edges[-1], colors=PAGE_BG, linewidth=2.2)
ax.set_xlim(x_edges[0], x_edges[-1])
ax.set_ylim(y_edges[-1], y_edges[0])

# Variable names below the matrix, share of present values above each column
ax.set_xticks(x_edges[:-1] + 0.5, VARIABLES, rotation=28, ha="right", rotation_mode="anchor")
for i, share in enumerate(present_share):
    # Rounded down, so a column with a single gap never reads as 100%
    ax.text(
        i + 0.5,
        1.012,
        "100%" if share == 1 else f"{np.floor(share * 1000) / 10:.1f}%",
        transform=ax.get_xaxis_transform(),
        ha="center",
        va="bottom",
        fontsize=8,
        color=INK if share == present_share.min() or share == 1 else INK_SOFT,
        fontweight="bold" if share == 1 else "normal",
    )
ax.text(
    -0.012,
    1.012,
    "Present",
    transform=ax.transAxes,
    ha="right",
    va="bottom",
    fontsize=8,
    color=INK_SOFT,
    style="italic",
)

# Sparkline: how many variables each record holds
ax_spark.stairs(present_per_record, y_edges, orientation="horizontal", baseline=None, color=BRAND, linewidth=1.0)
ax_spark.set_xlim(0, n_vars)
ax_spark.set_xticks([0, n_vars])
ax_spark.set_title("Variables\npresent", fontsize=8, color=INK_SOFT, style="italic", pad=4)

# Style
title = "Building Survey Gaps · heatmap-missingness · python · matplotlib · anyplot.ai"
title_fontsize = max(8, round(12 * 67 / len(title))) if len(title) > 67 else 12
fig.suptitle(title, fontsize=title_fontsize, fontweight="medium", color=INK, x=0.47, y=0.975)
ax.set_ylabel(f"{RECORD} (table order)", fontsize=10, color=INK)
ax.yaxis.set_major_locator(MaxNLocator(nbins=10, integer=True))
for axis in (ax, ax_spark):
    axis.tick_params(axis="both", labelsize=8, colors=INK_SOFT, length=0, pad=4)
    for spine in axis.spines.values():
        spine.set_visible(False)
ax_spark.tick_params(axis="x", labelsize=7)
ax_spark.xaxis.grid(True, alpha=0.15, linewidth=0.6, color=INK)

legend = fig.legend(
    handles=[
        Patch(facecolor=BRAND, edgecolor=INK_SOFT, linewidth=0.5, label="Present"),
        Patch(facecolor=MISSING, edgecolor=INK_SOFT, linewidth=0.5, label="Missing (empty cell)"),
    ],
    loc="lower right",
    bbox_to_anchor=(0.985, 0.015),
    ncol=1,
    fontsize=8,
    frameon=True,
)
legend.get_frame().set_facecolor(ELEVATED_BG)
legend.get_frame().set_edgecolor(INK_SOFT)
legend.get_frame().set_linewidth(0.5)
plt.setp(legend.get_texts(), color=INK_SOFT)

fig.subplots_adjust(left=0.07, right=0.985, top=0.88, bottom=0.2)
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
