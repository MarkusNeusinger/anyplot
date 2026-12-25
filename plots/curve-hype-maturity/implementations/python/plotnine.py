""" anyplot.ai
curve-hype-maturity: Technology Hype Curve with Maturity Phases
Library: plotnine 0.15.9 | Python 3.14.11
Quality: 85/100 | Created: 2026-12-25
"""

import os

import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, to_hex
from plotnine import (
    aes,
    annotate,
    element_blank,
    element_line,
    element_rect,
    element_text,
    geom_line,
    geom_point,
    geom_segment,
    geom_text,
    geom_vline,
    ggplot,
    labs,
    scale_fill_manual,
    scale_shape_manual,
    scale_x_continuous,
    scale_y_continuous,
    theme,
    theme_minimal,
)


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"
INK_MUTED = "#6B6A63" if THEME == "light" else "#A8A79F"

# Imprint palette: all eight positions (the year classes use the marks ramp below instead)
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]
SEQ_MARKS = (
    [(0.0, "#009E73"), (0.687, "#024582"), (1.0, "#351E45")]
    if THEME == "light"
    else [(0.0, "#6F7E20"), (0.21, "#009E73"), (1.0, "#CDD9FF")]
)

# Constants: the curve, its phases and the ordered year classes hold for any data
PHASES = ["Trigger", "Peak", "Trough", "Recovery", "Plateau"]
PHASE_LIMITS = [0.13, 0.28, 0.47, 0.74]
YEAR_CLASSES = ["Under 2 years", "2 to 5 years", "5 to 10 years", "Over 10 years"]
CLASS_SHAPES = ["o", "s", "^", "D"]
STEEP = 1.2  # a flank steeper than this (expectation units per unit of time) takes side labels


def hype_curve(t):
    """Narrow bell for the peak plus a slow logistic rise to the plateau."""
    return 0.12 + np.exp(-(((t - 0.20) / 0.065) ** 2)) + 0.62 / (1 + np.exp(-(t - 0.58) / 0.07))


# Columns: set these to your table's column names
TECHNOLOGY = "Technology"  # role: technology
POSITION = "Position along the curve"  # role: position
YEARS = "Years to plateau"  # role: years_to_plateau

# Data: replace this block with your own table, for example df = pd.read_csv("assessments.csv")
df = pd.DataFrame(
    {
        TECHNOLOGY: [
            "Orbital tourism flights",
            "Autonomous airport shuttles",
            "AI trip planners",
            "Biometric boarding gates",
            "Electric short-haul aircraft",
            "Metaverse travel showrooms",
            "Blockchain loyalty points",
            "Hotel service robots",
            "Digital travel credentials",
            "Dynamic tour pricing",
            "Sustainable aviation fuel",
            "Smart luggage trackers",
            "Mobile boarding passes",
            "Contactless hotel keys",
        ],
        POSITION: [0.04, 0.09, 0.165, 0.205, 0.245, 0.31, 0.37, 0.43, 0.52, 0.585, 0.645, 0.70, 0.80, 0.90],
        YEARS: [
            "Over 10 years",
            "5 to 10 years",
            "2 to 5 years",
            "2 to 5 years",
            "Over 10 years",
            "5 to 10 years",
            "Over 10 years",
            "5 to 10 years",
            "2 to 5 years",
            "Under 2 years",
            "5 to 10 years",
            "Under 2 years",
            "Under 2 years",
            "Under 2 years",
        ],
    }
)

# Plot: reads only df and the constants above
ramp = LinearSegmentedColormap.from_list("imprint_seq", SEQ_MARKS)
class_colors = [to_hex(ramp(i / (len(YEAR_CLASSES) - 1))) for i in range(len(YEAR_CLASSES))]

curve = pd.DataFrame({"t": np.linspace(0, 1, 400)})
curve["height"] = hype_curve(curve["t"])
top = curve["height"].max()

