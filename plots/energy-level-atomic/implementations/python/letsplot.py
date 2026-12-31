""" anyplot.ai
energy-level-atomic: Atomic Energy Level Diagram
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 90/100 | Updated: 2026-12-31
"""

import os

import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    arrow,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_rect,
    geom_segment,
    geom_text,
    ggplot,
    ggsize,
    labs,
    layer_tooltips,
    scale_color_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme tokens — Imprint palette, theme-adaptive chrome
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"

# Imprint categorical palette — canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
HC_EV_NM = 1239.84  # photon energy (eV) times wavelength (nm)
VISIBLE_NM = (380, 750)  # visible window; the series that falls in it is drawn thicker
SERIES_NAMES = ["Lyman (UV)", "Balmer (Visible)", "Paschen (IR)"]  # by lower level, ground state first
POWER = 0.33  # nonlinear energy axis: spreads the levels converging on the ionization limit

# Columns: set these to your table's column names
LEVEL = "Level"  # role: level
ENERGY = "Energy (eV)"  # role: energy
TRANSITION_TO = "Transition to"  # role: transition_to
WAVELENGTH = "Wavelength (nm)"  # role: wavelength

# Data: replace this block with your own table, for example df = pd.read_csv("levels.csv")
# Hydrogen atom: E_n = -13.6 / n² eV for n = 1..6, and the emission lines that end on n = 1, 2 and 3
# (Lyman, Balmer, Paschen), each fed by the three levels just above its end level
energy_ev = {n: -13.6 / n**2 for n in range(1, 7)}
lines_to = {2: [1], 3: [1, 2], 4: [1, 2, 3], 5: [2, 3], 6: [3]}  # upper level -> the levels its lines end on
df = pd.DataFrame(
    [
        {
            LEVEL: f"n={n}",
            ENERGY: energy,
            TRANSITION_TO: None if lower is None else f"n={lower}",
            WAVELENGTH: None if lower is None else HC_EV_NM / (energy - energy_ev[lower]),
        }
        for n, energy in energy_ev.items()
        for lower in lines_to.get(n, [None])
    ]
)

# Plot: reads only df and the constants above
# One row per level; a level's energy is the same on each of its rows
levels = df.groupby(LEVEL, sort=False)[ENERGY].first().sort_values().reset_index()
# Bound-state energies (none above 0) sit below an ionization limit at 0 and take the nonlinear axis that spreads
# the levels converging on it; other energies (measured up from the ground state, arbitrary units) take a linear
# axis, and the limit's line, band, label and tick are left out
bound = not (levels[ENERGY] > 0).any()
levels["y"] = -((-levels[ENERGY]) ** POWER) if bound else levels[ENERGY]
levels["energy_label"] = levels[ENERGY].map(lambda e: f"{e:.2f} eV")
ion_y = 0.0
y_top = ion_y if bound else levels["y"].max()
y_span = y_top - levels["y"].min()
# Pointer strip around each level line, a few pixels either side of it
levels["strip_lo"], levels["strip_hi"] = levels["y"] - 0.012 * y_span, levels["y"] + 0.012 * y_span

# Schematic horizontal layout (not data)
x_start, x_end = 0.08, 0.70
x_label_right = x_end + 0.04
levels["x_start"], levels["x_end"] = x_start, x_end
levels["x_label_right"], levels["x_label_left"] = x_label_right, x_start - 0.012

