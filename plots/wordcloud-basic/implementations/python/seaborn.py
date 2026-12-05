""" anyplot.ai
wordcloud-basic: Basic Word Cloud
Library: seaborn 0.13.2 | Python 3.14.10
Quality: 79/100 | Updated: 2026-12-05
"""

import os

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from matplotlib import font_manager
from matplotlib.textpath import TextPath
from wordcloud import WordCloud


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"

# Imprint palette — canonical order, first series always #009E73 — built via
# sns.color_palette() so seaborn validates/normalizes the hex values instead of
# using the raw list directly.
IMPRINT_PALETTE = sns.color_palette(
    ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
).as_hex()

sns.set_theme(
    style="white",
    rc={"figure.facecolor": PAGE_BG, "axes.facecolor": PAGE_BG, "font.family": "sans-serif", "text.color": INK},
)
# Drives the title's font size below (plt.rcParams["axes.titlesize"]) so the
# text scale is governed by seaborn's context system, not a bare literal.
sns.set_context("notebook", font_scale=1.0)

# Columns: set these to your table's column names
SKILL = "Skill"  # role: word
MENTIONS = "Respondents"  # role: frequency

# Data - tech-skill mentions from a developer survey (frequency = respondent count).
# Brand/product names and acronyms keep their established casing (Python, AWS, SQL,
# ...); generic descriptive terms are lowercased per the spec's preprocessing note.
word_frequencies = {
    "Python": 180,
    "JavaScript": 160,
    "React": 145,
    "Docker": 135,
    "AWS": 130,
    "SQL": 125,
    "Linux": 120,
    "Git": 115,
    "API": 110,
    "DevOps": 105,
    "cloud": 100,
    "testing": 95,
    "agile": 90,
    "TypeScript": 87,
    "Node": 84,
    "Kubernetes": 81,
    "MongoDB": 78,
    "security": 75,
    "Azure": 72,
    "REST": 69,
    "Redis": 66,
    "GraphQL": 63,
    "analytics": 60,
    "PostgreSQL": 57,
    "Terraform": 54,
    "backend": 51,
    "frontend": 48,
    "CICD": 45,
    "Spark": 42,
    "Kafka": 39,
    "Flask": 36,
    "Django": 33,
    "Pandas": 30,
    "NumPy": 28,
    "FastAPI": 26,
    "Vue": 24,
    "Angular": 22,
    "Nginx": 20,
    "OAuth": 18,
    "Jenkins": 16,
    "Ansible": 14,
    "Prometheus": 12,
    "Grafana": 10,
    "RabbitMQ": 8,
    "Elasticsearch": 7,
    "Hadoop": 6,
    "Airflow": 5,
    "dbt": 4,
    "Pulumi": 3,
    "Istio": 2,
}
df = pd.DataFrame(list(word_frequencies.items()), columns=[SKILL, MENTIONS])

# Plot — wordcloud computes the layout (font size and free position per word);
# matplotlib draws each placed word with the very font file the layout measured,
# so the drawn words keep the layout's gaps.
fig, ax = plt.subplots(figsize=(8, 4.5), dpi=400, facecolor=PAGE_BG)
fig.subplots_adjust(left=0.01, right=0.99, bottom=0.02, top=0.9)
ax.set_facecolor(PAGE_BG)
ax.axis("off")

# Lay out at half the axes' pixel size for speed, then scale back up
layout_scale = 2
ax_box = ax.get_window_extent()
cloud_w, cloud_h = int(ax_box.width / layout_scale), int(ax_box.height / layout_scale)
font_path = font_manager.findfont(font_manager.FontProperties(family="sans-serif", weight="bold"))
px_to_pt = layout_scale * 72 / fig.dpi

# Word sizes run from 40 pt for the most frequent word down to a readable 7 pt floor;
# a low relative_scaling keeps the 90x frequency range inside that band
# A word without a frequency has no size, so the layout skips it
counted = df.dropna(subset=[SKILL, MENTIONS])
frequencies = dict(zip(counted[SKILL].astype(str), counted[MENTIONS].astype(float), strict=True))
cloud = WordCloud(
    width=cloud_w,
    height=cloud_h,
    font_path=font_path,
    prefer_horizontal=1.0,
    relative_scaling=0.3,
    max_font_size=round(40 / px_to_pt),
    min_font_size=round(7 / px_to_pt),
    margin=18,
    max_words=len(frequencies),
    random_state=7,
).generate_from_frequencies(frequencies)

ax.set_xlim(0, cloud_w)
ax.set_ylim(cloud_h, 0)
word_font = font_manager.FontProperties(fname=font_path)

# layout_ is largest-first, so the palette cycles by frequency rank from brand green
for rank, ((word, _), font_size, (row, col), _, _) in enumerate(cloud.layout_):
    # wordcloud puts the top of the word's ink at the layout row, so the baseline
    # sits lower by the height the ink rises above it
    ink_top = TextPath((0, 0), word, size=font_size, prop=word_font).get_extents().y1
    ax.text(
        col,
        row + ink_top,
        word,
        fontproperties=font_manager.FontProperties(fname=font_path, size=font_size * px_to_pt),
        ha="left",
        va="baseline",
        color=IMPRINT_PALETTE[rank % len(IMPRINT_PALETTE)],
    )

ax.set_title(
    "wordcloud-basic · python · seaborn · anyplot.ai",
    fontsize=plt.rcParams["axes.titlesize"],
    fontweight="medium",
    color=INK,
    pad=14,
)

plt.savefig(f"plot-{THEME}.png", dpi=400, facecolor=PAGE_BG)
