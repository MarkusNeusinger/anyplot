"""anyplot.ai
contour-density: Density Contour Plot
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-12-05
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
RULE = "rgba(26,26,23,0.10)" if THEME == "light" else "rgba(240,239,232,0.10)"
MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
# Imprint marks ramp (imprint_seq), low -> high density
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

TEMPERATURE = "Temperature (°C)"  # role: x
HUMIDITY = "Relative Humidity (%)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("measurements.csv")
np.random.seed(42)
clusters = [(400, 22, 3, 55, 8), (300, 31, 3.5, 73, 7.5), (150, 15, 2, 80, 5)]  # n, x mean, x sd, y mean, y sd
draws = [(np.random.normal(mx, sx, n), np.random.normal(my, sy, n)) for n, mx, sx, my, sy in clusters]
x = np.concatenate([d[0] for d in draws])
y = np.concatenate([d[1] for d in draws])
df = pd.DataFrame({TEMPERATURE: x, HUMIDITY: y})

# Plot - density contour with scatter overlay for context
anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    panel_grid_major=element_line(color=RULE, size=0.3),
    panel_grid_minor=element_blank(),
    axis_title=element_text(size=12, color=INK),
    axis_text=element_text(size=10, color=INK_SOFT),
    plot_title=element_text(size=16, color=INK),
    axis_line=element_line(color=INK_SOFT, size=0.5),
    legend_title=element_text(size=12, color=INK),
    legend_text=element_text(size=10, color=INK_SOFT),
    legend_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
)

# Colour ramp: interpolate the Imprint stops at their positions into a dense gradient
ramp_positions = np.linspace(0, 1, 64)
stop_pos = [p for p, _ in SEQ_MARKS]
stop_rgb = np.array([[int(h[i : i + 2], 16) for i in (1, 3, 5)] for _, h in SEQ_MARKS])
ramp = [
    "#" + "".join(f"{round(np.interp(t, stop_pos, stop_rgb[:, c])):02X}" for c in range(stop_rgb.shape[1]))
    for t in ramp_positions
]

# Axes reach 10 % beyond the data so every contour closes; humidity stops at 100 %
x_pad = 0.1 * (df[TEMPERATURE].max() - df[TEMPERATURE].min())
y_pad = 0.1 * (df[HUMIDITY].max() - df[HUMIDITY].min())
x_limits = [df[TEMPERATURE].min() - x_pad, df[TEMPERATURE].max() + x_pad]
y_limits = [df[HUMIDITY].min() - y_pad, min(df[HUMIDITY].max() + y_pad, 100)]

plot = (
    ggplot(df, aes(x=TEMPERATURE, y=HUMIDITY))
    + geom_point(color=MUTED, alpha=0.35, size=1.3)
    + geom_density2d(
        aes(color="..level.."),
        size=0.8,
        bins=10,
        tooltips=layer_tooltips().format("@..level..", ".5f").line("Contour density|@..level.."),
    )
    + scale_color_gradientn(colors=ramp, name="Density")
    + scale_x_continuous(limits=x_limits)
    + scale_y_continuous(limits=y_limits)
    + labs(title="contour-density · python · letsplot · anyplot.ai")
    + theme_minimal()
    + anyplot_theme
    + ggsize(800, 450)
)

# Save as PNG (scale 4x for 3200 × 1800 px) and HTML
ggsave(plot, f"plot-{THEME}.png", scale=4, path=".")
ggsave(plot, f"plot-{THEME}.html", path=".")
