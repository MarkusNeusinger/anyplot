"""anyplot.ai
wordcloud-basic: Basic Word Cloud
Library: plotly 6.9.0 | Python 3.13.14
Quality: pending | Updated: 2026-08-04
"""

import math
import os

import pandas as pd
import plotly.graph_objects as go


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (colorblind-safe, canonical order)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
MIN_SIZE, MAX_SIZE = 16, 40  # font size in px on the 800x450 logical canvas, scale=4 -> 3200x1800
CHAR_WIDTH = 0.62  # average glyph width as a share of the font size (sans-serif estimate)
LINE_HEIGHT = 1.2  # text box height as a share of the font size
WORD_GAP = 5  # clear space kept around every word, in logical px

# Columns: set these to your table's column names
WORD = "Tool"  # role: word
FREQUENCY = "Mentions"  # role: frequency
CATEGORY = "Category"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("terms.csv")
# Data-science tool ecosystem, grouped into categories (encoded via color)
df = pd.DataFrame(
    {
        WORD: [
            "NumPy", "Pandas", "SQL", "Git", "TensorFlow", "PyTorch", "Scikit-learn", "Matplotlib",
            "AWS", "Jupyter", "SciPy", "Plotly", "XGBoost", "Google Cloud", "Apache Spark", "Keras",
            "Docker", "Tableau", "Azure", "Power BI", "Kubernetes", "OpenCV", "Airflow", "Hugging Face",
            "Dask", "MLflow", "NLTK", "Statsmodels",
        ],
        FREQUENCY: [
            95, 92, 92, 88, 88, 85, 82, 80,
            80, 78, 78, 75, 75, 75, 72, 70,
            70, 68, 68, 65, 62, 60, 58, 55,
            52, 50, 48, 45,
        ],
        CATEGORY: [
            "Data Wrangling", "Data Wrangling", "Data Wrangling", "Data Engineering & Ops",
            "ML & Deep Learning", "ML & Deep Learning", "ML & Deep Learning", "Visualization & BI",
            "Cloud & AI Toolkits", "Visualization & BI", "Data Wrangling", "Visualization & BI",
            "ML & Deep Learning", "Cloud & AI Toolkits", "Data Engineering & Ops", "ML & Deep Learning",
            "Data Engineering & Ops", "Visualization & BI", "Cloud & AI Toolkits", "Visualization & BI",
            "Data Engineering & Ops", "Cloud & AI Toolkits", "Data Engineering & Ops", "ML & Deep Learning",
            "Data Wrangling", "Data Engineering & Ops", "Cloud & AI Toolkits", "Data Wrangling",
        ],
    }
)  # fmt: skip

# Plot: reads only df and the constants above
categories = list(df[CATEGORY].drop_duplicates())
low, high = df[FREQUENCY].min(), df[FREQUENCY].max()
span = max(high - low, 1)
df["size"] = MIN_SIZE + (df[FREQUENCY] - low) / span * (MAX_SIZE - MIN_SIZE)

# Word placement: the most frequent words go first, each on an expanding elliptical spiral
# from the center until its padded text box touches no word placed before it.
# Layout coordinates are logical px; the cloud area is the plot area of the 800x450 canvas.
CLOUD_W, CLOUD_H = 740, 335
order = df.sort_values(FREQUENCY, ascending=False, kind="stable").index
fit = 1.0  # all font sizes shrink together when a larger table does not fit the cloud area
while True:
    boxes = []  # (x_center, y_center, width, height) of placed words
    positions = {}
    for idx in order:
        size = df.loc[idx, "size"] * fit
        w = len(str(df.loc[idx, WORD])) * CHAR_WIDTH * size + 2 * WORD_GAP
        h = LINE_HEIGHT * size + 2 * WORD_GAP
        for step in range(8000):
            t = step * 0.05
            cx = CLOUD_W / 2 + 2.1 * 1.2 * t * math.cos(t)
            cy = CLOUD_H / 2 + 1.2 * t * math.sin(t)
            inside = w / 2 <= cx <= CLOUD_W - w / 2 and h / 2 <= cy <= CLOUD_H - h / 2
            free = all(abs(cx - bx) >= (w + bw) / 2 or abs(cy - by) >= (h + bh) / 2 for bx, by, bw, bh in boxes)
            if inside and free:
                boxes.append((cx, cy, w, h))
                positions[idx] = (cx, cy)
                break
        else:
            break  # this word found no free spot: shrink everything and place again
    if len(positions) == len(df):
        break
    fit *= 0.93
df["size"] *= fit
df["x"] = [positions[i][0] for i in df.index]
df["y"] = [positions[i][1] for i in df.index]

# One trace per category so the legend groups words by theme
# and doubles as a click-to-toggle filter (Plotly's native legend interactivity)
fig = go.Figure()
for i, category in enumerate(categories):
    rows = df[df[CATEGORY] == category]
    fig.add_trace(
        go.Scatter(
            x=rows["x"],
            y=rows["y"],
            mode="text",
            text=rows[WORD],
            textfont=dict(size=list(rows["size"]), family="Arial", color=IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)]),
            customdata=rows[FREQUENCY],
            hovertemplate=f"<b>%{{text}}</b><br>{FREQUENCY}: %{{customdata}}<extra></extra>",
            name=category,
        )
    )

# Style: theme-adaptive chrome; axes hidden since position fills space, not a data scale
fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    title=dict(
        text="wordcloud-basic · python · plotly · anyplot.ai", font=dict(size=18, color=INK), x=0.5, xanchor="center"
    ),
    xaxis=dict(showgrid=False, showticklabels=False, zeroline=False, range=[0, CLOUD_W]),
    yaxis=dict(showgrid=False, showticklabels=False, zeroline=False, range=[0, CLOUD_H]),
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font=dict(color=INK),
    margin=dict(l=30, r=30, t=60, b=55),
    legend=dict(
        orientation="h",
        y=-0.02,
        x=0.5,
        xanchor="center",
        yanchor="top",
        bgcolor=ELEVATED_BG,
        bordercolor=INK_SOFT,
        borderwidth=1,
        font=dict(color=INK_SOFT, size=11),
    ),
    hoverlabel=dict(bgcolor=ELEVATED_BG, font=dict(color=INK_SOFT)),
)

# Save outputs
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
