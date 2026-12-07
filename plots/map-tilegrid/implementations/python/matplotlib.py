"""anyplot.ai
map-tilegrid: Tile Grid Map for Equal-Area Geographic Comparison
Library: matplotlib 3.10.9 | Python 3.13.13
Quality: pending | Created: 2026-05-14
"""

import os

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.cm import ScalarMappable
from matplotlib.colors import LinearSegmentedColormap, Normalize


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Imprint sequential ramp (fields: colored tiles fill the plot)
SEQ_FIELDS = (
    [(0.0, "#66E2B2"), (0.369, "#009E73"), (0.803, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#404C02"), (0.487, "#009E73"), (1.0, "#CDD9FF")]
)
imprint_seq = LinearSegmentedColormap.from_list("imprint_seq", SEQ_FIELDS)

# Columns: set these to your table's column names
REGION = "State"  # role: region
VALUE = "Renewable energy share (%)"  # role: value
ROW = "Grid row"  # role: row
COL = "Grid column"  # role: col

# Data: replace this block with your own table, for example df = pd.read_csv("tiles.csv")
# US states tile grid layout with renewable energy share per state
df = pd.DataFrame(
    {
        REGION: [
            "ME",
            "MT",
            "ND",
            "MN",
            "WI",
            "MI",
            "VT",
            "NH",
            "WA",
            "ID",
            "WY",
            "SD",
            "IA",
            "IL",
            "IN",
            "OH",
            "PA",
            "NY",
            "MA",
            "OR",
            "NV",
            "CO",
            "NE",
            "MO",
            "KY",
            "WV",
            "VA",
            "NJ",
            "CT",
            "RI",
            "CA",
            "UT",
            "AZ",
            "KS",
            "AR",
            "TN",
            "NC",
            "SC",
            "MD",
            "DE",
            "NM",
            "OK",
            "LA",
            "MS",
            "AL",
            "GA",
            "TX",
            "FL",
            "DC",
            "AK",
            "HI",
        ],
        ROW: [
            0,
            1,
            1,
            1,
            1,
            1,
            1,
            1,
            2,
            2,
            2,
            2,
            2,
            2,
            2,
            2,
            2,
            2,
            2,
            3,
            3,
            3,
            3,
            3,
            3,
            3,
            3,
            3,
            3,
            3,
            4,
            4,
            4,
            4,
            4,
            4,
            4,
            4,
            4,
            4,
            5,
            5,
            5,
            5,
            5,
            5,
            6,
            6,
            6,
            7,
            7,
        ],
        COL: [
            10,
            3,
            4,
            5,
            6,
            7,
            9,
            10,
            0,
            1,
            2,
            3,
            4,
            5,
            6,
            7,
            8,
            9,
            10,
            0,
            1,
            2,
            3,
            4,
            5,
            6,
            7,
            8,
            9,
            10,
            0,
            1,
            2,
            3,
            4,
            5,
            6,
            7,
            8,
            9,
            2,
            3,
            4,
            5,
            6,
            7,
            3,
            7,
            8,
            0,
            1,
        ],
        VALUE: [
            72,
            65,
            54,
            48,
            22,
            18,
            88,
            32,
            84,
            78,
            15,
            81,
            62,
            24,
            11,
            10,
            16,
            38,
            19,
            72,
            42,
            35,
            43,
            17,
            9,
            6,
            21,
            11,
            14,
            22,
            58,
            24,
            38,
            55,
            18,
            16,
            24,
            18,
            12,
            10,
            45,
            52,
            11,
            8,
            13,
            17,
            28,
            20,
            5,
            30,
            36,
        ],
    }
)

# Plot: reads only df and the constants above
norm = Normalize(vmin=df[VALUE].min(), vmax=df[VALUE].max())
n_rows = df[ROW].max() + 1
n_cols = df[COL].max() + 1
TILE = 0.82
PAD = (1.0 - TILE) / 2.0

fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax.set_facecolor(PAGE_BG)

top3 = df.nlargest(3, VALUE)
bottom3 = df.nsmallest(3, VALUE)

for region, row, col, value in zip(df[REGION], df[ROW], df[COL], df[VALUE], strict=True):
    tile_color = imprint_seq(norm(value))
    highlight = INK if region in set(top3[REGION]) | set(bottom3[REGION]) else PAGE_BG
    ax.add_patch(
        mpatches.Rectangle(
            (col + PAD, -(row + 1) + PAD),
            TILE,
            TILE,
            facecolor=tile_color,
            edgecolor=highlight,
            linewidth=1.4 if highlight == INK else 1.0,
            zorder=2,
        )
    )
    r_c, g_c, b_c = tile_color[:3]
    lum = 0.2126 * r_c + 0.7152 * g_c + 0.0722 * b_c
    ax.text(
        col + 0.5,
        -(row + 0.5),
        region,
        ha="center",
        va="center",
        fontsize=7.5,
        fontweight="bold",
        color="#1A1A17" if lum > 0.45 else "#F0EFE8",
        zorder=3,
    )

ax.set_xlim(-0.2, n_cols + 0.2)
ax.set_ylim(-n_rows - 0.2, 0.2)
ax.set_aspect("equal", adjustable="box")
ax.axis("off")

cbar = fig.colorbar(ScalarMappable(cmap=imprint_seq, norm=norm), ax=ax, fraction=0.03, pad=0.02, shrink=0.8)
cbar.set_label(VALUE, fontsize=10, color=INK_SOFT, labelpad=8)
cbar.ax.tick_params(labelsize=8, labelcolor=INK_SOFT, colors=INK_SOFT)
cbar.outline.set_edgecolor(INK_SOFT)

title = "US Renewable Energy Share · map-tilegrid · python · matplotlib · anyplot.ai"
ax.set_title(title, fontsize=max(8, round(12 * 67 / len(title))), fontweight="medium", color=INK, pad=8)

summary = "Highest: " + "  ".join(f"{r} {v}%" for r, v in zip(top3[REGION], top3[VALUE], strict=True))
summary += "   |   Lowest: " + "  ".join(f"{r} {v}%" for r, v in zip(bottom3[REGION], bottom3[VALUE], strict=True))
fig.text(0.5, 0.035, summary, ha="center", va="center", fontsize=9, color=INK_SOFT)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
