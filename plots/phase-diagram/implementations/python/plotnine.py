"""anyplot.ai
phase-diagram: Phase Diagram (State Space Plot)
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-11-21
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    element_line,
    element_rect,
    element_text,
    geom_hline,
    geom_path,
    geom_point,
    geom_vline,
    ggplot,
    guide_colorbar,
    guide_legend,
    guides,
    labs,
    scale_color_gradientn,
    scale_shape_manual,
    theme,
    theme_minimal,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: position 1 for the start marker, sequential marks ramp for time
BRAND = "#009E73"
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants
MARKER = "Marker"  # legend title column, not a data column
START, EQUILIBRIUM = "Start", "Equilibrium"

# Columns
X = "Position x"  # role: x
DX_DT = "Velocity dx/dt"  # role: dx_dt
TIME = "Time (s)"  # role: t

# Data: damped harmonic oscillator, spiral converging to the equilibrium
omega = 2 * np.pi  # natural frequency
gamma = 0.5  # damping coefficient
amplitude = 2.0  # initial displacement
t = np.linspace(0, 8, 800)
decay = amplitude * np.exp(-gamma * t)
df = pd.DataFrame(
    {X: decay * np.cos(omega * t), DX_DT: decay * (-gamma * np.cos(omega * t) - omega * np.sin(omega * t)), TIME: t}
)

# Plot
# Markers: the start point and the equilibrium at the origin
start = df.iloc[[0]].copy()
start[MARKER] = START
equilibrium = pd.DataFrame({X: [0.0], DX_DT: [0.0], MARKER: [EQUILIBRIUM]})

# Theme-adaptive chrome
anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_grid_major=element_line(color=INK, size=0.3, alpha=0.10),
    panel_grid_minor=element_line(color=INK, size=0.2, alpha=0.05),
    axis_title=element_text(color=INK, size=10),
    axis_text=element_text(color=INK_SOFT, size=8),
    axis_line=element_line(color=INK_SOFT, size=0.5),
    plot_title=element_text(color=INK, size=12),
    legend_background=element_rect(fill=ELEVATED_BG, color="none"),
    legend_key=element_rect(fill=ELEVATED_BG, color="none"),
    legend_position="right",
    legend_box_spacing=0.02,
    legend_text=element_text(color=INK_SOFT, size=8),
    legend_title=element_text(color=INK, size=8),
    figure_size=(8, 4.5),
)

plot = (
    ggplot(df, aes(x=X, y=DX_DT, color=TIME))
    + geom_hline(yintercept=0, linetype="dashed", color=INK_MUTED, alpha=0.5, size=0.5)
    + geom_vline(xintercept=0, linetype="dashed", color=INK_MUTED, alpha=0.5, size=0.5)
    + geom_path(size=1.0, alpha=0.9)
    + geom_point(aes(x=X, y=DX_DT, shape=MARKER), data=start, size=4, color=BRAND, inherit_aes=False)
    + geom_point(aes(x=X, y=DX_DT, shape=MARKER), data=equilibrium, size=4, stroke=1.2, color=INK, inherit_aes=False)
    + scale_color_gradientn(
        colors=[c for _, c in SEQ_MARKS],
        values=[p for p, _ in SEQ_MARKS],
        breaks=np.linspace(df[TIME].min(), df[TIME].max(), 5),
        limits=(df[TIME].min(), df[TIME].max()),
    )
    + scale_shape_manual(values={START: "o", EQUILIBRIUM: "+"}, name="")
    + guides(
        shape=guide_legend(title=" ", order=1, override_aes={"color": [BRAND, INK]}), color=guide_colorbar(order=2)
    )
    + labs(title="phase-diagram · python · plotnine · anyplot.ai")
    + theme_minimal()
    + anyplot_theme
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
