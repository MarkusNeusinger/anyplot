"""anyplot.ai
treemap-basic: Basic Treemap
Library: pygal 3.1.3 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os

import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions, one per sector in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SECTOR = "Sector"  # role: category
COMPANY = "Company"  # role: subcategory
MARKET_CAP = "Market capitalization ($B)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("market_cap.csv")
df = pd.DataFrame(
    {
        SECTOR: ["Technology"] * 3 + ["Financials"] * 3 + ["Healthcare"] * 3 + ["Energy"] * 3,
        COMPANY: [
            "Apple",
            "Microsoft",
            "Nvidia",
            "Berkshire Hathaway",
            "JPMorgan Chase",
            "Visa",
            "Eli Lilly",
            "UnitedHealth",
            "J&J",
            "ExxonMobil",
            "Chevron",
            "Shell",
        ],
        MARKET_CAP: [3400, 3100, 2900, 950, 610, 560, 820, 480, 430, 470, 300, 220],
    }
)


# Plot: reads only df and the constants above
def _lighten(hex_color, t):
    """Blend hex_color toward white by fraction t (theme-independent)."""
    r, g, b = (round(int(hex_color[i : i + 2], 16) * (1 - t) + 255 * t) for i in (1, 3, 5))
    return f"#{r:02X}{g:02X}{b:02X}"


# Value-proportional shading within each sector: the largest company keeps
# the full sector color, smaller ones lighten toward white, reinforcing the
# size hierarchy beyond flat category coloring. Applied identically in both
# themes so data colors stay theme-independent.
sectors = {}
for sector_index, (sector, group) in enumerate(df.groupby(SECTOR, sort=False)):
    sector_color = IMPRINT_PALETTE[sector_index % len(IMPRINT_PALETTE)]
    max_value = group[MARKET_CAP].max()
    sectors[sector] = [
        {"value": value, "label": company, "color": _lighten(sector_color, 0.35 * (1 - value / max_value))}
        for company, value in group[[COMPANY, MARKET_CAP]].itertuples(index=False)
    ]

TITLE = "Market Capitalization by Sector · treemap-basic · python · pygal · anyplot.ai"

# Custom style for 3200x1800 px canvas with theme-adaptive colors
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=IMPRINT_PALETTE,
    title_font_size=round(66 * 67 / len(TITLE)),
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    # Treemap per-cell captions are CSS class text.label, styled by
    # value_label_font_size (not label_font_size, which only affects axis
    # text and has no effect on treemaps).
    value_label_font_size=32,
    stroke_width=2.5,
    # Fills at full opacity so each sector keeps the same color in both themes
    opacity="1",
    opacity_hover="0.9",
)

# Create treemap
chart = pygal.Treemap(
    width=3200,
    height=1800,
    style=custom_style,
    title=TITLE,
    legend_at_bottom=True,
    legend_at_bottom_columns=4,
    print_values=True,
    print_labels=True,
    # Captions: theme ink for contrast, centered in the cell; the name moves up and
    # the value down so a clear gap separates the two lines. Scoped to .series so
    # the hover box keeps pygal's own text placement.
    css=(
        "file://style.css",
        "file://graph.css",
        f"inline:.series text.label, .series text.value {{fill: {INK} !important; text-anchor: middle;}}",
        "inline:.series text.label {transform: translate(0, -18px);}",
        "inline:.series text.value {transform: translate(0, 16px);}",
    ),
    value_formatter=lambda x: f"${x}B",
)

# Add data by sector
for sector, items in sectors.items():
    chart.add(sector, items)

# Save as PNG and HTML with theme suffix
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
