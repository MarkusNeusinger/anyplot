""" anyplot.ai
pie-basic: Basic Pie Chart
Library: plotly 7.1.0 | Python 3.14.11
Quality: 86/100 | Updated: 2027-01-02
"""

import os

import pandas as pd
import plotly.graph_objects as go


# Theme
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per slice in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
PROCESSOR = "Payment processor"  # role: category
MARKET_SHARE = "Market share (%)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("shares.csv")
df = pd.DataFrame(
    {PROCESSOR: ["Paylark", "Cardova", "Tillsby", "Dimra", "Tapwell", "Others"], MARKET_SHARE: [38, 26, 18, 7, 5, 6]}
)

# Plot: reads only df and the constants above


def luminance(hex_color):
    channels = [int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


largest = df[MARKET_SHARE].idxmax()
pull = [0.08 if i == largest else 0 for i in range(len(df))]
# Label inside a slice: dark ink or white, whichever contrasts more with the slice color (same in both themes)
slice_colors = [IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(len(df))]
label_colors = ["#1A1A17" if contrast("#1A1A17", c) >= contrast("#FFFFFF", c) else "#FFFFFF" for c in slice_colors]

fig = go.Figure(
    data=[
        go.Pie(
            labels=df[PROCESSOR],
            values=df[MARKET_SHARE],
            texttemplate="%{label}<br>%{percent:.0%}",
            textposition="auto",
            insidetextorientation="horizontal",
            insidetextfont={"size": 13, "color": label_colors},
            outsidetextfont={"size": 13, "color": INK},
            hovertemplate="<b>%{label}</b><br>%{value}% market share<extra></extra>",
            marker={"colors": slice_colors, "line": {"color": PAGE_BG, "width": 3}},
            pull=pull,
            sort=False,
            direction="clockwise",
            rotation=90,
            domain={"x": [0.03, 0.71], "y": [0.06, 0.9]},
        )
    ]
)

# Layout
fig.update_layout(
    autosize=False,
    title={
        "text": (
            "pie-basic · python · plotly · anyplot.ai"
            f"<br><span style='font-size:11px;color:{INK_SOFT}'>"
            "Global digital payment market share, 2024</span>"
        ),
        "font": {"size": 16, "color": INK, "family": "Arial, sans-serif"},
        "x": 0.5,
        "xanchor": "center",
        "yanchor": "top",
        "y": 0.97,
    },
    legend={
        "font": {"size": 12, "color": INK_SOFT},
        "orientation": "v",
        "yanchor": "middle",
        "y": 0.5,
        "xanchor": "left",
        "x": 0.82,
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    margin={"t": 60, "b": 35, "l": 20, "r": 20},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
