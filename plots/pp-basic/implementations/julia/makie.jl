# anyplot.ai
# pp-basic: Probability-Probability (P-P) Plot
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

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

# Columns: set these to your table's column names
const THICKNESS = "Coating thickness (µm)"  # role: observed
const REFERENCE = "Theoretical distribution"  # role: theoretical_distribution

# Data: replace this block with your own table, for example df = CSV.read("measurements.csv", DataFrame)
# Process measurements with a right-skewed tail: 85% from a normal base, 15% with a positive boost
Random.seed!(42)
n_obs = 200
base_measurements = 50.0 .+ 8.0 .* randn(n_obs)
boost_flags       = Float64.(rand(n_obs) .< 0.15)
boost_amounts     = 20.0 .+ 5.0 .* abs.(randn(n_obs))
df = DataFrame(
    THICKNESS => base_measurements .+ boost_flags .* boost_amounts,
    REFERENCE => fill("normal", n_obs),
)

# Plot: reads only df and the constants above
values = collect(skipmissing(df[!, THICKNESS]))
n      = length(values)

# Standardise with the fitted mean and spread to compare against N(0, 1)
sorted_z = sort((values .- mean(values)) ./ std(values))

# Empirical CDF at Hazen plotting positions (i - 0.5) / n
empirical_cdf = [(i - 0.5) / n for i in 1:n]

# Theoretical normal CDF: Abramowitz & Stegun 26.2.17 rational approximation (error <= 7.5e-8)
abs_z    = abs.(sorted_z)
t_coeff  = 1.0 ./ (1.0 .+ 0.2316419 .* abs_z)
poly_val = t_coeff .* (0.319381530 .+ t_coeff .* (
           -0.356563782 .+ t_coeff .* (
            1.781477937 .+ t_coeff .* (
           -1.821255978 .+ t_coeff .* 1.330274429))))
p_upper         = 1.0 .- (1.0 / sqrt(2π)) .* exp.(-abs_z .^ 2 ./ 2.0) .* poly_val
theoretical_cdf = ifelse.(sorted_z .>= 0.0, p_upper, 1.0 .- p_upper)

# 95% Kolmogorov-Smirnov envelope half-width: 1.36 / sqrt(n)
delta  = 1.36 / sqrt(n)
xs_vec = collect(range(0.0, 1.0, length = 200))

fig = Figure(
    size            = (1200, 1200),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "pp-basic · julia · makie · anyplot.ai",
    titlesize         = 24,
    titlecolor        = INK,
    xlabel            = "Theoretical cumulative probability ($(first(df[!, REFERENCE])))",
    ylabel            = "Empirical cumulative probability",
    xlabelsize        = 18,
    ylabelsize        = 18,
    xticklabelsize    = 15,
    yticklabelsize    = 15,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    xgridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.12),
    ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.12),
    xminorgridvisible = false,
    yminorgridvisible = false,
    aspect            = AxisAspect(1),
    limits            = (0.0, 1.0, 0.0, 1.0),
    xticks            = 0.0:0.1:1.0,
    yticks            = 0.0:0.1:1.0,
)

# Faint 95% KS envelope around the diagonal
band!(ax, xs_vec, clamp.(xs_vec .- delta, 0.0, 1.0), clamp.(xs_vec .+ delta, 0.0, 1.0);
    color = RGBAf(INK.r, INK.g, INK.b, 0.12),
)

# 45-degree reference line of perfect fit
lines!(ax, [0.0, 1.0], [0.0, 1.0];
    color     = INK_SOFT,
    linewidth = 2.0,
    linestyle = :dash,
)

# One point per observation
scatter!(ax, theoretical_cdf, empirical_cdf;
    color       = IMPRINT_PALETTE[1],
    markersize  = 11,
    strokewidth = 0.5,
    strokecolor = PAGE_BG,
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
