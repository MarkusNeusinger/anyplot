""" anyplot.ai
heatmap-cohort-retention: Cohort Retention Heatmap
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 85/100 | Updated: 2026-12-01
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap, to_rgb


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for colored cells (fields stops), light to dark per theme
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)

# Theme-aware seaborn style
sns.set_theme(
    style="white",
    rc={
        "figure.facecolor": PAGE_BG,
        "axes.facecolor": PAGE_BG,
        "axes.edgecolor": INK_SOFT,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK_SOFT,
        "ytick.color": INK_SOFT,
    },
)

# Constants
RETENTION_SCALE = (0, 100)  # retention is a percentage

# Columns: set these to your table's column names
COHORT = "Signup cohort"  # role: cohort
PERIOD = "Months since signup"  # role: period
RETENTION = "Retention (%)"  # role: retention_rate
COHORT_SIZE = "Cohort size (users)"  # role: cohort_size

# Data: replace this block with your own long table, one row per cohort and period
np.random.seed(42)
cohorts = ["Jan 2024", "Feb 2024", "Mar 2024", "Apr 2024", "May 2024", "Jun 2024", "Jul 2024", "Aug 2024"]
sizes = np.random.randint(800, 2800, size=len(cohorts))
# Deliberately varied decay rates for distinct cross-cohort comparison
base_decays = [0.88, 0.74, 0.82, 0.67, 0.79, 0.86, 0.71, 0.90]
rows = []
for i, cohort in enumerate(cohorts):
    retention = 100.0
    rows.append((cohort, 0, retention, sizes[i]))
    for period in range(1, len(cohorts) - i):
        noise = np.random.uniform(-0.02, 0.02)
        retention = round(retention * min(base_decays[i] + noise, 0.98), 1)
        rows.append((cohort, period, retention, sizes[i]))
df = pd.DataFrame(rows, columns=[COHORT, PERIOD, RETENTION, COHORT_SIZE])

# Plot: reads only df and the constants above
table = df.pivot_table(index=COHORT, columns=PERIOD, values=RETENTION, sort=False)
cohort_sizes = df.groupby(COHORT, sort=False)[COHORT_SIZE].first()
annot_strings = table.map(lambda v: "" if np.isnan(v) else f"{v:.0f}%")

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400)
fig.set_facecolor(PAGE_BG)
ax.set_facecolor(PAGE_BG)

sns.heatmap(
    table,
    mask=table.isna(),
    annot=annot_strings,
    fmt="",
    xticklabels=True,
    yticklabels=True,
    cmap=imprint_seq,
    vmin=RETENTION_SCALE[0],
    vmax=RETENTION_SCALE[1],
    linewidths=2.5,
    linecolor=PAGE_BG,
    ax=ax,
    annot_kws={"fontsize": 11, "fontweight": "bold"},
    cbar_kws={"label": RETENTION, "shrink": 0.7, "aspect": 20, "pad": 0.02},
)

# Each cell's text takes the page-light or page-dark ink that contrasts with the cell's color
for text, value in zip(ax.texts, table.to_numpy()[~table.isna().to_numpy()], strict=True):
    r, g, b = to_rgb(imprint_seq((value - RETENTION_SCALE[0]) / (RETENTION_SCALE[1] - RETENTION_SCALE[0])))
    luminance = 0.2126 * r + 0.7152 * g + 0.0722 * b
    text.set_color("#1A1A17" if luminance > 0.4 else "#FAF8F1")

# Style
y_labels = [f"{cohort}  (n={size:,})" for cohort, size in cohort_sizes.items()]
ax.set_yticklabels(y_labels, rotation=0, fontsize=9)
ax.set_xticklabels([f"Month {p}" for p in table.columns], rotation=0, fontsize=8)
ax.set_xlabel("Periods Since Signup", fontsize=10, labelpad=10)
ax.set_ylabel(COHORT, fontsize=10, labelpad=8)
ax.set_title("heatmap-cohort-retention · python · seaborn · anyplot.ai", fontsize=12, fontweight="medium", pad=14)

# Colorbar styling
cbar = ax.collections[0].colorbar
cbar.ax.tick_params(labelsize=8, colors=INK_SOFT)
cbar.set_label(RETENTION, fontsize=9, labelpad=8, color=INK)
cbar.outline.set_visible(False)

# Remove all spines; hide tick marks
sns.despine(ax=ax, top=True, right=True, bottom=True, left=True)
ax.tick_params(axis="both", length=0)

# Explicit layout control; no bbox_inches="tight" (canvas drift)
fig.subplots_adjust(left=0.235, right=0.90, top=0.91, bottom=0.14)

# Save
plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
plt.close()
