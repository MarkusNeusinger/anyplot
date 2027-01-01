""" anyplot.ai
scatter-annotated: Annotated Scatter Plot with Text Labels
Library: plotly 7.1.0 | Python 3.14.11
Quality: 88/100 | Updated: 2027-01-01
"""

import os

import pandas as pd
from plotly import graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.10)" if THEME == "light" else "rgba(240,239,232,0.10)"

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
N_HIGHLIGHT = 3  # the largest points by x that get the accent color

# Columns: set these to your table's column names
MARKET_CAP = "Market Cap (Billion USD)"  # role: x
REVENUE = "Annual Revenue (Billion USD)"  # role: y
COMPANY = "Company"  # role: label

# Data: replace this block with your own table, for example df = pd.read_csv("companies.csv")
df = pd.DataFrame(
    {
        COMPANY: [
            "Apple",
            "Microsoft",
            "Alphabet",
            "Amazon",
            "Meta",
            "Tesla",
            "Nvidia",
            "Samsung",
            "TSMC",
            "Oracle",
            "Salesforce",
            "Netflix",
        ],
        MARKET_CAP: [2800, 2700, 1700, 1500, 900, 700, 1200, 350, 500, 300, 250, 250],
        REVENUE: [380, 210, 280, 520, 130, 95, 60, 230, 70, 50, 32, 33],
    }
)

# Plot: reads only df and the constants above
# Label offsets in pixels from the point (right/left, above/below); neighbours in the low-left cluster
# get directions that keep their leader lines apart
LABEL_OFFSETS = {
    "Apple": (50, -15),
    "Microsoft": (50, 15),
    "Alphabet": (60, 20),
    "Amazon": (-50, 15),
    "Meta": (0, 30),
    "Tesla": (0, -32),
    "Nvidia": (50, -15),
    "Samsung": (50, -15),
    "TSMC": (0, 32),
    "Oracle": (0, -32),
    "Salesforce": (0, 32),
    "Netflix": (-55, -32),
}
top_names = set(df.nlargest(N_HIGHLIGHT, MARKET_CAP)[COMPANY])
is_top = df[COMPANY].isin(top_names)

fig = go.Figure()
groups = [
    (f"{N_HIGHLIGHT} largest by market cap", df[is_top], IMPRINT_PALETTE[1], 13, 1),
    ("All others", df[~is_top], IMPRINT_PALETTE[0], 10, 2),
]
for name, part, color, size, rank in groups:
    fig.add_trace(
        go.Scatter(
            x=part[MARKET_CAP],
            y=part[REVENUE],
            mode="markers",
            name=name,
            legendrank=rank,
            marker=dict(size=size, color=color, opacity=0.8, line=dict(width=1.2, color=PAGE_BG)),
            text=part[COMPANY],
            customdata=part[REVENUE] / part[MARKET_CAP],
            hovertemplate=(
                "<b>%{text}</b><br>"
                + MARKET_CAP
                + ": $%{x:.0f}B<br>"
                + REVENUE
                + ": $%{y:.0f}B<br>"
                + "Revenue / market cap: %{customdata:.2f}x<extra></extra>"
            ),
        )
    )

annotations = []
for company, cap, rev in zip(df[COMPANY], df[MARKET_CAP], df[REVENUE]):
    ax, ay = LABEL_OFFSETS.get(company, (50, -15))
    accent = company in top_names
    annotations.append(
        dict(
            x=cap,
            y=rev,
            text=f"<b>{company}</b>",
            showarrow=True,
            arrowhead=0,
            arrowwidth=1,
            arrowcolor=INK_SOFT,
            standoff=6,
            ax=ax,
            ay=ay,
            font=dict(size=10, color=INK),
            bgcolor=ELEVATED_BG,
            bordercolor=IMPRINT_PALETTE[1] if accent else INK_SOFT,
            borderwidth=1.2 if accent else 0.8,
            borderpad=3,
        )
    )

# Style
fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    title=dict(
        text="scatter-annotated · python · plotly · anyplot.ai",
        font=dict(size=16, color=INK),
        x=0.5,
        xanchor="center",
        y=0.97,
        yanchor="top",
    ),
    xaxis=dict(
        title=dict(text=MARKET_CAP, font=dict(size=12, color=INK)),
        tickfont=dict(size=10, color=INK_SOFT),
        gridcolor=GRID,
        gridwidth=1,
        showline=True,
        linewidth=1,
        linecolor=INK_SOFT,
        range=[-0.08 * df[MARKET_CAP].max(), df[MARKET_CAP].max() * 1.1],
        zeroline=False,
    ),
    yaxis=dict(
        title=dict(text=REVENUE, font=dict(size=12, color=INK)),
        tickfont=dict(size=10, color=INK_SOFT),
        gridcolor=GRID,
        gridwidth=1,
        showline=True,
        linewidth=1,
        linecolor=INK_SOFT,
        range=[-0.12 * df[REVENUE].max(), df[REVENUE].max() * 1.12],
        zeroline=False,
    ),
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    annotations=annotations,
    margin=dict(l=70, r=40, t=80, b=60),
    showlegend=True,
    legend=dict(
        orientation="h",
        x=0.5,
        xanchor="center",
        y=1.0,
        yanchor="bottom",
        font=dict(size=11, color=INK_SOFT),
        bgcolor="rgba(0,0,0,0)",
        itemclick=False,
        itemdoubleclick=False,
    ),
    hovermode="closest",
    font=dict(family="Arial, sans-serif", color=INK),
)

fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
