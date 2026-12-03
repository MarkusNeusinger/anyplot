""" anyplot.ai
box-horizontal: Horizontal Box Plot
Library: plotly 7.1.0 | Python 3.14.10
Quality: 83/100 | Updated: 2026-12-03
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.10)" if THEME == "light" else "rgba(240,239,232,0.10)"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
SERVICE = "Service type"  # role: categories
RESPONSE = "Response time (ms)"  # role: values

# Data: replace this block with your own table, for example df = pd.read_csv("response_times.csv")
np.random.seed(42)
distributions = {
    "Database Query": (120, 40, 15),
    "API Gateway": (85, 25, 8),
    "Authentication": (45, 15, 5),
    "File Storage": (200, 80, 20),
    "Cache Lookup": (15, 5, 3),
    "Message Queue": (65, 30, 10),
}
rows = []
for service, (mean, std, n_outliers) in distributions.items():
    values = np.random.normal(mean, std, 100)
    outliers = np.random.normal(mean + 3 * std, std / 2, n_outliers)
    # Response times cannot be negative
    values = np.maximum(np.concatenate([values, outliers]), 5)
    rows.append(pd.DataFrame({SERVICE: service, RESPONSE: values}))
df = pd.concat(rows, ignore_index=True)

# Plot: reads only df and the constants above
# Sort services by median response time for easier comparison
order = df.groupby(SERVICE)[RESPONSE].median().sort_values().index

fig = go.Figure()
for i, service in enumerate(order):
    color = IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]
    fig.add_trace(
        go.Box(
            x=df.loc[df[SERVICE] == service, RESPONSE],
            name=service,
            orientation="h",
            marker=dict(color=color, size=7, opacity=0.8, line=dict(color=INK_SOFT, width=1)),
            line=dict(color=INK_SOFT, width=1.5),
            fillcolor=color,
            boxmean=False,
            hovertemplate="<b>%{name}</b><br>Value: %{x:.1f} ms<extra></extra>",
        )
    )

fig.update_layout(
    title=dict(
        text="box-horizontal · python · plotly · anyplot.ai", font=dict(size=18, color=INK), x=0.5, xanchor="center"
    ),
    xaxis=dict(
        title=dict(text=RESPONSE, font=dict(size=14, color=INK)),
        tickfont=dict(size=12, color=INK_SOFT),
        gridcolor=GRID,
        gridwidth=1,
        linecolor=INK_SOFT,
        zerolinecolor=GRID,
    ),
    yaxis=dict(
        title=dict(text=SERVICE, font=dict(size=14, color=INK)),
        tickfont=dict(size=12, color=INK_SOFT),
        linecolor=INK_SOFT,
    ),
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    showlegend=False,
    autosize=False,
    width=800,
    height=450,
    margin=dict(l=100, r=30, t=60, b=60),
    font=dict(color=INK),
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
