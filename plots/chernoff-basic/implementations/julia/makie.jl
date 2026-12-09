# anyplot.ai
# chernoff-basic: Chernoff Faces for Multivariate Data
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-08

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens -------------------------------------------------------------
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG      = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG  = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK          = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT     = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const BRAND        = colorant"#009E73"  # Imprint palette position 1

# --- Chernoff face recipe -------------------------------------------------------
# A custom Makie recipe: `chernoffface!` is a reusable, self-contained glyph
# (face outline + eyes/pupils + eyebrows + nose + mouth + label) whose shape is
# entirely driven by declarative attributes. This leans on Makie's recipe
# system (`@recipe`, attribute-linked sub-plots) rather than a generic
# poly!/lines!/text! loop.
@recipe(ChernoffFace, cx, cy) do scene
    Attributes(
        face_width    = 0.5,
        face_height   = 0.5,
        eye_size      = 0.5,
        eye_spacing   = 0.5,
        eyebrow_slant = 0.5,
        nose_length   = 0.5,
        mouth_curve   = 0.5,
        mouth_width   = 0.5,
        rx_base       = 0.55,
        ry_base       = 0.68,
        facecolor     = :white,
        outlinecolor  = :black,
        outlinewidth  = 3.0,
        ink           = :black,
        ink_soft      = :gray,
        label         = "",
        labelcolor    = :gray,
        labelsize     = 13.0,
    )
end

function Makie.plot!(cf::ChernoffFace)
    cx = cf[1][]
    cy = cf[2][]

    rx = cf.rx_base[] * (0.75 + 0.55 * cf.face_width[])
    ry = cf.ry_base[] * (0.75 + 0.55 * cf.face_height[])

    θ_face = range(0, 2π; length = 80)
    face_pts = [Point2f(cx + rx * cos(t), cy + ry * sin(t)) for t in θ_face]
    poly!(cf, face_pts; color = cf.facecolor, strokecolor = cf.outlinecolor,
          strokewidth = cf.outlinewidth)

    eye_r  = 0.05 + 0.07 * cf.eye_size[]
    eye_dx = rx * (0.25 + 0.20 * cf.eye_spacing[])
    eye_y  = cy + ry * 0.15
    θ_eye  = range(0, 2π; length = 40)

    for side in (-1, 1)
        ex = cx + side * eye_dx
        eye_pts = [Point2f(ex + eye_r * cos(t), eye_y + eye_r * sin(t)) for t in θ_eye]
        poly!(cf, eye_pts; color = cf.facecolor, strokecolor = cf.ink, strokewidth = 2)
        pupil_pts = [Point2f(ex + 0.5 * eye_r * cos(t), eye_y + 0.5 * eye_r * sin(t)) for t in θ_eye]
        poly!(cf, pupil_pts; color = cf.ink, strokewidth = 0)
    end

    brow_half_len = rx * 0.18
    brow_y = eye_y + eye_r * 1.6
    brow_slope = (0.5 - cf.eyebrow_slant[]) * 0.22 * ry

    for (side, mirror) in ((-1, 1), (1, -1))
        bx = cx + side * eye_dx
        dy = mirror * brow_slope
        lines!(cf, [Point2f(bx - brow_half_len, brow_y - dy), Point2f(bx + brow_half_len, brow_y + dy)];
               color = cf.ink_soft, linewidth = 4)
    end

    nose_len = ry * (0.18 + 0.22 * cf.nose_length[])
    nose_top = cy + ry * 0.02
    lines!(cf, [Point2f(cx, nose_top), Point2f(cx, nose_top - nose_len)];
           color = cf.ink_soft, linewidth = 2.5)

    mouth_width = rx * (0.55 + 0.55 * cf.mouth_width[])
    mouth_base_y = cy - ry * 0.50
    mouth_a = (0.5 - cf.mouth_curve[]) * 0.5 * ry / max((mouth_width / 2)^2, 1e-6)
    mouth_xs = range(-mouth_width / 2, mouth_width / 2; length = 30)
    mouth_pts = [Point2f(cx + xv, mouth_base_y + mouth_a * xv^2) for xv in mouth_xs]
    lines!(cf, mouth_pts; color = cf.ink, linewidth = 3.5)

    text!(cf, cx, cy - ry - 0.16; text = cf.label, color = cf.labelcolor,
          fontsize = cf.labelsize, align = (:center, :top))

    cf
