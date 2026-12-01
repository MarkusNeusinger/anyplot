""" anyplot.ai
heatmap-periodic-table: Periodic Table Property Heatmap
Library: letsplot 4.11.0 | Python 3.14.10
Quality: 83/100 | Updated: 2026-12-01
"""

import os
from itertools import pairwise

import pandas as pd
from lets_plot import *
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
MISSING_FILL = "#C4C4BE" if THEME == "light" else "#383835"

# Imprint sequential ramp for fields (cells that fill the plot): (position, hex) stops, low -> high
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
LIGHT_TEXT = "#F0EFE8"  # text on dark tiles
DARK_TEXT = "#1A1A17"  # text on light tiles


def ramp_color(stops, t):
    """The hex at t (0 to 1) along (position, hex) stops, blended linearly in sRGB."""
    t = min(max(t, 0.0), 1.0)
    (p0, c0), (p1, c1) = next((a, b) for a, b in pairwise(stops) if t <= b[0])
    share = (t - p0) / (p1 - p0)
    return "#" + "".join(
        f"{round(int(c0[i : i + 2], 16) * (1 - share) + int(c1[i : i + 2], 16) * share):02X}" for i in (1, 3, 5)
    )


def luminance(hex_color):
    """WCAG relative luminance of a hex color."""
    lin = [
        (c / 12.92) if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
        for c in (int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5))
    ]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


# Columns: set these to your table's column names
SYMBOL = "Symbol"  # role: symbol
ATOMIC_NUMBER = "Atomic number"  # role: atomic_number
GROUP = "Group"  # role: group
PERIOD = "Period"  # role: period
EN = "Electronegativity (Pauling)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("elements.csv")
# Period 8.5 is the lanthanide row and 9.5 the actinide row, drawn below the main table.
# An element without a value (None) is drawn as a grey tile.
df = pd.DataFrame(
    [
        # Period 1
        (1, "H", 1, 1, 2.20),
        (2, "He", 18, 1, None),
        # Period 2
        (3, "Li", 1, 2, 0.98),
        (4, "Be", 2, 2, 1.57),
        (5, "B", 13, 2, 2.04),
        (6, "C", 14, 2, 2.55),
        (7, "N", 15, 2, 3.04),
        (8, "O", 16, 2, 3.44),
        (9, "F", 17, 2, 3.98),
        (10, "Ne", 18, 2, None),
        # Period 3
        (11, "Na", 1, 3, 0.93),
        (12, "Mg", 2, 3, 1.31),
        (13, "Al", 13, 3, 1.61),
        (14, "Si", 14, 3, 1.90),
        (15, "P", 15, 3, 2.19),
        (16, "S", 16, 3, 2.58),
        (17, "Cl", 17, 3, 3.16),
        (18, "Ar", 18, 3, None),
        # Period 4
        (19, "K", 1, 4, 0.82),
        (20, "Ca", 2, 4, 1.00),
        (21, "Sc", 3, 4, 1.36),
        (22, "Ti", 4, 4, 1.54),
        (23, "V", 5, 4, 1.63),
        (24, "Cr", 6, 4, 1.66),
        (25, "Mn", 7, 4, 1.55),
        (26, "Fe", 8, 4, 1.83),
        (27, "Co", 9, 4, 1.88),
        (28, "Ni", 10, 4, 1.91),
        (29, "Cu", 11, 4, 1.90),
        (30, "Zn", 12, 4, 1.65),
        (31, "Ga", 13, 4, 1.81),
        (32, "Ge", 14, 4, 2.01),
        (33, "As", 15, 4, 2.18),
        (34, "Se", 16, 4, 2.55),
        (35, "Br", 17, 4, 2.96),
        (36, "Kr", 18, 4, 3.00),
        # Period 5
        (37, "Rb", 1, 5, 0.82),
        (38, "Sr", 2, 5, 0.95),
        (39, "Y", 3, 5, 1.22),
        (40, "Zr", 4, 5, 1.33),
        (41, "Nb", 5, 5, 1.60),
        (42, "Mo", 6, 5, 2.16),
        (43, "Tc", 7, 5, 1.90),
        (44, "Ru", 8, 5, 2.20),
        (45, "Rh", 9, 5, 2.20),
        (46, "Pd", 10, 5, 2.20),
        (47, "Ag", 11, 5, 1.93),
        (48, "Cd", 12, 5, 1.69),
        (49, "In", 13, 5, 1.78),
        (50, "Sn", 14, 5, 1.96),
        (51, "Sb", 15, 5, 2.05),
        (52, "Te", 16, 5, 2.10),
        (53, "I", 17, 5, 2.66),
        (54, "Xe", 18, 5, 2.60),
        # Period 6 — group 3 empty; La–Lu in the f-block row below
        (55, "Cs", 1, 6, 0.79),
        (56, "Ba", 2, 6, 0.89),
        (72, "Hf", 4, 6, 1.30),
        (73, "Ta", 5, 6, 1.50),
        (74, "W", 6, 6, 2.36),
        (75, "Re", 7, 6, 1.90),
        (76, "Os", 8, 6, 2.20),
        (77, "Ir", 9, 6, 2.20),
        (78, "Pt", 10, 6, 2.28),
        (79, "Au", 11, 6, 2.54),
        (80, "Hg", 12, 6, 2.00),
        (81, "Tl", 13, 6, 1.62),
        (82, "Pb", 14, 6, 2.33),
        (83, "Bi", 15, 6, 2.02),
        (84, "Po", 16, 6, 2.00),
        (85, "At", 17, 6, 2.20),
        (86, "Rn", 18, 6, 2.20),
        # Period 7 — group 3 empty; Ac–Lr in the f-block row below
        (87, "Fr", 1, 7, 0.70),
        (88, "Ra", 2, 7, 0.90),
        (104, "Rf", 4, 7, None),
        (105, "Db", 5, 7, None),
        (106, "Sg", 6, 7, None),
        (107, "Bh", 7, 7, None),
        (108, "Hs", 8, 7, None),
        (109, "Mt", 9, 7, None),
        (110, "Ds", 10, 7, None),
        (111, "Rg", 11, 7, None),
        (112, "Cn", 12, 7, None),
        (113, "Nh", 13, 7, None),
        (114, "Fl", 14, 7, None),
        (115, "Mc", 15, 7, None),
        (116, "Lv", 16, 7, None),
        (117, "Ts", 17, 7, None),
        (118, "Og", 18, 7, None),
        # Lanthanides: groups 3–17
        (57, "La", 3, 8.5, 1.10),
        (58, "Ce", 4, 8.5, 1.12),
        (59, "Pr", 5, 8.5, 1.13),
        (60, "Nd", 6, 8.5, 1.14),
        (61, "Pm", 7, 8.5, None),
        (62, "Sm", 8, 8.5, 1.17),
        (63, "Eu", 9, 8.5, None),
        (64, "Gd", 10, 8.5, 1.20),
        (65, "Tb", 11, 8.5, None),
        (66, "Dy", 12, 8.5, 1.22),
        (67, "Ho", 13, 8.5, 1.23),
        (68, "Er", 14, 8.5, 1.24),
        (69, "Tm", 15, 8.5, 1.25),
        (70, "Yb", 16, 8.5, None),
        (71, "Lu", 17, 8.5, 1.27),
        # Actinides: groups 3–17
        (89, "Ac", 3, 9.5, 1.10),
        (90, "Th", 4, 9.5, 1.30),
        (91, "Pa", 5, 9.5, 1.50),
        (92, "U", 6, 9.5, 1.38),
        (93, "Np", 7, 9.5, 1.36),
        (94, "Pu", 8, 9.5, 1.28),
        (95, "Am", 9, 9.5, 1.13),
        (96, "Cm", 10, 9.5, 1.28),
        (97, "Bk", 11, 9.5, 1.30),
        (98, "Cf", 12, 9.5, 1.30),
        (99, "Es", 13, 9.5, 1.30),
        (100, "Fm", 14, 9.5, 1.30),
        (101, "Md", 15, 9.5, 1.30),
        (102, "No", 16, 9.5, 1.30),
        (103, "Lr", 17, 9.5, None),
    ],
    columns=[ATOMIC_NUMBER, SYMBOL, GROUP, PERIOD, EN],
)

