"""anyplot.ai
chernoff-basic: Chernoff Faces for Multivariate Data
Library: plotnine 0.15.4 | Python 3.13.13
Quality: pending | Updated: 2026-05-15
"""

import os

import numpy as np
import pandas as pd
from plotnine import (
    aes,
    coord_fixed,
    element_rect,
    element_text,
    facet_wrap,
    geom_path,
    geom_point,
    geom_polygon,
    ggplot,
    labs,
    scale_fill_manual,
    theme,
    theme_void,
)


# Theme tokens
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
FEATURE_NAMES = [
    "face width",
    "face height",
    "eye size",
    "mouth curve",
]  # facial feature driven by each variable, in order

# Columns: set these to your table's column names
OBSERVATION = "Model"  # role: observation_id
CATEGORY = "Body type"  # role: extra
VARIABLES = [
    "Engine power (hp)",
    "Fuel efficiency (mpg)",
    "Safety rating (1-5)",
    "Comfort score (1-5)",
]  # role: variable_

# Data: replace this block with your own table, for example df = pd.read_csv("cars.csv")
df = pd.DataFrame(
    {
        OBSERVATION: ["Kestrel C1", "Wren C2", "Meridian S3", "Aurora S5", "Bison X7", "Tundra X9"],
        CATEGORY: ["Compact", "Compact", "Sedan", "Sedan", "SUV", "SUV"],
        VARIABLES[0]: [100, 150, 180, 220, 280, 320],
        VARIABLES[1]: [38, 30, 26, 22, 18, 15],
        VARIABLES[2]: [3.9, 4.5, 4.8, 4.2, 4.6, 4.9],
        VARIABLES[3]: [3.0, 3.6, 4.5, 4.1, 4.0, 4.4],
    }
)

# Plot: reads only df and the constants above
raw = df[VARIABLES[:4]]
norm = (raw - raw.min()) / (raw.max() - raw.min() + 1e-10)  # every variable on a common 0-1 scale
face_w = 0.6 + norm[VARIABLES[0]] * 0.4
face_h = 0.8 + norm[VARIABLES[1]] * 0.4
eye_r = 0.08 + norm[VARIABLES[2]] * 0.1
mouth_k = -0.3 + norm[VARIABLES[3]] * 0.6

ring = np.linspace(0, 2 * np.pi, 60)
curve = np.linspace(-1, 1, 25)
parts = []
for i, name in enumerate(df[OBSERVATION]):
    w, h, r, k = face_w.iloc[i], face_h.iloc[i], eye_r.iloc[i], mouth_k.iloc[i]
    shapes = {
        "face": (w * np.cos(ring), h * np.sin(ring)),
        "eye_l": (-0.35 * w + r * np.cos(ring), 0.25 * h + r * np.sin(ring)),
        "eye_r": (0.35 * w + r * np.cos(ring), 0.25 * h + r * np.sin(ring)),
        "pupil_l": (np.array([-0.35 * w]), np.array([0.25 * h])),
        "pupil_r": (np.array([0.35 * w]), np.array([0.25 * h])),
        "mouth": (0.25 * w * curve, -0.35 * h + k * (curve**2 - 1)),
        "nose": (np.zeros(2), np.array([0.1 * h, -0.1 * h])),
        "brow_l": (-0.35 * w + r * curve, 0.45 * h + 0.05 * curve),
        "brow_r": (0.35 * w + r * curve, 0.45 * h - 0.05 * curve),
    }
    for part, (xs, ys) in shapes.items():
        parts.append(
            pd.DataFrame(
                {
                    OBSERVATION: name,
                    CATEGORY: df[CATEGORY].iloc[i],
                    "part": part,
                    "shape": f"{name}-{part}",
                    "x": xs,
                    "y": ys,
                }
            )
        )
faces = pd.concat(parts, ignore_index=True)
faces[OBSERVATION] = pd.Categorical(
    faces[OBSERVATION], categories=df[OBSERVATION].dropna().unique().tolist()
)  # keep the data's order


def part_of(*names):
    return faces[faces["part"].isin(names)]


key = "  ·  ".join(f"{feature} = {variable}" for feature, variable in zip(FEATURE_NAMES, VARIABLES, strict=False))

anyplot_theme = theme(
    figure_size=(8, 4.5),
    plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
    plot_title=element_text(size=14, weight="bold", color=INK, ha="center", margin={"t": 8, "b": 4}),
    plot_caption=element_text(size=7, color=INK_SOFT, ha="center", margin={"t": 4, "b": 8}),
    legend_position="bottom",
    legend_background=element_rect(fill=ELEVATED_BG, color=INK_SOFT),
    legend_key=element_rect(fill=ELEVATED_BG, color="none"),
    legend_margin=6,
    legend_title=element_text(size=9, color=INK),
    legend_text=element_text(size=9, color=INK_SOFT),
    strip_text=element_text(size=10, color=INK, weight="bold"),
)

plot = (
    ggplot()
    + geom_polygon(
        data=part_of("face"), mapping=aes(x="x", y="y", group="shape", fill=CATEGORY), color=INK_SOFT, size=0.8
    )
    + geom_polygon(
        data=part_of("eye_l", "eye_r"),
        mapping=aes(x="x", y="y", group="shape"),
        fill=ELEVATED_BG,
        color=INK_SOFT,
        size=0.4,
    )
    + geom_point(data=part_of("pupil_l", "pupil_r"), mapping=aes(x="x", y="y"), color=INK_SOFT, size=2.5)
    + geom_path(
        data=part_of("mouth", "nose", "brow_l", "brow_r"),
        mapping=aes(x="x", y="y", group="shape"),
        color=INK_SOFT,
        size=0.7,
    )
    + facet_wrap(OBSERVATION, ncol=3)
    + scale_fill_manual(values=IMPRINT_PALETTE, limits=df[CATEGORY].unique().tolist())
    + labs(title="chernoff-basic · python · plotnine · anyplot.ai", caption=key)
    + theme_void()
    + anyplot_theme
    + coord_fixed(ratio=1)
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in")