end

# --- Columns: set these to your table's column names ---------------------------
const PATIENT = "Patient"                       # role: observation_id
const VARIABLES = [                             # role: variable_
    "Resting heart rate (bpm)", "Systolic BP (mmHg)", "Cholesterol (mg/dL)", "BMI (kg/m²)",
    "Blood glucose (mg/dL)", "Sleep (hours)", "Respiratory rate (breaths/min)", "Body temperature (°F)",
]

# Min-max normalize a variable to [0, 1] before mapping it to a facial feature (a missing value sits at the midpoint)
minmax(v) = coalesce.((v .- minimum(skipmissing(v))) ./ (maximum(skipmissing(v)) - minimum(skipmissing(v))), 0.5)

# Data
Random.seed!(42)
n = 12
spread = [  # (mean, sd, lowest, highest) per variable, in the order of VARIABLES
    (72, 12, 50, 110), (122, 14, 95, 165), (195, 30, 130, 280), (26, 4, 18, 38),
    (100, 18, 75, 160), (6.8, 1.1, 4.5, 9.0), (15, 2.5, 11, 22), (98.2, 0.6, 96.8, 100.4),
]
df = DataFrame(
    PATIENT => [string("P", lpad(i, 2, '0')) for i in 1:n],
    [col => clamp.(mu .+ sd .* randn(n), lo, hi) for (col, (mu, sd, lo, hi)) in zip(VARIABLES, spread)]...,
)

# Plot
n = nrow(df)
features = Dict(  # facial feature => driving column
    "Eye size" => VARIABLES[1], "Face width" => VARIABLES[2],
    "Eyebrow slant" => VARIABLES[3], "Face height" => VARIABLES[4],
    "Mouth curvature" => VARIABLES[5], "Mouth width" => VARIABLES[6],
    "Nose length" => VARIABLES[7], "Eye spacing" => VARIABLES[8],
)
feature_order = ["Eye size", "Face width", "Eyebrow slant", "Face height",
                 "Mouth curvature", "Mouth width", "Nose length", "Eye spacing"]
norm = Dict(f => minmax(df[!, features[f]]) for f in feature_order)

# Grid layout: 4 columns x 3 rows
ncols = 4
nrows = cld(n, ncols)
spacing_x, spacing_y = 2.0, 2.6
centers = [Point2f(mod(i - 1, ncols) * spacing_x, -div(i - 1, ncols) * spacing_y) for i in 1:n]

rx_max = 0.55 * 1.30
ry_max = 0.68 * 1.30

fig = Figure(
    size            = (1200, 1200),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "chernoff-basic · julia · makie · anyplot.ai",
    titlesize         = 30,
    titlecolor        = INK,
    backgroundcolor   = PAGE_BG,
    aspect            = DataAspect(),
)
hidedecorations!(ax)
hidespines!(ax)

xlims!(ax, -rx_max - 0.3, (ncols - 1) * spacing_x + rx_max + 0.3)
ylims!(ax, -(nrows - 1) * spacing_y - ry_max - 0.55, ry_max + 0.3)

for i in 1:n
    chernoffface!(ax, centers[i][1], centers[i][2];
        face_width    = norm["Face width"][i],
        face_height   = norm["Face height"][i],
        eye_size      = norm["Eye size"][i],
        eye_spacing   = norm["Eye spacing"][i],
        eyebrow_slant = norm["Eyebrow slant"][i],
        nose_length   = norm["Nose length"][i],
        mouth_curve   = norm["Mouth curvature"][i],
        mouth_width   = norm["Mouth width"][i],
        facecolor     = ELEVATED_BG,
        outlinecolor  = BRAND,
        outlinewidth  = 3.0,
        ink           = INK,
        ink_soft      = INK_SOFT,
        label         = df[i, PATIENT],
        labelcolor    = INK_SOFT,
        labelsize     = 16,
    )
end

# Key: which variable drives which facial feature (two columns of four)
key = GridLayout(fig[2, 1]; tellwidth = false)
for (c, rng) in enumerate((1:4, 5:8))
    Label(key[1, c], join(["$(feature_order[k]) ← $(features[feature_order[k]])" for k in rng], "\n");
          color = INK_SOFT, fontsize = 17, halign = :left, justification = :left,
          tellwidth = true)
end
colgap!(key, 40)
rowgap!(fig.layout, 6)

# --- Save -----------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
