""" anyplot.ai
line-tanabe-sugano: Tanabe-Sugano Diagram for Crystal Field Theory
Library: letsplot 4.11.0 | Python 3.14.10
Quality: 86/100 | Updated: 2026-12-05
"""

import os

import numpy as np
import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_line,
    geom_segment,
    geom_text,
    ggplot,
    ggsave,
    ggsize,
    labs,
    scale_color_manual,
    scale_linetype_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_classic,
)


LetsPlot.setup_html()

# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
GRID = "#D8D7D0" if THEME == "light" else "#3A3A36"  # 15% ink blended into the page background
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
ALLOWED, FORBIDDEN = "Spin-allowed (ΔS = 0)", "Spin-forbidden (ΔS ≠ 0)"
CLASS_COLORS = {ALLOWED: IMPRINT_PALETTE[0], FORBIDDEN: IMPRINT_PALETTE[1]}
ENERGY_MAX = 100.0  # top of the frame: the runaway 1A1g(S) term is clipped here instead of dropped
LABEL_GAP = 4.2  # minimum vertical spacing between two term labels in the gutter

# Columns
DELTA = "Δo/B"  # role: delta_over_b
ENERGY = "E/B"  # role: energy_over_b
TERM = "Term"  # role: term
SPIN = "Spin class"  # role: spin_allowed

# Data: Tanabe-Sugano energy matrices for an octahedral d8 ion (Ni2+), in units of the
# Racah parameter B with C = 4.5 B and the Racah A dropped. Each octahedral symmetry label
# gets one matrix over the free-ion terms that produce it; d8 reuses the d2 matrices with
# the sign of Dq reversed, the electron-hole relation between the two configurations.
c_over_b = 4.5
delta_over_b = np.linspace(0.0, 40.0, 301)
dq = -delta_over_b / 10.0
ones = np.ones_like(dq)

free_3f = -8.0 * ones  # ground term of the free d8 ion
free_3p = 7.0 * ones
free_1d = (-3.0 + 2 * c_over_b) * ones
free_1g = (4.0 + 2 * c_over_b) * ones
free_1s = (14.0 + 7 * c_over_b) * ones
root3 = np.sqrt(3.0)
root6 = np.sqrt(6.0)

blocks = [
    (["3A2g"], [[free_3f + 12 * dq]]),
    (["3T2g"], [[free_3f + 2 * dq]]),
    (["3T1g(F)", "3T1g(P)"], [[free_3f - 6 * dq, 4 * dq], [4 * dq, free_3p]]),
    (["1T1g(G)"], [[free_1g + 2 * dq]]),
    (["1A1g(G)", "1A1g(S)"], [[free_1g + 4 * dq, 4 * root6 * dq], [4 * root6 * dq, free_1s]]),
    (["1Eg(D)", "1Eg(G)"], [[free_1d + 24 / 7 * dq, 40 * root3 / 7 * dq], [40 * root3 / 7 * dq, free_1g + 4 / 7 * dq]]),
    (
        ["1T2g(D)", "1T2g(G)"],
        [[free_1d - 16 / 7 * dq, 20 * root3 / 7 * dq], [20 * root3 / 7 * dq, free_1g - 26 / 7 * dq]],
    ),
]

# Diagonalizing each block in ascending order keeps terms of the same symmetry and
# multiplicity from swapping identity, so their avoided crossings stay near-touches
levels = {}
for terms, block in blocks:
    eigenvalues = np.linalg.eigvalsh(np.moveaxis(np.array(block), -1, 0))
    for position, term in enumerate(terms):
        levels[term] = eigenvalues[:, position]

# Energies are measured from the ground term, which therefore runs flat along E/B = 0
ground = np.min(np.stack(list(levels.values())), axis=0)
df = pd.concat(
    [
        pd.DataFrame(
            {
                DELTA: delta_over_b,
                ENERGY: energy - ground,
                TERM: term,
                SPIN: ALLOWED if term.startswith("3") else FORBIDDEN,
            }
        )
        for term, energy in levels.items()
    ],
    ignore_index=True,
)

