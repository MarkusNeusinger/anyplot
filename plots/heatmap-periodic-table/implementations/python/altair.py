"""anyplot.ai
heatmap-periodic-table: Periodic Table Property Heatmap
Library: altair 6.2.1 | Python 3.13.13
Quality: pending | Updated: 2026-12-01
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
# Tile without a measured value: greyed, outside the colormap
TILE_NULL = "#C0BFB8" if THEME == "light" else "#3A3A37"

# Imprint palette (the continuous property below uses the Imprint sequential ramp instead)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp for colored cells that fill the plot: (position, hex) stops, low to high
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Columns: set these to your table's column names
SYMBOL = "Symbol"  # role: symbol
ATOMIC_NUMBER = "Atomic number"  # role: atomic_number
GROUP = "Group"  # role: group
PERIOD = "Period"  # role: period
IONIZATION = "1st ionization energy (eV)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("elements.csv").
# One row per element; lanthanides and actinides carry no group (they are placed in the detached
# rows below the table), and an element without a measured value has a missing value.
df = pd.DataFrame(
    [
        ("H", 1, 1, 1, 13.598),
        ("He", 2, 18, 1, 24.587),
        ("Li", 3, 1, 2, 5.392),
        ("Be", 4, 2, 2, 9.322),
        ("B", 5, 13, 2, 8.298),
        ("C", 6, 14, 2, 11.26),
        ("N", 7, 15, 2, 14.534),
        ("O", 8, 16, 2, 13.618),
        ("F", 9, 17, 2, 17.422),
        ("Ne", 10, 18, 2, 21.565),
        ("Na", 11, 1, 3, 5.139),
        ("Mg", 12, 2, 3, 7.646),
        ("Al", 13, 13, 3, 5.986),
        ("Si", 14, 14, 3, 8.151),
        ("P", 15, 15, 3, 10.486),
        ("S", 16, 16, 3, 10.36),
        ("Cl", 17, 17, 3, 12.968),
        ("Ar", 18, 18, 3, 15.76),
        ("K", 19, 1, 4, 4.341),
        ("Ca", 20, 2, 4, 6.113),
        ("Sc", 21, 3, 4, 6.561),
        ("Ti", 22, 4, 4, 6.828),
        ("V", 23, 5, 4, 6.746),
        ("Cr", 24, 6, 4, 6.767),
        ("Mn", 25, 7, 4, 7.434),
        ("Fe", 26, 8, 4, 7.902),
        ("Co", 27, 9, 4, 7.881),
        ("Ni", 28, 10, 4, 7.64),
        ("Cu", 29, 11, 4, 7.726),
        ("Zn", 30, 12, 4, 9.394),
        ("Ga", 31, 13, 4, 5.999),
        ("Ge", 32, 14, 4, 7.899),
        ("As", 33, 15, 4, 9.815),
        ("Se", 34, 16, 4, 9.752),
        ("Br", 35, 17, 4, 11.814),
        ("Kr", 36, 18, 4, 14.0),
        ("Rb", 37, 1, 5, 4.177),
        ("Sr", 38, 2, 5, 5.695),
        ("Y", 39, 3, 5, 6.217),
        ("Zr", 40, 4, 5, 6.634),
        ("Nb", 41, 5, 5, 6.759),
        ("Mo", 42, 6, 5, 7.092),
        ("Tc", 43, 7, 5, 7.28),
        ("Ru", 44, 8, 5, 7.361),
        ("Rh", 45, 9, 5, 7.459),
        ("Pd", 46, 10, 5, 8.337),
        ("Ag", 47, 11, 5, 7.576),
        ("Cd", 48, 12, 5, 8.994),
        ("In", 49, 13, 5, 5.786),
        ("Sn", 50, 14, 5, 7.344),
        ("Sb", 51, 15, 5, 8.608),
        ("Te", 52, 16, 5, 9.01),
        ("I", 53, 17, 5, 10.451),
        ("Xe", 54, 18, 5, 12.13),
        ("Cs", 55, 1, 6, 3.894),
        ("Ba", 56, 2, 6, 5.212),
        ("La", 57, None, 6, 5.577),
        ("Ce", 58, None, 6, 5.539),
        ("Pr", 59, None, 6, 5.473),
        ("Nd", 60, None, 6, 5.525),
        ("Pm", 61, None, 6, 5.582),
        ("Sm", 62, None, 6, 5.644),
        ("Eu", 63, None, 6, 5.67),
        ("Gd", 64, None, 6, 6.15),
        ("Tb", 65, None, 6, 5.864),
        ("Dy", 66, None, 6, 5.939),
        ("Ho", 67, None, 6, 6.022),
        ("Er", 68, None, 6, 6.108),
        ("Tm", 69, None, 6, 6.184),
        ("Yb", 70, None, 6, 6.254),
        ("Lu", 71, None, 6, 5.426),
        ("Hf", 72, 4, 6, 6.825),
        ("Ta", 73, 5, 6, 7.549),
        ("W", 74, 6, 6, 7.864),
        ("Re", 75, 7, 6, 7.833),
        ("Os", 76, 8, 6, 8.438),
        ("Ir", 77, 9, 6, 8.967),
        ("Pt", 78, 10, 6, 8.959),
        ("Au", 79, 11, 6, 9.226),
        ("Hg", 80, 12, 6, 10.438),
        ("Tl", 81, 13, 6, 6.108),
        ("Pb", 82, 14, 6, 7.417),
        ("Bi", 83, 15, 6, 7.286),
        ("Po", 84, 16, 6, 8.414),
        ("At", 85, 17, 6, 9.31),
        ("Rn", 86, 18, 6, 10.748),
        ("Fr", 87, 1, 7, 4.073),
        ("Ra", 88, 2, 7, 5.279),
        ("Ac", 89, None, 7, 5.17),
        ("Th", 90, None, 7, 6.308),
        ("Pa", 91, None, 7, 5.89),
        ("U", 92, None, 7, 6.194),
        ("Np", 93, None, 7, 6.266),
        ("Pu", 94, None, 7, 6.026),
        ("Am", 95, None, 7, 5.974),
        ("Cm", 96, None, 7, 5.991),
        ("Bk", 97, None, 7, 6.198),
        ("Cf", 98, None, 7, 6.282),
        ("Es", 99, None, 7, 6.42),
        ("Fm", 100, None, 7, 6.5),
        ("Md", 101, None, 7, 6.58),
        ("No", 102, None, 7, 6.65),
        ("Lr", 103, None, 7, 4.9),
        ("Rf", 104, 4, 7, None),
        ("Db", 105, 5, 7, None),
        ("Sg", 106, 6, 7, None),
        ("Bh", 107, 7, 7, None),
        ("Hs", 108, 8, 7, None),
        ("Mt", 109, 9, 7, None),
        ("Ds", 110, 10, 7, None),
        ("Rg", 111, 11, 7, None),
        ("Cn", 112, 12, 7, None),
        ("Nh", 113, 13, 7, None),
        ("Fl", 114, 14, 7, None),
        ("Mc", 115, 15, 7, None),
        ("Lv", 116, 16, 7, None),
        ("Ts", 117, 17, 7, None),
        ("Og", 118, 18, 7, None),
    ],
    columns=[SYMBOL, ATOMIC_NUMBER, GROUP, PERIOD, IONIZATION],
)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
TILE_HALF = 0.47  # half the tile side in table units; the rest is the gap between tiles
F_ROW_GAP = 0.6  # extra space between the main body and the detached f-block rows

# Detached rows: elements without a group go to groups 3.. in a row below their period,
# and a "*" / "**" marker tile holds their place in the main table
tiles = df.copy()
detached = tiles[GROUP].isna()
tiles["row"] = tiles[PERIOD].astype(float)
tiles["col"] = tiles[GROUP].astype(float)
tiles.loc[detached, "col"] = tiles[detached].groupby(PERIOD).cumcount() + tiles[GROUP].min() + 2
series = sorted(tiles.loc[detached, PERIOD].unique())
tiles.loc[detached, "row"] = tiles.loc[detached, PERIOD] + len(series) + F_ROW_GAP
markers = pd.DataFrame(
    {SYMBOL: ["*" * (i + 1) for i in range(len(series))], PERIOD: series, "col": tiles[GROUP].min() + 2.0}
)
markers["row"] = markers[PERIOD].astype(float)
tiles = pd.concat([tiles, markers], ignore_index=True)

# Tile geometry and labels
tiles["x1"] = tiles["col"] - TILE_HALF
tiles["x2"] = tiles["col"] + TILE_HALF
tiles["y1"] = tiles["row"] - TILE_HALF
tiles["y2"] = tiles["row"] + TILE_HALF
tiles["x_left"] = tiles["x1"] + 0.07
tiles["number_label"] = tiles[ATOMIC_NUMBER].apply(lambda v: str(int(v)) if pd.notna(v) else "")
tiles["value_label"] = tiles[IONIZATION].apply(lambda v: f"{v:.2f}" if pd.notna(v) else "")
tiles["tooltip_value"] = tiles[IONIZATION].apply(lambda v: f"{v:.3f}" if pd.notna(v) else "no measured value")

# Text color per tile: whichever of INK / the page color contrasts more with the tile's own color
lo, hi = df[IONIZATION].min(), df[IONIZATION].max()
position = ((tiles[IONIZATION] - lo) / (hi - lo)).to_numpy()
stops = np.array([p for p, _ in SEQ_FIELDS])
channels = np.array([[int(c[i : i + 2], 16) for i in (1, 3, 5)] for _, c in SEQ_FIELDS], dtype=float)
fill = np.stack([np.interp(position, stops, channels[:, k]) for k in range(3)], axis=1)
fill[np.isnan(position)] = [int(TILE_NULL[i : i + 2], 16) for i in (1, 3, 5)]


def luminance(rgb):
    lin = np.where(rgb / 255 <= 0.04045, rgb / 255 / 12.92, ((rgb / 255 + 0.055) / 1.055) ** 2.4)
    return lin @ np.array([0.2126, 0.7152, 0.0722])


dark_ink, light_ink = "#1A1A17", "#F0EFE8"
fill_lum = luminance(fill)
contrast_dark = (fill_lum + 0.05) / (luminance(np.array([[26.0, 26.0, 23.0]]))[0] + 0.05)
contrast_light = (luminance(np.array([[240.0, 239.0, 232.0]]))[0] + 0.05) / (fill_lum + 0.05)
tiles["text_color"] = np.where(contrast_dark >= contrast_light, dark_ink, light_ink)

measured = tiles[tiles[IONIZATION].notna()]
unmeasured = tiles[tiles[IONIZATION].isna()]

# Canvas: the whole chart is 800 x 450 (title, tiles and color bar); tiles are squares
WIDTH, HEIGHT, PAD = 800, 450, 10
n_cols = tiles["col"].max() - tiles["col"].min() + 1
n_rows = tiles["row"].max() - tiles["row"].min() + 1
x_scale = alt.Scale(domain=[tiles["col"].min() - 0.5 - 1.8, tiles["col"].max() + 0.5 + 1.8], nice=False)
y_scale = alt.Scale(domain=[tiles["row"].max() + 0.5, tiles["row"].min() - 0.5], nice=False)

# Title: descriptive prefix + mandated suffix, font size scaled to the length
title = "Ionization Energy · heatmap-periodic-table · python · altair · anyplot.ai"
title_size = round(16 * 67 / len(title)) if len(title) > 67 else 16


def position_encoding(x, y, x2=None, y2=None):
    enc = {
        "x": alt.X(x, type="quantitative", scale=x_scale, axis=None),
        "y": alt.Y(y, type="quantitative", scale=y_scale, axis=None),
    }
    if x2:
        enc["x2"], enc["y2"] = alt.X2(x2), alt.Y2(y2)
    return enc


tooltip = [
    alt.Tooltip(SYMBOL.translate(ESCAPE), type="nominal", title=SYMBOL),
    alt.Tooltip(ATOMIC_NUMBER.translate(ESCAPE), type="quantitative", title=ATOMIC_NUMBER, format="d"),
    alt.Tooltip("tooltip_value", type="nominal", title=IONIZATION),
]

null_rects = (
    alt.Chart(unmeasured)
    .mark_rect(stroke=PAGE_BG, strokeWidth=1)
    .encode(**position_encoding("x1", "y1", "x2", "y2"), color=alt.value(TILE_NULL), tooltip=tooltip)
)

value_rects = (
    alt.Chart(measured)
    .mark_rect(stroke=PAGE_BG, strokeWidth=1)
    .encode(
        **position_encoding("x1", "y1", "x2", "y2"),
        color=alt.Color(
            IONIZATION.translate(ESCAPE),
            type="quantitative",
            title=IONIZATION,
            scale=alt.Scale(
                domain=[lo + p * (hi - lo) for p, _ in SEQ_FIELDS], range=[c for _, c in SEQ_FIELDS], interpolate="rgb"
            ),
            legend=alt.Legend(
                orient="none",
                direction="horizontal",
                legendX=5.0 * WIDTH / (n_cols + 3.6),
                legendY=0.35 * HEIGHT / (n_rows + 1.0),
                gradientLength=300,
                gradientThickness=14,
                titleFontSize=13,
                labelFontSize=12,
                titleColor=INK,
                labelColor=INK_SOFT,
                titleLimit=400,
                values=[5, 10, 15, 20, 24.5],
            ),
        ),
        tooltip=tooltip,
    )
)

number_text = (
    alt.Chart(tiles[tiles[ATOMIC_NUMBER].notna()])
    .mark_text(align="left", baseline="top", fontSize=7, dy=-17)
    .encode(
        **position_encoding("x_left", "row"),
        text="number_label:N",
        color=alt.Color("text_color:N", scale=None, legend=None),
    )
)

symbol_text = (
    alt.Chart(tiles)
    .mark_text(align="center", baseline="middle", fontSize=14, fontWeight="bold", dy=-1)
    .encode(
        **position_encoding("col", "row"),
        text=alt.Text(SYMBOL.translate(ESCAPE), type="nominal"),
        color=alt.Color("text_color:N", scale=None, legend=None),
    )
)

value_text = (
    alt.Chart(measured)
    .mark_text(align="center", baseline="bottom", fontSize=7, dy=15)
    .encode(
        **position_encoding("col", "row"),
        text="value_label:N",
        color=alt.Color("text_color:N", scale=None, legend=None),
    )
)

chart = (
    alt.layer(null_rects, value_rects, number_text, symbol_text, value_text)
    .properties(
        width=WIDTH,
        height=HEIGHT,
        background=PAGE_BG,
        padding=PAD,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        title=alt.Title(title, fontSize=title_size, color=INK, offset=6),
    )
    .configure_view(fill=PAGE_BG, stroke="transparent")
)

chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

# Fit-to-canvas guard: scale an overshoot down as a whole (never crop), centre on the target canvas
TW, TH = 3200, 1800
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
