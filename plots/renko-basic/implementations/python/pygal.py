"""anyplot.ai
renko-basic: Basic Renko Chart
Library: pygal 3.1.3 | Python 3.14.11
Quality: pending | Updated: 2027-01-02
"""

import os

import numpy as np
import pandas as pd
import pygal
from pygal.style import Style


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette
IMPRINT_PALETTE = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")
BULLISH = IMPRINT_PALETTE[0]  # brand green: price moved up
BEARISH = IMPRINT_PALETTE[4]  # Imprint red: price moved down

# Constants
BRICK_SIZE = 2.0  # price move that draws one brick
MAX_BRICKS = 200  # bricks shown
MAX_PRICE_LABELS = 14  # price labels on the axis before the step widens
LABEL_EVERY = 5  # one x label per this many bricks

DATE = "Date"  # role: date
CLOSE = "Price ($)"  # role: close

# Data: replace this block with your own table, for example df = pd.read_csv("prices.csv")
np.random.seed(42)
n_days = 180
returns = np.random.normal(0.001, 0.02, n_days)
df = pd.DataFrame({DATE: pd.bdate_range("2024-01-02", periods=n_days), CLOSE: 100 * np.cumprod(1 + returns)})

# Plot
prices = df[CLOSE].to_numpy()

# Build Renko bricks from the closing prices
bricks = []
current_brick_price = round(prices[0] / BRICK_SIZE) * BRICK_SIZE
direction = None

for price in prices:
    while True:
        if direction is None:
            if price >= current_brick_price + BRICK_SIZE:
                bricks.append({"price": current_brick_price, "direction": "up"})
                current_brick_price += BRICK_SIZE
                direction = "up"
            elif price <= current_brick_price - BRICK_SIZE:
                bricks.append({"price": current_brick_price - BRICK_SIZE, "direction": "down"})
                current_brick_price -= BRICK_SIZE
                direction = "down"
            else:
                break
        elif direction == "up":
            if price >= current_brick_price + BRICK_SIZE:
                bricks.append({"price": current_brick_price, "direction": "up"})
                current_brick_price += BRICK_SIZE
            elif price <= current_brick_price - 2 * BRICK_SIZE:
                current_brick_price -= BRICK_SIZE
                bricks.append({"price": current_brick_price - BRICK_SIZE, "direction": "down"})
                current_brick_price -= BRICK_SIZE
                direction = "down"
            else:
                break
        else:
            if price <= current_brick_price - BRICK_SIZE:
                bricks.append({"price": current_brick_price - BRICK_SIZE, "direction": "down"})
                current_brick_price -= BRICK_SIZE
            elif price >= current_brick_price + 2 * BRICK_SIZE:
                current_brick_price += BRICK_SIZE
                bricks.append({"price": current_brick_price, "direction": "up"})
                current_brick_price += BRICK_SIZE
                direction = "up"
            else:
                break

bricks = bricks[:MAX_BRICKS]

# Price range: the axis runs from the lowest brick bottom to the highest brick top
y_min = min(b["price"] for b in bricks)
y_max = max(b["price"] for b in bricks) + BRICK_SIZE

# Style: the spacer layer is transparent so only the bricks show
custom_style = Style(
    background=PAGE_BG,
    plot_background=PAGE_BG,
    foreground=INK,
    foreground_strong=INK,
    foreground_subtle=INK_MUTED,
    guide_stroke_color=INK_MUTED,
    major_guide_stroke_color=INK_MUTED,
    colors=("transparent", BULLISH, BEARISH, "transparent"),
    opacity="1",
    title_font_size=66,
    label_font_size=44,
    major_label_font_size=44,
    legend_font_size=44,
    value_font_size=36,
    stroke_width=2.5,
)

chart = pygal.StackedBar(
    width=3200,
    height=1800,
    title="renko-basic · python · pygal · anyplot.ai",
    x_title="Brick index",
    y_title=CLOSE,
    style=custom_style,
    show_legend=True,
    legend_at_bottom=True,
    legend_at_bottom_columns=4,
    legend_box_size=36,
    show_y_guides=True,
    show_x_guides=False,
    print_values=False,
    show_minor_x_labels=False,
    spacing=12,
    css=[
        "file://style.css",
        "file://graph.css",
        # the spacer, its empty twin and their legend slots take no hover and no space in the legend
        "inline:#activate-serie-0, #activate-serie-3 { display: none; }",
        "inline:.serie-0 * { pointer-events: none; }",
        # gap between the price labels and the y axis line
        "inline:.axis.y text { transform: translate(-8px, 0); }",
    ],
)

# Axis labels: whole brick numbers and whole prices, wider steps when the axis grows
x_step = LABEL_EVERY * -(-len(bricks) // (LABEL_EVERY * 10))
price_step = BRICK_SIZE * -(-round((y_max - y_min) / BRICK_SIZE) // MAX_PRICE_LABELS)
chart.x_labels = [str(i) for i in range(len(bricks))]
chart.x_labels_major = [str(i) for i in range(0, len(bricks), x_step)]
chart.y_labels = [
    {"value": float(y - y_min), "label": f"${y:g}"} for y in np.arange(y_min, y_max + price_step / 2, price_step)
]

# Stacked layers: transparent spacer lifts each brick to its real price; the axis labels carry the price
spacer_values = [{"value": brick["price"] - y_min, "formatter": lambda _: ""} for brick in bricks]
up_values = [
    {"value": BRICK_SIZE, "formatter": lambda _, p=brick["price"]: f"${p:g} to ${p + BRICK_SIZE:g}"}
    if brick["direction"] == "up"
    else None
    for brick in bricks
]
down_values = [
    {"value": BRICK_SIZE, "formatter": lambda _, p=brick["price"]: f"${p:g} to ${p + BRICK_SIZE:g}"}
    if brick["direction"] == "down"
    else None
    for brick in bricks
]

chart.add("", spacer_values)
chart.add("Bullish (up)", up_values)
chart.add("Bearish (down)", down_values)
chart.add(" ", [None] * len(bricks))  # empty twin of the spacer: the two legend entries sit centred in four columns

# Save outputs
chart.render_to_png(f"plot-{THEME}.png")
with open(f"plot-{THEME}.html", "wb") as f:
    f.write(chart.render())