# Plot
df["y"] = -df[PERIOD]
df["number_label"] = df[ATOMIC_NUMBER].astype(str)

# Tile color along the ramp; text switches between light and dark with the tile's luminance
en_min, en_max = df[EN].min(), df[EN].max()
tile_fill = [MISSING_FILL if pd.isna(v) else ramp_color(SEQ_FIELDS, (v - en_min) / (en_max - en_min)) for v in df[EN]]
df["text_color"] = [
    INK_SOFT if pd.isna(v) else (LIGHT_TEXT if luminance(fill) < 0.18 else DARK_TEXT)
    for v, fill in zip(df[EN], tile_fill, strict=True)
]
has_value = df[EN].notna()
df_colored = df[has_value]
df_missing = df[~has_value]

title = "Electronegativity · heatmap-periodic-table · python · letsplot · anyplot.ai"
title_size = max(11, round(16 * 67 / len(title)))

anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_grid_major=element_blank(),
    panel_grid_minor=element_blank(),
    axis_title=element_blank(),
    axis_text=element_blank(),
    axis_ticks=element_blank(),
    axis_line=element_blank(),
    plot_title=element_text(color=INK, size=title_size),
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    legend_text=element_text(color=INK_SOFT, size=12),
    legend_title=element_text(color=INK, size=13),
)

plot = (
    ggplot()
    # Grey tiles for elements with no defined electronegativity
    + geom_tile(
        mapping=aes(x=GROUP, y="y"),
        data=df_missing,
        fill=MISSING_FILL,
        color=PAGE_BG,
        size=0.4,
        width=0.93,
        height=0.93,
        tooltips=layer_tooltips().line(f"@{{{SYMBOL}}} (#@{{{ATOMIC_NUMBER}}})").line("Electronegativity: not defined"),
    )
    # Colored tiles: Imprint sequential ramp for fields
    + geom_tile(
        mapping=aes(x=GROUP, y="y", fill=EN),
        data=df_colored,
        color=PAGE_BG,
        size=0.4,
        width=0.93,
        height=0.93,
        tooltips=layer_tooltips().line(f"@{{{SYMBOL}}} (#@{{{ATOMIC_NUMBER}}})").line(f"@{{{EN}}} Pauling"),
    )
    # Element symbol, centered
    + geom_text(
        mapping=aes(x=GROUP, y="y", label=SYMBOL, color="text_color"), data=df, size=3.0, fontface="bold", vjust=0.6
    )
    # Atomic number, top-left corner
    + geom_text(
        mapping=aes(x=GROUP, y="y", label="number_label", color="text_color"),
        data=df,
        size=1.7,
        nudge_x=-0.30,
        nudge_y=0.30,
        hjust=0,
    )
    + scale_color_identity()
    + scale_fill_gradientn(colors=[ramp_color(SEQ_FIELDS, k / 255) for k in range(256)], name="Pauling\nEN")
    + labs(title=title)
    + ggsize(800, 450)
    + anyplot_theme
)

ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
