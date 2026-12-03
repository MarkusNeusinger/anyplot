"""anyplot.ai
bar-diverging: Diverging Bar Chart
Library: plotly 7.1.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-03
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

# Imprint palette: position 1 (brand green) for positive, position 5 (matte
# red) for negative — sentiment/polarity semantic exception
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
POSITIVE_COLOR = IMPRINT_PALETTE[0]
NEGATIVE_COLOR = IMPRINT_PALETTE[4]

# Constants
SCORE_LIMIT = 100  # the satisfaction scale runs from -100 to +100 for any data
TICK_STEP = 25

# Columns: set these to your table's column names
DEPARTMENT = "Department"  # role: category
SCORE = "Satisfaction Score (-100 to +100)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("survey.csv")
# Customer satisfaction survey results by department, from -100 (very dissatisfied) to +100 (very satisfied)
df = pd.DataFrame(
    {
        DEPARTMENT: [
            "Customer Support",
            "Product Quality",
            "Delivery Speed",
            "Website Experience",
            "Return Policy",
            "Price Value",
            "Mobile App",
            "Payment Options",
            "Product Variety",
            "Checkout Process",
        ],
        SCORE: [72, 58, -25, 45, -42, 31, -15, 68, 22, -8],
    }
)

# Plot: reads only df and the constants above
# Sort by value for better pattern recognition (smallest first, so the largest ends on top)
df = df.sort_values(SCORE, kind="stable").reset_index(drop=True)
scores = df[SCORE].astype(float)

# Imprint brand green for positive, matte red for negative
colors = [POSITIVE_COLOR if v >= 0 else NEGATIVE_COLOR for v in scores]

# Value labels follow the bar color, except the matte red on the dark page, which falls short of 4.5:1 there
label_colors = [INK_SOFT if (v < 0 and THEME == "dark") else c for v, c in zip(scores, colors, strict=True)]

# Redundant non-color encoding beyond bar direction + sign: a diagonal hatch flags negative bars
patterns = ["" if v >= 0 else "/" for v in scores]

# The two extreme bars (sorted ascending, so first and last) get a bolder outline
extreme_indices = {0, len(df) - 1}
line_widths = [2.5 if i in extreme_indices else 1 for i in range(len(df))]
line_colors = [INK if i in extreme_indices else PAGE_BG for i in range(len(df))]

# Net sentiment context for the subtitle and richer hover cards
net_avg = scores.mean()
bottom_cat, bottom_val = df[DEPARTMENT].iloc[0], scores.iloc[0]
top_cat, top_val = df[DEPARTMENT].iloc[-1], scores.iloc[-1]
sentiment_labels = ["Positive" if v >= 0 else "Negative" for v in scores]
customdata = list(zip(sentiment_labels, scores.abs(), strict=True))

fig = go.Figure()

fig.add_trace(
    go.Bar(
        y=df[DEPARTMENT],
        x=scores,
        orientation="h",
        marker={
            "color": colors,
            "line": {"color": line_colors, "width": line_widths},
            "pattern": {"shape": patterns, "fgcolor": PAGE_BG, "size": 6, "solidity": 0.25},
        },
        text=[f"{v:+.0f}" for v in scores],
        textposition="outside",
        textfont={"size": 12, "color": label_colors},
        customdata=customdata,
        hovertemplate=(
            "<b>%{y}</b><br>Score: %{x:+.0f}<br>Sentiment: %{customdata[0]}<br>"
            f"Magnitude: %{{customdata[1]}} of {SCORE_LIMIT}<extra></extra>"
        ),
    )
)

# Zero baseline
fig.add_vline(x=0, line={"color": INK_SOFT, "width": 2})

fig.update_layout(
    autosize=False,
    title={
        "text": (
            "bar-diverging · python · plotly · anyplot.ai<br>"
            f"<span style='font-size:13px;font-weight:normal;color:{INK_SOFT}'>"
            f"Net sentiment {net_avg:+.0f} avg · {top_cat} leads ({top_val:+.0f}) · "
            f"{bottom_cat} trails ({bottom_val:+.0f})</span>"
        ),
        "font": {"size": 20, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={
        "title": {"text": SCORE, "font": {"size": 16, "color": INK}},
        "tickfont": {"size": 13, "color": INK_SOFT},
        "range": [-SCORE_LIMIT, SCORE_LIMIT],
        "dtick": TICK_STEP,
        "gridcolor": GRID,
        "linecolor": INK_SOFT,
        "zeroline": False,
    },
    yaxis={
        "title": {"text": DEPARTMENT, "font": {"size": 16, "color": INK}},
        "tickfont": {"size": 13, "color": INK_SOFT},
        "automargin": True,
        "linecolor": INK_SOFT,
    },
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    showlegend=False,
    margin={"l": 20, "r": 60, "t": 110, "b": 70},
    bargap=0.3,
)

# Save outputs
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
