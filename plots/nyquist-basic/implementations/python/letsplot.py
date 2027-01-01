""" anyplot.ai
nyquist-basic: Nyquist Plot for Control Systems
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 87/100 | Updated: 2027-01-01
"""
# ruff: noqa: F405

import os

import numpy as np
import pandas as pd
from lets_plot import *  # noqa: F403
from scipy import signal


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

COLOR_MAIN = IMPRINT_PALETTE[0]  # brand green: main Nyquist curve
COLOR_MIRROR = IMPRINT_PALETTE[2]  # blue: negative-frequency mirror and phase margin
COLOR_CRITICAL = IMPRINT_PALETTE[4]  # matte red: critical point (semantic: danger)
PM_LABEL_TEXT = COLOR_MIRROR if THEME == "light" else INK_SOFT  # blue on the dark label box is too faint

# Constants
CRITICAL_POINT = (-1.0, 0.0)  # the Nyquist stability criterion looks at (-1, 0)

# Columns: set these to your table's column names
REAL = "Real"  # role: real
IMAGINARY = "Imaginary"  # role: imaginary
FREQUENCY = "Frequency (rad/s)"  # role: frequency

# Data: replace this block with your own table, for example df = pd.read_csv("response.csv")
# Third-order system G(s) = 2 / ((s+1)(0.5s+1)(0.2s+1)), 500 log-spaced frequencies
omega = np.logspace(-2, 2, 500)
_, response = signal.freqresp(signal.TransferFunction([2.0], np.polymul(np.polymul([1, 1], [0.5, 1]), [0.2, 1])), omega)
df = pd.DataFrame({REAL: response.real, IMAGINARY: response.imag, FREQUENCY: omega})

# Plot: reads only df and the constants above
df = df.dropna().reset_index(drop=True)
n = len(df)
re = df[REAL].to_numpy()
im = df[IMAGINARY].to_numpy()
freq = df[FREQUENCY].to_numpy()
span = max(np.ptp(re), np.ptp(im))  # label offsets scale with the size of the curve
crit_x, crit_y = CRITICAL_POINT

# Negative-frequency mirror and unit circle
df_mirror = pd.DataFrame({REAL: re, IMAGINARY: -im, FREQUENCY: -freq})
theta = np.linspace(0, 2 * np.pi, 200)
df_circle = pd.DataFrame({REAL: np.cos(theta), IMAGINARY: np.sin(theta)})
df_critical = pd.DataFrame({REAL: [crit_x], IMAGINARY: [crit_y]})
df_origin = pd.DataFrame({REAL: [0.0], IMAGINARY: [0.0]})
df_critical_label = pd.DataFrame({REAL: [crit_x + 0.1 * span], IMAGINARY: [crit_y - 0.12 * span]})

# Margins: solved between the two samples around each crossing, not taken from the nearest sample
marker_rows = []  # one row per ringed crossover: position and label
crossings = np.where((im[1:] * im[:-1] < 0) & (re[:-1] < 0))[0]  # phase crossover: curve meets the negative real axis
if len(crossings) > 0:
    k = crossings[0]
    t = -im[k] / (im[k + 1] - im[k])
    x_cross = re[k] + t * (re[k + 1] - re[k])
    w_cross = freq[k] * (freq[k + 1] / freq[k]) ** t
    gain_margin_db = 20 * np.log10(1.0 / abs(x_cross))
    marker_rows.append((x_cross, 0.0, f"ω = {w_cross:.2f} rad/s,\nGM = {gain_margin_db:.1f} dB", -0.16, 0.02))

magnitude = np.hypot(re, im)
gain_crossings = np.where((magnitude[1:] - 1) * (magnitude[:-1] - 1) < 0)[0]  # gain crossover: |G(jw)| = 1
if len(gain_crossings) > 0:
    k = gain_crossings[0]
    t = (1 - magnitude[k]) / (magnitude[k + 1] - magnitude[k])
    x_gain = re[k] + t * (re[k + 1] - re[k])
    y_gain = im[k] + t * (im[k + 1] - im[k])
    w_gain = freq[k] * (freq[k + 1] / freq[k]) ** t
    phase_margin = 180 + np.degrees(np.arctan2(y_gain, x_gain))
    marker_rows.append((x_gain, y_gain, f"ω = {w_gain:.2f} rad/s,\nPM = {phase_margin:.1f}°", -0.16, -0.2))

# Label offsets (dx, dy) in data units place each box beside its marker, right edge at the label position
df_rings = pd.DataFrame(marker_rows, columns=[REAL, IMAGINARY, "label", "dx", "dy"])
df_rings["x_label"] = df_rings[REAL] + df_rings["dx"]
df_rings["y_label"] = df_rings[IMAGINARY] + df_rings["dy"]

