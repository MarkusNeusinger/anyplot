"""anyplot.ai
timeline-basic: Event Timeline
Library: plotly 6.7.0 | Python 3.13.13
Quality: pending | Updated: 2026-05-11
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

# Constants
STEM_LENGTHS = [0.3, 0.6]  # label distance from the axis; alternates so neighbouring labels sit at different heights

# Columns: set these to your table's column names
DATE = "Date"  # role: date
EVENT = "Event"  # role: event
PHASE = "Phase"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("milestones.csv")
df = pd.DataFrame(
    {
        DATE: pd.to_datetime(
            [
                "2025-01-13",
                "2025-02-10",
                "2025-03-03",
                "2025-04-22",
                "2025-06-16",
                "2025-07-07",
                "2025-08-04",
                "2025-09-15",
                "2025-11-03",
                "2025-12-08",
            ]
        ),
        EVENT: [
            "Kickoff",
            "Specs Signed",
            "Design Review",
            "Prototype",
            "Alpha Build",
            "Feature Freeze",
            "Beta Release",
            "Security Audit",
            "Public Launch",
            "Retrospective",
        ],
        PHASE: ["Planning"] * 3 + ["Build"] * 2 + ["Test"] * 3 + ["Launch"] * 2,
    }
)

# Plot: reads only df and the constants above
n = len(df)
side = [1 if i % 2 == 0 else -1 for i in range(n)]  # alternate above and below the axis
reach = [side[i] * STEM_LENGTHS[(i // 2) % len(STEM_LENGTHS)] for i in range(n)]
span = df[DATE].max() - df[DATE].min()
x_lo, x_hi = df[DATE].min() - span * 0.06, df[DATE].max() + span * 0.06

fig = go.Figure()

# Timeline axis
fig.add_trace(
    go.Scatter(
        x=[x_lo, x_hi], y=[0, 0], mode="lines", line=dict(color=INK_SOFT, width=2), hoverinfo="skip", showlegend=False
    )
)

# Connectors from each marker to its label (one trace, gaps between segments)
stem_x, stem_y = [], []
for date, y in zip(df[DATE], reach, strict=True):
    stem_x += [date, date, None]
    stem_y += [0, y, None]
fig.add_trace(
    go.Scatter(
        x=stem_x,
        y=stem_y,
        mode="lines",
        line=dict(color=INK_SOFT, width=1, dash="dot"),
        hoverinfo="skip",
        showlegend=False,
    )
)

# Event labels at the end of each connector
fig.add_trace(
    go.Scatter(
        x=df[DATE],
        y=reach,
        mode="text",
        text=[f"<b>{event}</b><br>{date:%d %b}" for event, date in zip(df[EVENT], df[DATE], strict=True)],
        textposition=["top center" if y > 0 else "bottom center" for y in reach],
        textfont=dict(size=10, color=INK),
        hoverinfo="skip",
        showlegend=False,
    )
)

# Markers, one trace per category
for i, (phase, rows) in enumerate(df.groupby(PHASE, sort=False)):
    fig.add_trace(
        go.Scatter(
            x=rows[DATE],
            y=[0] * len(rows),
            mode="markers",
            marker=dict(size=11, color=IMPRINT_PALETTE[i], line=dict(color=PAGE_BG, width=1.5)),
            name=str(phase),
            customdata=rows[EVENT],
            hovertemplate="<b>%{customdata}</b><br>%{x|%d %B %Y}<extra></extra>",
        )
    )

fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    title=dict(
        text="timeline-basic · python · plotly · anyplot.ai", font=dict(size=16, color=INK), x=0.5, xanchor="center"
    ),
    xaxis=dict(
        title=dict(text=DATE, font=dict(size=12, color=INK)),
        tickfont=dict(size=10, color=INK_SOFT),
        range=[x_lo, x_hi],
        tickformat="%b %Y",
        dtick="M1",
        showgrid=True,
        gridcolor=GRID,
        zeroline=False,
        showline=False,
    ),
    yaxis=dict(visible=False, range=[-1, 1], fixedrange=True),
    template="plotly_white",
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font=dict(color=INK),
    legend=dict(
        title=dict(text=PHASE, font=dict(size=11, color=INK)),
        orientation="h",
        yanchor="top",
        y=-0.2,
        xanchor="center",
        x=0.5,
        font=dict(size=11, color=INK_SOFT),
        bgcolor=ELEVATED_BG,
        bordercolor=INK_SOFT,
        borderwidth=1,
    ),
    margin=dict(l=40, r=40, t=60, b=100),
)

# Save as PNG and HTML
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
