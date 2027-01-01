"""anyplot.ai
scatter-complex-plane: Complex Plane Visualization (Argand Diagram)
Library: letsplot 4.11.0 | Python 3.14.11
Quality: pending | Updated: 2027-01-01
"""

import os

import numpy as np
import pandas as pd
from lets_plot import *  # noqa: F403
from lets_plot.export import ggsave as export_ggsave


LetsPlot.setup_html()  # noqa: F405

THEME = os.getenv("ANYPLOT_THEME", "light")

# Imprint palette — theme-independent, canonical order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Theme-adaptive chrome tokens
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
RULE = "rgba(26,26,23,0.15)" if THEME == "light" else "rgba(240,239,232,0.15)"

# Unit circle subtle tint using Imprint brand green
CIRCLE_ALPHA = 0.08 if THEME == "light" else 0.12

# Columns: set these to your table's column names
REAL = "Real Part"  # role: real
IMAG = "Imaginary Part"  # role: imaginary
LABEL = "Label"  # role: label
CATEGORY = "Category"  # role: extra

# Data: replace this block with your own table, for example df = pd.read_csv("complex_numbers.csv")
roots_angles = 2 * np.pi * np.arange(5) / 5
roots_real = np.cos(roots_angles)
roots_imag = np.sin(roots_angles)
arbitrary_real = np.array([1.8, -2.0, 0.5, -0.4, 2.3, -1.6])
arbitrary_imag = np.array([1.3, -1.4, 2.1, -1.9, -0.5, 0.7])
df = pd.DataFrame(
    {
        REAL: np.concatenate([roots_real, arbitrary_real, [roots_real[1] + roots_real[2]]]),
        IMAG: np.concatenate([roots_imag, arbitrary_imag, [roots_imag[1] + roots_imag[2]]]),
        LABEL: [f"ω{k}" for k in range(5)] + [f"z{i + 1}" for i in range(6)] + ["ω1+ω2"],
        CATEGORY: ["5th Root of Unity"] * 5 + ["Arbitrary"] * 6 + ["Sum"],
    }
)

# Plot: reads only df and the constants above
all_real = df[REAL].to_numpy()
all_imag = df[IMAG].to_numpy()
all_mag = np.hypot(all_real, all_imag)
all_angle = np.arctan2(all_imag, all_real)

df["rect_form"] = [f"{r:.2f}{'+' if i >= 0 else '−'}{abs(i):.2f}i" for r, i in zip(all_real, all_imag, strict=True)]
df["polar_form"] = [f"r={m:.2f}, θ={a:.0f}°" for m, a in zip(all_mag, np.degrees(all_angle), strict=True)]
df["magnitude"] = all_mag
df["angle_deg"] = np.degrees(all_angle)

# Square plane: equal half-range on both axes, wide enough for the labels beyond the outermost point
half_range = np.nanmax(np.abs(np.concatenate([all_real, all_imag]))) + 0.9
ticks = list(range(-int(half_range), int(half_range) + 1))

# Geometry in data units: one data unit is units_px logical pixels on the ~475 px plane
units_px = 475 / (2 * half_range)
ring_r = 8.0 / units_px  # outer radius of a hollow marker
label_gap = 0.05  # clear space around every label
name_px, form_px = 10.0, 9.0  # logical text heights of the two label lines
line_h = 0.5 * (name_px + form_px) / units_px
label_w = np.maximum(df[LABEL].str.len() * 0.62 * name_px, df["rect_form"].str.len() * 0.56 * form_px) / units_px
label_h = 1.0 * (name_px + form_px) / units_px

# Vectors from origin; each stops at its marker's ring so the arrowhead tip sits on the ring edge
arrows_df = pd.DataFrame(
    {
        "x_start": np.zeros(len(df)),
        "y_start": np.zeros(len(df)),
        "x_end": all_real - ring_r * np.cos(all_angle),
        "y_end": all_imag - ring_r * np.sin(all_angle),
        CATEGORY: df[CATEGORY],
    }
)

# Unit circle path
theta = np.linspace(0, 2 * np.pi, 400)
circle_df = pd.DataFrame({"x": np.cos(theta), "y": np.sin(theta)})


