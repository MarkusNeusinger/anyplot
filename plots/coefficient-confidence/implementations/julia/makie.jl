# anyplot.ai
# coefficient-confidence: Coefficient Plot with Confidence Intervals
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-01

using CairoMakie
using Colors
using DataFrames
using Random
using Printf

# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
const THEME     = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG   = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK       = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT  = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"
# Imprint palette position 1 — significant coefficients
const BRAND     = colorant"#009E73"

# Columns: set these to your table's column names
const VARIABLE    = "Variable"                 # role: variable
const COEFFICIENT = "Coefficient estimate"     # role: coefficient
const CI_LOWER    = "CI lower"                 # role: ci_lower
const CI_UPPER    = "CI upper"                 # role: ci_upper

# Data: replace this block with your own table, for example df = CSV.read("coefficients.csv", DataFrame)
# Coefficients from a multiple linear regression predicting housing sale price
# (thousands of USD), controlling for all other predictors.
Random.seed!(42)
coefficients = [45.2, -12.6, 18.7, 15.3, 9.8, 8.1, 6.4, -3.2, -2.1]
standard_errors = 0.28 .* abs.(coefficients) .+ 1.2 .+ 2.0 .* rand(length(coefficients))
df = DataFrame(
    VARIABLE => [
        "Square Footage (per 100 sq ft)", "Distance to Downtown (mi)", "Bathrooms", "School Rating",
        "Garage Spaces", "Renovated (Y/N)", "Lot Size (acres)", "Bedrooms", "Age (years)",
    ],
    COEFFICIENT => coefficients,
    CI_LOWER => coefficients .- 1.96 .* standard_errors,
    CI_UPPER => coefficients .+ 1.96 .* standard_errors,
)
# Order by coefficient magnitude, largest effect first (drawn at the top)
df = df[sortperm(abs.(df[!, COEFFICIENT]), rev = true), :]

# Plot: reads only df and the constants above
rows = dropmissing(df, [VARIABLE, COEFFICIENT, CI_LOWER, CI_UPPER])
variables = rows[!, VARIABLE]
estimates = rows[!, COEFFICIENT]
lower = rows[!, CI_LOWER]
upper = rows[!, CI_UPPER]
significant = .!((lower .<= 0) .& (0 .<= upper))
n = length(variables)
y_positions = collect(n:-1:1)
point_colors = [sig ? BRAND : INK_MUTED for sig in significant]
span = maximum(upper) - minimum(lower)

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "coefficient-confidence · julia · makie · anyplot.ai",
    titlesize         = 24,
    titlecolor        = INK,
    xlabel            = "Coefficient Estimate (Δ Sale Price, \$ thousands)",
    xlabelsize        = 18,
    xlabelcolor       = INK,
    xticklabelsize    = 16,
    xticklabelcolor   = INK_SOFT,
    yticks            = (y_positions, variables),
    yticklabelsize    = 16,
    yticklabelcolor   = INK_SOFT,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinevisible  = false,
    bottomspinecolor  = INK_SOFT,
    xgridvisible      = true,
    ygridvisible      = false,
    xgridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.15),
)

vlines!(ax, [0.0]; color = INK_SOFT, linestyle = :dash, linewidth = 2)

# rangebars! draws directly from the lower to the upper bound.
rangebars!(
    ax, y_positions, lower, upper;
    direction = :x, color = point_colors, whiskerwidth = 14, linewidth = 3,
)
scatter!(
    ax, estimates, y_positions;
    color = point_colors, markersize = 22, strokewidth = 1.5, strokecolor = PAGE_BG,
)

# Value labels on the outward side of each CI (away from the zero line), so
# they never collide with the reference line.
pos_mask = estimates .>= 0
neg_mask = .!pos_mask
text!(
    ax, upper[pos_mask] .+ 0.02 .* span, y_positions[pos_mask];
    text = [@sprintf("%+.1f", c) for c in estimates[pos_mask]],
    color = point_colors[pos_mask], fontsize = 15, align = (:left, :center),
)
text!(
    ax, lower[neg_mask] .- 0.02 .* span, y_positions[neg_mask];
    text = [@sprintf("%+.1f", c) for c in estimates[neg_mask]],
    color = point_colors[neg_mask], fontsize = 15, align = (:right, :center),
)

# Legend — semantic mapping must be explicit per style guide
elem_sig = MarkerElement(color = BRAND, marker = :circle, markersize = 22, strokewidth = 1.5, strokecolor = PAGE_BG)
elem_ns  = MarkerElement(color = INK_MUTED, marker = :circle, markersize = 22, strokewidth = 1.5, strokecolor = PAGE_BG)
axislegend(
    ax, [elem_sig, elem_ns], ["Significant (95% CI excludes zero)", "Not significant"];
    position = :rb, labelcolor = INK_SOFT, labelsize = 15,
    backgroundcolor = ELEVATED_BG, framevisible = false,
)

xlims!(ax, minimum(lower) - 0.1 * span, maximum(upper) + 0.12 * span)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
