"""anyplot.ai
icicle-basic: Basic Icicle Chart
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-21
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"

# Imprint palette: all eight positions, one per hierarchy level in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
NAME = "name"  # role: name
PARENT = "parent"  # role: parent
VALUE = "value"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("files.csv")
# File system hierarchy: only the leaves carry a size (in GB); the root has an empty parent
df = pd.DataFrame(
    {
        NAME: [
            "root",
            "Documents",
            "Photos",
            "Code",
            "Projects",
            "Archive",
            "Work_Docs",
            "Personal",
            "Vacation",
            "Family",
            "website",
            "analytics",
            "mobile-app",
            "Backup_2024",
        ],
        PARENT: [
            "",
            "root",
            "root",
            "root",
            "root",
            "root",
            "Documents",
            "Documents",
            "Photos",
            "Photos",
            "Code",
            "Code",
            "Code",
            "Archive",
        ],
        VALUE: [None, None, None, None, 15, None, 12, 13, 8, 12, 10, 12, 8, 10],
    }
)

# Plot: reads only df and the constants above
# A parent named only in the parent column has no row of its own: add it at the top level
tree = df.set_index(NAME)
absent = sorted(set(tree[PARENT]) - set(tree.index) - {""})
tree = pd.concat([tree, pd.DataFrame({PARENT: [""] * len(absent), VALUE: [None] * len(absent)}, index=absent)])

# Every parent's value is the sum of its children, so each rectangle spans exactly its value
is_parent = tree.index.isin(tree[PARENT])
total = tree[VALUE].astype(float).fillna(0)
level = pd.Series(0, index=tree.index)
for _ in range(len(tree)):
    child_sum = total.groupby(tree[PARENT]).sum().reindex(tree.index).fillna(0)
    total = total.where(~is_parent, child_sum)
    level = tree[PARENT].map(level).add(1).fillna(0).astype(int)

colors = [IMPRINT_PALETTE[n % len(IMPRINT_PALETTE)] for n in level]

# Label ink: dark or light, whichever contrasts more with the fill (same in both themes)
rgb = np.array([[int(c[i : i + 2], 16) for i in (1, 3, 5)] for c in colors]) / 255
linear = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
lum = linear @ np.array([0.2126, 0.7152, 0.0722])
label_ink = np.where((lum + 0.05) / 0.0662 > 0.99 / (lum + 0.05), "#1A1A17", "#FAF8F1")

fig = go.Figure(
    go.Icicle(
        labels=tree.index,
        parents=tree[PARENT],
        values=total,
        branchvalues="total",
        marker={"colors": colors, "line": {"color": PAGE_BG, "width": 1.5}},
        textposition="middle center",
        textfont={"size": 10, "color": label_ink},
        leaf={"opacity": 1},
        hovertemplate=f"<b>%{{label}}</b><br>{VALUE}: %{{value}}<extra></extra>",
    )
)

fig.update_layout(
    title={
        "text": "icicle-basic · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    autosize=False,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK, "family": "Arial, sans-serif"},
    uniformtext={"minsize": 10, "mode": "hide"},
    margin={"l": 40, "r": 40, "t": 80, "b": 40},
    showlegend=False,
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
