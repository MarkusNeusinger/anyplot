""" anyplot.ai
treemap-basic: Basic Treemap
Library: plotly 7.1.0 | Python 3.14.11
Quality: 89/100 | Updated: 2026-12-26
"""

import colorsys
import os
import sys

import pandas as pd


sys.path = [p for p in sys.path if p != os.path.dirname(os.path.abspath(__file__))]
import plotly.graph_objects as go  # noqa: E402


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (canonical order), one position per main category
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
DARK_INK, LIGHT_INK = "#1A1A17", "#F0EFE8"  # the two text extremes a tile can use


def lighten(hex_color, amount):
    """Blend a hex color toward white in HLS space; amount 0=unchanged, 1=white."""
    r, g, b = (int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5))
    h, lightness, s = colorsys.rgb_to_hls(r, g, b)
    lightness = lightness + (1 - lightness) * amount
    r2, g2, b2 = colorsys.hls_to_rgb(h, lightness, s)
    return f"#{round(r2 * 255):02X}{round(g2 * 255):02X}{round(b2 * 255):02X}"


def channel(c):
    """Linearize one 0-255 sRGB channel for the WCAG luminance formula."""
    c /= 255
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def relative_luminance(hex_color):
    """WCAG relative luminance of a hex color."""
    r, g, b = (channel(int(hex_color[i : i + 2], 16)) for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def best_text_color(bg_hex):
    """Pick the ink extreme with higher WCAG contrast against bg_hex."""
    bg_lum = relative_luminance(bg_hex)
    contrast_dark = (bg_lum + 0.05) / (relative_luminance(DARK_INK) + 0.05)
    contrast_light = (relative_luminance(LIGHT_INK) + 0.05) / (bg_lum + 0.05)
    return DARK_INK if contrast_dark >= contrast_light else LIGHT_INK


# Columns: set these to your table's column names
CATEGORY = "Department"  # role: category
SUBCATEGORY = "Cost center"  # role: subcategory
VALUE = "Budget (thousand USD)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("budget.csv")
df = pd.DataFrame(
    {
        CATEGORY: ["Engineering"] * 4 + ["Marketing"] * 3 + ["Sales"] * 3 + ["Operations"] * 2 + ["HR"] * 2,
        SUBCATEGORY: [
            "Infrastructure",
            "Product Dev",
            "QA",
            "Research",
            "Digital Ads",
            "Content",
            "Events",
            "Direct Sales",
            "Partnerships",
            "Support",
            "Logistics",
            "Facilities",
            "Recruiting",
            "Training",
        ],
        VALUE: [450, 380, 120, 200, 280, 150, 90, 320, 180, 140, 160, 120, 110, 80],
    }
)

# Plot: reads only df and the constants above
# Departments are independent roots (parent "") rather than children of one synthetic
# root: Plotly's static export always renders a breadcrumb strip for a single unifying
# root (a kaleido quirk that ignores pathbar.visible=False), so per-department roots
# keep the canvas free of that stray element. Node ids combine department and cost
# center so equal cost-center names under different departments never collide.
departments = list(df[CATEGORY].unique())
totals = df.groupby(CATEGORY, sort=False)[VALUE].sum()
dept_color = {dept: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, dept in enumerate(departments)}

ids = departments + (df[CATEGORY] + "/" + df[SUBCATEGORY]).tolist()
labels = departments + df[SUBCATEGORY].tolist()
parents = [""] * len(departments) + df[CATEGORY].tolist()
treemap_values = totals.tolist() + df[VALUE].tolist()

# Shading: within each department the largest cost center keeps the full hue and
# smaller ones lighten, a second encoding of magnitude layered on top of area.
lo = df.groupby(CATEGORY)[VALUE].transform("min")
hi = df.groupby(CATEGORY)[VALUE].transform("max")
share = ((df[VALUE] - lo) / (hi - lo).where(hi > lo, 1)).where(hi > lo, 1.0)
leaf_colors = [lighten(dept_color[dept], 0.55 - 0.4 * s) for dept, s in zip(df[CATEGORY], share, strict=True)]
colors = [dept_color[dept] for dept in departments] + leaf_colors

text = [f"<b>{dept}</b><br>${total:,.0f}K" for dept, total in totals.items()]
text += [f"{sub}<br>${val:,.0f}K" for sub, val in zip(df[SUBCATEGORY], df[VALUE], strict=True)]

# Hover share line: department headers show their share of the whole budget,
# cost centers their share of the department.
dept_total = df.groupby(CATEGORY)[VALUE].transform("sum")
hover_share = [f"Share of total budget: {t / totals.sum():.1%}" for t in totals]
hover_share += [f"Share of department: {v / t:.1%}" for v, t in zip(df[VALUE], dept_total, strict=True)]

# Depth-aware text: bold 24px headers and 16px leaf labels each pick black or cream
# from their own fill, so every label reads in both themes.
textsizes = [24] * len(departments) + [16] * len(df)
textcolors = [best_text_color(c) for c in colors]

fig = go.Figure(
    go.Treemap(
        ids=ids,
        labels=labels,
        parents=parents,
        values=treemap_values,
        branchvalues="total",
        pathbar={"visible": False},
        text=text,
        textinfo="text",
        textposition="middle center",
        textfont={"size": textsizes, "color": textcolors},
        marker={
            "colors": colors,
            "line": {"width": 2, "color": PAGE_BG},
            "cornerradius": 6,
            "pad": {"t": 22, "l": 4, "r": 4, "b": 4},
        },
        customdata=hover_share,
        hovertemplate="<b>%{label}</b><br>Budget: $%{value:,.0f}K<br>%{customdata}<extra></extra>",
    )
)

# Style
fig.update_layout(
    autosize=False,
    title={
        "text": "treemap-basic · python · plotly · anyplot.ai",
        "font": {"size": 20, "color": INK},
        "x": 0.5,
        "xanchor": "center",
        "y": 1,
        "yref": "container",
        "yanchor": "top",
        "pad": {"t": 8},
    },
    margin={"t": 14, "l": 20, "r": 20, "b": 20},
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK_SOFT, "size": 14},
)

# Save: 3200 x 1800 (landscape)
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
