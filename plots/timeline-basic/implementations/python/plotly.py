"""anyplot.ai
timeline-basic: Event Timeline
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-05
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
GRID = "rgba(26,26,23,0.10)" if THEME == "light" else "rgba(240,239,232,0.10)"

# Imprint palette: all eight positions, one per category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
DATE = "Date"  # role: date
EVENT = "Event"  # role: event
CATEGORY = "Category"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("events.csv")
df = pd.DataFrame(
    {
        DATE: pd.to_datetime(
            [
                "2023-01-16",
                "2023-02-27",
                "2023-04-03",
                "2023-05-22",
                "2023-06-12",
                "2023-10-09",
                "2023-10-30",
                "2024-02-12",
                "2024-08-19",
            ]
        ),
        EVENT: [
            "Project Kickoff",
            "Requirements Signed Off",
            "Architecture Review",
            "Prototype Demo",
            "Alpha Build",
            "Beta Release",
            "Security Audit",
            "Public Launch",
            "Version 2.0 Shipped",
        ],
        CATEGORY: ["Planning", "Planning", "Design", "Design", "Development", "Testing", "Testing", "Launch", "Launch"],
    }
)

# Plot: reads only df and the constants above
# Labels alternate above and below the axis; each side staggers two stem heights
side = [1 if i % 2 == 0 else -1 for i in range(len(df))]
tier = [(i // 2) % 2 for i in range(len(df))]
stem = [s * (0.4 + 0.45 * t) for s, t in zip(side, tier)]
categories = list(df[CATEGORY].unique())
span = df[DATE].max() - df[DATE].min()
x_range = [df[DATE].min() - span * 0.09, df[DATE].max() + span * 0.09]

fig = go.Figure()

# Timeline axis line
fig.add_trace(
    go.Scatter(
        x=x_range, y=[0, 0], mode="lines", line=dict(color=INK_SOFT, width=3), hoverinfo="skip", showlegend=False
    )
)

# One connector per event, from the axis to its label
for date, y_end in zip(df[DATE], stem):
    fig.add_trace(
        go.Scatter(
            x=[date, date],
            y=[0, y_end],
            mode="lines",
            line=dict(color=INK_SOFT, width=1.2, dash="dot"),
            hoverinfo="skip",
            showlegend=False,
        )
    )

# Event markers at their dates, one trace per category
for i, category in enumerate(categories):
    rows = df[df[CATEGORY] == category]
    fig.add_trace(
        go.Scatter(
            x=rows[DATE],
            y=[0] * len(rows),
            mode="markers",
            marker=dict(size=11, color=IMPRINT_PALETTE[i], line=dict(color=PAGE_BG, width=1.5)),
            name=category,
            customdata=list(zip(rows[EVENT], rows[DATE].dt.strftime("%B %d, %Y"))),
            hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[1]}<extra></extra>",
        )
    )

# Event name with its date underneath, placed at the end of the connector
for date, event, y_end in zip(df[DATE], df[EVENT], stem):
    fig.add_annotation(
        x=date,
        y=y_end,
        text=f"<b>{event}</b><br>{date:%b %Y}",
        showarrow=False,
        font=dict(size=10, color=INK),
        xanchor="center",
        yanchor="bottom" if y_end > 0 else "top",
        yshift=3 if y_end > 0 else -3,
    )

# Style
fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    title=dict(text="timeline-basic · python · plotly · anyplot.ai", font=dict(size=16, color=INK), x=0.5),
    xaxis=dict(
        title=dict(text=DATE, font=dict(size=12, color=INK)),
        tickfont=dict(size=10, color=INK_SOFT),
        type="date",
        range=x_range,
        dtick="M3",
        tickformat="%b %Y",
        showgrid=True,
        gridcolor=GRID,
        gridwidth=1,
        zeroline=False,
        linecolor=INK_SOFT,
    ),
    yaxis=dict(visible=False, range=[-1.55, 1.55], fixedrange=True),
    template="plotly_white",
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font=dict(color=INK),
    legend=dict(
        orientation="h",
        yanchor="bottom",
        y=1.0,
        xanchor="center",
        x=0.5,
        font=dict(size=10, color=INK_SOFT),
        bgcolor=ELEVATED_BG,
        bordercolor=INK_SOFT,
        borderwidth=1,
    ),
    margin=dict(l=40, r=40, t=80, b=60),
)

# Save as PNG and HTML
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