# Two plain frequency dots, interpolated on the curve
dot_freq = np.array([0.1, 0.4])
df_dots = pd.DataFrame(
    {
        REAL: np.interp(np.log10(dot_freq), np.log10(freq), re),
        IMAGINARY: np.interp(np.log10(dot_freq), np.log10(freq), im),
        "label": [f"ω = {w:g} rad/s" for w in dot_freq],
    }
)
df_dots["x_label"] = df_dots[REAL] - 0.12
df_dots["y_label"] = df_dots[IMAGINARY] + 0.1

# Direction arrows toward increasing frequency
step = max(n // 100, 1)
arrow_from = (np.array([0.1, 0.3, 0.6]) * (n - 1)).astype(int)
arrow_to = np.minimum(arrow_from + step, n - 1)
df_arrows = pd.DataFrame({"x": re[arrow_from], "y": im[arrow_from], "xend": re[arrow_to], "yend": im[arrow_to]})

plot = (
    ggplot()
    # Unit circle reference
    + geom_path(aes(x=REAL, y=IMAGINARY), data=df_circle, color=INK_MUTED, size=0.5, linetype="dashed", tooltips="none")
    # Mirror curve (negative frequencies), dashed and fainter
    + geom_path(
        aes(x=REAL, y=IMAGINARY),
        data=df_mirror,
        color=COLOR_MIRROR,
        size=0.8,
        alpha=0.38,
        linetype="dashed",
        tooltips="none",
    )
    # Main Nyquist curve with interactive tooltips
    + geom_path(
        aes(x=REAL, y=IMAGINARY),
        data=df,
        color=COLOR_MAIN,
        size=2.0,
        tooltips=layer_tooltips()
        .format("^x", ".3~g")
        .format("^y", ".3~g")
        .format("@{Frequency (rad/s)}", ".3~g")
        .line("Re|^x")
        .line("Im|^y")
        .line(f"ω (rad/s)|@{{{FREQUENCY}}}"),
    )
    + geom_segment(
        aes(x="x", y="y", xend="xend", yend="yend"),
        data=df_arrows,
        color=COLOR_MAIN,
        size=1.4,
        arrow=arrow(length=12, type="closed"),
    )
    # Crossover rings with their labels beside them
    + geom_point(
        aes(x=REAL, y=IMAGINARY), data=df_rings, color=COLOR_MIRROR, size=7, shape=1, stroke=2.0, tooltips="none"
    )
    + geom_label(
        aes(x="x_label", y="y_label", label="label"),
        data=df_rings,
        hjust=1,
        size=3.8,
        color=PM_LABEL_TEXT,
        fill=ELEVATED_BG,
        alpha=0.93,
        label_padding=0.3,
        label_r=0.15,
        label_size=0.4,
        fontface="bold",
        tooltips="none",
    )
    # Two plain frequency dots
    + geom_point(aes(x=REAL, y=IMAGINARY), data=df_dots, color=COLOR_MAIN, size=4, tooltips="none")
    + geom_label(
        aes(x="x_label", y="y_label", label="label"),
        data=df_dots,
        hjust=1,
        size=3.5,
        color=INK_SOFT,
        fill=ELEVATED_BG,
        alpha=0.9,
        label_padding=0.3,
        label_r=0.2,
        label_size=0.2,
        tooltips="none",
    )
    # Critical point, marked and labelled
    + geom_point(aes(x=REAL, y=IMAGINARY), data=df_critical, color=COLOR_CRITICAL, size=10, shape=4, stroke=3.0)
    + geom_text(
        aes(x=REAL, y=IMAGINARY), data=df_critical_label, label="(−1, 0)", size=4, color=COLOR_CRITICAL, fontface="bold"
    )
    # Origin marker
    + geom_point(aes(x=REAL, y=IMAGINARY), data=df_origin, color=INK_MUTED, size=3, shape=3, stroke=1.5)
    + labs(
        x=REAL,
        y=IMAGINARY,
        title="nyquist-basic · python · letsplot · anyplot.ai",
        subtitle="G(s) = 2 / [(s+1)(0.5s+1)(0.2s+1)]  —  Stable: curve does not encircle (−1, 0)",
    )
    + coord_fixed(ratio=1)  # 1:1 so the unit circle stays circular
    + theme_minimal()
    + theme(
        axis_text=element_text(size=10, color=INK_SOFT),
        axis_title=element_text(size=12, color=INK),
        plot_title=element_text(size=16, color=INK),
        plot_subtitle=element_text(size=10, color=INK_SOFT),
        panel_grid_major=element_line(color=INK_SOFT, size=0.12),
        panel_grid_minor=element_blank(),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_border=element_blank(),
        axis_line=element_blank(),
        axis_ticks=element_blank(),
        axis_ticks_length=0,
        plot_margin=[10, 20, 15, 15],
    )
)

# The fixed aspect leaves the canvas edges transparent: a one-panel grid paints the page color
plot = gggrid([plot]) + ggsize(600, 600) + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))

# Save: theme-suffixed PNG (2400 x 2400 at scale=4) and interactive HTML
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
