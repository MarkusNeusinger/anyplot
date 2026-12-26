"""anyplot.ai
spectrum-basic: Frequency Spectrum Plot
Library: letsplot 4.11.0 | Python 3.14.10
Quality: pending | Updated: 2026-11-21
"""

import os
import shutil

import numpy as np
import pandas as pd
from lets_plot import *


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID_COLOR = "rgba(26, 26, 23, 0.08)" if THEME == "light" else "rgba(240, 239, 232, 0.08)"

# Imprint palette: first series is always brand green
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
FREQUENCY = "Frequency (Hz)"  # role: frequency
AMPLITUDE = "Power density (dB)"  # role: amplitude
AMPLITUDE_LABEL = "Velocity power density (dB re 1 (m/s)²/Hz)"  # axis title with the dB reference

# Data: replace this block with your own table, for example df = pd.read_csv("spectrum.csv")
# Invented air speeds behind a 30 mm rod in a 10 m/s wind, averaged over 64 records
rng = np.random.default_rng(42)
freq = np.arange(10, 4001, 1.0)  # one bin per Hz
floor_db = -15 - 17 * np.log10(freq / 10)  # falls 17 dB per decade from -15 dB at 10 Hz
averaging = rng.gamma(shape=64, scale=1 / 64, size=freq.size)  # scatter left after 64 averages
power = 10 ** (floor_db / 10) * averaging
for centre, level_db in [(67, -5), (133, -18)]:  # vortex shedding St·U/d = 0.2 · 10 / 0.03 and its harmonic
    power += 10 ** (level_db / 10) * np.exp(-0.5 * ((freq - centre) / 1.2) ** 2)
df = pd.DataFrame({FREQUENCY: freq, AMPLITUDE: np.round(10 * np.log10(power), 1)})

# Plot: reads only df and the constants above
# Dominant peaks: local maxima standing 10 dB above the running median, at most three
LABEL = "Peak label"
trend = df[AMPLITUDE].rolling(61, center=True).median()
is_peak = (df[AMPLITUDE] == df[AMPLITUDE].rolling(21, center=True, min_periods=1).max()) & (df[AMPLITUDE] - trend > 10)
peaks = df[is_peak].nlargest(3, AMPLITUDE).copy()
peaks[LABEL] = peaks[FREQUENCY].round().astype(int).astype(str) + " Hz"

y_low = np.floor(df[AMPLITUDE].min() / 5) * 5
y_high = np.ceil((df[AMPLITUDE].max() + 8) / 5) * 5
x_low, x_high = df[FREQUENCY].min(), df[FREQUENCY].max()
decades = 10.0 ** np.arange(np.floor(np.log10(x_low)), np.ceil(np.log10(x_high)) + 1)
x_breaks = sorted({b for d in decades for b in (d, 2 * d, 5 * d) if x_low <= b <= x_high})
fill_df = df.assign(**{"Fill bottom": y_low})

hover = layer_tooltips().line(f"@|@{{{FREQUENCY}}}").line(f"@|@{{{AMPLITUDE}}}")

plot = (
    ggplot(df, aes(x=FREQUENCY, y=AMPLITUDE))
    + geom_ribbon(
        aes(ymin="Fill bottom", ymax=AMPLITUDE),
        data=fill_df,
        fill=IMPRINT_PALETTE[0],
        alpha=0.2,
        size=0,
        tooltips="none",
    )
    + geom_line(color=IMPRINT_PALETTE[0], size=1.0, tooltips=hover, sampling="none")
    + geom_text(
        aes(label=LABEL), data=peaks, color=INK, size=6, nudge_y=3.5, fontface="bold", tooltips="none", sampling="none"
    )
    + scale_x_log10(limits=[x_low, x_high], breaks=x_breaks, labels=[f"{b:g}" for b in x_breaks], expand=[0, 0])
    + scale_y_continuous(limits=[y_low, y_high], expand=[0, 0])
    + labs(title="Air Behind a Round Rod · spectrum-basic · python · letsplot · anyplot.ai", y=AMPLITUDE_LABEL)
    + theme_minimal()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, size=0),
        panel_grid_major=element_line(color=GRID_COLOR, size=0.3),
        panel_grid_minor=element_blank(),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        plot_title=element_text(size=16, color=INK, face="bold"),
        axis_line=element_line(color=INK_SOFT, size=0.3),
        axis_tooltip=element_blank(),
    )
    + ggsize(800, 450)  # scaled 4x to 3200 x 1800
)

# Save as PNG and HTML (ggsave writes into a lets-plot-images/ subdirectory)
ggsave(plot, f"plot-{THEME}.png", scale=4)
ggsave(plot, f"plot-{THEME}.html")

for ext in ("png", "html"):
    src = f"lets-plot-images/plot-{THEME}.{ext}"
    if os.path.exists(src):
        shutil.move(src, f"plot-{THEME}.{ext}")

try:
    os.rmdir("lets-plot-images")
except OSError:
    pass
