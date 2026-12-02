"""anyplot.ai
wordcloud-basic: Basic Word Cloud
Library: altair 6.3.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import os
import sys


# Prevent local file from shadowing the altair package
script_dir = os.path.dirname(os.path.abspath(__file__)) if __file__ else os.getcwd()
if script_dir in sys.path:
    sys.path.remove(script_dir)

import altair as alt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from PIL import Image  # noqa: E402


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
MIN_SIZE, MAX_SIZE = 12, 46  # font size range in chart pixels
PADDING = 5  # gap kept between two words
MARGIN = 8  # gap kept to the view edge

# Columns: set these to your table's column names
WORD = "Term"  # role: word
FREQUENCY = "Mentions"  # role: frequency
CATEGORY = "Topic"  # role: extra

# Data: terms mined from developer conference talk titles, grouped by topic.
# Replace this block with your own table, for example df = pd.read_csv("terms.csv")
rows = [
    ("Python", 100, "Languages"),
    ("analytics", 92, "Data & AI"),
    ("Kubernetes", 86, "Cloud & Infra"),
    ("JavaScript", 80, "Languages"),
    ("DevOps", 74, "Practices"),
    ("Docker", 70, "Cloud & Infra"),
    ("security", 66, "Practices"),
    ("AWS", 62, "Cloud & Infra"),
    ("database", 58, "Data & AI"),
    ("API", 56, "Practices"),
    ("machine learning", 54, "Data & AI"),
    ("TypeScript", 50, "Languages"),
    ("AI", 48, "Data & AI"),
    ("agile", 46, "Practices"),
    ("testing", 44, "Practices"),
    ("Terraform", 42, "Cloud & Infra"),
    ("microservices", 38, "Practices"),
    ("Rust", 36, "Languages"),
    ("Git", 34, "Practices"),
    ("Azure", 32, "Cloud & Infra"),
    ("GraphQL", 30, "Data & AI"),
    ("Go", 28, "Languages"),
    ("scalability", 26, "Practices"),
    ("Java", 25, "Languages"),
    ("GCP", 24, "Cloud & Infra"),
    ("NoSQL", 23, "Data & AI"),
    ("serverless", 22, "Cloud & Infra"),
    ("CI/CD", 21, "Practices"),
    ("data pipeline", 20, "Data & AI"),
    ("Swift", 19, "Languages"),
    ("monitoring", 18, "Practices"),
    ("Redis", 17, "Data & AI"),
    ("networking", 16, "Cloud & Infra"),
    ("Kotlin", 15, "Languages"),
    ("automation", 15, "Practices"),
    ("PostgreSQL", 14, "Data & AI"),
    ("load balancing", 13, "Cloud & Infra"),
    ("refactoring", 13, "Practices"),
    ("C++", 12, "Languages"),
    ("observability", 11, "Practices"),
    ("caching", 11, "Cloud & Infra"),
    ("neural networks", 10, "Data & AI"),
    ("deployment", 10, "Practices"),
    ("Elixir", 9, "Languages"),
    ("firewall", 9, "Cloud & Infra"),
]
df = pd.DataFrame(rows, columns=[WORD, FREQUENCY, CATEGORY])


# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
view_w, view_h = 790, 408  # the view that the 800 x 450 fitted chart leaves below the title
topics = list(dict.fromkeys(df[CATEGORY]))
topic_colors = {topic: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, topic in enumerate(topics)}

# Legend sits inside the view, top right; its box is kept free of words
legend_w, legend_h = 128, 22 + 17 * len(topics)
legend_box = (view_w - legend_w - MARGIN, MARGIN, legend_w + MARGIN, legend_h + MARGIN)

# Font size grows linearly with frequency
freq = df[FREQUENCY].astype(float)
span = (freq.max() - freq.min()) or 1.0
sizes = MIN_SIZE + (freq - freq.min()) / span * (MAX_SIZE - MIN_SIZE)

# Elliptical spiral packing from the centre, most frequent word first. Every
# fourth word below the top three turns 90 degrees to fill vertical gaps.
order = freq.sort_values(ascending=False, kind="stable").index
cx, cy = view_w / 2, view_h / 2
aspect = view_w / view_h
placed = [legend_box]
layout = {}
for rank, i in enumerate(order):
    size = sizes[i]
    turned = rank >= 3 and rank % 4 == 0
    text_w, text_h = len(str(df.at[i, WORD])) * size * 0.58, size * 1.2
    box_w, box_h = (text_h, text_w) if turned else (text_w, text_h)
    theta = radius = 0.0
    x, y = cx - box_w / 2, cy - box_h / 2
    for _ in range(20000):
        x = cx + radius * aspect * np.cos(theta) - box_w / 2
        y = cy + radius * np.sin(theta) - box_h / 2
        inside = MARGIN < x < view_w - box_w - MARGIN and MARGIN < y < view_h - box_h - MARGIN
        if inside and all(
            x + box_w + PADDING < px or px + pw + PADDING < x or y + box_h + PADDING < py or py + ph + PADDING < y
            for px, py, pw, ph in placed
        ):
            break
        theta += 0.15
        radius += 0.35
    placed.append((x, y, box_w, box_h))
    layout[i] = (x + box_w / 2, y + box_h / 2, 90 if turned else 0)

cloud = df.assign(
    x=pd.Series({i: v[0] for i, v in layout.items()}),
    y=pd.Series({i: v[1] for i, v in layout.items()}),
    angle=pd.Series({i: v[2] for i, v in layout.items()}),
    size=sizes,
)

# Title: mandated format, fontsize scaled off the 67-char baseline
title_text = "wordcloud-basic · python · altair · anyplot.ai"
title_fontsize = max(11, round(16 * min(1.0, 67 / len(title_text))))

# Chart: text marks sized by frequency, coloured by topic, some rotated
chart = (
    alt.Chart(cloud)
    .mark_text(fontWeight="bold", align="center", baseline="middle")
    .encode(
        x=alt.X("x:Q", scale=alt.Scale(domain=[0, view_w]), axis=None),
        y=alt.Y("y:Q", scale=alt.Scale(domain=[0, view_h]), axis=None),
        text=alt.Text(WORD.translate(ESCAPE), type="nominal"),
        size=alt.Size("size:Q", scale=None, legend=None),
        angle=alt.Angle("angle:Q", scale=None),
        color=alt.Color(
            CATEGORY.translate(ESCAPE),
            type="nominal",
            title=CATEGORY,
            sort=None,
            scale=alt.Scale(domain=topics, range=[topic_colors[t] for t in topics]),
            legend=alt.Legend(orient="none", legendX=view_w - legend_w, legendY=MARGIN),
        ),
        tooltip=[
            alt.Tooltip(WORD.translate(ESCAPE), type="nominal", title=WORD),
            alt.Tooltip(CATEGORY.translate(ESCAPE), type="nominal", title=CATEGORY),
            alt.Tooltip(FREQUENCY.translate(ESCAPE), type="quantitative", title=FREQUENCY),
        ],
    )
    .properties(
        width=800,
        height=450,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(title_text, fontSize=title_fontsize, anchor="middle", color=INK),
    )
    .configure_view(fill=PAGE_BG, strokeWidth=0)
    .configure_legend(
        fillColor=ELEVATED_BG,
        strokeColor=INK_SOFT,
        padding=6,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=11,
        titleFontSize=12,
        symbolSize=120,
    )
)

# Save: pad (never crop) up to the exact canonical target (prompts/library/altair.md "Canvas")
chart.save(f"plot-{THEME}.png", scale_factor=4.0)

TARGET_W, TARGET_H = 3200, 1800
img = Image.open(f"plot-{THEME}.png").convert("RGB")
if img.size != (TARGET_W, TARGET_H):
    scale = min(1.0, TARGET_W / img.width, TARGET_H / img.height)
    img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    canvas = Image.new("RGB", (TARGET_W, TARGET_H), PAGE_BG)
    canvas.paste(img, ((TARGET_W - img.width) // 2, (TARGET_H - img.height) // 2))
    canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