# Transitions: every row that names a target is one arrow from its level to that target, drawn when
# both levels are drawn. A series gathers the arrows that share a lower level, ordered by the upper one
rank_of = {level: rank for rank, level in enumerate(levels[LEVEL])}
arrow_df = df.loc[df[TRANSITION_TO].notna(), [LEVEL, TRANSITION_TO, WAVELENGTH]].copy()
arrow_df["from_rank"] = arrow_df[LEVEL].map(rank_of)
arrow_df["to_rank"] = arrow_df[TRANSITION_TO].map(rank_of)
arrow_df["y_from"] = arrow_df["from_rank"].map(levels["y"])
arrow_df["y_to"] = arrow_df["to_rank"].map(levels["y"])
arrow_df = arrow_df.dropna(subset=["y_from", "y_to"])
arrow_df["lower"] = arrow_df[["from_rank", "to_rank"]].min(axis=1).astype(int)
arrow_df["upper"] = arrow_df[["from_rank", "to_rank"]].max(axis=1)
arrow_df = arrow_df.sort_values(["lower", "upper"]).reset_index(drop=True)
arrow_df["series_idx"] = arrow_df.groupby("lower").ngroup()
arrow_df["k"] = arrow_df.groupby("lower").cumcount()
series_gap = (x_end - x_start - 0.06) / max(arrow_df["series_idx"].nunique(), 1)
# Arrows of a series step 0.045 apart, closer when the longest series would not fit in 3/4 of its column
longest = arrow_df["k"].max() + 1 if len(arrow_df) else 1
arrow_step = min(0.045, 0.75 * series_gap / longest)
arrow_df["x"] = x_start + 0.06 + arrow_df["series_idx"] * series_gap + arrow_df["k"] * arrow_step
# A series without a name in the Constants is named by its direction: emission arrows run to its lower
# level, absorption arrows from it
arrow_df["emission"] = arrow_df["from_rank"] > arrow_df["to_rank"]
emits = arrow_df.groupby("lower")["emission"].agg(["all", "any"])
prefix = {r: "to " if all_ else "to/from " if any_ else "from " for r, all_, any_ in emits.itertuples()}
arrow_df["series"] = arrow_df["lower"].map(
    lambda r: SERIES_NAMES[r] if r < len(SERIES_NAMES) else prefix[r] + levels.loc[r, LEVEL]
)
emission_only, absorption_only = emits["all"].all(), not emits["any"].any()
legend_title = "Emission series" if emission_only else "Absorption series" if absorption_only else "Transition series"
arrow_df["strip_xmin"], arrow_df["strip_xmax"] = arrow_df["x"] - 0.012, arrow_df["x"] + 0.012
arrow_df["strip_lo"] = arrow_df[["y_from", "y_to"]].min(axis=1)
arrow_df["strip_hi"] = arrow_df[["y_from", "y_to"]].max(axis=1)
arrow_df["transition"] = arrow_df[LEVEL] + " → " + arrow_df[TRANSITION_TO]
arrow_df["is_last"] = arrow_df["k"] == arrow_df.groupby("series_idx")["k"].transform("max")
series_order = list(arrow_df.drop_duplicates("series_idx")["series"])
arrow_df["wavelength_label"] = arrow_df[WAVELENGTH].map(lambda w: f"{w:.1f} nm", na_action="ignore")
in_visible = arrow_df[WAVELENGTH].between(*VISIBLE_NM)
arrow_df["size"] = (
    arrow_df["series_idx"].map(in_visible.groupby(arrow_df["series_idx"]).any()).map({True: 2.2, False: 1.4})
)

# Wavelength annotation beside the last (rightmost) transition of each series,
# halfway between its lower level and the level just above it, clear of the other arrows; a transition
# without a wavelength gets no label
alpha_arrows = arrow_df[arrow_df["is_last"] & arrow_df[WAVELENGTH].notna()].copy()
alpha_arrows["y_mid"] = (alpha_arrows["lower"].map(levels["y"]) + (alpha_arrows["lower"] + 1).map(levels["y"])) / 2
alpha_arrows["x_label"] = alpha_arrows["x"] + 0.015

# Ionization limit line, label and continuum band above it, each a one-row frame kept only for bound states
ion_df = pd.DataFrame({"x": [x_start], "xend": [x_end], "y": [ion_y], "yend": [ion_y]})
ion_label_df = pd.DataFrame({"x": [x_label_right], "y": [ion_y], "label": ["0 eV (ionization)"]})
ion_band_df = pd.DataFrame({"xmin": [x_start], "xmax": [x_end], "ymin": [ion_y], "ymax": [ion_y + 0.1 * y_span]})
ion_rows = 1 if bound else 0
ion_df, ion_label_df, ion_band_df = (frame.head(ion_rows) for frame in (ion_df, ion_label_df, ion_band_df))

# Y-axis ticks at actual energy values (transformed positions, eV labels)
ticks = pd.DataFrame(
    {"y": [*levels["y"], *ion_df["y"]], "label": [f"{e:.3g}" for e in levels[ENERGY]] + ["0"] * ion_rows}
)
ticks = ticks.dropna().drop_duplicates("y")
y_limits = [ticks["y"].min() - 0.05 * y_span, y_top + (0.12 if bound else 0.05) * y_span]  # bound: band 0.1 + margin

