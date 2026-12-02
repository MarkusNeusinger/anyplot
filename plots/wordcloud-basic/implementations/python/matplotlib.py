""" anyplot.ai
wordcloud-basic: Basic Word Cloud
Library: matplotlib 3.11.2 | Python 3.14.10
Quality: 83/100 | Updated: 2026-12-02
"""

import os

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.font_manager import FontProperties
from wordcloud import WordCloud


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"

# Imprint palette — 8 hues, canonical order (see prompts/default-style-guide.md)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Canvas in pixels at 400 dpi; the cloud fills the part below the title
CANVAS_W, CANVAS_H = 3200, 1800
CLOUD_H = round(CANVAS_H * 0.94)
PAD = 70  # clear space between the cloud and the canvas edge

# Columns: set these to your table's column names
WORD = "Skill"  # role: word
FREQUENCY = "Mentions"  # role: frequency

# Data: replace this block with your own table, for example df = pd.read_csv("terms.csv")
# Tech industry survey responses about most valued skills
word_frequencies = {
    "Python": 150,
    "JavaScript": 120,
    "data": 110,
    "machine learning": 100,
    "cloud": 95,
    "API": 90,
    "database": 85,
    "security": 80,
    "DevOps": 75,
    "Java": 72,
    "Docker": 70,
    "Kubernetes": 65,
    "React": 60,
    "SQL": 58,
    "AWS": 55,
    "Golang": 53,
    "Git": 52,
    "agile": 50,
    "testing": 48,
    "Linux": 45,
    "TypeScript": 42,
    "Node": 40,
    "REST": 38,
    "Rust": 36,
    "CI/CD": 35,
    "microservices": 32,
    "serverless": 31,
    "Azure": 30,
    "MongoDB": 28,
    "encryption": 27,
    "Redis": 26,
    "GraphQL": 24,
    "compliance": 23,
    "Terraform": 22,
    "blockchain": 20,
    "Spark": 20,
    "IoT": 18,
    "analytics": 18,
    "frontend": 16,
    "mentoring": 16,
    "backend": 15,
    "code review": 15,
    "scalability": 14,
    "refactoring": 14,
    "automation": 13,
    "onboarding": 13,
    "architecture": 12,
    "networking": 11,
}

df = pd.DataFrame({WORD: list(word_frequencies), FREQUENCY: list(word_frequencies.values())})

# Plot: reads only df and the constants above
# Assign Imprint hues by frequency rank (not by word hash) so color carries
# meaning: the most-valued skill is always brand green, the runner-up
# lavender, and so on — a deliberate hierarchy instead of an arbitrary bucket.
ranked_words = df.sort_values(FREQUENCY, ascending=False, kind="stable")[WORD].tolist()
rank_color = {word: IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i, word in enumerate(ranked_words)}


wc = WordCloud(
    width=CANVAS_W - 2 * PAD,
    height=CLOUD_H - 2 * PAD,
    max_words=100,
    min_font_size=18,
    max_font_size=200,
    random_state=42,
    prefer_horizontal=0.6,
    relative_scaling=0.5,
    margin=14,
).generate_from_frequencies(df.set_index(WORD)[FREQUENCY].to_dict())

# Canvas and sizing: see default-style-guide.md "Visual Sizing Defaults"
fig = plt.figure(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
ax = fig.add_axes([0, 0, 1, CLOUD_H / CANVAS_H])
ax.set_facecolor(PAGE_BG)
ax.set_xlim(-PAD, CANVAS_W - PAD)
ax.set_ylim(CLOUD_H - PAD, -PAD)
ax.axis("off")

# Draw each word as matplotlib text at the size, position and orientation the wordcloud layout chose
word_font = FontProperties(fname=wc.font_path)
for (word, _), font_size, (row, col), orientation, _ in wc.layout_:
    ax.text(
        col,
        row,
        word,
        fontproperties=word_font,
        fontsize=font_size * 72 / 400,
        rotation=90 if orientation else 0,
        color=rank_color[word],
        ha="left",
        va="top",
    )

# Title
title = "wordcloud-basic · python · matplotlib · anyplot.ai"
title_fontsize = round(12 * 67 / len(title)) if len(title) > 67 else 12
fig.suptitle(title, fontsize=title_fontsize, fontweight="medium", color=INK, y=0.97)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)  # bbox_inches MUST stay default (None)
