"""anyplot.ai
pictogram-basic: Pictogram Chart (Isotype Visualization)
Library: letsplot 4.10.1 | Python 3.13.13
Quality: pending | Updated: 2026-06-03
"""

import math
import os

import pandas as pd
from lets_plot import *


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: position 1 carries every icon of the basic pictogram
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
COUNTRY = "Country"  # role: category
PRODUCTION = "Production (thousand MT)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("coffee.csv")
df = pd.DataFrame(
    {COUNTRY: ["Brazil", "Vietnam", "Colombia", "Indonesia", "Ethiopia"], PRODUCTION: [45, 32, 14, 11, 8]}
)

# Plot: reads only df and the constants above
df = df.dropna(subset=[PRODUCTION]).reset_index(drop=True)
n_rows = len(df)
top = df[PRODUCTION].max()
unit = 10 ** math.floor(math.log10(top)) / 2  # one icon stands for this many units
ICON = 0.8  # icon edge in data units, same width and height for every icon

# One square per full unit; the remainder is one square cut to its fraction of the width
icons = []
for i, value in enumerate(df[PRODUCTION]):
    y = n_rows - i  # first row on top, row 0 left for the legend
    full, remainder = divmod(value / unit, 1)
    for k in range(int(full)):
        icons.append((k, y, ICON))
    if remainder > 1e-9:
        icons.append((int(full), y, ICON * remainder))
icon_df = pd.DataFrame(icons, columns=["col", "row", "width"])
icon_df["xmin"] = icon_df["col"] + (1 - ICON) / 2
icon_df["xmax"] = icon_df["xmin"] + icon_df["width"]
icon_df["ymin"] = icon_df["row"] - ICON / 2
icon_df["ymax"] = icon_df["row"] + ICON / 2

n_cols = math.ceil(top / unit)
label_df = pd.DataFrame(
    {"x": n_cols + 0.2, "y": [n_rows - i for i in range(n_rows)], "label": [f"{v:g}k MT" for v in df[PRODUCTION]]}
)

# Legend: the same square as the rows, then the unit value it stands for
legend_icon = pd.DataFrame(
    {"xmin": [(1 - ICON) / 2], "xmax": [(1 + ICON) / 2], "ymin": [-ICON / 2], "ymax": [ICON / 2]}
)
legend_text = pd.DataFrame({"x": [1.1], "y": [0.0], "label": [f"= {unit:g}k MT of coffee production"]})

title = "pictogram-basic · python · letsplot · anyplot.ai"

plot = (
    ggplot()
    + geom_rect(
        aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
        data=icon_df,
        fill=IMPRINT_PALETTE[0],
        color=PAGE_BG,
        size=0.5,
        tooltips="none",
    )
    + geom_rect(
        aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
        data=legend_icon,
        fill=IMPRINT_PALETTE[0],
        color=PAGE_BG,
        size=0.5,
    )
    + geom_text(aes(x="x", y="y", label="label"), data=label_df, size=6, color=INK_SOFT, hjust=0, fontface="bold")
    + geom_text(aes(x="x", y="y", label="label"), data=legend_text, size=6, color=INK_SOFT, hjust=0)
    + scale_y_continuous(
        breaks=[n_rows - i for i in range(n_rows)], labels=list(df[COUNTRY]), limits=[-0.7, n_rows + 0.6], expand=[0, 0]
    )
    + scale_x_continuous(limits=[0, n_cols + 2.2], expand=[0, 0])
    + labs(x="", y="", title=title, subtitle=f"{PRODUCTION}: each icon stands for {unit:g} thousand MT")
    + ggsize(800, 450)
    + theme_minimal()
    + theme(
        plot_title=element_text(size=16, face="bold", color=INK),
        plot_subtitle=element_text(size=12, color=INK_SOFT),
        axis_title=element_blank(),
        axis_text_y=element_text(size=12, face="bold", color=INK),
        axis_text_x=element_blank(),
        axis_ticks=element_blank(),
        panel_grid=element_blank(),
        legend_position="none",
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG, size=0),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG, size=0),
    )
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