# Plot
df = df[df[ENERGY] <= ENERGY_MAX]
delta_max = df[DELTA].max()
spin_allowed = df[df[SPIN] == ALLOWED]
spin_forbidden = df[df[SPIN] == FORBIDDEN]

# Term labels sit in a gutter at the right edge, nudged apart where two curves converge
tips = df.groupby(TERM).tail(1).sort_values(ENERGY).reset_index(drop=True)
reaches_edge = tips[DELTA] == delta_max
label_y = tips.loc[reaches_edge, ENERGY].to_numpy(copy=True)
for position in range(1, len(label_y)):
    label_y[position] = max(label_y[position], label_y[position - 1] + LABEL_GAP)
tips["label_y"] = tips[ENERGY] - 3.0
tips.loc[reaches_edge, "label_y"] = label_y
tips["label_x"] = np.where(reaches_edge, delta_max + 1.2, tips[DELTA] - 6.5)
tips["symbol"] = tips[TERM].str.replace(r"^(\d)([A-Z])(\d?)g", r"\\(^{\1}\2_{\3g}\\)", regex=True)
classes = [ALLOWED, FORBIDDEN]

# Horizontal grid drawn as segments that stop at the last sample, so no rule reaches into
# the label gutter; the vertical grid and the y axis line stay with the theme
y_breaks = np.arange(0, ENERGY_MAX + 1, 20)
grid_y = pd.DataFrame({"y": y_breaks, "x": 0.0, "xend": delta_max})
panel_top = label_y[-1] + 2.0
x_breaks = np.arange(0, delta_max + 1, 10)
x_right = delta_max * 1.2125  # opens the label gutter right of the last sample

plot = (
    ggplot(mapping=aes(DELTA, ENERGY))
    + geom_segment(aes(x="x", y="y", xend="xend", yend="y"), data=grid_y, color=GRID, size=0.5)
    + geom_line(aes(color=SPIN, linetype=SPIN, group=TERM), data=spin_forbidden, size=0.9)
    + geom_line(aes(color=SPIN, linetype=SPIN, group=TERM), data=spin_allowed, size=1.9)
    + geom_segment(
        aes(xend="label_x", yend="label_y", color=SPIN), data=tips[reaches_edge], size=0.4, show_legend=False
    )
    + geom_text(
        aes("label_x", "label_y", label="symbol", color=SPIN),
        data=tips,
        size=5.4,
        hjust=0,
        nudge_x=0.4,
        show_legend=False,
    )
    + scale_color_manual(values=[CLASS_COLORS[c] for c in classes], breaks=classes)
    + scale_linetype_manual(values=["solid", "dashed"], breaks=classes)
    + scale_x_continuous(limits=(0.0, x_right), breaks=x_breaks, expand=[0, 0.5])
    + scale_y_continuous(limits=(0.0, panel_top), breaks=y_breaks, expand=[0, 2.6])
    + labs(
        title="line-tanabe-sugano · python · letsplot · anyplot.ai",
        subtitle=r"\(d^{8}\) ion (\(Ni^{2+}\)) in an octahedral ligand field · \(C/B\) = 4.5",
        x=r"Reduced ligand-field strength \(\Delta_{o}/B\)",
        y=r"Reduced term energy \(E/B\)",
    )
    + ggsize(600, 600)
    + theme_classic()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_grid_major_x=element_line(color=GRID, size=0.5),
        panel_grid_major_y=element_blank(),
        panel_grid_minor=element_blank(),
        axis_line_x=element_blank(),
        axis_line_y=element_line(color=INK_SOFT, size=1.0),
        axis_ticks=element_blank(),
        axis_title=element_text(size=12, color=INK),
        axis_text=element_text(size=10, color=INK_SOFT),
        plot_title=element_text(size=16, color=INK),
        plot_subtitle=element_text(size=12, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color=GRID),
        legend_key=element_rect(fill=ELEVATED_BG, color=ELEVATED_BG),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_title=element_blank(),
        legend_position="bottom",
        legend_box_spacing=14,
    )
)

# Save
ggsave(plot, f"plot-{THEME}.png", scale=4, path=".")
ggsave(plot, f"plot-{THEME}.html", path=".")