points = df.dropna(subset=[POSITION]).copy()
points["height"] = hype_curve(points[POSITION])
points["slope"] = (hype_curve(points[POSITION] + 1e-4) - hype_curve(points[POSITION] - 1e-4)) / 2e-4
span = top - curve["height"].min()
y_lo, y_hi = curve["height"].min() - 0.25 * span, top + 0.1 * span

# Label layout in panel units: x runs 0 to 1, y 0 to ASPECT, so distances are true on the page
ASPECT = 0.58  # panel height / panel width
CHAR_W, LINE_H, MARK_R, PAD = 0.0086, 0.027, 0.013, 0.005
to_py = ASPECT / (y_hi - y_lo)
dense_t = np.linspace(0, 1, 3000)
curve_xy = np.column_stack([dense_t, (hype_curve(dense_t) - y_lo) * to_py])
marks = np.column_stack([points[POSITION], (points["height"] - y_lo) * to_py])
NOTE = "Positions are illustrative assessments"


def box_hits(box, pts, pad=PAD):
    """True when any of the points lies inside the padded box (x0, y0, x1, y1)."""
    inside = (pts[:, 0] > box[0] - pad) & (pts[:, 0] < box[2] + pad)
    return bool(np.any(inside & (pts[:, 1] > box[1] - pad) & (pts[:, 1] < box[3] + pad)))


def segments_cross(p, q, r, s):
    """True when segment p-q properly crosses segment r-s."""
    side = [
        np.sign((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))
        for a, b, c in [(p, q, r), (p, q, s), (r, s, p), (r, s, q)]
    ]
    return side[0] * side[1] < 0 and side[2] * side[3] < 0


boxes = [(1 - len(NOTE) * CHAR_W * 0.95, 0, 1, LINE_H * 1.5)]
leaders, layout = [], []
for i, (label, slope) in enumerate(zip(points[TECHNOLOGY], points["slope"], strict=True)):
    others = np.delete(marks, i, axis=0)
    # A name stays on one line where it fits and may break once, at the space nearest its middle
    words = str(label).split()
    cut = min(range(1, len(words)), key=lambda k: abs(len(" ".join(words[:k])) - len(" ".join(words[k:]))), default=0)
    texts = [str(label)] + ([" ".join(words[:cut]) + "\n" + " ".join(words[cut:])] if cut else [])
    # Preferred side: left of a rising flank, right of a falling one, above or below a flat stretch
    prefer = -1 if slope > STEEP else 1 if slope < -STEEP else 0
    flat_dir = 1 if marks[i, 1] > ASPECT / 2 else -1
    candidates = sorted(
        (
            np.hypot(gx * abs(sx), gy)
            + 0.12 * (sx != prefer)
            + 0.05 * (sx == 0 and np.sign(gy) != flat_dir)
            + 0.1 * ("\n" in text),
            sx,
            gx,
            gy,
            text,
        )
        for text in texts
        for sx in (-1, 0, 1)
        for gx in ((0.02,) if sx == 0 else (0.02, 0.05, 0.09, 0.14))
        for gy in np.arange(-8, 9) * 0.025
        if not (sx == 0 and abs(gy) < 0.03)
    )
    chosen = None
    for _, sx, gx, gy, text in candidates:
        width = max(len(line) for line in text.split("\n")) * CHAR_W
        height = LINE_H * (1 + 0.85 * text.count("\n"))
        ax, ay = marks[i, 0] + sx * gx, marks[i, 1] + gy
        left = ax - width if sx < 0 else ax if sx > 0 else ax - width / 2
        box = (left, ay - height / 2, left + width, ay + height / 2)
        near = np.clip(marks[i], box[:2], box[2:])
        chosen = chosen or (ax, ay, sx, box, near, text)  # crowded beyond every candidate: the preferred spot
        trail = near + np.linspace(0, 1, 25)[:, None] * (marks[i] - near)
        trail = trail[np.hypot(*(trail - marks[i]).T) > MARK_R * 1.2]
        if (
            box[0] < 0.005
            or box[2] > 0.995
            or box[1] < 0.005
            or box[3] > ASPECT
            or box_hits(box, curve_xy)
            or box_hits(box, others, MARK_R)
            or any(
                not (box[2] < b[0] - PAD or box[0] > b[2] + PAD or box[3] < b[1] - PAD or box[1] > b[3] + PAD)
                for b in boxes
            )
            or any(box_hits(box, np.linspace(p, q, 25), 0) for p, q in leaders)
            or any(box_hits(b, trail, 0) for b in boxes)
            or (len(trail) and np.min(np.hypot(*(trail[:, None, :] - others[None]).T)) < MARK_R * 1.3)
            or any(segments_cross(near, marks[i], p, q) for p, q in leaders)
        ):
            continue
        chosen = (ax, ay, sx, box, near, text)
        break
    ax, ay, sx, box, near, text = chosen
    boxes.append(box)
    gap = np.hypot(*(marks[i] - near))
    end = marks[i] - (marks[i] - near) / max(gap, 1e-9) * MARK_R
    if gap > MARK_R * 1.4:
        leaders.append((near, marks[i]))
    layout.append((text, ax, ay, {-1: "right", 0: "center", 1: "left"}[sx], *near, *end, gap > MARK_R * 1.4))

