""" anyplot.ai
profile-semantic-differential: Semantic Differential Profile (Polarity Profile)
Library: plotly 7.1.0 | Python 3.14.11
Quality: 86/100 | Created: 2026-12-23
"""

import os

import pandas as pd
import plotly.graph_objects as go


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
GRID = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
SCALE_POINTS = [1, 2, 3, 4, 5, 6, 7]  # the seven points of the rating scale
NEUTRAL = 4  # the neutral middle of the scale
MARKER_SYMBOLS = ["circle", "diamond", "square", "triangle-up", "pentagon", "hexagon", "star", "cross"]

# Columns: set these to your table's column names
ITEM_ORDER = "Item order"  # role: item_order
LEFT_POLE = "Left pole"  # role: left_pole
RIGHT_POLE = "Right pole"  # role: right_pole
EDITOR = "Code editor"  # role: group
MEAN_RATING = "Mean rating (1–7)"  # role: mean_rating

# Data: replace this block with your own table, for example df = pd.read_csv("editor_survey.csv")
word_pairs = [
    ("slow", "fast"),
    ("cluttered", "clean"),
    ("hard to learn", "easy to learn"),
    ("unstable", "stable"),
    ("closed", "extensible"),
    ("dated", "modern"),
    ("solitary", "collaborative"),
    ("confusing", "clear"),
    ("heavy", "lightweight"),
    ("expensive", "affordable"),
]
ratings = {
    "Quillcode": [6.1, 5.8, 5.4, 5.2, 6.3, 5.9, 4.1, 5.6, 6.0, 6.4],
    "Brackett Studio": [3.4, 2.7, 2.9, 6.2, 4.6, 3.8, 5.9, 3.6, 2.2, 2.5],
    "Nimbus IDE": [4.8, 4.9, 4.2, 3.1, 3.3, 6.4, 6.3, 4.7, 4.4, 4.3],
}
df = pd.DataFrame(
    [
        {ITEM_ORDER: i + 1, LEFT_POLE: left, RIGHT_POLE: right, EDITOR: editor, MEAN_RATING: values[i]}
        for editor, values in ratings.items()
        for i, (left, right) in enumerate(word_pairs)
    ]
)

# Plot: reads only df and the constants above
poles = df.drop_duplicates(ITEM_ORDER).sort_values(ITEM_ORDER)

fig = go.Figure()
for i, (editor, rows) in enumerate(df.groupby(EDITOR, sort=False)):
    rows = rows.sort_values(ITEM_ORDER)
    fig.add_trace(
        go.Scatter(
            x=rows[MEAN_RATING],
            y=rows[ITEM_ORDER],
            mode="lines+markers",
            name=str(editor),
            line={"color": IMPRINT_PALETTE[i], "width": 3.5, "shape": "linear"},
            marker={
                "symbol": MARKER_SYMBOLS[i],
                "size": 17,
                "color": IMPRINT_PALETTE[i],
                "line": {"color": PAGE_BG, "width": 2},
            },
            customdata=rows[[LEFT_POLE, RIGHT_POLE]],
            hovertemplate="%{customdata[0]} – %{customdata[1]}<br>"
            + MEAN_RATING
            + ": %{x:.1f}<extra>%{fullData.name}</extra>",
        )
    )

# Right-hand pole words on a second y axis that mirrors the first
fig.add_trace(
    go.Scatter(
        x=[NEUTRAL] * len(poles),
        y=poles[ITEM_ORDER],
        yaxis="y2",
        mode="markers",
        marker={"opacity": 0},
        showlegend=False,
        hoverinfo="skip",
    )
)

# Neutral reference line, fainter than the profiles
fig.add_vline(
    x=NEUTRAL,
    line={"color": INK_MUTED, "width": 2, "dash": "dash"},
    layer="below",
    annotation={"text": "neutral", "font": {"size": 12, "color": INK_MUTED}, "yanchor": "bottom"},
    annotation_position="top",
)

# Style
title = "Developer Survey of Three Editors · profile-semantic-differential · python · plotly · anyplot.ai"
title_size = max(11, round(16 * 67 / len(title))) if len(title) > 67 else 16
pole_axis = {
    "tickmode": "array",
    "tickvals": poles[ITEM_ORDER],
    "tickfont": {"size": 14, "color": INK},
    "autorange": "reversed",
    "showgrid": True,
    "gridcolor": GRID,
    "showline": False,
    "ticks": "",
    "zeroline": False,
}
fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    margin={"l": 130, "r": 130, "t": 60, "b": 60},
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    title={"text": title, "font": {"size": title_size, "color": INK}, "x": 0.5, "xanchor": "center"},
    xaxis={
        "title": {"text": MEAN_RATING, "font": {"size": 12, "color": INK}},
        "range": [min(SCALE_POINTS) - 0.4, max(SCALE_POINTS) + 0.4],
        "tickmode": "array",
        "tickvals": SCALE_POINTS,
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": True,
        "gridcolor": GRID,
        "zeroline": False,
        "showline": True,
        "linecolor": INK_SOFT,
        "ticks": "",
    },
    yaxis={**pole_axis, "ticktext": poles[LEFT_POLE], "side": "left"},
    yaxis2={
        **pole_axis,
        "ticktext": poles[RIGHT_POLE],
        "side": "right",
        "overlaying": "y",
        "matches": "y",
        "showgrid": False,
    },
    legend={
        "title": {"text": EDITOR, "font": {"size": 11, "color": INK}},
        "orientation": "h",
        "x": 0.5,
        "xanchor": "center",
        "y": -0.14,
        "yanchor": "top",
        "bgcolor": PAGE_BG,
        "borderwidth": 0,
        "font": {"size": 11, "color": INK_SOFT},
    },
    hoverlabel={"bgcolor": ELEVATED_BG, "font": {"color": INK}},
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
