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
DATE = "Date of first ascent"  # role: date
EVENT = "Peak"  # role: event
CATEGORY = "Range"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("events.csv")
df = pd.DataFrame(
    {
        DATE: pd.to_datetime(
            [
                "1950-06-03",
                "1953-05-29",
                "1953-07-03",
                "1954-07-31",
                "1954-10-19",
                "1955-05-15",
                "1955-05-25",
                "1956-05-09",
                "1956-05-18",
                "1956-07-07",
                "1957-06-09",
                "1958-07-05",
                "1960-05-13",
                "1964-05-02",
            ]
        ),
        EVENT: [
            "Annapurna",
            "Everest",
            "Nanga Parbat",
            "K2",
            "Cho Oyu",
            "Makalu",
            "Kangchenjunga",
            "Manaslu",
            "Lhotse",
            "Gasherbrum II",
            "Broad Peak",
            "Gasherbrum I",
            "Dhaulagiri",
            "Shishapangma",
        ],
        CATEGORY: ["Himalaya"] * 14,
    }
)
df.loc[df[EVENT].isin(["K2", "Broad Peak", "Gasherbrum I", "Gasherbrum II"]), CATEGORY] = "Karakoram"

# Plot: reads only df and the constants above
WIDTH, HEIGHT = 800, 450
MARGIN = dict(l=40, r=40, t=50, b=50)
plot_w = WIDTH - MARGIN["l"] - MARGIN["r"]
plot_h = HEIGHT - MARGIN["t"] - MARGIN["b"]
CHAR_PX = 6.6  # estimated width of one bold 10 px character
LABEL_OFFSET_PX = 12  # marker radius plus gap before the label
HALF_LABEL_PX = 14  # half the height of a two-line label

labels = [f"{d.day} {d:%b %Y}" for d in df[DATE]]
label_px = [LABEL_OFFSET_PX + CHAR_PX * max(len(e), len(t)) + 6 for e, t in zip(df[EVENT], labels)]

# Date range: a little room before the first date, room after the last for its label
span = df[DATE].max() - df[DATE].min()
left_pad = span * 0.04
full_span = (span + left_pad) / (1 - label_px[-1] / plot_w)
x_range = [df[DATE].min() - left_pad, df[DATE].min() - left_pad + full_span]
label_span = [pd.Timedelta(days=full_span.days * px / plot_w) for px in label_px]

# Each label sits at its own height; a later event whose connector would cross it gets a lower one
level = [1] * len(df)
for i in reversed(range(len(df))):
    under = [level[j] for j in range(i + 1, len(df)) if df[DATE][j] - df[DATE][i] <= label_span[i]]
    level[i] = 1 + max(under, default=0)
n_levels = max(level)

# Heights fill the space between title and date axis: lowest label just above the axis, highest just below the title
pitch_px = (plot_h - 2 * HALF_LABEL_PX) / max(n_levels - 1, 1)
pad = HALF_LABEL_PX / pitch_px
y_range = [1 - pad, n_levels + pad]
categories = list(df[CATEGORY].unique())

fig = go.Figure()

# One connector per event, from the date axis up to its label
for date, height in zip(df[DATE], level):
    fig.add_trace(
        go.Scatter(
            x=[date, date],
            y=[y_range[0], height],
            mode="lines",
            line=dict(color=INK_SOFT, width=1, dash="dot"),
            hoverinfo="skip",
            showlegend=False,
        )
    )

# Event markers at the label end of their connectors, one trace per range
for i, category in enumerate(categories):
    rows = df[df[CATEGORY] == category]
    fig.add_trace(
        go.Scatter(
            x=rows[DATE],
            y=[level[k] for k in rows.index],
            mode="markers",
            marker=dict(size=10, color=IMPRINT_PALETTE[i], line=dict(color=PAGE_BG, width=1.5)),
            name=category,
            customdata=list(zip(rows[EVENT], [labels[k] for k in rows.index])),
            hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[1]}<extra></extra>",
        )
    )

# Name with its full date underneath, beside the marker
for date, event, text, height in zip(df[DATE], df[EVENT], labels, level):
    fig.add_annotation(
        x=date,
        y=height,
        text=f"<b>{event}</b><br>{text}",
        showarrow=False,
        font=dict(size=10, color=INK),
        xanchor="left",
        yanchor="middle",
        xshift=LABEL_OFFSET_PX - 2,
        align="left",
    )

# Style
fig.update_layout(
    autosize=False,
    width=WIDTH,
    height=HEIGHT,
    title=dict(
        text="First Ascents of the 8,000 m Peaks · timeline-basic · python · plotly · anyplot.ai",
        font=dict(size=16, color=INK),
        x=0.5,
    ),
    xaxis=dict(
        title=dict(text=DATE, font=dict(size=12, color=INK)),
        tickfont=dict(size=10, color=INK_SOFT),
        type="date",
        range=x_range,
        dtick="M12",
        tickformat="%Y",
        showgrid=True,
        gridcolor=GRID,
        gridwidth=1,
        zeroline=False,
        linecolor=INK_SOFT,
        linewidth=2,
    ),
    yaxis=dict(visible=False, range=y_range, fixedrange=True),
    template="plotly_white",
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font=dict(color=INK),
    legend=dict(
        title=dict(text=CATEGORY, font=dict(size=10, color=INK)),
        yanchor="top",
        y=0.99,
        xanchor="right",
        x=0.99,
        font=dict(size=10, color=INK_SOFT),
        bgcolor=ELEVATED_BG,
        bordercolor=INK_SOFT,
        borderwidth=1,
    ),
    margin=MARGIN,
)

# Save as PNG and HTML
fig.write_image(f"plot-{THEME}.png", width=WIDTH, height=HEIGHT, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