def clearance(xs, ys, cx, cy, half_w, half_h):
    """Smallest distance from the points (xs, ys) to the label box centred on (cx, cy)."""
    return np.hypot(np.maximum(np.abs(xs - cx) - half_w, 0), np.maximum(np.abs(ys - cy) - half_h, 0)).min()


# Obstacles a label must stay clear of: vectors, both axes and the dashed circle (sampled points)
along = np.linspace(0, 1, 120)
vec_x = (along[:, None] * arrows_df["x_end"].to_numpy()).ravel()
vec_y = (along[:, None] * arrows_df["y_end"].to_numpy()).ravel()
axis_s = np.linspace(-half_range, half_range, 900)
line_x = np.concatenate([vec_x, axis_s, np.zeros_like(axis_s), circle_df["x"]])
line_y = np.concatenate([vec_y, np.zeros_like(axis_s), axis_s, circle_df["y"]])

# Each label sits beside its own point, outward from the origin, and turns aside where a mark is in the way
offsets = np.radians(np.arange(-180, 181, 10))
label_x = np.zeros(len(df))
label_y = np.zeros(len(df))
placed = []
label_w = label_w.to_numpy()
# Most crowded points first: the ones with a close neighbour have the fewest free spots
pair_dist = np.hypot(all_real[:, None] - all_real, all_imag[:, None] - all_imag) + np.eye(len(df)) * 1e9
for i in np.argsort(pair_dist.min(axis=1)):
    half_w, half_h = label_w[i] / 2, label_h / 2
    others = np.delete(np.arange(len(df)), i)
    best = None
    # Strict rules first; relax the "clearly closest to its own point" ratio and the gap only when nothing fits
    for ratio, gap in [(0.95, label_gap), (1.2, label_gap), (np.inf, label_gap / 2)]:
        for off in offsets:
            ux, uy = np.cos(all_angle[i] + off), np.sin(all_angle[i] + off)
            for dist in np.arange(0.05, 1.6, 0.02):
                cx, cy = all_real[i] + dist * ux, all_imag[i] + dist * uy
                if abs(cx) + half_w > half_range or abs(cy) + half_h > half_range:
                    continue
                own = clearance(all_real[i], all_imag[i], cx, cy, half_w, half_h)
                nearest_other = clearance(all_real[others], all_imag[others], cx, cy, half_w, half_h)
                if own < ring_r + gap or nearest_other < ring_r + gap or own > ratio * nearest_other:
                    continue
                if clearance(line_x, line_y, cx, cy, half_w, half_h) < gap:
                    continue
                if any(
                    abs(cx - px) < half_w + pw + gap and abs(cy - py) < half_h + label_h / 2 + gap
                    for px, py, pw in placed
                ):
                    continue
                cost = own + 0.02 * abs(off)
                if best is None or cost < best[0]:
                    best = (cost, cx, cy)
        if best is not None:
            break
    if best is None:  # no free spot at all: sit straight outward from the point
        reach = ring_r + label_gap + max(half_w, half_h)
        best = (0, all_real[i] + reach * np.cos(all_angle[i]), all_imag[i] + reach * np.sin(all_angle[i]))
    label_x[i], label_y[i] = best[1], best[2]
    placed.append((best[1], best[2], half_w))

df["label_x"] = label_x
df["label_y"] = label_y

# Tooltips for HTML interactivity — lets-plot distinctive feature
point_tooltips = (
    layer_tooltips()  # noqa: F405
    .title(f"@{{{LABEL}}}")
    .line(f"Category|@{{{CATEGORY}}}")
    .line("Rectangular|@rect_form")
    .line("Polar|@polar_form")
    .format("magnitude", ".3f")
    .format("angle_deg", ".1f")
)

