"""anyplot.ai
network-force-directed: Force-Directed Graph
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Created: 2026-12-26
"""

import sys
from pathlib import Path


# Remove script directory from path to avoid name collision with pygal package
_script_dir = str(Path(__file__).parent)
sys.path = [p for p in sys.path if p != _script_dir]

import os  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pygal  # noqa: E402
from pygal.style import Style  # noqa: E402


# Theme-adaptive tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint categorical palette — first data series always #009E73
IMPRINT = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
PLOT_W, PLOT_H = (
    3080,
    1474,
)  # pygal's plot area in px for this canvas, margin and two-row bottom legend: one unit = one px on x and y
NODE_R_MIN, NODE_R_MAX = 16, 36  # node radius in px, by number of links
LABEL_SIZE = 40  # printed word size in px
VALUE_FONT = 36  # pygal draws a point's printed text this many px right of and below the point
PAD = 0.0192  # pygal keeps this share of the plot area free on each side of the data range
HUB_LINKS = 9  # a word with this many links or more is a hub

# Columns: set these to your table's column names
SOURCE = "Word A"  # role: source
TARGET = "Word B"  # role: target
SOURCE_TOPIC = "Topic A"  # role: source_group
TARGET_TOPIC = "Topic B"  # role: target_group

# Data: replace this block with your own edge list, for example df = pd.read_csv("word_pairs.csv")
# Invented town newspaper: two words are linked when they occur in the same article.
topics = {
    "Harbor": ["trawler", "pier", "catch", "cod", "net", "dock", "mooring", "ferry", "lighthouse", "skipper", "ice", "auction"],
    "Town council": ["council", "mayor", "budget", "vote", "bridge", "permit", "tax", "school", "hearing", "zoning", "library"],
    "Weather": ["storm", "gale", "rain", "forecast", "fog", "swell", "frost", "wind", "flood", "sunshine", "warning"],
}  # fmt: skip
links = [
    # Harbor, hub "trawler"
    ("trawler", "pier"), ("trawler", "catch"), ("trawler", "cod"), ("trawler", "net"), ("trawler", "dock"),
    ("trawler", "skipper"), ("trawler", "ice"), ("trawler", "auction"), ("trawler", "mooring"), ("trawler", "ferry"),
    ("pier", "dock"), ("pier", "mooring"), ("pier", "lighthouse"), ("catch", "cod"),
    ("catch", "auction"), ("cod", "auction"), ("dock", "ferry"), ("skipper", "ice"), ("lighthouse", "mooring"),
    # Town council, hub "council"
    ("council", "mayor"), ("council", "budget"), ("council", "vote"), ("council", "bridge"), ("council", "permit"),
    ("council", "tax"), ("council", "school"), ("council", "hearing"), ("council", "zoning"), ("council", "library"),
    ("mayor", "vote"), ("mayor", "hearing"), ("budget", "tax"), ("budget", "school"), ("budget", "bridge"),
    ("permit", "zoning"), ("hearing", "zoning"), ("school", "library"), ("vote", "hearing"), ("tax", "school"),
    # Weather, hub "storm"
    ("storm", "gale"), ("storm", "rain"), ("storm", "forecast"), ("storm", "fog"), ("storm", "swell"),
    ("storm", "wind"), ("storm", "flood"), ("storm", "warning"), ("storm", "frost"),
    ("gale", "wind"), ("gale", "swell"), ("gale", "warning"), ("rain", "flood"), ("rain", "fog"),
    ("forecast", "warning"), ("forecast", "sunshine"), ("forecast", "frost"), ("fog", "sunshine"),
    ("frost", "rain"), ("wind", "warning"),
    # Between topics
    ("trawler", "storm"), ("lighthouse", "fog"), ("ferry", "gale"), ("mooring", "swell"), ("bridge", "pier"),
    ("council", "dock"),
]  # fmt: skip
topic_of = {word: topic for topic, words in topics.items() for word in words}
df = pd.DataFrame(
    [(a, b, topic_of[a], topic_of[b]) for a, b in links], columns=[SOURCE, TARGET, SOURCE_TOPIC, TARGET_TOPIC]
)

