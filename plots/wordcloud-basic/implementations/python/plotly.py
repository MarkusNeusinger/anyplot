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

# Imprint palette, all eight positions in canonical order — one color per tool category
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
WORD = "Tool"  # role: word
FREQUENCY = "Mentions"  # role: frequency
CATEGORY = "Category"  # role: extra
FONT_SIZE = "Font size (px)"  # role: extra
X = "x"  # role: extra
Y = "y"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("terms.csv")
# Data-science tool ecosystem, one row per tool, grouped into categories (encoded via color).
# Positions come from a spiral word-cloud layout run once on the sample (no word touches another);
# the font size follows frequency linearly.
df = pd.DataFrame(
    [
        ("NumPy", 95, "Data Wrangling", 35.2, 0.129, 0.836),
        ("Pandas", 92, "Data Wrangling", 34.0, 0.439, 0.368),
        ("SQL", 92, "Data Wrangling", 34.0, 0.609, 0.453),
        ("SciPy", 78, "Data Wrangling", 28.4, 0.123, 0.380),
        ("Dask", 52, "Data Wrangling", 18.0, 0.211, 0.282),
        ("Statsmodels", 45, "Data Wrangling", 15.2, 0.677, 0.118),
        ("TensorFlow", 88, "ML & Deep Learning", 32.4, 0.366, 0.250),
        ("PyTorch", 85, "ML & Deep Learning", 31.2, 0.172, 0.684),
        ("Scikit-learn", 82, "ML & Deep Learning", 30.0, 0.598, 0.958),
        ("XGBoost", 75, "ML & Deep Learning", 27.2, 0.362, 0.631),
        ("Keras", 70, "ML & Deep Learning", 25.2, 0.762, 0.400),
        ("Hugging Face", 55, "ML & Deep Learning", 19.2, 0.087, 0.216),
        ("Matplotlib", 80, "Visualization & BI", 29.2, 0.628, 0.726),
        ("Jupyter", 78, "Visualization & BI", 28.4, 0.399, 0.738),
        ("Plotly", 75, "Visualization & BI", 27.2, 0.386, 0.940),
        ("Tableau", 68, "Visualization & BI", 24.4, 0.808, 0.305),
        ("Power BI", 65, "Visualization & BI", 23.2, 0.688, 0.221),
        ("Git", 88, "Data Engineering & Ops", 32.4, 0.853, 0.561),
        ("Apache Spark", 72, "Data Engineering & Ops", 26.0, 0.304, 0.551),
        ("Docker", 70, "Data Engineering & Ops", 25.2, 0.160, 0.461),
        ("Kubernetes", 62, "Data Engineering & Ops", 22.0, 0.438, 0.839),
        ("Airflow", 58, "Data Engineering & Ops", 20.4, 0.006, 0.065),
        ("MLflow", 50, "Data Engineering & Ops", 17.2, 0.070, 0.725),
        ("AWS", 80, "Cloud & AI Toolkits", 29.2, 0.752, 0.476),
        ("Google Cloud", 75, "Cloud & AI Toolkits", 27.2, 0.269, 0.134),
        ("Azure", 68, "Cloud & AI Toolkits", 24.4, 0.089, 0.531),
        ("OpenCV", 60, "Cloud & AI Toolkits", 21.2, 0.162, 0.927),
        ("NLTK", 48, "Cloud & AI Toolkits", 16.4, 0.068, 0.902),
    ],
    columns=[WORD, FREQUENCY, CATEGORY, FONT_SIZE, X, Y],
)

# Plot: reads only df and the constants above
fig = go.Figure()
for i, (cat, rows) in enumerate(df.groupby(CATEGORY, sort=False)):
    fig.add_trace(
        go.Scatter(
            x=rows[X],
            y=rows[Y],
            mode="text",
            text=rows[WORD],
            textposition="bottom right",
            textfont=dict(
                size=rows[FONT_SIZE].fillna(df[FONT_SIZE].min()),
                family="DejaVu Sans, Arial, sans-serif",
                color=IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)],
            ),
            customdata=rows[FREQUENCY],
            hovertemplate="<b>%{text}</b><br>Mentions: %{customdata}<extra></extra>",
            name=cat,
        )
    )

# Style — theme-adaptive chrome; axes hidden since position fills space, not a data scale
fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    title=dict(
        text="wordcloud-basic · python · plotly · anyplot.ai", font=dict(size=18, color=INK), x=0.5, xanchor="center"
    ),
    xaxis=dict(showgrid=False, showticklabels=False, zeroline=False, range=[0, 1]),
    yaxis=dict(showgrid=False, showticklabels=False, zeroline=False, range=[0, 1]),
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font=dict(color=INK),
    margin=dict(l=30, r=30, t=60, b=50),
    legend=dict(
        orientation="h",
        y=-0.02,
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
