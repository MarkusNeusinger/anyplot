"""anyplot.ai
marimekko-basic: Basic Marimekko Chart
Library: plotly 6.9.0 | Python 3.13.14
Quality: pending | Updated: 2026-07-24
"""

import os

import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette — first series always #009E73
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants


def relative_luminance(hex_color):
    """WCAG relative luminance of a hex color."""
    r, g, b = (int(hex_color.lstrip("#")[i : i + 2], 16) / 255 for i in (0, 2, 4))
    r, g, b = (c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in (r, g, b))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


REGION = "Region (width = market size)"  # role: x_category
PRODUCT_LINE = "Product Line"  # role: y_category
REVENUE = "Revenue ($M)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("sales.csv")
df = pd.DataFrame(
    {
        REGION: ["North America", "Europe", "Asia Pacific", "Latin America"] * 3,
        PRODUCT_LINE: ["Enterprise"] * 4 + ["SMB"] * 4 + ["Consumer"] * 4,
        REVENUE: [120, 55, 150, 30, 90, 65, 120, 40, 60, 45, 180, 50],
    }
)

# Plot
table = df.pivot_table(index=REGION, columns=PRODUCT_LINE, values=REVENUE, sort=False, aggfunc="sum")
regions = list(table.index)
products = list(table.columns)
column_totals = table.sum(axis=1)
widths = (column_totals / column_totals.sum()).tolist()
x_positions = [sum(widths[:j]) + widths[j] / 2 for j in range(len(widths))]

fig = go.Figure()
for i, product in enumerate(products):
    shares = table[product] / column_totals
    bottoms = table[products[:i]].sum(axis=1) / column_totals
    color = IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]
    label_ink = "#1A1A17" if relative_luminance(color) > 0.179 else "#FFFFFF"
    fig.add_trace(
        go.Bar(
            x=x_positions,
            y=shares,
            width=widths,
            name=product,
            marker={"color": color, "line": {"color": ELEVATED_BG, "width": 2}},
            base=bottoms,
            text=[f"${v:.0f}M" for v in table[product]],
            textposition="inside",
            insidetextanchor="middle",
            textfont={"size": 11, "color": label_ink},
            hovertemplate=(
                "<b>%{customdata[0]}</b><br>"
                "Product: " + str(product) + "<br>"
                "Value: $%{customdata[1]:.0f}M<br>"
                "Share: %{y:.1%}<extra></extra>"
            ),
            customdata=list(zip(regions, table[product], strict=True)),
        )
    )

# Style
fig.update_layout(
    autosize=False,
    template="none",
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    title={
        "text": "Market Share by Region · marimekko-basic · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={
        "title": {"text": REGION, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "tickmode": "array",
        "tickvals": x_positions,
        "ticktext": regions,
        "range": [0, 1],
        "showgrid": False,
        "showline": True,
        "mirror": False,
        "linecolor": INK_SOFT,
        "zerolinecolor": INK_SOFT,
    },
    yaxis={
        "title": {"text": "Product Mix (share within region)", "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "tickformat": ".0%",
        "range": [0, 1],
        "showgrid": True,
        "showline": True,
        "mirror": False,
        "gridwidth": 1,
        "gridcolor": GRID,
        "linecolor": INK_SOFT,
        "zerolinecolor": INK_SOFT,
    },
    barmode="stack",
    bargap=0.02,
    legend={
        "title": {"text": PRODUCT_LINE, "font": {"size": 11, "color": INK}},
        "font": {"size": 10, "color": INK_SOFT},
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "orientation": "v",
        "yanchor": "top",
        "y": 1,
        "xanchor": "left",
        "x": 1.02,
    },
    hoverlabel={"bgcolor": ELEVATED_BG, "bordercolor": INK_SOFT, "font": {"color": INK, "size": 10}},
    margin={"l": 85, "r": 120, "t": 60, "b": 65},
)

# Hard target: 3200 x 1800 landscape (see prompts/library/plotly.md "Canvas — hard rule")
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
