"""anyplot.ai
treemap-basic: Basic Treemap
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Updated: 2027-01-02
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
            "Velqora",
            "Tessandrix",
            "Brimlux",
            "Pellingham Mutual",
            "Larkmoor Bancorp",
            "Fennpay",
            "Curadell",
            "Ostrevia Health",
            "Nimbrel",
            "Drumlow Oil",
            "Petravane",
            "Gasmere",
        ],
        MARKET_CAP: [3400, 3100, 2900, 950, 610, 560, 820, 480, 430, 470, 300, 220],
    }
)


# Plot: reads only df and the constants above
def _lighten(hex_color, t):
    """Blend hex_color toward white by fraction t (theme-independent)."""
    r, g, b = (round(int(hex_color[i : i + 2], 16) * (1 - t) + 255 * t) for i in (1, 3, 5))
    return f"#{r:02X}{g:02X}{b:02X}"


def _luminance(hex_color):
    """WCAG relative luminance of a hex color."""
    r, g, b = (int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5))
    r, g, b = (c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in (r, g, b))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _contrast(hex_a, hex_b):
    """WCAG contrast ratio between two hex colors."""
    hi, lo = sorted((_luminance(hex_a), _luminance(hex_b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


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

# Captions: dark ink on pale fills, page-light ink on the darker blue ones, so
# every name keeps at least 4.5:1 against its rectangle in both themes.
DARK_INK, LIGHT_INK = "#1A1A17", "#FAF8F1"
caption_rules = []
for serie_index, items in enumerate(sectors.values()):
    for item_index, item in enumerate(items):
        ink = DARK_INK if _contrast(item["color"], DARK_INK) >= 4.5 else LIGHT_INK
        first = 2 * item_index + 1  # each rectangle writes a name, then a value, as siblings
        caption_rules.append(
            f".text-overlay .serie-{serie_index} text:nth-child({first}), "
            f".text-overlay .serie-{serie_index} text:nth-child({first + 1}) {{fill: {ink} !important;}}"
        )

TITLE = "Market Capitalization by Sector · treemap-basic · python · pygal · anyplot.ai"

# Custom style for 3200x1800 px canvas with theme-adaptive colors
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=IMPRINT_PALETTE,
    opacity="1",
    title_font_size=round(66 * 67 / len(TITLE)),
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    # pygal spaces a caption's name and value lines by value_font_size; the CSS
    # below draws the value at 36 px, so the larger spacing opens the gap.
    value_font_size=60,
    # Treemap per-cell captions are CSS class text.label, styled by
    # value_label_font_size (not label_font_size, which only affects axis
    # text and has no effect on treemaps).
    value_label_font_size=32,
    stroke_width=2.5,
)

caption_css = (
    ".text-overlay text {text-anchor: middle !important; "
    'font-family: "DejaVu Sans Condensed", "DejaVu Sans", sans-serif !important;} '
    + ".text-overlay text.value {font-size: 36px !important;} "
    # Page-colored border between all rectangles, drawn over the fills
    f"rect.rect {{stroke: {PAGE_BG} !important; stroke-width: 5px !important;}} " + " ".join(caption_rules)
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
    css=("file://style.css", "file://graph.css", f"inline:{caption_css}"),
    value_formatter=lambda x: f"${x}B",
)

# Add data by sector
for sector, items in sectors.items():
    chart.add(sector, items)

# Save as PNG and HTML with theme suffix
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
