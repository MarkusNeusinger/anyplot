"""anyplot.ai
gantt-basic: Basic Gantt Chart
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-21
"""

import os

import pandas as pd
import plotly.express as px


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: all eight positions, one per category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
TODAY_SHARE = 0.44  # the current-date line sits at this share of the schedule's span

# Columns: set these to your table's column names
TASK = "Task"  # role: task
START = "Start"  # role: start
END = "End"  # role: end
CATEGORY = "Category"  # role: category

# Data: replace this block with your own table, for example df = pd.read_csv("schedule.csv", parse_dates=[START, END])
df = pd.DataFrame(
    {
        TASK: [
            "Casting",
            "Set Design",
            "Music Rehearsals",
            "Chorus Rehearsals",
            "Staging Rehearsals",
            "Costume Making",
            "Prop Building",
            "Lighting Programming",
            "Technical Rehearsals",
            "Dress Rehearsals",
            "Performances",
        ],
        START: pd.to_datetime(
            [
                "2026-02-02",
                "2026-02-09",
                "2026-03-09",
                "2026-03-23",
                "2026-04-20",
                "2026-03-02",
                "2026-04-06",
                "2026-05-11",
                "2026-05-25",
                "2026-06-01",
                "2026-06-06",
            ]
        ),
        END: pd.to_datetime(
            [
                "2026-03-06",
                "2026-04-04",
                "2026-04-30",
                "2026-05-08",
                "2026-05-22",
                "2026-04-24",
                "2026-05-08",
                "2026-05-16",
                "2026-05-30",
                "2026-06-06",
                "2026-06-27",
            ]
        ),
        CATEGORY: ["Planning"] * 2 + ["Rehearsals"] * 3 + ["Workshops"] * 3 + ["On Stage"] * 3,
    }
)

# Plot: reads only df and the constants above
categories = list(df[CATEGORY].unique())
df = df.sort_values(
    [CATEGORY, START], key=lambda c: c.map(categories.index) if c.name == CATEGORY else c, kind="stable"
)
df = df.reset_index(drop=True)
today = df[START].min() + (df[END].max() - df[START].min()) * TODAY_SHARE

title = "Opera Production · gantt-basic · python · plotly · anyplot.ai"
title_size = round(16 * 67 / len(title)) if len(title) > 67 else 16

fig = px.timeline(
    df,
    x_start=START,
    x_end=END,
    y=TASK,
    color=CATEGORY,
    color_discrete_sequence=IMPRINT_PALETTE,
    category_orders={CATEGORY: categories},
)
fig.update_yaxes(autorange="reversed", categoryorder="array", categoryarray=df[TASK])

# Current-date line, spanning the full plot height
fig.add_shape(
    type="line",
    xref="x",
    yref="paper",
    x0=today,
    x1=today,
    y0=0,
    y1=1,
    line={"color": INK_SOFT, "width": 1.5, "dash": "dash"},
    layer="above",
)
fig.add_annotation(
    x=today,
    xref="x",
    yref="paper",
    y=0,
    text="Today",
    showarrow=False,
    font={"size": 10, "color": INK_SOFT},
    yanchor="bottom",
    xanchor="left",
    xshift=4,
    yshift=4,
)

fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    title={"text": title, "font": {"size": title_size, "color": INK}, "x": 0.5, "xanchor": "center"},
    xaxis={
        "title": {"text": f"Date ({df[START].min().year})", "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "tickformat": "%b %d",
        "showgrid": True,
        "gridwidth": 1,
        "gridcolor": GRID,
        "linecolor": INK_SOFT,
        "zerolinecolor": INK_SOFT,
    },
    yaxis={
        "title": {"text": TASK, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": False,
        "linecolor": INK_SOFT,
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    legend={
        "title": {"text": CATEGORY, "font": {"size": 10, "color": INK}},
        "font": {"size": 10, "color": INK_SOFT},
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "orientation": "h",
        "yanchor": "bottom",
        "y": 1.02,
        "xanchor": "center",
        "x": 0.5,
    },
    margin={"l": 130, "r": 40, "t": 90, "b": 55},
    bargap=0.3,
)
fig.update_traces(marker={"line": {"color": PAGE_BG, "width": 0.5}}, opacity=0.9)

fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
