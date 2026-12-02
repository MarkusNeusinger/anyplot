"""anyplot.ai
wordcloud-basic: Basic Word Cloud
Library: pygal 3.1.3 | Python 3.13.14
Quality: pending | Updated: 2026-08-04
"""

import os

import cairosvg
import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"

# Imprint palette (first series = #009E73)
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
CANVAS_W, CANVAS_H = 3200, 1800  # canonical landscape canvas
MIN_SIZE, MAX_SIZE = 50, 187  # font size range in px, mapped linearly from frequency

# Columns: set these to your table's column names
WORD = "Tool"  # role: word
FREQUENCY = "Mentions"  # role: frequency

# Data: replace this block with your own table, for example df = pd.read_csv("terms.csv")
# DevOps tooling adoption survey: term frequencies from a platform-engineering survey
df = pd.DataFrame(
    {
        WORD: [
            "Kubernetes",
            "Docker",
            "Terraform",
            "Ansible",
            "Helm",
            "Jenkins",
            "GitLab",
            "ArgoCD",
            "Prometheus",
            "Grafana",
            "Vault",
            "Consul",
            "CircleCI",
            "Chef",
            "Puppet",
            "GitOps",
            "Istio",
            "Envoy",
            "Fluentd",
            "Loki",
            "Kibana",
            "Vagrant",
            "Packer",
            "Nginx",
            "HAProxy",
            "Zabbix",
            "Nagios",
            "PagerDuty",
        ],
        FREQUENCY: [
            195,
            178,
            162,
            148,
            135,
            122,
            110,
            98,
            90,
            82,
            75,
            68,
            60,
            54,
            48,
            44,
            40,
            36,
            32,
            29,
            26,
            23,
            20,
            18,
            16,
            14,
            12,
            10,
        ],
    }
)

# Plot
# Scale frequencies to font sizes; largest words are placed first
min_freq = df[FREQUENCY].min()
max_freq = df[FREQUENCY].max()
sorted_words = list(
    df.sort_values(FREQUENCY, ascending=False, kind="stable")[[WORD, FREQUENCY]].itertuples(index=False)
)
n_words = len(sorted_words)

# Build word positions using spiral algorithm; opacity tiers by frequency add a
# secondary depth cue beyond size alone (top tier fully opaque, tail eases back)
word_data = []
placed_boxes = []

for i, (word, freq) in enumerate(sorted_words):
    # Scale frequency to font size
    size = int(MIN_SIZE + (freq - min_freq) / max(max_freq - min_freq, 1) * (MAX_SIZE - MIN_SIZE))
    opacity = round(0.85 + 0.15 * (freq - min_freq) / max(max_freq - min_freq, 1), 2)

    # Estimate dimensions (generous width factor so bold glyphs keep a visible gap)
    w = len(word) * size * 0.7
    h = size * 1.2

    # Spiral placement - centered with balanced distribution, biased below the title band
    cx, cy = CANVAS_W / 2, CANVAS_H / 2 + 60

    # Ellipse ratio narrows from wide (matches the 16:9 canvas for early, large
    # words) toward near-circular for the tail, so late/small words reach the
    # top-right/bottom-right voids instead of stacking against the horizontal bound
    progress = i / max(n_words - 1, 1)
    ellipse_x = 2.8 - 1.2 * progress
    ellipse_y = 1.8 - 0.2 * progress

    # Stagger each word's starting angle by the golden angle so consecutive
    # spirals fan out in different directions instead of retracing the same
    # path and piling into whichever gap opens first along it
    angle = i * 2.399963
    radius = 0
    x, y = cx, cy
    box = (cx - w / 2, cy - h / 2, w, h)

    for _ in range(50000):
        # Elliptical spiral
        test_x = cx + radius * ellipse_x * np.cos(angle) - w / 2
        test_y = cy + radius * ellipse_y * np.sin(angle) - h / 2

        # Check bounds with margins for title and edges
        if 67 < test_x < CANVAS_W - w - 67 and 150 < test_y < CANVAS_H - h - 67:
            test_box = (test_x, test_y, w, h)
            # Check for overlap with placed words
            overlap = False
            for pb in placed_boxes:
                x1, y1, w1, h1 = test_box
                x2, y2, w2, h2 = pb
                padding = 48  # Padding to prevent clustering / guarantee a visible gap
                if not (
                    x1 + w1 + padding < x2 or x2 + w2 + padding < x1 or y1 + h1 + padding < y2 or y2 + h2 + padding < y1
                ):
                    overlap = True
                    break
            if not overlap:
                x = test_x + w / 2
                y = test_y + h / 2
                box = test_box
                break

        angle += 0.06  # Slower angle progression for better spacing
        radius += 2.33  # Moderate radius growth

    placed_boxes.append(box)
    word_data.append(
        {
            "word": word,
            "x": x,
            "y": y,
            "size": size,
            "opacity": opacity,
            "color": IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)],
        }
    )

