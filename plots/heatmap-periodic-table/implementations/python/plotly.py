"""anyplot.ai
heatmap-periodic-table: Periodic Table Property Heatmap
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-01
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.colors import sample_colorscale, unlabel_rgb


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette (all eight positions; this plot colors tiles with the continuous ramp below)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for fields (colored tiles that fill the plot), stops of this theme
SEQ_FIELDS = (
    [[0.0, "#66E2B2"], [0.369, "#009E73"], [0.803, "#024582"], [1.0, "#351E45"]]
    if THEME == "light"
    else [[0.0, "#404C02"], [0.487, "#009E73"], [1.0, "#CDD9FF"]]
)
GREY_TILE = "#8A8A82" if THEME == "light" else "#5A5A55"  # elements without a value, outside the ramp
GREY_TEXT = "#1A1A17" if THEME == "light" else "#FFFFFF"

# Constants
DARK_TEXT, LIGHT_TEXT = "#1A1A17", "#FFFFFF"
LUMINANCE_CROSSOVER = 0.19  # relative luminance above which dark text beats white text on a tile
GAP_ROWS = 1  # empty rows between the main table and the detached lanthanide and actinide rows

# Columns: set these to your table's column names
ATOMIC_NUMBER = "Atomic number"  # role: atomic_number
SYMBOL = "Symbol"  # role: symbol
GROUP = "Group"  # role: group
PERIOD = "Period"  # role: period
IE1 = "IE₁ (kJ/mol)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("elements.csv").
# Lanthanides and actinides have no group; they sit in their period's detached row, in atomic-number order.
# An element without a value (IE1 is NaN) is drawn as a grey tile.
df = pd.DataFrame(
    [
        (1, "H", 1, 1, 1312.0),
        (2, "He", 18, 1, 2372.3),
        (3, "Li", 1, 2, 520.2),
        (4, "Be", 2, 2, 899.5),
        (5, "B", 13, 2, 800.6),
        (6, "C", 14, 2, 1086.5),
        (7, "N", 15, 2, 1402.3),
        (8, "O", 16, 2, 1313.9),
        (9, "F", 17, 2, 1681.0),
        (10, "Ne", 18, 2, 2080.7),
        (11, "Na", 1, 3, 495.8),
        (12, "Mg", 2, 3, 737.7),
        (13, "Al", 13, 3, 577.5),
        (14, "Si", 14, 3, 786.5),
        (15, "P", 15, 3, 1011.8),
        (16, "S", 16, 3, 999.6),
        (17, "Cl", 17, 3, 1251.2),
        (18, "Ar", 18, 3, 1520.6),
        (19, "K", 1, 4, 418.8),
        (20, "Ca", 2, 4, 589.8),
        (21, "Sc", 3, 4, 633.1),
        (22, "Ti", 4, 4, 658.8),
        (23, "V", 5, 4, 650.9),
        (24, "Cr", 6, 4, 652.9),
        (25, "Mn", 7, 4, 717.3),
        (26, "Fe", 8, 4, 762.5),
        (27, "Co", 9, 4, 760.4),
        (28, "Ni", 10, 4, 737.1),
        (29, "Cu", 11, 4, 745.5),
        (30, "Zn", 12, 4, 906.4),
        (31, "Ga", 13, 4, 578.8),
        (32, "Ge", 14, 4, 762.0),
        (33, "As", 15, 4, 947.0),
        (34, "Se", 16, 4, 941.0),
        (35, "Br", 17, 4, 1139.9),
        (36, "Kr", 18, 4, 1350.8),
        (37, "Rb", 1, 5, 403.0),
        (38, "Sr", 2, 5, 549.5),
        (39, "Y", 3, 5, 600.0),
        (40, "Zr", 4, 5, 640.1),
        (41, "Nb", 5, 5, 652.1),
        (42, "Mo", 6, 5, 684.3),
        (43, "Tc", 7, 5, 702.0),
        (44, "Ru", 8, 5, 710.2),
        (45, "Rh", 9, 5, 719.7),
        (46, "Pd", 10, 5, 804.4),
        (47, "Ag", 11, 5, 731.0),
        (48, "Cd", 12, 5, 867.8),
        (49, "In", 13, 5, 558.3),
        (50, "Sn", 14, 5, 708.6),
        (51, "Sb", 15, 5, 834.0),
        (52, "Te", 16, 5, 869.3),
        (53, "I", 17, 5, 1008.4),
        (54, "Xe", 18, 5, 1170.4),
        (55, "Cs", 1, 6, 375.7),
        (56, "Ba", 2, 6, 502.9),
        (57, "La", None, 6, 538.1),
        (58, "Ce", None, 6, 534.4),
        (59, "Pr", None, 6, 527.0),
        (60, "Nd", None, 6, 533.1),
        (61, "Pm", None, 6, 540.0),
        (62, "Sm", None, 6, 544.5),
        (63, "Eu", None, 6, 547.1),
        (64, "Gd", None, 6, 593.4),
        (65, "Tb", None, 6, 565.8),
        (66, "Dy", None, 6, 573.0),
        (67, "Ho", None, 6, 581.0),
        (68, "Er", None, 6, 589.3),
        (69, "Tm", None, 6, 596.7),
        (70, "Yb", None, 6, 603.4),
        (71, "Lu", None, 6, 523.5),
        (72, "Hf", 4, 6, 658.5),
        (73, "Ta", 5, 6, 761.0),
        (74, "W", 6, 6, 770.0),
        (75, "Re", 7, 6, 760.0),
        (76, "Os", 8, 6, 840.0),
        (77, "Ir", 9, 6, 880.0),
        (78, "Pt", 10, 6, 870.0),
        (79, "Au", 11, 6, 890.1),
        (80, "Hg", 12, 6, 1007.1),
        (81, "Tl", 13, 6, 589.4),
        (82, "Pb", 14, 6, 715.6),
        (83, "Bi", 15, 6, 703.0),
        (84, "Po", 16, 6, 812.1),
        (85, "At", 17, 6, 920.0),
        (86, "Rn", 18, 6, 1037.0),
        (87, "Fr", 1, 7, 380.0),
        (88, "Ra", 2, 7, 509.3),
        (89, "Ac", None, 7, 499.0),
        (90, "Th", None, 7, 587.0),
        (91, "Pa", None, 7, 568.0),
        (92, "U", None, 7, 597.6),
        (93, "Np", None, 7, 604.5),
        (94, "Pu", None, 7, 584.7),
        (95, "Am", None, 7, 578.0),
        (96, "Cm", None, 7, 581.0),
        (97, "Bk", None, 7, 601.0),
        (98, "Cf", None, 7, 608.0),
        (99, "Es", None, 7, 619.0),
        (100, "Fm", None, 7, 627.0),
        (101, "Md", None, 7, 635.0),
        (102, "No", None, 7, 641.6),
        (103, "Lr", None, 7, 443.0),
        (104, "Rf", 4, 7, 580.0),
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
    ],
    columns=[ATOMIC_NUMBER, SYMBOL, GROUP, PERIOD, IE1],
)

# Plot: reads only df and the constants above
# Grid position of every tile: column from the group, row from the period; the groupless
# elements of each period fill a detached row below the main table, starting at group 3.
tiles = df.copy()
detached = tiles[GROUP].isna()
tiles["col"] = tiles[GROUP].rank(method="dense") - 1
tiles["row"] = tiles[PERIOD].rank(method="dense") - 1
main_cols = int(tiles.loc[~detached, "col"].max()) + 1
main_rows = int(tiles.loc[~detached, "row"].max()) + 1
first_detached_period = tiles.loc[detached, PERIOD].min()
occupied = set(tiles.loc[~detached & (tiles[PERIOD] == first_detached_period), "col"])
gap_col = next(c for c in range(main_cols) if c not in occupied)  # where the detached rows start
tiles.loc[detached, "col"] = gap_col + tiles[detached].groupby(PERIOD).cumcount()
tiles.loc[detached, "row"] = main_rows + GAP_ROWS + (tiles.loc[detached, "row"] - tiles.loc[detached, "row"].min())
n_rows = int(tiles["row"].max()) + 1
n_cols = max(main_cols, int(tiles["col"].max()) + 1)
rows_i, cols_i = tiles["row"].astype(int).to_numpy(), tiles["col"].astype(int).to_numpy()

has_value = tiles[IE1].notna().to_numpy()
z_colored = np.full((n_rows, n_cols), np.nan)
z_colored[rows_i[has_value], cols_i[has_value]] = tiles[IE1].to_numpy()[has_value]
z_grey = np.full((n_rows, n_cols), np.nan)
z_grey[rows_i[~has_value], cols_i[~has_value]] = 1.0
ie_min, ie_max = tiles[IE1].min(), tiles[IE1].max()

# Text color per tile: dark or white, whichever reads better on the tile's colormap color
unit_pos = ((tiles[IE1] - ie_min) / (ie_max - ie_min)).fillna(0.0).clip(0, 1)
tile_rgb = np.array([unlabel_rgb(c) for c in sample_colorscale(SEQ_FIELDS, unit_pos.tolist())]) / 255.0
linear = np.where(tile_rgb <= 0.04045, tile_rgb / 12.92, ((tile_rgb + 0.055) / 1.055) ** 2.4)
luminance = linear @ np.array([0.2126, 0.7152, 0.0722])
text_color = np.where(luminance > LUMINANCE_CROSSOVER, DARK_TEXT, LIGHT_TEXT)
text_color = np.where(has_value, text_color, GREY_TEXT)

title = "First Ionization Energy · heatmap-periodic-table · python · plotly · anyplot.ai"
title_fs = max(11, round(16 * (67 / len(title) if len(title) > 67 else 1.0)))

fig = go.Figure()

# Layer 1: grey tiles for elements without a value
fig.add_trace(
    go.Heatmap(
        z=z_grey,
        colorscale=[[0.0, GREY_TILE], [1.0, GREY_TILE]],
        showscale=False,
        zmin=0,
        zmax=1,
        xgap=3,
        ygap=3,
        hoverinfo="skip",
    )
)

# Layer 2: Imprint-ramp tiles for elements with a value
fig.add_trace(
    go.Heatmap(
        z=z_colored,
        colorscale=SEQ_FIELDS,
        zmin=ie_min,
        zmax=ie_max,
        xgap=3,
        ygap=3,
        colorbar={
            "title": {"text": IE1, "font": {"size": 11, "color": INK}, "side": "right"},
            "tickfont": {"size": 10, "color": INK_SOFT},
            "tickcolor": INK_SOFT,
            "thickness": 14,
            "len": 0.68,
            "y": 0.5,
            "x": 1.01,
            "bgcolor": ELEVATED_BG,
            "bordercolor": INK_MUTED,
            "borderwidth": 0.5,
        },
        hoverinfo="skip",
    )
)


def label(x, y, text, size, color, bold=False, xanchor="center", yanchor="middle"):
    """One annotation in data coordinates."""
    return {
        "x": x,
        "y": y,
        "text": f"<b>{text}</b>" if bold else str(text),
        "font": {"size": size, "color": color, "family": "Arial"},
        "showarrow": False,
        "xref": "x",
        "yref": "y",
        "xanchor": xanchor,
        "yanchor": yanchor,
    }


annotations = []

# Period numbers on the left edge, group numbers along the top edge
for period in sorted(df.loc[df[GROUP].notna(), PERIOD].unique()):
    annotations.append(label(-0.8, period - 1, int(period), 8, INK_MUTED))
for group in sorted(df[GROUP].dropna().unique()):
    annotations.append(label(group - 1, -0.72, int(group), 8, INK_MUTED))

# Element tiles: symbol centered in bold, atomic number in the top-left corner
for col, row, symbol, number, color in zip(
    cols_i, rows_i, tiles[SYMBOL], tiles[ATOMIC_NUMBER], text_color, strict=True
):
    annotations.append(label(col, row + 0.14, symbol, 10, color, bold=True))
    annotations.append(label(col - 0.4, row - 0.4, number, 6, color, xanchor="left", yanchor="top"))

# Series names in the empty left cells of the detached rows
for period in sorted(tiles.loc[detached, PERIOD].unique()):
    series = "Lanthanides" if period == tiles.loc[detached, PERIOD].min() else "Actinides"
    row = tiles.loc[detached & (tiles[PERIOD] == period), "row"].iloc[0]
    annotations.append(label(gap_col / 2 - 0.5, row, series, 7, INK_MUTED))

fig.update_layout(
    title={
        "text": title,
        "font": {"size": title_fs, "color": INK},
        "x": 0.47,
        "xanchor": "center",
        "y": 0.98,
        "yanchor": "top",
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    autosize=False,
    width=800,
    height=450,
    margin={"l": 45, "r": 100, "t": 35, "b": 30},
    xaxis={
        "showticklabels": False,
        "showgrid": False,
        "zeroline": False,
        "showline": False,
        "range": [-1.1, n_cols - 0.5],
    },
    yaxis={
        "showticklabels": False,
        "showgrid": False,
        "zeroline": False,
        "showline": False,
        "range": [n_rows - 0.5, -1.1],  # reversed: period 1 at the top; extra room above for the group numbers
    },
    annotations=annotations,
)

# Thin separator lines framing the gap above the detached rows
for y_sep in (main_rows - 0.4, main_rows + GAP_ROWS - 0.6):
    fig.add_shape(
        type="line",
        x0=gap_col - 0.4,
        x1=tiles.loc[detached, "col"].max() + 0.4,
        y0=y_sep,
        y1=y_sep,
        line={"color": INK_MUTED, "width": 0.8},
        xref="x",
        yref="y",
    )

# Key for the grey tiles, below the colorbar
fig.add_shape(
    type="rect",
    xref="paper",
    yref="paper",
    x0=1.012,
    x1=1.034,
    y0=0.08,
    y1=0.08 + 0.022 * 655 / 385,
    fillcolor=GREY_TILE,
    line={"width": 0},
)
fig.add_annotation(
    x=1.04,
    y=0.08 + 0.011 * 655 / 385,
    xref="paper",
    yref="paper",
    text="no data",
    showarrow=False,
    xanchor="left",
    yanchor="middle",
    font={"size": 10, "color": INK_SOFT, "family": "Arial"},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
