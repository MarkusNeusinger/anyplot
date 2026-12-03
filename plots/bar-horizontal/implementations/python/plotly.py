""" anyplot.ai
bar-horizontal: Horizontal Bar Chart
Library: plotly 7.1.0 | Python 3.14.10
Quality: 87/100 | Updated: 2026-12-03
"""

import os

import pandas as pd
import plotly.graph_objects as go


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
BRAND = "#009E73"  # Imprint palette position 1 — the leading category

# Columns: set these to your table's column names
LANGUAGE = "Programming Language"  # role: category
RESPONSES = "Number of Responses"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("survey.csv")
# Survey results: "What programming language do you use most?"
df = pd.DataFrame(
    {
        LANGUAGE: ["Python", "JavaScript", "TypeScript", "Java", "C++", "Go", "Rust", "Ruby", "PHP", "Swift"],
        RESPONSES: [2847, 2156, 1823, 1542, 987, 756, 623, 412, 389, 298],
    }
)

# Plot — see default-style-guide.md "Visual Sizing Defaults" for the canvas + sizing values
# Emphasize the leading category, mute the rest — "highlight specific bars to
# draw attention" per the spec's own guidance, using the muted semantic anchor.
leader = df[RESPONSES].idxmax()
bar_colors = [BRAND if i == leader else INK_MUTED for i in df.index]

fig = go.Figure()
fig.add_trace(
    go.Bar(
        y=df[LANGUAGE],
        x=df[RESPONSES],
        orientation="h",
        marker={"color": bar_colors, "line": {"color": PAGE_BG, "width": 1}},
        texttemplate="%{x:,}",
        textposition="outside",
        textfont={"size": 12, "color": INK_SOFT},
        cliponaxis=False,
        hovertemplate="<b>%{y}</b><br>%{x:,} responses<extra></extra>",
    )
)

# Style — title kept at the default 16px since the mandated title is only
# 45 chars (well under the 67-char baseline the sizing table is tuned for)
fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    margin={"l": 140, "r": 50, "t": 110, "b": 70},
    title={
        "text": "bar-horizontal · python · plotly · anyplot.ai",
        "font": {"size": 16, "color": INK},
        "subtitle": {
            "text": f"n = {df[RESPONSES].sum():,} survey respondents",
            "font": {"size": 11, "color": INK_SOFT},
        },
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={
        "title": {"text": RESPONSES, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "showgrid": False,
        "showline": True,
        "linecolor": INK_SOFT,
        "zerolinecolor": INK_SOFT,
        "range": [0, df[RESPONSES].max() * 1.12],
    },
    yaxis={
        "title": {"text": LANGUAGE, "font": {"size": 12, "color": INK}},
        "tickfont": {"size": 10, "color": INK_SOFT},
        "autorange": "reversed",
        "showgrid": False,
        "showline": True,
        "linecolor": INK_SOFT,
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK},
    bargap=0.3,
    showlegend=False,
)

# Save
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