# Plot: nodes, degrees and the layout are derived from df
topic_by_word = dict(zip(df[SOURCE], df[SOURCE_TOPIC], strict=True))
topic_by_word.update(zip(df[TARGET], df[TARGET_TOPIC], strict=True))
words = list(topic_by_word)
topic_names = list(dict.fromkeys(topic_by_word.values()))
n = len(words)
index_of = {word: i for i, word in enumerate(words)}
edge_index = [(index_of[a], index_of[b]) for a, b in zip(df[SOURCE], df[TARGET], strict=True)]
is_bridge = [a != b for a, b in zip(df[SOURCE_TOPIC], df[TARGET_TOPIC], strict=True)]
degree = np.zeros(n, dtype=int)
for a, b in edge_index:
    degree[a] += 1
    degree[b] += 1
radius = NODE_R_MIN + (NODE_R_MAX - NODE_R_MIN) * degree / degree.max()

# Force-directed layout (Fruchterman-Reingold), same on every run: seeded start, 400 cooling steps.
# Gravity pulls less along x, so the settled cloud is wider than tall and fills the landscape canvas.
edge_a, edge_b = np.array(edge_index).T
rng = np.random.default_rng(5)
positions = rng.uniform(-1, 1, (n, 2))
k = 0.5
gravity = np.array([0.5, 1.0])
iterations = 400
for iteration in range(iterations):
    diff = positions[:, None, :] - positions[None, :, :]
    dist = np.maximum(np.linalg.norm(diff, axis=2), 0.01)
    displacement = (k * k / dist**2)[:, :, None] * diff
    displacement = displacement.sum(axis=1) - gravity * positions
    delta = positions[edge_a] - positions[edge_b]
    pull = np.linalg.norm(delta, axis=1, keepdims=True) / k * delta
    np.subtract.at(displacement, edge_a, pull)
    np.add.at(displacement, edge_b, pull)
    step = np.linalg.norm(displacement, axis=1, keepdims=True)
    positions += displacement / np.maximum(step, 1e-9) * np.minimum(step, 0.1 * (1 - iteration / iterations))

# Fit onto the plot area with one factor for x and y, keeping room for the largest node and its word
margin_x, margin_y = 190, 120
centred = positions - (positions.max(axis=0) + positions.min(axis=0)) / 2
extent = positions.max(axis=0) - positions.min(axis=0)
scale = min((PLOT_W - 2 * margin_x) / extent[0], (PLOT_H - 2 * margin_y) / extent[1])
xy = centred * scale + np.array([PLOT_W, PLOT_H]) / 2

# Place every word beside its own node: try eight directions, take the one that touches the fewest nodes, lines and words
text_w = np.array([0.6 * LABEL_SIZE * len(str(word)) for word in words])
text_h = 1.1 * LABEL_SIZE


def box_hits_circle(cx, cy, w, h, px, py, r):
    nearest_x = min(max(px, cx - w / 2), cx + w / 2)
    nearest_y = min(max(py, cy - h / 2), cy + h / 2)
    return (nearest_x - px) ** 2 + (nearest_y - py) ** 2 < (r + 4) ** 2


line_points = xy[edge_a][:, None, :] + (xy[edge_b] - xy[edge_a])[:, None, :] * np.linspace(0, 1, 40)[None, :, None]


def lines_under_box(cx, cy, w, h):
    """Per line: does any of its sample points lie under the word's box?"""
    under = (np.abs(line_points[..., 0] - cx) < w / 2 + 3) & (np.abs(line_points[..., 1] - cy) < h / 2 + 3)
    return under.any(axis=1)


angles = np.deg2rad(np.arange(0, 360, 22.5))
label_xy = np.zeros((n, 2))
placed = []
for i in np.argsort(-degree):
    best, best_cost = None, None
    for angle in angles:
        # The box centre sits on an ellipse around the node, so its near edge is a few px from the node's rim
        cx = xy[i, 0] + np.cos(angle) * (radius[i] + 8 + text_w[i] / 2)
        cy = xy[i, 1] + np.sin(angle) * (radius[i] + 6 + text_h / 2)
        cost = 0.0
        if not (
            text_w[i] / 2 + 10 < cx < PLOT_W - text_w[i] / 2 - 10 and text_h / 2 + 10 < cy < PLOT_H - text_h / 2 - 10
        ):
            cost += 100
        cost += 10 * sum(box_hits_circle(cx, cy, text_w[i], text_h, *xy[j], radius[j]) for j in range(n))
        own_line = (edge_a == i) | (edge_b == i)
        cost += (np.where(own_line, 1, 40) * lines_under_box(cx, cy, text_w[i], text_h)).sum()
        cost += 10 * sum(abs(cx - ox) < (text_w[i] + ow) / 2 + 4 and abs(cy - oy) < text_h + 4 for ox, oy, ow in placed)
        cost += 0.3 * abs(np.sin(angle))  # prefer a word beside its node over one above or below
        if best_cost is None or cost < best_cost:
            best, best_cost = (cx, cy), cost
    label_xy[i] = best
    placed.append((*best, text_w[i]))


