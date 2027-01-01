"""anyplot.ai
wordcloud-basic: Basic Word Cloud
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-02
"""

import math
import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_rect,
    element_text,
    geom_text,
    ggplot,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_manual,
    scale_size_identity,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_void,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"

# Imprint palette (first series always #009E73)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
FOCAL_WORDS = 3  # the most frequent words stay horizontal
ROTATE_EVERY = 5  # every fifth word after them turns vertical
ROTATE_PHASE = 2
VERTICAL = 90  # angle of a vertical word, in degrees

# Columns: set these to your table's column names
WORD = "word"  # role: word
FREQUENCY = "frequency"  # role: frequency

# Data: replace this block with your own table, for example df = pd.read_csv("words.csv")
# Hobbies named in a club survey
df = pd.DataFrame(
    {
        WORD: [
            "reading",
            "photography",
            "hiking",
            "gardening",
            "yoga",
            "golf",
            "judo",
            "chess",
            "art",
            "dance",
            "sewing",
            "tennis",
            "baking",
            "board games",
            "opera",
            "pottery",
            "film",
            "poetry",
            "rowing",
            "singing",
            "puzzles",
            "knitting",
            "piano",
            "archery",
            "sailing",
            "astronomy",
        ],
        FREQUENCY: [
            100,
            92,
            85,
            78,
            75,
            70,
            68,
            62,
            58,
            55,
            52,
            50,
            48,
            45,
            42,
            38,
            35,
            32,
            30,
            28,
            26,
            24,
            22,
            20,
            18,
            35,
        ],
    }
)

# Plot
# Sort by frequency (largest first for better placement)
df = df.iloc[np.argsort(df[FREQUENCY].to_numpy())[::-1]].reset_index(drop=True)
words = df[WORD].tolist()
frequencies = df[FREQUENCY].tolist()

# Canvas dimensions (data-space, independent of the exported pixel size) -
# square domain so the naturally circular/blob-shaped spiral fills the frame
# evenly on all sides (landscape left large empty side margins)
canvas_width = 150
canvas_height = 150

# Scale font sizes for readability (mm, geom_text units) - floor raised so the
# smallest-frequency words stay legible once scaled down to mobile widths
min_freq, max_freq = df[FREQUENCY].min(), df[FREQUENCY].max()
min_size, max_size = 13.5, 29
normalized = [(freq - min_freq) / (max_freq - min_freq) for freq in frequencies]
base_sizes = [min_size + (n**0.6) * (max_size - min_size) for n in normalized]


# Vertical rotation for a subset of words (skip the top 3 focal terms) - a
# lets-plot geom_text `angle` aesthetic, the classic word-cloud variety cue
angles = [VERTICAL if (i >= FOCAL_WORDS and i % ROTATE_EVERY == ROTATE_PHASE) else 0 for i in range(len(words))]

# Spiral word placement with collision detection (rotation-aware bounding box)
char_width_ratio = 0.36  # measured glyph advance of the bold face, per unit of text size
line_height_ratio = 0.62
margin = 3
padding = 0.9
step = 0.25
max_iterations = 1200  # spiral radius reaches past the canvas corner
shrink = 1.0  # one common factor on all sizes, lowered until every word fits

while True:
    sizes = [size * shrink for size in base_sizes]
    placed = []
    positions_x = []
    positions_y = []

    for word, size, angle in zip(words, sizes, angles, strict=True):
        raw_width = len(word) * size * char_width_ratio
        raw_height = size * line_height_ratio
        word_width, word_height = (raw_height, raw_width) if angle == VERTICAL else (raw_width, raw_height)

        t = 0
        placed_word = False

        while t < max_iterations and not placed_word:
            r = 0.1 + t * 0.08
            theta = t * 0.35
            x = canvas_width / 2 + r * math.cos(theta) * 0.95
            y = canvas_height / 2 + r * math.sin(theta)

            if (
                x - word_width / 2 < margin
                or x + word_width / 2 > canvas_width - margin
                or y - word_height / 2 < margin
                or y + word_height / 2 > canvas_height - margin
            ):
                t += step
                continue

            collision = any(
                abs(x - px) < (word_width / 2 + pw / 2 + padding) and abs(y - py) < (word_height / 2 + ph / 2 + padding)
                for px, py, pw, ph in placed
            )

            if not collision:
                placed.append((x, y, word_width, word_height))
                positions_x.append(x)
                positions_y.append(y)
                placed_word = True
            else:
                t += step

        if not placed_word:
            break

    if len(placed) == len(words):
        break
    shrink *= 0.95

# Keep the placed words with their layout
df = df.assign(size=sizes, angle=angles, x=positions_x, y=positions_y).dropna(subset=["x", "y"])
df = df.reset_index(drop=True)

# Assign Imprint colors to words
df["color"] = [IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(len(df))]

# Plot with theme-adaptive chrome
anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    plot_title=element_text(size=16, color=INK, hjust=0.5),
    legend_position="none",
    axis_title=element_blank(),
    axis_text=element_blank(),
)

word_tooltips = layer_tooltips().title(f"@{WORD}").line(f"{FREQUENCY}|@{FREQUENCY}")

plot = (
    ggplot(df, aes(x="x", y="y", label=WORD, size="size", color="color", angle="angle"))
    + geom_text(fontface="bold", tooltips=word_tooltips)
    + scale_size_identity()
    + scale_color_manual(values=df["color"].unique(), guide="none")
    + scale_x_continuous(limits=(0, canvas_width), expand=[0, 0])
    + scale_y_continuous(limits=(0, canvas_height), expand=[0, 0])
    + labs(title="wordcloud-basic · python · letsplot · anyplot.ai")
    + theme_void()
    + anyplot_theme
    + ggsize(600, 600)
)

# Save
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
