# anyplot.ai
# pdp-basic: Partial Dependence Plot
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: pending | Updated: 2026-12-18

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics

# --- Theme tokens -----------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette — 8 hues, theme-independent
const IMPRINT_PALETTE = [
    colorant"#009E73",  # 1 — brand green, ALWAYS first series
    colorant"#C475FD", colorant"#4467A3", colorant"#BD8233", colorant"#AE3030",
    colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const FEATURE = "Square Footage"                         # role: feature_values
const PDP     = "Partial Dependence on Price (\$K)"      # role: partial_dependence
const LOWER   = "ci_lower"                               # role: ci_lower
const UPPER   = "ci_upper"                               # role: ci_upper

# Data: replace this block with your own table, for example df = CSV.read("pdp.csv", DataFrame)
# Partial dependence of a gradient-boosting home-price model on square
# footage, centered at zero: steep gains for small homes, saturating later.
Random.seed!(42)
sqft = collect(range(500.0, 4000.0, length = 80))
raw_effect = 95.0 .* log.(sqft ./ 500.0)
effect = raw_effect .- mean(raw_effect)
# Prediction variability is tightest near 1,800 sqft, where most training homes sit, and widens at the extremes
band_width = 8.0 .+ 42.0 .* (1.0 .- exp.(-((sqft .- 1800.0) .^ 2) ./ (2 * 900.0^2)))
df = DataFrame(
    FEATURE => sqft,
    PDP     => effect,
    LOWER   => effect .- band_width,
    UPPER   => effect .+ band_width,
)

# Plot: reads only df and the constants above
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "pdp-basic · julia · makie · anyplot.ai",
    titlesize          = 26,
    titlecolor         = INK,
    xlabel             = FEATURE,
    ylabel             = PDP * ", centered at zero",
    xlabelsize         = 16,
    ylabelsize         = 16,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticklabelsize     = 13,
    yticklabelsize     = 13,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridvisible       = false,
    ygridvisible       = true,
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.12),
)

hlines!(ax, [0.0]; color = INK_SOFT, linewidth = 1.5, linestyle = :dash)

x = coalesce.(df[!, FEATURE], NaN)
band!(ax, x, coalesce.(df[!, LOWER], NaN), coalesce.(df[!, UPPER], NaN); color = (IMPRINT_PALETTE[1], 0.18), label = "Variability band")
lines!(ax, x, coalesce.(df[!, PDP], NaN); color = IMPRINT_PALETTE[1], linewidth = 3.5, label = "Partial dependence")

axislegend(
    ax;
    position        = :lt,
    labelsize       = 16,
    labelcolor      = INK,
    backgroundcolor = PAGE_BG,
    framecolor      = INK_SOFT,
    framewidth      = 1,
    patchsize       = (32, 16),
    padding         = (12, 12, 8, 8),
)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
