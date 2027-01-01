"""anyplot.ai
line-parametric: Parametric Curve Plot
Library: plotnine 0.15.9 | Python 3.14.11
Quality: pending | Updated: 2027-01-01
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    facet_wrap,
    geom_blank,
    geom_path,
    geom_point,
    ggplot,
    guide_colorbar,
    guide_legend,
    guides,
    labs,
    scale_color_gradientn,
    scale_fill_manual,
    scale_shape_manual,
    theme,
    theme_void,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette (marks ramp for colored lines on the page), single-polarity along t
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
START_LABEL = "Start (t = 0)"
END_LABEL = "End (t = tmax)"
MARKER_FILLS = [IMPRINT_PALETTE[0], IMPRINT_PALETTE[4]]  # green = start, matte red = end

# Columns: set these to your table's column names
CURVE = "Curve"  # role: extra
T = "Parameter t"  # role: t
X = "Horizontal position x(t)"  # role: x
Y = "Vertical position y(t)"  # role: y

# Data: replace this block with your own table, for example df = pd.read_csv("curves.csv")
n_points = 1000
t_liss = np.linspace(0, 2 * np.pi, n_points)
t_spiral = np.linspace(0, 4 * np.pi, n_points)
df = pd.DataFrame(
    {
        CURVE: ["Lissajous · x = sin(3t), y = sin(2t)"] * n_points + ["Spiral · x = t·cos(t), y = t·sin(t)"] * n_points,
        T: np.concatenate([t_liss, t_spiral]),
        X: np.concatenate([np.sin(3 * t_liss), t_spiral * np.cos(t_spiral)]),
        Y: np.concatenate([np.sin(2 * t_liss), t_spiral * np.sin(t_spiral)]),
    }
)

# Plot: reads only df and the constants above
curves = df[CURVE].unique().tolist()
# Normalize t to [0, 1] per curve so every panel uses the full color gradient
t_by_curve = df.groupby(CURVE, sort=False)[T]
df["t_norm"] = (df[T] - t_by_curve.transform("min")) / (t_by_curve.transform("max") - t_by_curve.transform("min"))

# Start and end markers sit on each curve's true first and last point
first = df.loc[t_by_curve.idxmin()].assign(endpoint=START_LABEL)
last = df.loc[t_by_curve.idxmax()].assign(endpoint=END_LABEL)
markers = pd.concat([first, last], ignore_index=True)

# Free facet scales ignore coord_equal, so each panel is a square (aspect_ratio=1) whose x and y limits span the
# same length around the curve's own centre: one data unit is then equally long on both axes in every panel
extent = df.groupby(CURVE, sort=False).agg(x_lo=(X, "min"), x_hi=(X, "max"), y_lo=(Y, "min"), y_hi=(Y, "max"))
half = np.maximum(extent.x_hi - extent.x_lo, extent.y_hi - extent.y_lo) * 1.1 / 2
cx, cy = (extent.x_lo + extent.x_hi) / 2, (extent.y_lo + extent.y_hi) / 2
limits = pd.concat(
    [
        pd.DataFrame({CURVE: extent.index, X: (cx - half).to_numpy(), Y: (cy - half).to_numpy()}),
        pd.DataFrame({CURVE: extent.index, X: (cx + half).to_numpy(), Y: (cy + half).to_numpy()}),
    ],
    ignore_index=True,
)

plot = (
    ggplot(df, aes(x=X, y=Y, color="t_norm"))
    + geom_blank(data=limits, inherit_aes=False, mapping=aes(x=X, y=Y))
    + geom_path(aes(group=CURVE), size=1.0, alpha=0.94)
    + geom_point(
        aes(shape="endpoint", fill="endpoint"), data=markers, color=INK, size=3.5, stroke=0.8, show_legend=True
    )
    + scale_shape_manual(name="Direction", values={START_LABEL: "o", END_LABEL: "D"})
    + scale_fill_manual(name="Direction", values={START_LABEL: MARKER_FILLS[0], END_LABEL: MARKER_FILLS[1]})
    + facet_wrap(CURVE, scales="free")
    + scale_color_gradientn(
        name=T,
        colors=[c for _, c in SEQ_MARKS],
        values=[p for p, _ in SEQ_MARKS],
        breaks=[0.0, 0.25, 0.5, 0.75, 1.0],
        labels=["0", "¼", "½", "¾", "tmax"],
        guide=guide_colorbar(nbin=200),
    )
    + labs(title="line-parametric · python · plotnine · anyplot.ai", x=X, y=Y)
    + guides(shape=guide_legend(order=2), fill=guide_legend(order=2))
    + theme_void()
    + theme(
        figure_size=(8, 4.5),
        plot_title=element_text(size=12, weight="bold", color=INK, margin={"b": 8}),
        axis_title_x=element_text(size=10, color=INK, margin={"t": 6}),
        axis_title_y=element_text(size=10, color=INK, angle=90, margin={"r": 6}),
        aspect_ratio=1,
        axis_text=element_text(size=8, color=INK_SOFT),
        axis_ticks=element_blank(),
        legend_title=element_text(size=8, weight="bold", color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        legend_key=element_rect(fill=ELEVATED_BG, color=ELEVATED_BG),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT, size=0.3),
        legend_box_margin=4,
        strip_text=element_text(size=9, weight="bold", color=INK, margin={"b": 6}),
        strip_background=element_rect(fill=ELEVATED_BG, color="none"),
        panel_spacing_x=0.02,
        panel_grid_major=element_line(color=INK, size=0.2, alpha=0.15),
        panel_grid_minor=element_blank(),
        panel_background=element_rect(fill=PAGE_BG, color="none"),
        plot_background=element_rect(fill=PAGE_BG, color="none"),
        plot_margin=0.0,
        plot_margin_left=0.012,
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
