"""anyplot.ai
line-tanabe-sugano: Tanabe-Sugano Diagram for Crystal Field Theory
Library: altair 6.3.0 | Python 3.13.15
Quality: pending | Created: 2026-10-01
"""

import os

import altair as alt
import numpy as np
import pandas as pd
from PIL import Image


# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME = os.getenv("ANYPLOT_THEME", "light")
PAGE_BG = "#FAF8F1" if THEME == "light" else "#1A1A17"
ELEVATED_BG = "#FFFDF6" if THEME == "light" else "#242420"
INK = "#1A1A17" if THEME == "light" else "#F0EFE8"
INK_SOFT = "#4A4A44" if THEME == "light" else "#B8B7B0"

# Imprint palette: position 1 = spin-allowed terms, position 2 = spin-forbidden terms
IMPRINT_PALETTE = ["#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314"]

# Constants
RACAH_C_OVER_B = 4.42  # C/B ratio of the V³⁺ ion; curve shapes depend on it
ENERGY_CEILING = 80  # E/B window of the diagram: curves leave it at the top
SPIN_ALLOWED = "Spin-allowed (ΔS = 0)"
SPIN_FORBIDDEN = "Spin-forbidden (ΔS ≠ 0)"

# Columns: set these to your table's column names
FIELD = "Δₒ/B — reduced ligand-field strength"  # role: delta_over_b
TERM = "Term"  # role: term
ENERGY = "E/B — reduced term energy"  # role: energy_over_b
SPIN = "Spin class"  # role: spin_allowed

# Data: replace this block with your own table, for example df = pd.read_csv("terms.csv")
# Tanabe-Sugano matrices for the d² octahedral ion V³⁺, in units of B with the Racah A
# dropped. Each symmetry block is diagonalized at every field strength; the strong-field
# basis states carry Δ_o/B per electron promoted from t₂g to e_g, so the diagonals grow
# by Δ_o/B or 2·Δ_o/B. Both roots of every block are kept.
delta_over_b = np.linspace(0.0, 40.0, 301)
flat = np.zeros_like(delta_over_b)
c = RACAH_C_OVER_B


def diagonalize(a, b, d, e):
    """Eigenvalues of the symmetric 2x2 blocks [[a, b], [b, d]] at every field strength."""
    blocks = np.moveaxis(np.array([[a + flat, b + flat], [b + flat, d + e]]), -1, 0)
    return np.linalg.eigvalsh(blocks)


triplet_t1 = diagonalize(-5.0, 6.0, 4.0, delta_over_b)
singlet_e = diagonalize(1.0 + 2 * c, -2 * np.sqrt(3.0), 2 * c, 2 * delta_over_b)
singlet_t2 = diagonalize(1.0 + 2 * c, 2 * np.sqrt(3.0), 2 * c, delta_over_b)
singlet_a1 = diagonalize(10.0 + 5 * c, np.sqrt(6.0) * (2.0 + c), 8.0 + 4 * c, 2 * delta_over_b)

# Term energies, measured from the ³T₁g(F) ground term
ground_term = triplet_t1[:, 0]
term_energies = {
    "³T₁g(F)": triplet_t1[:, 0],
    "³T₂g": -8.0 + delta_over_b,
    "³T₁g(P)": triplet_t1[:, 1],
    "³A₂g": -8.0 + 2 * delta_over_b,
    "¹T₂g(D)": singlet_t2[:, 0],
    "¹Eg(D)": singlet_e[:, 0],
    "¹A₁g(G)": singlet_a1[:, 0],
    "¹T₂g(G)": singlet_t2[:, 1],
    "¹T₁g": 4.0 + 2 * c + delta_over_b,
    "¹Eg(G)": singlet_e[:, 1],
    "¹A₁g(S)": singlet_a1[:, 1],
}
df = pd.DataFrame(
    {
        FIELD: np.tile(delta_over_b, len(term_energies)),
        TERM: np.repeat(list(term_energies), delta_over_b.size),
        ENERGY: np.concatenate([energy - ground_term for energy in term_energies.values()]),
    }
)
df[SPIN] = np.where(df[TERM].str.startswith("³"), SPIN_ALLOWED, SPIN_FORBIDDEN)

# Plot: reads only df and the constants above
ESCAPE = str.maketrans({".": "\\.", "[": "\\[", "]": "\\]", ":": "\\:"})
field, term, energy, spin = (name.translate(ESCAPE) for name in (FIELD, TERM, ENERGY, SPIN))

# Keep the part of every curve inside the energy window; upper roots leave it at the top
visible = df[df[ENERGY] <= ENERGY_CEILING]
x_max = df[FIELD].max()
x_domain = [df[FIELD].min(), x_max * 1.18]  # right gutter for the term labels
x_ticks = np.arange(0, x_max + 1, 10).tolist()
y_ticks = np.arange(0, ENERGY_CEILING + 1, 20).tolist()

