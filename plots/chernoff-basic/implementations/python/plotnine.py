"""anyplot.ai
chernoff-basic: Chernoff Faces for Multivariate Data
Library: plotnine 0.15.9 | Python 3.14.10
Quality: pending | Updated: 2026-12-05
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
# Face fills keep their color in both themes, so the features are theme-independent too
FEATURE_INK = "#1A1A17"
EYE_WHITE = "#FFFDF6"

# Imprint palette: all eight positions, one per group in order
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Columns: set these to your table's column names
MODEL = "Model"  # role: observation_id
VEHICLE_CLASS = "Vehicle class"  # role: extra
VARIABLES = [
    "Engine power (hp)",
    "Fuel efficiency (mpg)",
    "Safety rating (1-5)",
    "Comfort score (1-5)",
]  # role: variable_

# Data: replace this block with your own table, for example df = pd.read_csv("cars.csv")
df = pd.DataFrame(
    {
        MODEL: ["Kestrel C1", "Wren C2", "Halden S3", "Marlow S5", "Ridgeback X3", "Tundra X7"],
        VEHICLE_CLASS: ["Compact", "Compact", "Sedan", "Sedan", "SUV", "SUV"],
        VARIABLES[0]: [100, 150, 180, 220, 280, 320],
        VARIABLES[1]: [38, 30, 26, 22, 18, 15],
        VARIABLES[2]: [3.9, 4.5, 4.8, 4.2, 4.6, 4.9],
        VARIABLES[3]: [3.0, 3.6, 4.5, 4.1, 4.0, 4.4],
    }
)

# Plot: reads only df and the constants above
POWER, EFFICIENCY, SAFETY, COMFORT = VARIABLES
models = df[MODEL].astype(str).tolist()
classes = df[VEHICLE_CLASS].unique().tolist()

# Normalize every variable to 0-1, then map each to one facial feature
variables = df[VARIABLES]
norm = (variables - variables.min()) / (variables.max() - variables.min()).replace(0, 1)
fw = (0.6 + 0.4 * norm[POWER]).to_numpy()[:, None]  # face half-width
fh = (0.8 + 0.4 * norm[EFFICIENCY]).to_numpy()[:, None]  # face half-height
es = (0.08 + 0.1 * norm[SAFETY]).to_numpy()[:, None]  # eye radius
mc = (-0.3 + 0.6 * norm[COMFORT]).to_numpy()[:, None]  # mouth curvature

angle = np.linspace(0, 2 * np.pi, 40)[None, :]
unit = np.linspace(-1, 1, 20)[None, :]
brow_t = np.linspace(-1, 1, 10)[None, :]


def part(name, x, y):
    """One row per vertex: (n_faces, n_vertices) arrays become a long frame of one part."""
    n_faces, n_vertices = x.shape
    return pd.DataFrame(
        {
            MODEL: pd.Categorical(np.repeat(models, n_vertices), categories=list(dict.fromkeys(models))),
            VEHICLE_CLASS: np.repeat(df[VEHICLE_CLASS].to_numpy(), n_vertices),
            "part": name,
            "x": x.ravel(),
            "y": y.ravel(),
        }
    )


# Eyes: white of the eye (radius es) and a pupil that is always smaller, so a ring stays visible
eye_y = 0.25 * fh
eyes = {"left": -0.35 * fw, "right": 0.35 * fw}
whites = pd.concat(
    [part(f"white_{side}", cx + es * np.cos(angle), eye_y + es * np.sin(angle)) for side, cx in eyes.items()]
)
pupils = pd.concat(
    [
        part(f"pupil_{side}", cx + 0.5 * es * np.cos(angle), eye_y + 0.5 * es * np.sin(angle))
        for side, cx in eyes.items()
    ]
)

face = part("face", fw * np.cos(angle), fh * np.sin(angle))

# Mouth sits low enough that its centre never touches the nose, even at the extreme frown
mouth = part("mouth", 0.25 * fw * unit, -0.45 * fh + mc * (unit**2 - 1))
nose = part("nose", np.zeros((len(df), 2)), fh * np.array([[0.08, -0.08]]))
brow_y = eye_y + es + 0.1  # each brow rides a fixed gap above the top of its own eye
brow_left = part("brow_left", -0.35 * fw + es * brow_t, brow_y + 0.05 * brow_t)
brow_right = part("brow_right", 0.35 * fw + es * brow_t, brow_y - 0.05 * brow_t)
lines = pd.concat([mouth, nose, brow_left, brow_right])
for frame in (whites, pupils, lines):
    frame["group"] = frame[MODEL].astype(str) + "|" + frame["part"]
face["group"] = face[MODEL].astype(str)

key = (
    f"Key: face width = {POWER} · face height = {EFFICIENCY}\n"
    f"eye size = {SAFETY} · mouth curve = {COMFORT} (smile = high)"
)

plot = (
    ggplot()
    + geom_polygon(face, aes(x="x", y="y", group="group", fill=VEHICLE_CLASS), color=INK_SOFT, size=0.8)
    + geom_polygon(whites, aes(x="x", y="y", group="group"), fill=EYE_WHITE, color=FEATURE_INK, size=0.8)
    + geom_polygon(pupils, aes(x="x", y="y", group="group"), fill=FEATURE_INK, color=FEATURE_INK, size=0.2)
    + geom_path(lines, aes(x="x", y="y", group="group"), color=FEATURE_INK, size=1.2, lineend="round")
    + facet_wrap([MODEL], ncol=len(models))
    + scale_fill_manual(values=IMPRINT_PALETTE, limits=classes)
    + coord_fixed(ratio=1)
    + labs(
        title="chernoff-basic · python · plotnine · anyplot.ai",
        subtitle="Six car models, one face each; color shows the vehicle class",
        caption=key,
        fill=VEHICLE_CLASS,
    )
    + theme_void()
    + theme(
        figure_size=(8, 4.5),
        plot_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        panel_background=element_rect(fill=PAGE_BG, color=PAGE_BG),
        plot_title=element_text(size=13, weight="bold", color=INK, ha="center", margin={"t": 8, "b": 3}),
        plot_subtitle=element_text(size=9, color=INK_SOFT, ha="center", margin={"b": 4}),
        plot_caption=element_text(size=8, color=INK_SOFT, ha="center", margin={"t": 3, "b": 8}),
        plot_margin_left=0.03,
        plot_margin_right=0.03,
        legend_position="bottom",
        legend_background=element_rect(fill=ELEVATED_BG, color="none"),
        legend_key=element_rect(fill=ELEVATED_BG, color="none"),
        legend_margin=6,
        legend_title=element_text(size=9, color=INK),
        legend_text=element_text(size=8, color=INK_SOFT),
        strip_text=element_text(size=9, color=INK, weight="bold"),
    )
)

plot.save(f"plot-{THEME}.png", dpi=400, width=8, height=4.5, units="in")