# Theme — fully adaptive chrome
anyplot_theme = theme(
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, size=0),
    axis_text_x=element_blank(),
    axis_ticks_x=element_blank(),
    axis_title_x=element_blank(),
    axis_line_x=element_blank(),
    axis_text_y=element_text(size=10, color=INK_SOFT),
    axis_title_y=element_text(size=12, color=INK),
    axis_line_y=element_line(color=INK_SOFT, size=0.8),
    axis_ticks_y=element_line(color=INK_SOFT),
    plot_title=element_text(size=16, hjust=0.5, color=INK),
    plot_subtitle=element_text(size=12, hjust=0.5, color=INK_SOFT),
    panel_grid_major_x=element_blank(),
    panel_grid_minor_x=element_blank(),
    panel_grid_major_y=element_blank(),
    panel_border=element_blank(),
    panel_grid_minor_y=element_blank(),
    legend_position=[0.98, 0.42],
    legend_justification=[1, 0.5],
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT, size=0.4),
    legend_key=element_rect(fill=ELEVATED_BG, size=0),
    legend_title=element_text(size=11, color=INK),
    legend_text=element_text(size=10, color=INK_SOFT),
)

plot = (
    ggplot()
    # Ionization continuum — subtle band above 0 eV
    + geom_rect(
        data=ion_band_df,
        mapping=aes(xmin="xmin", xmax="xmax", ymin="ymin", ymax="ymax"),
        fill=INK_SOFT,
        alpha=0.10,
        color=PAGE_BG,
        tooltips="none",
    )
    # Invisible strip over each level line: the pointer target of the interactive page
    + geom_rect(
        data=levels,
        mapping=aes(xmin="x_start", xmax="x_end", ymin="strip_lo", ymax="strip_hi"),
        fill=PAGE_BG,
        alpha=0,
        color="transparent",
        tooltips=layer_tooltips().line(f"@{LEVEL}").line("Energy: @energy_label"),
    )
    # Energy level horizontal lines
    + geom_segment(
        data=levels, mapping=aes(x="x_start", xend="x_end", y="y", yend="y"), size=2.0, color=INK, tooltips="none"
    )
    # Quantum state labels (left of each level line)
    + geom_text(
        data=levels,
        mapping=aes(x="x_label_left", y="y", label=LEVEL),
        hjust=1,
        size=4.2,
        color=INK,
        fontface="bold",
        tooltips="none",
    )
    # Ionization limit dashed line and label
    + geom_segment(
        data=ion_df,
        mapping=aes(x="x", xend="xend", y="y", yend="yend"),
        size=1.2,
        color=INK_SOFT,
        linetype="dashed",
        tooltips="none",
    )
    + geom_text(
        data=ion_label_df, mapping=aes(x="x", y="y", label="label"), hjust=0, size=4, color=INK_MUTED, tooltips="none"
    )
)

# Transition arrows (native open arrowheads), one layer per line width
for width in sorted(arrow_df["size"].unique()):
    plot = plot + geom_segment(
        data=arrow_df[arrow_df["size"] == width],
        mapping=aes(x="x", xend="x", y="y_from", yend="y_to", color="series"),
        size=width,
        arrow=arrow(angle=28, length=9, type="open"),
        tooltips="none",
    )

plot = (
    plot
    # Invisible strip over each arrow: the pointer target of the interactive page
    + geom_rect(
        data=arrow_df,
        mapping=aes(xmin="strip_xmin", xmax="strip_xmax", ymin="strip_lo", ymax="strip_hi"),
        fill=PAGE_BG,
        alpha=0,
        color="transparent",
        tooltips=layer_tooltips().line("@series").line("@transition").line("λ = @wavelength_label"),
    )
    # Wavelength labels on the last transition of each series
    + geom_text(
        data=alpha_arrows,
        mapping=aes(x="x_label", y="y_mid", label="wavelength_label"),
        hjust=0,
        size=3.8,
        color=INK_MUTED,
        fontface="italic",
        tooltips="none",
    )
    + scale_color_manual(
        values=[IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)] for i in range(len(series_order))],
        limits=series_order,
        name=legend_title,
    )
    + scale_x_continuous(limits=[-0.05, 1.05], expand=[0, 0])
    + scale_y_continuous(breaks=list(ticks["y"]), labels=list(ticks["label"]), limits=y_limits)
    + labs(
        x="",
        y=ENERGY,
        title="energy-level-atomic · python · letsplot · anyplot.ai",
        subtitle="Hydrogen Atom: Lyman, Balmer & Paschen Series",
    )
    + ggsize(800, 450)
    + anyplot_theme
)

# Save — PNG at 3200×1800 (scale=4 × ggsize 800×450) + HTML
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
