# anyplot.ai
# rose-basic: Basic Rose Chart
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-07-25

using CairoMakie
using Colors
using DataFrames
using Random

Random.seed!(42)

# --- Theme tokens -----------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns
const MONTH = "Month"                  # role: category
const RAINFALL = "Rainfall (mm)"       # role: value

# Data
# Monthly rainfall for a temperate coastal city: wetter autumn/winter,
# drier summer, a natural 12-month cycle.
Random.seed!(42)
base_rainfall_mm = [82, 68, 74, 58, 52, 41, 33, 38, 54, 71, 88, 95]
df = DataFrame(
    MONTH => ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
    RAINFALL => base_rainfall_mm .+ randn(length(base_rainfall_mm)) .* 4,
)

# Plot
months = unique(df[!, MONTH])
n_months = length(months)
rainfall_mm = coalesce.(df[!, RAINFALL], NaN)  # a missing month draws as a gap
fig = Figure(
    size            = (1200, 1200),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = PolarAxis(
    fig[1, 1];
    theta_0             = -pi / 2,  # January starts at 12 o'clock
    direction           = -1,       # clockwise, matching calendar order
    backgroundcolor     = PAGE_BG,
    title               = "Monthly Rainfall · rose-basic · julia · makie · anyplot.ai",
    titlesize           = 20,
    titlecolor          = INK,
    thetaticks          = (range(0, 2pi, length = n_months + 1)[1:n_months], months),
    thetaticklabelsize  = 14,
    thetaticklabelcolor = INK_SOFT,
    thetagridvisible    = false,
    rticks              = 40:20:100,
    rtickformat         = vs -> ["$(round(Int, v)) mm" for v in vs],
    rtickangle          = 13pi / 12,  # Jul–Aug gap: the driest wedges, so the labels sit beyond their tips
    rticklabelsize      = 15,
    rticklabelcolor     = INK_SOFT,
    rgridvisible        = true,
    rgridcolor          = RGBAf(INK.r, INK.g, INK.b, 0.15),
    rgridwidth          = 1,
    spinecolor          = INK_SOFT,
    spinewidth          = 1,
    rlimits             = (0, maximum(filter(!isnan, rainfall_mm)) * 1.13),
)

# Equal-angle wedges, radius proportional to value — filled with `band!`
# since it (unlike `poly!`) respects the PolarAxis per-vertex transform
# and traces a true curved arc rather than a straight-edged rectangle.
# Fill alpha is ramped by value (the spec's "varying saturation" option).
theta = range(0, 2pi, length = n_months + 1)[1:n_months]
half_width = (2pi / n_months) * 0.9 / 2
n_arc_samples = 40
rmin, rmax = extrema(filter(!isnan, rainfall_mm))

for (t, rv) in zip(theta, rainfall_mm)
    ts = collect(range(t - half_width, t + half_width, length = n_arc_samples))
    alpha = 0.55 + 0.45 * (rv - rmin) / (rmax - rmin)
    wedge_color = RGBAf(IMPRINT_PALETTE[1].r, IMPRINT_PALETTE[1].g, IMPRINT_PALETTE[1].b, alpha)
    band!(
        ax, ts, zeros(n_arc_samples), fill(rv, n_arc_samples);
        color = wedge_color,
    )
end

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