# Term labels sit where each curve ends inside the window; labels that end close together
# are pushed apart in y (text only, the curves stay on their data values)
labels = visible.loc[visible.groupby(TERM, sort=False)[FIELD].idxmax()].sort_values(ENERGY).reset_index(drop=True)
labels["label_y"] = labels[ENERGY].clip(ENERGY_CEILING * 0.03, ENERGY_CEILING * 0.985)
min_gap = ENERGY_CEILING * 0.034
for i in range(len(labels)):
    for j in range(i):
        if (
            abs(labels.at[i, FIELD] - labels.at[j, FIELD]) < x_max * 0.2
            and labels.at[i, "label_y"] - labels.at[j, "label_y"] < min_gap
        ):
            labels.at[i, "label_y"] = labels.at[j, "label_y"] + min_gap

spin_domain = [SPIN_ALLOWED, SPIN_FORBIDDEN]
spin_color = alt.Color(
    spin,
    type="nominal",
    title=None,
    scale=alt.Scale(domain=spin_domain, range=IMPRINT_PALETTE),
    legend=alt.Legend(title=None, orient="top-left", offset=12),
)
x_axis = alt.X(
    field, type="quantitative", title=FIELD, scale=alt.Scale(domain=x_domain, nice=False), axis=alt.Axis(values=x_ticks)
)
y_scale = alt.Scale(domain=[0, ENERGY_CEILING], nice=False)

term_lines = (
    alt.Chart(visible)
    .mark_line()
    .encode(
        x=x_axis,
        y=alt.Y(energy, type="quantitative", title=ENERGY, scale=y_scale, axis=alt.Axis(values=y_ticks)),
        detail=alt.Detail(term, type="nominal"),
        color=spin_color,
        strokeDash=alt.StrokeDash(
            spin,
            type="nominal",
            scale=alt.Scale(domain=spin_domain, range=[[1, 0], [10, 6]]),
            legend=alt.Legend(title=None, orient="top-left", offset=12),
        ),
        strokeWidth=alt.StrokeWidth(
            spin, type="nominal", scale=alt.Scale(domain=spin_domain, range=[4.2, 2.0]), legend=None
        ),
        tooltip=[
            alt.Tooltip(term, type="nominal", title=TERM),
            alt.Tooltip(field, type="quantitative", title="Δₒ/B", format=".1f"),
            alt.Tooltip(energy, type="quantitative", title="E/B", format=".2f"),
        ],
    )
)

term_labels = (
    alt.Chart(labels)
    .mark_text(align="left", baseline="middle", fontSize=13, fontWeight=600, dx=7)
    .encode(
        x=x_axis,
        y=alt.Y("label_y", type="quantitative", scale=y_scale),
        text=alt.Text(term, type="nominal"),
        color=alt.Color(spin, type="nominal", scale=alt.Scale(domain=spin_domain, range=IMPRINT_PALETTE), legend=None),
    )
)

chart = (
    alt.layer(term_lines, term_labels)
    .properties(
        width=600,
        height=600,
        autosize=alt.AutoSizeParams(type="fit", contains="padding"),
        padding=10,
        background=PAGE_BG,
        title=alt.Title(
            "line-tanabe-sugano · python · altair · anyplot.ai",
            subtitle=[
                f"d² octahedral ion (V³⁺) at C/B = {RACAH_C_OVER_B}",
                "E/B measured from the ³T₁g(F) ground term",
            ],
            fontSize=16,
            subtitleFontSize=12,
            anchor="start",
            offset=16,
        ),
    )
    .configure(font="Lato")
    .configure_view(fill=PAGE_BG, stroke=None)
    .configure_axis(
        domainColor=INK_SOFT,
        tickColor=INK_SOFT,
        gridColor=INK,
        gridOpacity=0.15,
        labelColor=INK_SOFT,
        titleColor=INK,
        labelFontSize=10,
        titleFontSize=12,
        labelPadding=7,
        titlePadding=12,
    )
    .configure_title(color=INK, subtitleColor=INK_SOFT, subtitleLineHeight=16)
    .configure_legend(
        fillColor=ELEVATED_BG,
        labelColor=INK_SOFT,
        labelFontSize=10,
        symbolStrokeWidth=3,
        symbolSize=260,
        padding=11,
        cornerRadius=3,
    )
)

# Save
chart.save(f"plot-{THEME}.png", scale_factor=4.0)

TW, TH = 2400, 2400
_img = Image.open(f"plot-{THEME}.png").convert("RGB")
if _img.size != (TW, TH):
    _scale = min(1.0, TW / _img.width, TH / _img.height)
    _img = _img.resize((round(_img.width * _scale), round(_img.height * _scale)), Image.LANCZOS)
    _canvas = Image.new("RGB", (TW, TH), PAGE_BG)
    _canvas.paste(_img, ((TW - _img.width) // 2, (TH - _img.height) // 2))
    _canvas.save(f"plot-{THEME}.png")

chart.save(f"plot-{THEME}.html")
