""" anyplot.ai
spectrum-basic: Frequency Spectrum Plot
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 85/100 | Updated: 2026-12-26
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    annotation_logticks,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_line,
    ggplot,
    labs,
    scale_x_log10,
    theme,
    theme_minimal,
)


# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
BRAND = "#009E73"  # Imprint palette position 1, the single spectrum

# Columns: set these to your table's column names
FREQUENCY = "Frequency (Hz)"  # role: frequency
AMPLITUDE = "Acceleration (dB re 1 (m/s²)²/Hz)"  # role: amplitude

# Data: replace this block with your own table, for example df = pd.read_csv("spectrum.csv")
# Averaged ground-motion spectrum at an invented seismic station near a city: a floor, two
# microseism humps and broad city noise above 1 Hz
rng = np.random.default_rng(42)
frequencies = np.geomspace(0.01, 50, 512)
log_f = np.log10(frequencies)
components_db = [
    np.full_like(log_f, -175.0),
    -145.0 - 12 * ((log_f - np.log10(0.07)) / 0.09) ** 2,
    -125.0 - 12 * ((log_f - np.log10(0.2)) / 0.13) ** 2,
    -119.5 - 12 * ((log_f - np.log10(8.0)) / 0.8) ** 2,
]
power = sum(10 ** (c / 10) for c in components_db)
amplitudes = 10 * np.log10(power) + rng.normal(0, 0.9, frequencies.size)
df = pd.DataFrame({FREQUENCY: frequencies, AMPLITUDE: amplitudes})

# Plot: reads only df and the constants above
plot = (
    ggplot(df, aes(x=FREQUENCY, y=AMPLITUDE))
    + geom_line(color=BRAND, size=0.6)
    + scale_x_log10(breaks=[0.01, 0.1, 1, 10], labels=["0.01", "0.1", "1", "10"])
    + annotation_logticks(sides="b", color=INK_SOFT, size=0.4, alpha=0.8)
    + labs(title="Ground Motion at a Seismic Station · spectrum-basic · python · plotnine · anyplot.ai")
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_grid_major=element_line(color=INK, size=0.3, alpha=0.15),
        panel_grid_minor=element_blank(),
        plot_title=element_text(size=11, weight="bold", color=INK),
        plot_title_position="plot",
        axis_title=element_text(size=10, color=INK),
        axis_text=element_text(size=8, color=INK_SOFT),
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
