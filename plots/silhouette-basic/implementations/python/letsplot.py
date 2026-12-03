"""anyplot.ai
silhouette-basic: Silhouette Plot
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *
from sklearn.cluster import KMeans
from sklearn.datasets import load_iris
from sklearn.metrics import silhouette_samples


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"
GRID_MINOR = "rgba(26,26,23,0.05)" if THEME == "light" else "rgba(240,239,232,0.05)"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
GAP = 5  # empty rows between two cluster blocks

# Columns: set these to your table's column names
SAMPLES = "Sepal length (cm)"  # role: samples
CLUSTER = "Cluster"  # role: cluster_labels
SILHOUETTE = "Silhouette Coefficient"  # role: silhouette_values

# Data: replace this block with your own table, for example df = pd.read_csv("silhouettes.csv")
X = load_iris().data
labels = KMeans(n_clusters=3, random_state=42, n_init=10).fit_predict(X)
df = pd.DataFrame(
    {SAMPLES: X[:, 0], CLUSTER: [f"Cluster {k}" for k in labels], SILHOUETTE: silhouette_samples(X, labels)}
)

# Plot: reads only df and the constants above
df = df.sort_values([CLUSTER, SILHOUETTE]).reset_index(drop=True)
block = pd.factorize(df[CLUSTER])[0]
df["row"] = np.arange(len(df)) + block * GAP
avg_silhouette = df[SILHOUETTE].mean()

low = min(0.0, df[SILHOUETTE].min())
labels_df = df.groupby(CLUSTER, sort=False).agg(row=("row", "mean"), avg=(SILHOUETTE, "mean")).reset_index()
labels_df["label"] = [f"{c}\n(avg: {a:.2f})" for c, a in zip(labels_df[CLUSTER], labels_df["avg"])]
labels_df["x"] = low - 0.03
avg_label = pd.DataFrame(
    {"x": [avg_silhouette + 0.02], "row": [df["row"].min()], "label": [f"Avg: {avg_silhouette:.2f}"]}
)

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_grid_major_x=element_line(color=GRID, size=0.3),
    panel_grid_minor_x=element_line(color=GRID_MINOR, size=0.2),
    panel_grid_major_y=element_blank(),
    panel_grid_minor_y=element_blank(),
    axis_title=element_text(size=12, color=INK),
    axis_text_x=element_text(size=10, color=INK_SOFT),
    axis_text_y=element_blank(),
    axis_ticks_y=element_blank(),
    axis_line=element_line(color=INK_SOFT),
    plot_title=element_text(size=16, color=INK),
    legend_position="right",
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    legend_text=element_text(size=10, color=INK_SOFT),
    legend_title=element_text(size=12, color=INK),
)

plot = (
    ggplot(df, aes(x=SILHOUETTE, y="row", color=CLUSTER))
    + geom_segment(aes(xend=SILHOUETTE, yend="row"), x=0, size=1.0)
    + geom_vline(xintercept=avg_silhouette, color=INK_SOFT, linetype="dashed", size=0.8)
    + geom_text(aes(x="x", y="row", label="label"), data=labels_df, size=4, hjust=1, color=INK_SOFT)
    + geom_text(aes(x="x", y="row", label="label"), data=avg_label, size=4, hjust=0, vjust=0, color=INK_SOFT)
    + scale_color_manual(values=IMPRINT_PALETTE)
    + scale_x_continuous(limits=[low - 0.17, 1.0])
    + labs(
        x=SILHOUETTE,
        y="Sample Index (sorted within cluster)",
        title="silhouette-basic · python · letsplot · anyplot.ai",
    )
    + theme_minimal()
    + anyplot_theme
    + ggsize(800, 450)
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
