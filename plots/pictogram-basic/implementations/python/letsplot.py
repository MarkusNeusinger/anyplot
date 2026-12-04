"""anyplot.ai
pictogram-basic: Pictogram Chart (Isotype Visualization)
Library: letsplot 4.10.1 | Python 3.13.13
Quality: pending | Updated: 2026-06-03
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette — canonical order, first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
ICON_VALUE = 500  # one icon stands for this many units
RADIUS = 0.4  # icon radius in row-spacing units

# Columns: set these to your table's column names
COUNTRY = "Country"  # role: category
PRODUCTION = "Production (thousand metric tonnes)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("coffee.csv")
df = pd.DataFrame(
    {COUNTRY: ["Brazil", "Vietnam", "Colombia", "Indonesia", "Ethiopia"], PRODUCTION: [3700, 1800, 780, 700, 430]}
)

# Plot
df = df.dropna(subset=[PRODUCTION]).astype({PRODUCTION: float})
df = df.sort_values(PRODUCTION, ascending=False).reset_index(drop=True)
n_rows = len(df)
df["row"] = n_rows - 1 - df.index  # highest value at the top
icons = df[PRODUCTION] / ICON_VALUE
n_cols = int(np.ceil(icons.max()))

# One polygon per icon: a full circle, or only the left part of it for a fractional remainder
angle = np.linspace(0, 2 * np.pi, 72)
shapes = []
for k, (country, value, row) in enumerate(zip(df[COUNTRY], df[PRODUCTION], df["row"])):
    for col in range(int(np.ceil(icons[k]))):
        share = min(1.0, icons[k] - col)
        cut = np.linspace(-RADIUS, -RADIUS + 2 * RADIUS * share, 48)
        arc = np.sqrt(RADIUS**2 - cut**2)
        x = np.concatenate([cut, cut[::-1]]) + col if share < 1 else RADIUS * np.cos(angle) + col
        y = np.concatenate([arc, -arc[::-1]]) + row if share < 1 else RADIUS * np.sin(angle) + row
        shapes.append(
            pd.DataFrame(
                {
                    "x": x,
                    "y": y,
                    "icon": f"{country}-{col}",
                    COUNTRY: country,
                    PRODUCTION: value,
                    "share": share,
                    "col": col,
                    "row": row,
                }
            )
        )
icon_shapes = pd.concat(shapes, ignore_index=True)
partial = icon_shapes[icon_shapes["share"] < 1].drop_duplicates("icon")
ghost_shapes = pd.concat(
    [
        pd.DataFrame({"x": RADIUS * np.cos(angle) + p.col, "y": RADIUS * np.sin(angle) + p.row, "icon": p.icon})
        for p in partial.itertuples()
    ]
    or [pd.DataFrame({"x": [], "y": [], "icon": []})],
    ignore_index=True,
)

# Legend row: the same circle, one icon wide, with its unit value
legend_row = -1.2
legend_circle = pd.DataFrame({"x": RADIUS * np.cos(angle), "y": RADIUS * np.sin(angle) + legend_row, "icon": "legend"})
legend_text = pd.DataFrame(
    {"x": [RADIUS + 0.3], "y": [legend_row], "label": [f"= {ICON_VALUE:,} thousand metric tonnes"]}
)
value_labels = pd.DataFrame(
    {"x": [n_cols - 1 + 0.8] * n_rows, "y": df["row"], "label": [f"{v:,.0f} kt" for v in df[PRODUCTION]]}
)

title = "pictogram-basic · python · letsplot · anyplot.ai"
subtitle = f"Coffee production by country, 2023 — each icon represents {ICON_VALUE:,} thousand metric tonnes"

plot = (
    ggplot()
    + geom_polygon(aes(x="x", y="y", group="icon"), data=ghost_shapes, fill=PAGE_BG, color=INK_SOFT, size=0.8)
    + geom_polygon(
        aes(x="x", y="y", group="icon"),
        data=icon_shapes,
        fill=IMPRINT_PALETTE[0],
        color=PAGE_BG,
        size=0,
        tooltips=layer_tooltips().title(f"@{{{COUNTRY}}}").line(f"Production, thousand t|@{{{PRODUCTION}}}"),
    )
    + geom_polygon(aes(x="x", y="y", group="icon"), data=legend_circle, fill=IMPRINT_PALETTE[0], color=PAGE_BG, size=0)
    + geom_text(aes(x="x", y="y", label="label"), data=legend_text, size=6, color=INK_SOFT, hjust=0)
    + geom_text(aes(x="x", y="y", label="label"), data=value_labels, size=6, color=INK, hjust=0, fontface="bold")
    + scale_y_continuous(breaks=df["row"].tolist(), labels=df[COUNTRY].tolist(), expand=[0, 0])
    + scale_x_continuous(expand=[0, 0])
    + coord_fixed(xlim=[-0.7, n_cols + 1.6], ylim=[legend_row - 0.6, n_rows - 0.35])
    + labs(x="", y="", title=title, subtitle=subtitle)
    + theme_minimal()
    + theme(
        plot_title=element_text(size=16, face="bold", color=INK),
        plot_subtitle=element_text(size=12, color=INK_SOFT),
        axis_title=element_blank(),
        axis_text_y=element_text(size=13, face="bold", color=INK),
        axis_text_x=element_blank(),
        axis_ticks=element_blank(),
        panel_grid=element_blank(),
        legend_position="none",
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG, size=0),
        panel_background=element_rect(fill=PAGE_BG, size=0),
    )
)
plot = gggrid([plot]) + ggsize(800, 450) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
