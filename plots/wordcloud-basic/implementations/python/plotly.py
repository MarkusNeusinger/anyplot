"""anyplot.ai
wordcloud-basic: Basic Word Cloud
Library: plotly 6.9.0 | Python 3.13.14
Quality: pending | Updated: 2026-08-04
"""

import os

import pandas as pd
import plotly.graph_objects as go


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette, all eight positions in canonical order: one color per tool category
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
CATEGORY_COLORS = [
    c for c in IMPRINT_PALETTE if c != "#AE3030"
]  # red is kept for negative meaning, so categories skip it
MIN_SIZE, MAX_SIZE = 16, 40  # font sizes in pt on the 800x450 logical canvas (scale=4 -> 3200x1800 px)

# Columns: set these to your table's column names
WORD = "Word"  # role: word
FREQUENCY = "Frequency"  # role: frequency
CATEGORY = "Category"  # role: extra
X = "X"  # role: extra
Y = "Y"  # role: extra

CATEGORIES = [
    "Data Wrangling",
    "ML & Deep Learning",
    "Visualization & BI",
    "Data Engineering & Ops",
    "Cloud & AI Toolkits",
]

# Data: replace this block with your own table, for example df = pd.read_csv("words.csv")
# Data-science tool ecosystem; positions were solved by a bounding-box nearest-to-center
# packing pass so no two words overlap on the 800x450 canvas.
df = pd.DataFrame(
    {
        WORD: [
            "NumPy",
            "Pandas",
            "SQL",
            "SciPy",
            "Dask",
            "Statsmodels",
            "TensorFlow",
            "PyTorch",
            "Scikit-learn",
            "XGBoost",
            "Keras",
            "Hugging Face",
            "Matplotlib",
            "Jupyter",
            "Plotly",
            "Tableau",
            "Power BI",
            "Git",
            "Apache Spark",
            "Docker",
            "Kubernetes",
            "Airflow",
            "MLflow",
            "AWS",
            "Google Cloud",
            "Azure",
            "OpenCV",
            "NLTK",
        ],
        FREQUENCY: [
            95,
            92,
            92,
            78,
            52,
            45,
            88,
            85,
            82,
            75,
            70,
            55,
            80,
            78,
            75,
            68,
            65,
            88,
            72,
            70,
            62,
            58,
            50,
            80,
            75,
            68,
            60,
            48,
        ],
        CATEGORY: [
            CATEGORIES[c] for c in [0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 2, 3, 3, 3, 3, 3, 3, 4, 4, 4, 4, 4]
        ],
        X: [
            0.5,
            0.5,
            0.5,
            0.674,
            0.435,
            0.326,
            0.5,
            0.5,
            0.728,
            0.298,
            0.739,
            0.832,
            0.267,
            0.298,
            0.688,
            0.73,
            0.736,
            0.393,
            0.736,
            0.275,
            0.253,
            0.528,
            0.618,
            0.638,
            0.185,
            0.3,
            0.5,
            0.402,
        ],
        Y: [
            0.498,
            0.677,
            0.32,
            0.646,
            0.965,
            0.99,
            0.843,
            0.154,
            0.333,
            0.179,
            0.498,
            0.609,
            0.498,
            0.646,
            0.191,
            0.775,
            0.892,
            0.326,
            0.056,
            0.781,
            0.898,
            0.972,
            0.965,
            0.498,
            0.357,
            0.05,
            0.025,
            0.038,
        ],
    }
)

# Plot: reads only df and the constants above
min_freq, max_freq = df[FREQUENCY].min(), df[FREQUENCY].max()
bold_from = df[FREQUENCY].median()

# One trace per category so the legend groups words by theme
# and doubles as a click-to-toggle filter (Plotly's native legend interactivity)
fig = go.Figure()
for i, (category, rows) in enumerate(df.groupby(CATEGORY, sort=False)):
    freqs = rows[FREQUENCY]
    sizes = MIN_SIZE + (freqs - min_freq) / (max_freq - min_freq) * (MAX_SIZE - MIN_SIZE)
    # Heavier weight for the most frequent tools adds a hierarchy cue beyond size alone
    families = ["Arial Black" if bold else "Arial" for bold in (freqs >= bold_from).fillna(False)]

    fig.add_trace(
        go.Scatter(
            x=rows[X],
            y=rows[Y],
            mode="text",
            text=rows[WORD],
            textfont=dict(size=list(sizes), family=families, color=CATEGORY_COLORS[i % len(CATEGORY_COLORS)]),
            customdata=freqs,
            hovertemplate="<b>%{text}</b><br>" + FREQUENCY + ": %{customdata}<extra></extra>",
            name=str(category),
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
    xaxis=dict(showgrid=False, showticklabels=False, zeroline=False, range=[-0.02, 1.02]),
    yaxis=dict(showgrid=False, showticklabels=False, zeroline=False, range=[-0.03, 1.03]),
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font=dict(color=INK),
    margin=dict(l=30, r=30, t=80, b=25),
    legend=dict(
        orientation="h",
        y=-0.06,
        x=0.5,
        xanchor="center",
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
