""" anyplot.ai
ternary-basic: Basic Ternary Plot
Library: plotnine 0.15.9 | Python 3.14.10
Quality: 82/100 | Updated: 2026-12-02
"""

import os
import sys


sys.path.pop(0)

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_fixed,
    element_rect,
    element_text,
    geom_point,
    geom_polygon,
    geom_segment,
    geom_text,
    ggplot,
    labs,
    theme,
    theme_void,
)


# Theme tokens (Imprint palette)
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint position 1

# Columns: set these to your table's column names
SAND = "Sand (%)"  # role: component_a
SILT = "Silt (%)"  # role: component_b
CLAY = "Clay (%)"  # role: component_c

# Data: replace this block with your own table, for example df = pd.read_csv("soil.csv")
# Soil composition samples (sand, silt, clay); Dirichlet mixtures give sand-, silt- and clay-heavy soils
np.random.seed(42)
n_points = 50
raw1 = np.random.dirichlet(alpha=[5, 1, 1], size=n_points // 3) * 100  # Sand-heavy
raw2 = np.random.dirichlet(alpha=[1, 5, 1], size=n_points // 3) * 100  # Silt-heavy
raw3 = np.random.dirichlet(alpha=[1, 1, 5], size=n_points - 2 * (n_points // 3)) * 100  # Clay-heavy
raw = np.vstack([raw1, raw2, raw3])
np.random.shuffle(raw)
df = pd.DataFrame({SAND: raw[:, 0], SILT: raw[:, 1], CLAY: raw[:, 2]})

# Plot: reads only df and the constants above
H = np.sqrt(3) / 2  # height of the unit equilateral triangle


def to_xy(sand, silt, clay):
    """Ternary shares to Cartesian: sand bottom-left, silt bottom-right, clay top."""
    total = sand + silt + clay
    return (silt + 0.5 * clay) / total, H * clay / total


df["x"], df["y"] = to_xy(df[SAND], df[SILT], df[CLAY])
vertices = pd.DataFrame({"x": [0, 1, 0.5], "y": [0, 0, H]})

# Grid lines every 20 %, each set parallel to the side opposite its component's vertex
steps = np.array([0.2, 0.4, 0.6, 0.8])
zero = np.zeros_like(steps)
grid_sets = [
    (to_xy(steps, 1 - steps, zero), to_xy(steps, zero, 1 - steps)),  # constant sand
    (to_xy(1 - steps, steps, zero), to_xy(zero, steps, 1 - steps)),  # constant silt
    (to_xy(1 - steps, zero, steps), to_xy(zero, 1 - steps, steps)),  # constant clay
]
grid_df = pd.concat(
    [pd.DataFrame({"x": a[0], "y": a[1], "xend": b[0], "yend": b[1]}) for a, b in grid_sets], ignore_index=True
)

# Edge tick labels: sand on the left edge (rises toward the bottom-left vertex), silt on the
# bottom edge (rises toward the right), clay on the right edge (rises toward the top)
ticks = np.array([0, 0.2, 0.4, 0.6, 0.8, 1.0])
zero_t = np.zeros_like(ticks)
sand_x, sand_y = to_xy(ticks, zero_t, 1 - ticks)
silt_x, silt_y = to_xy(1 - ticks, ticks, zero_t)
clay_x, clay_y = to_xy(zero_t, 1 - ticks, ticks)
offset = 0.05
tick_df = pd.DataFrame(
    {
        "x": np.concatenate([sand_x - offset * H, silt_x, clay_x + offset * H]),
        "y": np.concatenate([sand_y + offset * 0.5, silt_y - offset, clay_y + offset * 0.5]),
        "label": [f"{int(t * 100)}" for t in np.tile(ticks, 3)],
    }
)

# Vertex labels name the component that is 100 % there
vertex_labels = pd.DataFrame({"x": [0.04, 0.96, 0.5], "y": [-0.12, -0.12, H + 0.05], "label": [SAND, SILT, CLAY]})

plot = (
    ggplot()
    + geom_polygon(data=vertices, mapping=aes(x="x", y="y"), fill=PAGE_BG, color=INK_SOFT, size=1.0)
    + geom_segment(data=grid_df, mapping=aes(x="x", y="y", xend="xend", yend="yend"), color=INK, size=0.4, alpha=0.15)
    + geom_point(data=df, mapping=aes(x="x", y="y"), color=BRAND, size=4, alpha=0.8)
    + geom_text(data=tick_df, mapping=aes(x="x", y="y", label="label"), size=8, color=INK_SOFT)
    + geom_text(data=vertex_labels, mapping=aes(x="x", y="y", label="label"), size=10, fontweight="bold", color=INK)
    + labs(title="ternary-basic · python · plotnine · anyplot.ai")
    + coord_fixed(ratio=1)
    + theme_void()
    + theme(
        figure_size=(6, 6),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(size=13, ha="center", color=INK, weight="medium"),
        plot_margin=0.03,
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=6, height=6, units="in", verbose=False)
