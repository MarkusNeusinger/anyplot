""" anyplot.ai
treemap-basic: Basic Treemap
Library: letsplot 4.11.0 | Python 3.14.11
Quality: 86/100 | Updated: 2026-12-26
"""

import os

import pandas as pd
from lets_plot import (
    LetsPlot,
    aes,
    element_blank,
    element_rect,
    element_text,
    geom_rect,
    geom_text,
    ggplot,
    ggsize,
    labs,
    layer_tooltips,
    scale_alpha_identity,
    scale_color_identity,
    scale_fill_manual,
    theme,
    theme_void,
)
from lets_plot.export import ggsave


LetsPlot.setup_html()

# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per main category in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
DARK_INK = "#1A1A17"
LIGHT_INK = "#F0EFE8"
CANVAS_RATIO = 1.6  # width : height of the treemap box, matching the drawn panel

# Columns: set these to your table's column names
CATEGORY = "Department"  # role: category
SUBCATEGORY = "Cost center"  # role: subcategory
VALUE = "Budget (share of total)"  # role: value

# Data: replace this block with your own table, for example df = pd.read_csv("budget.csv")
df = pd.DataFrame(
    {
        CATEGORY: ["Engineering"] * 3 + ["Marketing"] * 2 + ["Sales"] * 2 + ["Operations", "HR", "Finance"],
        SUBCATEGORY: ["Backend", "Frontend", "DevOps", "Digital", "Events", "Enterprise", "SMB"]
        + ["Infrastructure", "Recruiting", "Planning"],
        VALUE: [15, 12, 5, 14, 8, 12, 6, 12, 7, 5],
    }
)


# Plot: reads only df and the constants above
def squarify(values, x, y, w, h):
    """Squarified treemap: one (x, y, w, h) rectangle per value, tiling the box exactly."""
    areas = [v * w * h / sum(values) for v in values]
    rects = []
    while areas:
        short = min(w, h)
        count, best = 0, float("inf")
        for n in range(1, len(areas) + 1):
            row = areas[:n]
            worst = max(short**2 * max(row) / sum(row) ** 2, sum(row) ** 2 / (short**2 * min(row)))
            if worst > best:
                break
            count, best = n, worst
        row, areas = areas[:count], areas[count:]
        thick = sum(row) / short
        offset = 0.0
        for a in row:
            length = a / thick
            if w >= h:
                rects.append((x, y + offset, thick, length))
            else:
                rects.append((x + offset, y, length, thick))
            offset += length
        if w >= h:
            x, w = x + thick, w - thick
        else:
            y, h = y + thick, h - thick
    return rects


def relative_luminance(hex_color):
    channels = [int(hex_color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def tint(hex_color, share):
    """The color mixed with white by the given share."""
    return "#" + "".join(f"{round(int(hex_color[i : i + 2], 16) * (1 - share) + 255 * share):02X}" for i in (1, 3, 5))


def best_label_color(bg_hex):
    """Whichever of the dark and light ink has the higher WCAG contrast on the fill."""
    lum = relative_luminance(bg_hex)
    dark = (lum + 0.05) / (relative_luminance(DARK_INK) + 0.05)
    light = (relative_luminance(LIGHT_INK) + 0.05) / (lum + 0.05)
    return DARK_INK if dark >= light else LIGHT_INK


# Two-level layout: departments tile the box, then each department's cost centers tile its block
total = df[VALUE].sum()
departments = df.groupby(CATEGORY, sort=False)[VALUE].sum().sort_values(ascending=False)
box_w = 100 * CANVAS_RATIO
dept_rects = squarify(departments.tolist(), 0, 0, box_w, 100)

rows, blocks = [], []
for i, (dept, (x, y, w, h)) in enumerate(zip(departments.index, dept_rects, strict=True)):
    members = df[df[CATEGORY] == dept].sort_values(VALUE, ascending=False)
    blocks.append({"xmin": x, "ymin": y, "xmax": x + w, "ymax": y + h})
    for rank, ((_, member), (sx, sy, sw, sh)) in enumerate(
        zip(members.iterrows(), squarify(members[VALUE].tolist(), x, y, w, h), strict=True)
    ):
        pct = member[VALUE] / total * 100
        if sw > 0.2 * box_w and sh > 20:
            label = f"{dept}\n{member[SUBCATEGORY]}\n{pct:.0f}%"
        elif sw > 0.12 * box_w and sh > 12:
            label = f"{member[SUBCATEGORY]}\n{pct:.0f}%"
        elif sw > 0.1 * box_w and sh > 8:
            label = member[SUBCATEGORY]
        else:
            label = ""
        rows.append(
            {
                "xmin": sx,
                "ymin": sy,
                "xmax": sx + sw,
                "ymax": sy + sh,
                "label_x": sx + sw / 2,
                "label_y": sy + sh / 2,
                "label": label,
                # shading intensity by nesting depth: the largest cost center keeps the full color, the rest get lighter
                "tint": min(0.2 * rank, 0.4),
                CATEGORY: dept,
                SUBCATEGORY: member[SUBCATEGORY],
                "share": f"{pct:.0f}% of total",
                "label_color": best_label_color(tint(IMPRINT_PALETTE[i % len(IMPRINT_PALETTE)], min(0.2 * rank, 0.4))),
            }
        )

rect_df = pd.DataFrame(rows)
block_df = pd.DataFrame(blocks)
rect_df[CATEGORY] = pd.Categorical(rect_df[CATEGORY], categories=departments.index)

plot = (
    ggplot()
    + geom_rect(
        aes(xmin="xmin", ymin="ymin", xmax="xmax", ymax="ymax", fill=CATEGORY),
        data=rect_df,
        color=INK_SOFT,
        size=0.5,
        tooltips=layer_tooltips().line(f"@{{{CATEGORY}}}").line(f"@{{{SUBCATEGORY}}}").line("@share"),
    )
    + geom_rect(
        aes(xmin="xmin", ymin="ymin", xmax="xmax", ymax="ymax", alpha="tint"),
        data=rect_df,
        fill="#FFFFFF",
        color="rgba(0,0,0,0)",
        size=0,
        show_legend=False,
        tooltips="none",
    )
    + geom_rect(
        aes(xmin="xmin", ymin="ymin", xmax="xmax", ymax="ymax"),
        data=block_df,
        fill="rgba(0,0,0,0)",
        color=INK,
        size=1.6,
        tooltips="none",
    )
    + geom_text(
        aes(x="label_x", y="label_y", label="label", color="label_color"), data=rect_df, size=7, fontface="bold"
    )
    + scale_fill_manual(values=IMPRINT_PALETTE)
    + scale_color_identity()
    + scale_alpha_identity()
    + labs(title="Budget Breakdown · treemap-basic · python · letsplot · anyplot.ai", fill=CATEGORY)
    + theme_void()
    + theme(
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(size=16, color=INK, hjust=0.5),
        legend_title=element_text(size=12, color=INK),
        legend_text=element_text(size=10, color=INK_SOFT),
        legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
        legend_position="right",
        axis_title=element_blank(),
        axis_text=element_blank(),
        axis_tooltip=element_blank(),
    )
    + ggsize(800, 450)
)

# Save outputs with theme suffix
ggsave(plot, f"plot-{THEME}.png", path=".", scale=4)
ggsave(plot, f"plot-{THEME}.html", path=".")
