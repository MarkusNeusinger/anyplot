"""anyplot.ai
bar-spine: Spine Plot for Two-Variable Proportions
Library: plotly 7.1.0 | Python 3.13.15
Quality: pending | Updated: 2026-09-27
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

# Imprint palette: all eight positions in canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
# Imprint semantic exception: literal subscription statuses map to the status
# anchors a reader expects (good=green, warning=amber, bad=red); any other
# status falls back to the palette position.
SEMANTIC = {"Active": "#009E73", "On Trial": "#DDCC77", "Cancelled": "#AE3030"}
GOOD, BAD = "Active", "Cancelled"  # statuses the two callouts compare
LIGHT_FILLS = {"#DDCC77"}  # fills that need dark ink for in-segment labels
LABEL_MIN_SHARE = 0.09  # segments thinner than this stay unlabeled

# Columns: set these to your table's column names
CHANNEL = "Acquisition channel"  # role: x_category
STATUS = "Status"  # role: fill_category
CUSTOMERS = "Customers"  # role: count

# Data: replace this block with your own table, for example df = pd.read_csv("subscriptions.csv")
channels = ["Direct", "Organic Search", "Social Media", "Email", "Referral"]
outcome_counts = {
    "Active": [220, 380, 350, 170, 185],
    "On Trial": [110, 155, 215, 80, 40],
    "Cancelled": [70, 85, 265, 60, 15],
}
df = pd.DataFrame(
    {
        CHANNEL: [ch for _ in outcome_counts for ch in channels],
        STATUS: [status for status, counts in outcome_counts.items() for _ in counts],
        CUSTOMERS: [n for counts in outcome_counts.values() for n in counts],
    }
)

# Plot: reads only df and the constants above
table = df.pivot_table(index=CHANNEL, columns=STATUS, values=CUSTOMERS, aggfunc="sum", sort=False)
sizes = table.sum(axis=1)
props = table.div(sizes, axis=0)

# Bar widths proportional to the marginal counts; centers along the cumulative axis
widths = sizes / sizes.sum()
centers = widths.cumsum() - widths / 2

fig = go.Figure()
for i, status in enumerate(table.columns):
    share = props[status]
    fill = SEMANTIC.get(status, IMPRINT_PALETTE[i])
    fig.add_trace(
        go.Bar(
            name=str(status),
            x=centers,
            y=share,
            width=widths,
            marker_color=fill,
            marker_line_width=0,
            text=[f"{p:.0%}" if pd.notna(p) and p >= LABEL_MIN_SHARE else "" for p in share],
            textposition="inside",
            textfont=dict(size=11, color="#1A1A17" if fill in LIGHT_FILLS else "white"),
            hovertemplate=[
                f"<b>{ch}</b><br>{status}: {p:.1%}<br>n={m:,.0f}<extra></extra>"
                for ch, p, m in zip(table.index, share, sizes)
            ],
        )
    )

# Storytelling callouts: targets chosen by a rule over the data
callouts = []
if BAD in props.columns:
    worst = props[BAD].idxmax()
    callouts.append((worst, f"<b>{props.loc[worst, BAD]:.0%} churned</b><br>highest cancellation"))
if GOOD in props.columns:
    best = props[GOOD].idxmax()
    callouts.append((best, f"<b>{props.loc[best, GOOD]:.0%} active</b><br>best retention"))

for channel, text in callouts:
    fig.add_annotation(
        x=centers[channel],
        y=1.0,
        xref="x",
        yref="y",
        text=text,
        showarrow=True,
        arrowhead=2,
        arrowwidth=1.5,
        arrowcolor=INK_SOFT,
        ax=0,
        ay=-40,
        align="center",
        font=dict(size=11, color=INK),
        bgcolor=ELEVATED_BG,
        bordercolor=INK_SOFT,
        borderwidth=1,
        borderpad=6,
    )

# Style
title = "Subscription Outcomes by Channel · bar-spine · python · plotly · anyplot.ai"
title_size = round(16 * min(1.0, 67 / len(title)))
ticktext = [f"<b>{ch}</b><br>n={m:,.0f}" for ch, m in zip(table.index, sizes)]

fig.update_layout(
    autosize=False,
    barmode="stack",
    bargap=0,
    title=dict(text=title, font=dict(size=title_size, color=INK), x=0.5, xanchor="center"),
    xaxis=dict(
        title=dict(text=CHANNEL, font=dict(size=12, color=INK)),
        tickmode="array",
        tickvals=list(centers),
        ticktext=ticktext,
        tickfont=dict(size=10, color=INK_SOFT),
        range=[0, 1],
        showgrid=False,
        zeroline=False,
        linecolor=INK_SOFT,
        showline=True,
        ticks="",
    ),
    yaxis=dict(
        title=dict(text="Proportion of customers", font=dict(size=12, color=INK)),
        tickformat=".0%",
        tickfont=dict(size=10, color=INK_SOFT),
        tickvals=[0, 0.2, 0.4, 0.6, 0.8, 1.0],
        # Headroom above the 100% bar tops for the storytelling callouts.
        range=[0, 1.22],
        gridcolor=GRID,
        showgrid=True,
        linecolor=INK_SOFT,
        showline=True,
        zeroline=False,
    ),
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font=dict(color=INK),
    legend=dict(
        title=dict(text=STATUS, font=dict(color=INK, size=11)),
        bgcolor=ELEVATED_BG,
        bordercolor=INK_SOFT,
        borderwidth=1,
        font=dict(color=INK_SOFT, size=10),
        traceorder="normal",
        x=1.02,
        y=0.75,
        xanchor="left",
        yanchor="top",
    ),
    margin=dict(l=90, r=150, t=90, b=90),
)

# Save — hard target: 3200 x 1800 (landscape).
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