def to_data(px):
    """Plot-area px (y up) to the chart's data units, so the layout's px are the picture's px on both axes."""
    size = np.array([PLOT_W, PLOT_H])
    return tuple((np.asarray(px) - PAD * size) / (1 - 2 * PAD))


# A word's carrier point sits up and left of the word by pygal's text offset
carrier_xy = label_xy + np.array([-VALUE_FONT, VALUE_FONT])

# Style — topic series use Imprint positions 1-3; links within a topic use INK_MUTED, links between topics Imprint[3]
BRIDGE_COLOR = IMPRINT[3]
topic_colors = tuple(IMPRINT[i % len(IMPRINT)] for i in range(len(topic_names)))
# Series order: the two line series, the topics, the word carrier
series_colors = (INK_MUTED, BRIDGE_COLOR, *topic_colors, INK)

custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    colors=series_colors,
    value_colors=(INK,) * len(series_colors),
    value_label_font_size=LABEL_SIZE,
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=VALUE_FONT,
    stroke_width=2.5,
    opacity="1",
    stroke_opacity="1",
    opacity_hover="1",
    dot_opacity="1",
    tooltip_font_size=28,
    font_family="DejaVu Sans, Helvetica, Arial, sans-serif",
)

chart = pygal.XY(
    width=3200,
    height=1800,
    style=custom_style,
    title="network-force-directed · python · pygal · anyplot.ai",
    x_title="Line = same article (dashed: between topics) · node size = links",
    print_labels=True,
    show_legend=True,
    show_x_guides=False,
    show_y_guides=False,
    show_x_labels=False,
    show_y_labels=False,
    stroke=True,
    allow_interruptions=True,
    dots_size=18,
    legend_at_bottom=True,
    legend_at_bottom_columns=5,
    truncate_legend=-1,
    legend_box_size=24,
    css=[
        "file://style.css",
        "file://graph.css",
        "inline:.legends .legend:last-child{display:none} .text-overlay .label{text-anchor:middle}",
    ],
    margin=60,
    range=(0, PLOT_H),
    xrange=(0, PLOT_W),
)

# Lines first so the nodes sit on top: links within a topic solid, links between topics dashed
within, between = [], []
for (a, b), cross in zip(edge_index, is_bridge, strict=True):
    (between if cross else within).extend([to_data(xy[a]), to_data(xy[b]), None])
chart.add("Link within a topic", within, stroke=True, show_dots=False, fill=False)
chart.add(
    "Link between topics",
    between,
    stroke=True,
    show_dots=False,
    fill=False,
    stroke_style={"width": 2.5, "dasharray": "10 8", "linecap": "round"},
)

# One series per topic: the nodes, sized by number of links, with a hover text per node
for topic in topic_names:
    points = [
        {
            "value": to_data(xy[i]),
            "formatter": lambda _, w=words[i], d=degree[i]: f"{w} · {d} links",
            "node": {"r": round(float(radius[i]), 1)},
        }
        for i in range(n)
        if topic_by_word[words[i]] == topic
    ]
    chart.add(topic, points, stroke=False)

# Words: invisible points at each word's place, one series that carries every printed name
chart.add(
    "Word",
    [{"value": to_data(carrier_xy[i]), "label": words[i], "node": {"r": 0}} for i in range(n)],
    stroke=False,
    dots_size=1,
)

# Save outputs (theme-aware filenames)
chart.render_to_file(f"plot-{THEME}.svg")
chart.render_to_png(f"plot-{THEME}.png")

with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
