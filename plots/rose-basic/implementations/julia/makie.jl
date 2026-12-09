# anyplot.ai
# rose-basic: Basic Rose Chart
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-07-25

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens -----------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# --- Columns ----------------------------------------------------------------
const MONTH = "Month"                 # role: category
const RAINFALL = "Rainfall (mm)"      # role: value

# Data
# Monthly rainfall for a temperate coastal city: wetter autumn/winter,
# drier summer, a natural 12-month cycle where the circular layout maps
# directly onto the calendar.
Random.seed!(42)
base_rainfall_mm = [82, 68, 74, 58, 52, 41, 33, 38, 54, 71, 88, 95]
df = DataFrame(
    MONTH => ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
    RAINFALL => base_rainfall_mm .+ randn(length(base_rainfall_mm)) .* 4,
)

# Plot
months = df[!, MONTH]
values = df[!, RAINFALL]
n_months = length(months)

fig = Figure(
    size            = (1200, 1200),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = PolarAxis(
    fig[1, 1];
    theta_0             = -pi / 2,  # first category at 12 o'clock
    direction           = -1,       # clockwise, matching calendar order
    backgroundcolor     = PAGE_BG,
    title               = "Monthly Rainfall · rose-basic · julia · makie · anyplot.ai",
    titlesize           = 24,
    titlecolor          = INK,
    thetaticks          = (range(0, 2pi, length = n_months + 1)[1:n_months], months),
    thetaticklabelsize  = 18,
    thetaticklabelcolor = INK_SOFT,
    thetagridvisible    = false,
    rtickformat         = vs -> ["$(round(Int, v)) mm" for v in vs],
    rtickangle          = 13pi / 12,  # gap between the two driest wedges, keeps labels off the tall wedges
    rticklabelsize      = 16,
    rticklabelcolor     = INK_SOFT,
    rgridvisible        = true,
    rgridcolor          = RGBAf(INK.r, INK.g, INK.b, 0.2),
    rgridwidth          = 1,
    spinecolor          = INK_SOFT,
    spinewidth          = 1,
    rlimits             = (0, maximum(skipmissing(values)) * 1.12),
)

# Equal-angle wedges, radius proportional to value, filled with `band!`
# since it (unlike `poly!`) respects the PolarAxis per-vertex transform
# and traces a true curved arc. The fill alpha varies with the value (the
# spec's "single color with varying saturation" option).
theta = range(0, 2pi, length = n_months + 1)[1:n_months]
half_width = (2pi / n_months) * 0.8 / 2
n_arc_samples = 40
vmin, vmax = extrema(skipmissing(values))

for (t, v) in zip(theta, values)
    ismissing(v) && continue  # a missing value leaves its wedge empty
    ts = collect(range(t - half_width, t + half_width, length = n_arc_samples))
    alpha = 0.7 + 0.3 * (v - vmin) / max(vmax - vmin, eps())
    band!(
        ax, ts, zeros(n_arc_samples), fill(v, n_arc_samples);
        color = RGBAf(IMPRINT_PALETTE[1].r, IMPRINT_PALETTE[1].g, IMPRINT_PALETTE[1].b, alpha),
    )
end

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
