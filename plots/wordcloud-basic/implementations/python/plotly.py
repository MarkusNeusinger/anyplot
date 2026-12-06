""" anyplot.ai
wordcloud-basic: Basic Word Cloud
Library: plotly 6.9.0 | Python 3.13.14
Quality: pending | Updated: 2026-08-04
"""

import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per category in order of first appearance
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
FONT_FAMILY = "DejaVu Sans"
# FONT_FAMILY's metrics in ems: the advance of each printable ASCII character from space to
# tilde, and the reach of its ink above and below the baseline; any other character counts
# as wide as the widest, and a word with one reaches as high as an accented capital
ASCII_ADVANCE_EM = [
    int(width) / 1000
    for row in (
        "318 401 460 838 636 950 780 275 390 390 500 838 318 361 318 337 636 636 636 636 636 636 636 636 636",
        "636 337 337 838 838 838 531 1000 684 686 698 770 632 575 775 752 295 295 656 557 863 748 787 603 787",
        "695 635 611 732 684 989 685 611 685 390 337 390 838 500 500 613 635 550 635 615 352 635 634 278 278",
        "579 278 974 634 612 635 635 411 521 392 634 592 818 592 592 525 636 337 636 838",
    )
    for width in row.split()
]
OTHER_ADVANCE_EM = 1.0
ASCENT_EM, ACCENT_ASCENT_EM, DESCENT_EM = 0.76, 0.93, 0.24
DESCENDERS = set("gjpqy,;()[]{}|@$Q_")


def advance_em(text):
    """Width of a text set in FONT_FAMILY, in ems; kerning only ever narrows it."""
    return sum(ASCII_ADVANCE_EM[ord(c) - 32] if " " <= c <= "~" else OTHER_ADVANCE_EM for c in text)


SMALLEST_SHARE = 0.4  # the least frequent word's font size as a share of the most frequent word's
FILL = 0.55  # share of the cloud area the words' boxes aim to cover before the packing starts
LARGEST_SHARE = 0.22  # the largest font size never exceeds this share of the cloud area's height
GAP_EM = 0.3  # clear space around every word, in ems of its own size, split over both sides
BASELINE_EM = 0.25  # plotly draws a centred text's baseline this far below its anchor point
LEGEND_FONT = 12

# Columns: set these to your table's column names
WORD = "Tool"  # role: word
FREQUENCY = "Frequency"  # role: frequency
CATEGORY = "Tool category"  # role: extra

# Data: data-science tool ecosystem, one row per tool with its frequency and category;
# replace this block with your own table, for example df = pd.read_csv("terms.csv")
tools = {
    "Data Wrangling": [("NumPy", 95), ("pandas", 92), ("SQL", 92), ("SciPy", 78), ("Dask", 52), ("Statsmodels", 45)],
    "ML & Deep Learning": [
        ("TensorFlow", 88),
        ("PyTorch", 85),
        ("scikit-learn", 82),
        ("XGBoost", 75),
        ("Keras", 70),
        ("Hugging Face", 55),
    ],
    "Visualization & BI": [("Matplotlib", 80), ("Jupyter", 78), ("Plotly", 75), ("Tableau", 68), ("Power BI", 65)],
    "Data Engineering & Ops": [
        ("Git", 88),
        ("Apache Spark", 72),
        ("Docker", 70),
        ("Kubernetes", 62),
        ("Airflow", 58),
        ("MLflow", 50),
    ],
    "Cloud & AI Toolkits": [("AWS", 80), ("Google Cloud", 75), ("Azure", 68), ("OpenCV", 60), ("NLTK", 48)],
}
df = pd.DataFrame(
    [(tool, count, category) for category, entries in tools.items() for tool, count in entries],
    columns=[WORD, FREQUENCY, CATEGORY],
)

# Plot: reads only df and the constants above
drawable = df.dropna(subset=[WORD, FREQUENCY, CATEGORY])  # a word without its size or colour cannot be drawn
categories = list(dict.fromkeys(drawable[CATEGORY]))
words = drawable.sort_values(FREQUENCY, ascending=False, kind="stable")
texts = words[WORD].astype(str).to_numpy()
counts = words[FREQUENCY].to_numpy(dtype=float)
# The legend names the colours while each category has its own; past eight the colours
# repeat, so the hover text alone names a word's category
show_legend = 1 < len(categories) <= len(IMPRINT_PALETTE)

# Each word's box per em of font size: its width, and its ink above and below the baseline
advance = np.array([advance_em(text) for text in texts])
above = np.array([ASCENT_EM if text.isascii() else ACCENT_ASCENT_EM for text in texts])
below = np.array([DESCENT_EM if DESCENDERS & set(text) or not text.isascii() else 0.02 for text in texts])

# Canvas: 800 x 450 at scale 4, with one axis unit per layout pixel, so the packing below
# works on the real geometry. The right margin holds the legend, as wide as its longest text.
legend_w = max(advance_em(str(label)) for label in [*categories, CATEGORY]) * LEGEND_FONT + 60
MARGIN_L, MARGIN_T, MARGIN_B = 24, 64, 24
margin_r = int(np.ceil(legend_w)) + 24 if show_legend else MARGIN_L
area_w, area_h = 800 - MARGIN_L - margin_r, 450 - MARGIN_T - MARGIN_B