layout_cols = ["label_text", "lx", "ly", "ha", "sx0", "sy0", "sx1", "sy1", "lead"]
layout = pd.DataFrame(layout, columns=layout_cols, index=points.index)
points = points.join(layout)
points["label_x"], points["label_y"] = points["lx"], y_lo + points["ly"] / to_py
points["seg_x"], points["seg_y"] = points["sx0"], y_lo + points["sy0"] / to_py
points["end_x"], points["end_y"] = points["sx1"], y_lo + points["sy1"] / to_py

bounds = [0.0, *PHASE_LIMITS, 1.0]
phase_centers = [(lo + hi) / 2 for lo, hi in zip(bounds[:-1], bounds[1:], strict=False)]

title = "Travel Tech Hype Curve · curve-hype-maturity · python · plotnine · anyplot.ai"
title_size = round(12 * min(1.0, 67 / len(title)))

plot = (
    ggplot()
    + geom_vline(xintercept=PHASE_LIMITS, color=INK_MUTED, size=0.35, alpha=0.7)
    + geom_line(curve, aes(x="t", y="height"), color=INK_SOFT, size=1.1)
    + geom_segment(
        points[points["lead"]], aes(x="seg_x", y="seg_y", xend="end_x", yend="end_y"), color=INK_MUTED, size=0.4
    )
    + geom_point(points, aes(x=POSITION, y="height", fill=YEARS, shape=YEARS), color=PAGE_BG, size=4.2, stroke=0.6)
    + geom_text(points, aes(x="label_x", y="label_y", label="label_text", ha="ha"), color=INK, size=7.5, va="center")
    + annotate(
        "text",
        x=0.995,
        y=y_lo + 0.006 / to_py,
        label=NOTE,
        ha="right",
        va="bottom",
        color=INK_SOFT,
        size=7,
        fontstyle="italic",
    )
    + scale_fill_manual(values=class_colors, limits=YEAR_CLASSES, drop=False, name=YEARS)
    + scale_shape_manual(values=CLASS_SHAPES, limits=YEAR_CLASSES, drop=False, name=YEARS)
    + scale_x_continuous(breaks=phase_centers, labels=PHASES, limits=(0, 1), expand=(0, 0))
    + scale_y_continuous(limits=(y_lo, y_hi), expand=(0, 0))
    + labs(title=title, x="Time", y="Expectations")
    + theme_minimal()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color="none"),
        panel_grid=element_blank(),
        axis_ticks=element_blank(),
        axis_text_y=element_blank(),
        axis_text_x=element_text(color=INK, size=9),
        axis_title=element_text(color=INK, size=10),
        axis_line=element_line(color=INK_SOFT, size=0.6),
        plot_title=element_text(color=INK, size=title_size),
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_text=element_text(color=INK_SOFT, size=8),
        legend_title=element_text(color=INK, size=9),
        legend_position="right",
    )
)

# Save
plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in", verbose=False)
