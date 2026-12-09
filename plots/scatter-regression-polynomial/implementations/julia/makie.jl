# anyplot.ai
# scatter-regression-polynomial: Scatter Plot with Polynomial Regression
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 85/100 | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics

# Theme tokens
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
const BRAND = IMPRINT_PALETTE[1]
const FIT_COLOR = IMPRINT_PALETTE[2]

# Constants
const DEGREE = 2  # quadratic fit, the spec's default

# Columns: set these to your table's column names
const DISTANCE = "Horizontal Distance (m)"  # role: x
const HEIGHT = "Height (m)"                 # role: y

# Data: replace this block with your own table, for example df = CSV.read("shots.csv", DataFrame)
Random.seed!(42)
n_shots = 90
distance_m = sort(rand(n_shots) .* 55.0)
height_true_m = -0.028 .* distance_m .^ 2 .+ 2.0 .* distance_m
df = DataFrame(DISTANCE => distance_m, HEIGHT => height_true_m .+ randn(n_shots) .* 1.3)

# Plot: reads only df and the constants above
rows = dropmissing(df, [DISTANCE, HEIGHT])
x = Float64.(rows[!, DISTANCE])
y = Float64.(rows[!, HEIGHT])
n = length(x)

# Least-squares polynomial fit (Vandermonde design)
design(v) = hcat((v .^ p for p in 0:DEGREE)...)
X = design(x)
coeffs = X \ y
residuals = y .- X * coeffs
sse = sum(residuals .^ 2)
sst = sum((y .- mean(y)) .^ 2)
r_squared = 1 - sse / sst
mse = sse / (n - (DEGREE + 1))
xtx = X' * X

x_grid = collect(range(minimum(x), maximum(x), length = 200))
X_grid = design(x_grid)
y_grid = X_grid * coeffs
se_grid = [sqrt(mse * (X_grid[i, :]' * (xtx \ X_grid[i, :]))) for i in 1:size(X_grid, 1)]
y_lower = y_grid .- 1.96 .* se_grid
y_upper = y_grid .+ 1.96 .* se_grid

# Equation + goodness-of-fit annotation
terms = join(
    [
        string(coeffs[i + 1] >= 0 ? (i == DEGREE ? "" : "+ ") : (i == DEGREE ? "-" : "- "),
               abs(round(coeffs[i + 1], digits = 4)), i == 0 ? "" : (i == 1 ? "x" : "x^$i"))
        for i in DEGREE:-1:0
    ], " ")
eqn_text = "ŷ = " * replace(terms, "x^2" => "x²") * "\nR² = $(round(r_squared, digits = 3))"

title_str = "Projectile Motion · scatter-regression-polynomial · julia · makie · anyplot.ai"
title_fontsize = max(18, round(Int, 32 * 67 / length(title_str)))

fig = Figure(
    size = (1600, 900),
    fontsize = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title = title_str,
    titlesize = title_fontsize,
    titlecolor = INK,
    xlabel = DISTANCE,
    ylabel = HEIGHT,
    xlabelsize = 14,
    ylabelsize = 14,
    xlabelcolor = INK,
    ylabelcolor = INK,
    xticklabelsize = 12,
    yticklabelsize = 12,
    xticklabelcolor = INK_SOFT,
    yticklabelcolor = INK_SOFT,
    xtickcolor = INK_SOFT,
    ytickcolor = INK_SOFT,
    backgroundcolor = PAGE_BG,
    topspinevisible = false,
    rightspinevisible = false,
    leftspinecolor = INK_SOFT,
    bottomspinecolor = INK_SOFT,
    xgridcolor = RGBAf(INK.r, INK.g, INK.b, 0.15),
    ygridcolor = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xminorgridvisible = false,
    yminorgridvisible = false,
)

band!(ax, x_grid, y_lower, y_upper;
      color = RGBAf(FIT_COLOR.r, FIT_COLOR.g, FIT_COLOR.b, 0.15),
      label = "95% confidence band")
scatter!(ax, x, y;
         color = BRAND, alpha = 0.65, markersize = 11,
         strokecolor = PAGE_BG, strokewidth = 0.5,
         label = "Measured height")
lines!(ax, x_grid, y_grid; color = FIT_COLOR, linewidth = 3.0, label = "Quadratic fit (degree $DEGREE)")

text!(ax, 0.97, 0.06, text = eqn_text, space = :relative,
      align = (:right, :bottom), fontsize = 13, color = INK)

axislegend(ax, position = :lt, framevisible = false, labelsize = 12, labelcolor = INK_SOFT)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