# Font size grows linearly with frequency, from SMALLEST_SHARE of the largest size up to it
span = counts.max() - counts.min()
position = (counts - counts.min()) / span if span > 0 else np.ones_like(counts)
relative = SMALLEST_SHARE + (1 - SMALLEST_SHARE) * position
unit_area = np.sum(advance * (above + below) * relative**2)
largest = min(LARGEST_SHARE * area_h, np.sqrt(FILL * area_w * area_h / unit_area))

# Packing: largest word first, each at the free spot nearest the centre (distance scaled to
# the area's aspect), tested on a pixel occupancy grid through its summed-area table. The
# wordcloud package's layout_ puts each word at a random free spot instead, which scatters
# a short list across the canvas. When a word finds no spot, all sizes shrink and the
# packing restarts, so every word is drawn.
grid_y, grid_x = np.mgrid[0:area_h, 0:area_w]
while True:
    occupied = np.zeros((area_h, area_w), dtype=np.int32)
    boxes = []
    for i in range(len(texts)):
        size = largest * relative[i]
        box_w = int(np.ceil((advance[i] + GAP_EM) * size))
        box_h = int(np.ceil((above[i] + below[i] + GAP_EM) * size))
        if box_w > area_w or box_h > area_h:
            break
        table = np.pad(occupied.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
        rows, cols = area_h - box_h + 1, area_w - box_w + 1
        covered = table[box_h:, box_w:] - table[:rows, box_w:] - table[box_h:, :cols] + table[:rows, :cols]
        distance = ((grid_x[:rows, :cols] + (box_w - area_w) / 2) / area_w) ** 2 + (
            (grid_y[:rows, :cols] + (box_h - area_h) / 2) / area_h
        ) ** 2
        distance[covered > 0] = np.inf
        row, col = np.unravel_index(np.argmin(distance), distance.shape)
        if not np.isfinite(distance[row, col]):
            break
        occupied[row : row + box_h, col : col + box_w] = 1
        boxes.append((col, row, box_w, box_h))
    if len(boxes) == len(texts):
        break
    largest *= 0.95

# Anchor points: the advance's centre, BASELINE_EM above the baseline; then the whole cloud
# shifts so its extent sits in the middle of the area
sizes = largest * relative
left, bottom, box_w, box_h = np.array(boxes, dtype=float).T
xs = left + (advance + GAP_EM) * sizes / 2
ys = bottom + (below + GAP_EM / 2 + BASELINE_EM) * sizes
xs += (area_w - (left + box_w).max() - left.min()) / 2
ys += (area_h - (bottom + box_h).max() - bottom.min()) / 2

# One trace per category, so the legend names the colours and toggles a category on click
fig = go.Figure()
for g, category in enumerate(categories):
    member = (words[CATEGORY] == category).to_numpy()
    fig.add_trace(
        go.Scatter(
            x=xs[member],
            y=ys[member],
            mode="text",
            text=texts[member],
            textposition="middle center",
            textfont={"size": sizes[member], "family": FONT_FAMILY, "color": IMPRINT_PALETTE[g % len(IMPRINT_PALETTE)]},
            customdata=counts[member],
            hovertemplate=f"<b>%{{text}}</b><br>{FREQUENCY}: %{{customdata:,}}<br>{CATEGORY}: {category}<extra></extra>",
            name=str(category),
        )
    )

# Style: axes hidden, since a word's position is layout, not a data scale
fig.update_layout(
    autosize=False,
    width=800,
    height=450,
    title={
        "text": "wordcloud-basic · python · plotly · anyplot.ai",
        "font": {"size": 18, "color": INK},
        "x": 0.5,
        "xanchor": "center",
    },
    xaxis={"visible": False, "range": [0, area_w]},
    yaxis={"visible": False, "range": [0, area_h]},
    paper_bgcolor=PAGE_BG,
    plot_bgcolor=PAGE_BG,
    font={"color": INK, "family": FONT_FAMILY},
    margin={"l": MARGIN_L, "r": margin_r, "t": MARGIN_T, "b": MARGIN_B, "autoexpand": False},
    showlegend=show_legend,
    legend={
        "title": {"text": CATEGORY, "font": {"size": LEGEND_FONT, "color": INK}},
        "x": 1 + 16 / area_w,
        "xanchor": "left",
        "y": 0.5,
        "yanchor": "middle",
        "bgcolor": ELEVATED_BG,
        "bordercolor": INK_SOFT,
        "borderwidth": 1,
        "font": {"size": LEGEND_FONT, "color": INK_SOFT},
    },
    hoverlabel={"bgcolor": ELEVATED_BG, "font": {"color": INK}},
)

# Save outputs: 3200 x 1800
fig.write_image(f"plot-{THEME}.png", width=800, height=450, scale=4)
fig.write_html(f"plot-{THEME}.html", include_plotlyjs="cdn")
