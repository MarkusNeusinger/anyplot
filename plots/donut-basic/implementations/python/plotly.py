""" anyplot.ai
donut-basic: Basic Donut Chart
Library: plotly 7.1.0 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-02
"""

import os

import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette — 8 hues in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: category
BUDGET = "Budget (million USD)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("budget.csv")
# FY2026 corporate budget allocation ($100M total)
df = pd.DataFrame(
    {DEPARTMENT: ["Engineering", "Sales", "Marketing", "Operations", "R&D", "G&A"], BUDGET: [42, 24, 14, 10, 6, 4]}
)

# Plot
total = df[BUDGET].sum()
font_family = "Inter, Arial, sans-serif"

fig = go.Figure(
    data=[
        go.Pie(
            labels=df[DEPARTMENT],
            values=df[BUDGET],
            hole=0.55,
            marker={
                "colors": IMPRINT_PALETTE,
                "line": {"color": PAGE_BG, "width": 3},  # theme-adaptive separator lines
            },
            textinfo="label+percent",
            textfont={"size": 18, "color": INK, "family": font_family},
            textposition="outside",
            sort=False,
            direction="clockwise",
            rotation=327,
            automargin=True,
            hovertemplate="<b>%{label}</b><br>%{percent:.0%}<br>$%{value}M<extra></extra>",
        )
    ]
)

# Three-level center annotation: header / bold total / year
fig.add_annotation(
    text="Total Budget", x=0.5, y=0.62, font={"size": 22, "color": INK_SOFT, "family": font_family}, showarrow=False
)
fig.add_annotation(
    text=f"<b>${total}M</b>", x=0.5, y=0.5, font={"size": 56, "color": INK, "family": font_family}, showarrow=False
)
fig.add_annotation(
    text="FY2026", x=0.5, y=0.38, font={"size": 18, "color": INK_MUTED, "family": font_family}, showarrow=False
)

title = "donut-basic · python · plotly · anyplot.ai"
fig.update_layout(
    autosize=False,
    width=600,
    height=600,
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK, "family": font_family},
    title={"text": title, "font": {"size": 16, "color": INK}, "x": 0.5, "xanchor": "center"},
    showlegend=False,
    margin={"l": 80, "r": 80, "t": 80, "b": 80},
)

# Save — square 2400×2400 px (symmetric donut chart)
fig.write_image(f"plot-{THEME}.png", width=600, height=600, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