# Recenter the whole cloud within the safe canvas area: the spiral settles
# wherever overlap checks first succeed, which tends to drift the bounding
# box off-center (e.g. a large left-side void with words crowded right).
# Shifting every word by the same offset preserves all relative spacing and
# the zero-overlap guarantee while balancing the leftover whitespace.
safe_left, safe_right = 67, CANVAS_W - 67
safe_top, safe_bottom = 150, CANVAS_H - 67
box_min_x = min(b[0] for b in placed_boxes)
box_max_x = max(b[0] + b[2] for b in placed_boxes)
box_min_y = min(b[1] for b in placed_boxes)
box_max_y = max(b[1] + b[3] for b in placed_boxes)
shift_x = (safe_left + safe_right) / 2 - (box_min_x + box_max_x) / 2
shift_y = (safe_top + safe_bottom) / 2 - (box_min_y + box_max_y) / 2
for item in word_data:
    item["x"] += shift_x
    item["y"] += shift_y

# Minimal pygal chart as canvas, using pygal's own title rendering (idiomatic
# high-level API) instead of hand-drawn SVG text; only the word placement below
# needs manual SVG injection since pygal has no word-cloud primitive.
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    title_font_size=66,
    title_font_family="sans-serif",  # match the bold sans-serif word text below
)

chart = pygal.XY(
    style=custom_style,
    width=CANVAS_W,
    height=CANVAS_H,
    title="wordcloud-basic · python · pygal · anyplot.ai",
    show_legend=False,
    show_x_labels=False,
    show_y_labels=False,
    show_x_guides=False,
    show_y_guides=False,
    show_dots=False,
    stroke=False,
    margin=0,
)

# Add dummy data (required for chart to render)
chart.add("", [(0, 0)])

# Render SVG and manually inject the word cloud text elements (no pygal
# primitive exists for freeform-positioned, variably-sized text)
svg_string = chart.render(is_unicode=True)
text_elements = "".join(
    f'<text x="{int(item["x"])}" y="{int(item["y"])}" font-size="{item["size"]}" font-weight="bold" '
    f'fill="{item["color"]}" fill-opacity="{item["opacity"]}" text-anchor="middle" '
    f'dominant-baseline="middle" font-family="sans-serif">{str(item["word"]).replace("&", "&amp;").replace("<", "&lt;")}</text>'
    for item in word_data
)

# Write modified SVG
modified_svg = svg_string.replace("</svg>", text_elements + "</svg>")
with open(f"plot-{THEME}.svg", "w") as f:
    f.write(modified_svg)

# Render PNG using cairosvg
cairosvg.svg2png(bytestring=modified_svg.encode(), write_to=f"plot-{THEME}.png")

# Save as HTML for interactive viewing
with open(f"plot-{THEME}.html", "w") as f:
    f.write(
        f"""<!DOCTYPE html>
<html>
<head>
    <title>wordcloud-basic · python · pygal · anyplot.ai</title>
    <style>
        body {{ margin: 0; display: flex; justify-content: center; align-items: center; min-height: 100vh; background: {PAGE_BG}; }}
        svg {{ max-width: 100%; height: auto; }}
    </style>
</head>
<body>
{modified_svg}
</body>
</html>"""
    )
