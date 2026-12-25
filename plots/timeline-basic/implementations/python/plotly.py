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
        CATEGORY: [
            "Himalaya",
            "Himalaya",
            "Himalaya",
            "Karakoram",
            "Himalaya",
            "Himalaya",
            "Himalaya",
            "Himalaya",
            "Himalaya",
            "Karakoram",
            "Karakoram",
            "Karakoram",
            "Himalaya",
            "Himalaya",
        ],
    }
)

# Plot: reads only df and the constants above
WIDTH, HEIGHT = 800, 450
MARGIN = dict(l=40, r=40, t=45, b=55)
plot_w = WIDTH - MARGIN["l"] - MARGIN["r"]
plot_h = HEIGHT - MARGIN["t"] - MARGIN["b"]
TIER_PX = 27  # vertical step between label rows, in plot pixels
LABEL_H = 25  # height of a two-line label, in plot pixels
N_TIERS = 6  # label rows on each side of the axis

span = df[DATE].max() - df[DATE].min()
x_min = df[DATE].min() - span * 0.04
# Widen the right end so the last label (drawn to the right of its marker) fits
est_w = [max(len(str(name)) * 6.0, 11 * 5.4) + 6 for name in df[EVENT]]
days_per_px = span.days / (plot_w - max(est_w))
x_max = df[DATE].max() + pd.Timedelta(days=max(est_w) * days_per_px)
days_per_px = (x_max - x_min).days / plot_w


# Place each label beside its marker, to its right or left, above or below the axis.
# A backtracking search over the label rows (lowest first) finds an arrangement where
# no label touches another label, a marker or another event's connector
def clash(a, b):
    """True when two placements on the same side of the axis touch each other."""
    if a[1] * b[1] < 0:
        return False
    for p, q in ((a, b), (b, a)):
        box_left, box_right = min(p[2] - 3, p[0] - 5.5), max(p[3] + 3, p[0] + 5.5)  # label plus marker
        if box_left < q[0] < box_right and abs(q[1]) >= abs(p[1]) - LABEL_H / 2:
            return True
    return abs(a[1] - b[1]) < LABEL_H + 2 and a[2] < b[3] + 3 and b[2] < a[3] + 3


options = []  # per event: (x_px, y_px, label left, label right, direction), lowest rows first
for i, (date, w) in enumerate(zip(df[DATE], est_w)):
    first_side = 1 if i % 2 == 0 else -1  # alternate above and below when both are free
    x_px = (date - x_min).days / days_per_px
    options.append(
        [
            (x_px, side * tier * TIER_PX, *((x_px + 8, x_px + 8 + w) if d > 0 else (x_px - 8 - w, x_px - 8)), d)
            for tier in range(1, N_TIERS + 1)
            for side in (first_side, -first_side)
            for d in (1, -1)
            if (x_px - 8 - w if d < 0 else x_px) > -4
        ]
    )

chosen, next_option, k = [], [0] * len(options), 0
for _ in range(20000):  # search budget; beyond it, events keep their lowest row
    if k == len(options) or k < 0:
        break
    while next_option[k] < len(options[k]):
        candidate = options[k][next_option[k]]
        next_option[k] += 1
        if not any(clash(candidate, other) for other in chosen):
            chosen.append(candidate)
            k += 1
            break
    else:
        next_option[k] = 0
        k -= 1
        if chosen:
            chosen.pop()
chosen += [o[0] for o in options[len(chosen) :]]
stem = [c[1] for c in chosen]
direction = [c[4] for c in chosen]

categories = list(df[CATEGORY].unique())
color_of = dict(zip(categories, IMPRINT_PALETTE))

TITLE = "First Ascents of the 8,000 m Peaks · timeline-basic · python · plotly · anyplot.ai"
fig = go.Figure()

# Timeline axis line
fig.add_trace(
    go.Scatter(
        x=[x_min, x_max], y=[0, 0], mode="lines", line=dict(color=INK_SOFT, width=3), hoverinfo="skip", showlegend=False
    )
)

# One connector per event, from the axis to its marker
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

# Event markers at the label end of each connector, one trace per range
for category in categories:
    mask = (df[CATEGORY] == category).to_numpy()
    rows = df[mask]
    fig.add_trace(
        go.Scatter(
            x=rows[DATE],
            y=[y for y, m in zip(stem, mask) if m],
            mode="markers",
            marker=dict(size=9, color=color_of[category], line=dict(color=PAGE_BG, width=1.5)),
            name=category,
            customdata=list(zip(rows[EVENT], rows[DATE].dt.strftime("%d %B %Y"))),
            hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[1]}<extra></extra>",
        )
    )

# Peak name with its full date underneath, beside the marker
for date, event, y_end, d in zip(df[DATE], df[EVENT], stem, direction):
    fig.add_annotation(
        x=date,
        y=y_end,
        text=f"<b>{event}</b><br>{date.day} {date:%b %Y}",
        showarrow=False,
        font=dict(size=10, color=INK),
        xanchor="left" if d > 0 else "right",
        yanchor="middle",
        xshift=9 * d,
        align="left" if d > 0 else "right",
    )

# Style
fig.update_layout(
    autosize=False,
    width=WIDTH,
    height=HEIGHT,
    title=dict(text=TITLE, font=dict(size=13, color=INK), x=0.5),
    xaxis=dict(
        title=dict(text=DATE, font=dict(size=12, color=INK)),
        tickfont=dict(size=10, color=INK_SOFT),
        type="date",
        range=[x_min, x_max],
        dtick="M12",
        tickformat="%Y",
        showgrid=True,
        gridcolor=GRID,
        gridwidth=1,
        zeroline=False,
        linecolor=INK_SOFT,
    ),
    yaxis=dict(visible=False, range=[-plot_h / 2, plot_h / 2], fixedrange=True),
    template="plotly_white",
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font=dict(color=INK),
    legend=dict(
        orientation="h",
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