anyplot_theme = theme(  # noqa: F405
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),  # noqa: F405
    panel_background=element_rect(fill=PAGE_BG, size=0),  # noqa: F405
    panel_grid_major=element_line(color=RULE, size=0.25),  # noqa: F405
    panel_grid_minor=element_blank(),  # noqa: F405
    axis_title=element_text(size=12, color=INK),  # noqa: F405
    axis_text=element_text(size=10, color=INK_SOFT),  # noqa: F405
    axis_line=element_blank(),  # noqa: F405
    panel_border=element_blank(),  # noqa: F405
    plot_title=element_text(size=14, color=INK, face="bold"),  # noqa: F405
    plot_subtitle=element_text(size=10, color=INK_SOFT, face="italic"),  # noqa: F405
    legend_position="bottom",
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),  # noqa: F405
    legend_text=element_text(size=10, color=INK_SOFT),  # noqa: F405
    legend_title=element_text(size=11, color=INK),  # noqa: F405
    plot_margin=[8, 8, 4, 8],
)

plot = (
    ggplot()  # noqa: F405
    # Unit circle filled region (subtle Imprint green tint)
    + geom_polygon(  # noqa: F405
        data=circle_df,
        mapping=aes(x="x", y="y"),  # noqa: F405
        fill=IMPRINT_PALETTE[0],
        alpha=CIRCLE_ALPHA,
        color="rgba(0,0,0,0)",
        tooltips="none",
    )
    # Dashed unit circle reference
    + geom_path(  # noqa: F405
        data=circle_df,
        mapping=aes(x="x", y="y"),  # noqa: F405
        color=INK_SOFT,
        size=0.8,
        linetype="dashed",
        tooltips="none",
    )
    # Real and imaginary axes through origin
    + geom_hline(yintercept=0, color=INK_SOFT, size=0.4)  # noqa: F405
    + geom_vline(xintercept=0, color=INK_SOFT, size=0.4)  # noqa: F405
    # Vectors from origin (magnitude and phase), each ending in a whole arrowhead at its ring
    + geom_segment(  # noqa: F405
        data=arrows_df,
        mapping=aes(  # noqa: F405
            x="x_start", y="y_start", xend="x_end", yend="y_end", color=CATEGORY
        ),
        size=1.0,
        alpha=0.85,
        arrow=arrow(length=12, angle=20, type="closed"),  # noqa: F405
    )
    # Points with interactive tooltips
    + geom_point(  # noqa: F405
        data=df,
        mapping=aes(x=REAL, y=IMAG, color=CATEGORY),  # noqa: F405
        size=5,
        alpha=0.95,
        shape=21,
        fill=PAGE_BG,
        stroke=2.0,
        tooltips=point_tooltips,
    )
    # Bold name labels beside their points
    + geom_text(  # noqa: F405
        data=df,
        mapping=aes(x="label_x", y="label_y", label=LABEL, color=CATEGORY),  # noqa: F405
        size=5,
        fontface="bold",
        nudge_y=line_h / 2,
        show_legend=False,
    )
    # Rectangular form (a+bi) below the name
    + geom_text(  # noqa: F405
        data=df,
        mapping=aes(x="label_x", y="label_y", label="rect_form"),  # noqa: F405
        size=4.5,
        color=INK_SOFT,
        nudge_y=-line_h / 2,
    )
    + scale_color_manual(values=IMPRINT_PALETTE)  # noqa: F405
    + coord_fixed()  # noqa: F405
    + labs(  # noqa: F405
        x=REAL,
        y=IMAG,
        title="scatter-complex-plane · python · letsplot · anyplot.ai",
        subtitle="5th roots of unity, arbitrary points, and complex addition on the Argand diagram",
        color=CATEGORY + "\u2003",
    )
    + scale_x_continuous(breaks=ticks, limits=[-half_range, half_range], expand=[0, 0])  # noqa: F405
    + scale_y_continuous(breaks=ticks, limits=[-half_range, half_range], expand=[0, 0])  # noqa: F405
    + anyplot_theme
)

# Square canvas: 600×600 × scale=4 → 2400×2400 px; the one-panel grid paints the whole canvas in the page color
plot = (
    gggrid([plot])  # noqa: F405
    + ggsize(600, 600)  # noqa: F405
    + theme(plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG))  # noqa: F405
)

# Save PNG (scale=4 → 2400×2400 px) and interactive HTML to current directory
export_ggsave(plot, filename=f"plot-{THEME}.png", path=".", scale=4)
export_ggsave(plot, filename=f"plot-{THEME}.html", path=".")
