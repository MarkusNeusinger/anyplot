"""anyplot.ai
heatmap-periodic-table: Periodic Table Property Heatmap
Library: altair 6.2.1 | Python 3.13.13
Quality: pending | Created: 2026-06-15
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
# Null tile: greyed element with no measured value
TILE_NULL = "#C0BFB8" if THEME == "light" else "#3A3A37"
# Tile text on a colored tile: the page's dark or light ink, whichever contrasts more
INK_DARK_FIXED, INK_LIGHT_FIXED = "#1A1A17", "#F0EFE8"

# Imprint sequential ramp for fields (colored cells fill the plot), per theme
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)

# Canvas: landscape 3200 x 1800 = 800 x 450 at scale_factor 4
CANVAS_W, CANVAS_H = 800, 450
TW, TH = 3200, 1800

# Column constants
SYMBOL = "symbol"  # role: symbol
ATOMIC_NUMBER = "atomic_number"  # role: atomic_number
GROUP = "group"  # role: group
ROW = "display_period"  # role: period
IONIZATION = "1st Ionization Energy (eV)"  # role: value

# Data
# display_period 1-7 = main table; 8.5 = lanthanide row; 9.5 = actinide row
# None for ie_ev = element has no well-measured first IE (superheavy elements)
elements_data = [
    # Period 1
    ("H", 1, 1, 1, 13.598),
    ("He", 2, 18, 1, 24.587),
    # Period 2
    ("Li", 3, 1, 2, 5.392),
    ("Be", 4, 2, 2, 9.322),
    ("B", 5, 13, 2, 8.298),
    ("C", 6, 14, 2, 11.260),
    ("N", 7, 15, 2, 14.534),
    ("O", 8, 16, 2, 13.618),
    ("F", 9, 17, 2, 17.422),
    ("Ne", 10, 18, 2, 21.565),
    # Period 3
    ("Na", 11, 1, 3, 5.139),
    ("Mg", 12, 2, 3, 7.646),
    ("Al", 13, 13, 3, 5.986),
    ("Si", 14, 14, 3, 8.151),
    ("P", 15, 15, 3, 10.486),
    ("S", 16, 16, 3, 10.360),
    ("Cl", 17, 17, 3, 12.968),
    ("Ar", 18, 18, 3, 15.760),
    # Period 4
    ("K", 19, 1, 4, 4.341),
    ("Ca", 20, 2, 4, 6.113),
    ("Sc", 21, 3, 4, 6.561),
    ("Ti", 22, 4, 4, 6.828),
    ("V", 23, 5, 4, 6.746),
    ("Cr", 24, 6, 4, 6.767),
    ("Mn", 25, 7, 4, 7.434),
    ("Fe", 26, 8, 4, 7.902),
    ("Co", 27, 9, 4, 7.881),
    ("Ni", 28, 10, 4, 7.640),
    ("Cu", 29, 11, 4, 7.726),
    ("Zn", 30, 12, 4, 9.394),
    ("Ga", 31, 13, 4, 5.999),
    ("Ge", 32, 14, 4, 7.899),
    ("As", 33, 15, 4, 9.815),
    ("Se", 34, 16, 4, 9.752),
    ("Br", 35, 17, 4, 11.814),
    ("Kr", 36, 18, 4, 14.000),
    # Period 5
    ("Rb", 37, 1, 5, 4.177),
    ("Sr", 38, 2, 5, 5.695),
    ("Y", 39, 3, 5, 6.217),
    ("Zr", 40, 4, 5, 6.634),
    ("Nb", 41, 5, 5, 6.759),
    ("Mo", 42, 6, 5, 7.092),
    ("Tc", 43, 7, 5, 7.280),
    ("Ru", 44, 8, 5, 7.361),
    ("Rh", 45, 9, 5, 7.459),
    ("Pd", 46, 10, 5, 8.337),
    ("Ag", 47, 11, 5, 7.576),
    ("Cd", 48, 12, 5, 8.994),
    ("In", 49, 13, 5, 5.786),
    ("Sn", 50, 14, 5, 7.344),
    ("Sb", 51, 15, 5, 8.608),
    ("Te", 52, 16, 5, 9.010),
    ("I", 53, 17, 5, 10.451),
    ("Xe", 54, 18, 5, 12.130),
    # Period 6 main block (La-Lu pulled into f-block row)
    ("Cs", 55, 1, 6, 3.894),
    ("Ba", 56, 2, 6, 5.212),
    # group 3 → placeholder (*) added separately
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
    ("At", 85, 17, 6, 9.310),
    ("Rn", 86, 18, 6, 10.748),
    # Period 7 main block (Ac-Lr pulled into f-block row)
    ("Fr", 87, 1, 7, 4.073),
    ("Ra", 88, 2, 7, 5.279),
    # group 3 → placeholder (**) added separately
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
    # Lanthanides — f-block row 1 (display_period=8.5, groups 3-17)
    ("La", 57, 3, 8.5, 5.577),
    ("Ce", 58, 4, 8.5, 5.539),
    ("Pr", 59, 5, 8.5, 5.473),
    ("Nd", 60, 6, 8.5, 5.525),
    ("Pm", 61, 7, 8.5, 5.582),
    ("Sm", 62, 8, 8.5, 5.644),
    ("Eu", 63, 9, 8.5, 5.670),
    ("Gd", 64, 10, 8.5, 6.150),
    ("Tb", 65, 11, 8.5, 5.864),
    ("Dy", 66, 12, 8.5, 5.939),
    ("Ho", 67, 13, 8.5, 6.022),
    ("Er", 68, 14, 8.5, 6.108),
    ("Tm", 69, 15, 8.5, 6.184),
    ("Yb", 70, 16, 8.5, 6.254),
    ("Lu", 71, 17, 8.5, 5.426),
    # Actinides — f-block row 2 (display_period=9.5, groups 3-17)
    ("Ac", 89, 3, 9.5, 5.170),
    ("Th", 90, 4, 9.5, 6.308),
    ("Pa", 91, 5, 9.5, 5.890),
    ("U", 92, 6, 9.5, 6.194),
    ("Np", 93, 7, 9.5, 6.266),
    ("Pu", 94, 8, 9.5, 6.026),
    ("Am", 95, 9, 9.5, 5.974),
    ("Cm", 96, 10, 9.5, 5.991),
    ("Bk", 97, 11, 9.5, 6.198),
    ("Cf", 98, 12, 9.5, 6.282),
    ("Es", 99, 13, 9.5, 6.420),
    ("Fm", 100, 14, 9.5, 6.500),
    ("Md", 101, 15, 9.5, 6.580),
    ("No", 102, 16, 9.5, 6.650),
    ("Lr", 103, 17, 9.5, 4.900),
    # Placeholder tiles for La-Lu / Ac-Lr gaps in the main table
    ("*", None, 3, 6, None),
    ("**", None, 3, 7, None),
]

df = pd.DataFrame(elements_data, columns=[SYMBOL, ATOMIC_NUMBER, GROUP, ROW, IONIZATION])

# Plot
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
SYMBOL_F, NUMBER_F, GROUP_F, ROW_F, VALUE_F = (
    c.translate(ESCAPE) for c in (SYMBOL, ATOMIC_NUMBER, GROUP, ROW, IONIZATION)
)

# Tile geometry from the table position (0.47 half-width leaves a small gap between tiles)
HALF = 0.47
df["x1"] = df[GROUP] - HALF
df["x2"] = df[GROUP] + HALF
df["y1"] = df[ROW] - HALF
df["y2"] = df[ROW] + HALF
df["x_number"] = df[GROUP] - HALF + 0.07

# Tile labels
df["number_label"] = df[ATOMIC_NUMBER].map(lambda v: str(int(v)) if pd.notna(v) else "")
df["value_label"] = df[IONIZATION].map(lambda v: f"{v:.2f}" if pd.notna(v) else "")
df["tooltip_value"] = df[IONIZATION].map(lambda v: f"{v:.3f} eV" if pd.notna(v) else "no measured value")

# Ramp: one domain value per stop, placed by its position in the data's range
lo, hi = df[IONIZATION].min(), df[IONIZATION].max()
positions = [p for p, _ in SEQ_FIELDS]
domain = [lo + p * (hi - lo) for p in positions]

# Tile text switches with the tile's luminance: dark ink on light fills, light ink on dark fills
t = ((df[IONIZATION] - lo) / (hi - lo)).fillna(0).to_numpy()
channels = np.array([[int(c[k : k + 2], 16) for k in (1, 3, 5)] for _, c in SEQ_FIELDS], dtype=float) / 255
fill = np.stack([np.interp(t, positions, channels[:, k]) for k in range(3)], axis=1)
linear = np.where(fill <= 0.04045, fill / 12.92, ((fill + 0.055) / 1.055) ** 2.4)
luminance = linear @ np.array([0.2126, 0.7152, 0.0722])
df["text_color"] = np.where(luminance > 0.19, INK_DARK_FIXED, INK_LIGHT_FIXED)
df.loc[df[IONIZATION].isna(), "text_color"] = INK_SOFT

df_null = df[df[IONIZATION].isna()]
df_valid = df[df[IONIZATION].notna()]

# Title with length-scaled font
title_str = "Ionization Energy · heatmap-periodic-table · python · altair · anyplot.ai"
n = len(title_str)
title_fontsize = round(16 * 67 / n) if n > 67 else 16

# Shared scales: y reversed so period 1 is at the top; the x padding makes the tiles square
X_PAD = 0.55
x_scale = alt.Scale(domain=[df[GROUP].min() - X_PAD, df[GROUP].max() + X_PAD], nice=False)
y_scale = alt.Scale(domain=[df[ROW].max() + 0.52, df[ROW].min() - 0.52], nice=False)

x_enc = {"scale": x_scale, "axis": None}
y_enc = {"scale": y_scale, "axis": None}

# Null / placeholder tiles (grey)
null_rects = (
    alt.Chart(df_null)
    .mark_rect()
    .encode(
        x=alt.X("x1", type="quantitative", **x_enc),
        x2="x2",
        y=alt.Y("y1", type="quantitative", **y_enc),
        y2="y2",
        color=alt.value(TILE_NULL),
        tooltip=[alt.Tooltip(SYMBOL_F, title="Symbol"), alt.Tooltip("tooltip_value", title=IONIZATION)],
    )
)

# Valid tiles colored by first ionization energy (Imprint sequential ramp for fields)
valid_rects = (
    alt.Chart(df_valid)
    .mark_rect()
    .encode(
        x=alt.X("x1", type="quantitative", **x_enc),
        x2="x2",
        y=alt.Y("y1", type="quantitative", **y_enc),
        y2="y2",
        color=alt.Color(
            VALUE_F,
            type="quantitative",
            title=IONIZATION,
            scale=alt.Scale(domain=domain, range=[c for _, c in SEQ_FIELDS], interpolate="rgb", clamp=True),
            legend=alt.Legend(
                orient="none",
                legendX=235,
                legendY=40,
                direction="horizontal",
                gradientLength=250,
                gradientThickness=16,
                titleFontSize=13,
                labelFontSize=12,
                titleColor=INK,
                labelColor=INK_SOFT,
                titleLimit=400,
                values=[float(v) for v in np.arange(np.ceil(lo / 5) * 5, hi, 5)],
                format=".0f",
                offset=0,
            ),
        ),
        tooltip=[
            alt.Tooltip(SYMBOL_F, title="Symbol"),
            alt.Tooltip(NUMBER_F, type="quantitative", title="Atomic number", format="d"),
            alt.Tooltip("tooltip_value", title=IONIZATION),
        ],
    )
)

# Atomic number: small text, top-left corner of each tile
number_text = (
    alt.Chart(df)
    .mark_text(align="left", baseline="top", fontSize=8, dy=3)
    .encode(
        x=alt.X("x_number", type="quantitative", **x_enc),
        y=alt.Y("y1", type="quantitative", **y_enc),
        text="number_label:N",
        color=alt.Color("text_color:N", scale=None, legend=None),
    )
)

# Element symbol: bold, centered in the tile
symbol_text = (
    alt.Chart(df)
    .mark_text(align="center", baseline="middle", fontSize=15, fontWeight="bold", dy=0)
    .encode(
        x=alt.X(GROUP_F, type="quantitative", **x_enc),
        y=alt.Y(ROW_F, type="quantitative", **y_enc),
        text=alt.Text(SYMBOL_F, type="nominal"),
        color=alt.Color("text_color:N", scale=None, legend=None),
    )
)

# Property value: small text at the bottom of colored tiles
value_text = (
    alt.Chart(df_valid)
    .mark_text(align="center", baseline="bottom", fontSize=8)
    .encode(
        x=alt.X(GROUP_F, type="quantitative", **x_enc),
        y=alt.Y("y2", type="quantitative", **y_enc),
        text="value_label:N",
        color=alt.Color("text_color:N", scale=None, legend=None),
    )
)

# Compose all layers; autosize fit makes width/height the whole chart
chart = (
    alt.layer(null_rects, valid_rects, number_text, symbol_text, value_text)
    .properties(
        width=CANVAS_W,
        height=CANVAS_H,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(title_str, fontSize=title_fontsize, color=INK, offset=8),
    )
    .configure_view(fill=PAGE_BG, stroke="transparent")
    .configure_legend(fillColor="transparent", strokeColor="transparent")
)

# Save PNG and HTML
chart.save(f"plot-{THEME}.png", scale_factor=4.0)
chart.save(f"plot-{THEME}.html")

# Fit-to-canvas safety net: never crop, only rescale and pad
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")
