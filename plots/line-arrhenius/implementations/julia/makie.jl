# anyplot.ai
# line-arrhenius: Arrhenius Plot for Reaction Kinetics
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-08

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics
using Printf

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Physical constant
const R_GAS = 8.314  # J mol⁻¹ K⁻¹

# Columns: set these to your table's column names
const TEMPERATURE = "Temperature (K)"      # role: temperature_K
const RATE_CONST  = "Rate constant k (s⁻¹)" # role: rate_constant_k

# Data: first-order thermal decomposition, k = A * exp(-Ea / R / T), Ea = 80 kJ/mol, A = 1e10 s⁻¹
Random.seed!(42)
temperatures_K = [300.0, 330.0, 360.0, 400.0, 440.0, 480.0, 520.0, 560.0, 600.0]
k_ideal        = 1.0e10 .* exp.(-80_000.0 ./ (R_GAS .* temperatures_K))
df = DataFrame(
    TEMPERATURE => temperatures_K,
    RATE_CONST  => k_ideal .* (1.0 .+ 0.04 .* randn(length(temperatures_K))),
)

# Plot: reads only df and the constants above
# Arrhenius linearisation: x = 1000/T (avoids tiny tick numbers), y = ln(k)
rows         = dropmissing(df, [TEMPERATURE, RATE_CONST])
temps        = rows[!, TEMPERATURE]
inv_T_scaled = 1000.0 ./ temps
ln_k         = log.(rows[!, RATE_CONST])

# Linear regression: ln(k) = slope * (1000/T) + intercept
x_bar     = mean(inv_T_scaled)
y_bar     = mean(ln_k)
Sxx       = sum((inv_T_scaled .- x_bar) .^ 2)
slope     = sum((inv_T_scaled .- x_bar) .* (ln_k .- y_bar)) / Sxx
intercept = y_bar - slope * x_bar

ln_k_fit = slope .* inv_T_scaled .+ intercept
sse      = sum((ln_k .- ln_k_fit) .^ 2)
r_sq     = 1.0 - sse / sum((ln_k .- y_bar) .^ 2)

# Since x = 1000/T, slope × 1000 = -Ea/R
ea_kJmol = -slope * R_GAS

# Regression line, extended slightly beyond the data
margin = 0.08 * (maximum(inv_T_scaled) - minimum(inv_T_scaled))
x_fit  = collect(range(minimum(inv_T_scaled) - margin,
                       maximum(inv_T_scaled) + margin; length = 200))
y_fit  = slope .* x_fit .+ intercept

# 95% confidence band (t_{0.975, df=7} = 2.365)
n_pts   = length(inv_T_scaled)
s2      = sse / (n_pts - 2)
t_crit  = 2.365
se_band = sqrt.(s2 .* (1.0 / n_pts .+ (x_fit .- x_bar) .^ 2 ./ Sxx))
y_upper = y_fit .+ t_crit .* se_band
y_lower = y_fit .- t_crit .* se_band

# Secondary-axis temperatures: round values inside the measured range
top_T = [t for t in 50.0:50.0:2000.0 if minimum(temps) <= t <= maximum(temps)]

title_str  = "line-arrhenius · julia · makie · anyplot.ai"
title_size = length(title_str) > 67 ? max(14, round(Int, 20 * 67 / length(title_str))) : 20

fig = Figure(
    size            = (1200, 1200),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    xlabel             = "10³/T  (K⁻¹)",
    ylabel             = "ln(k)",
    xlabelsize         = 18,
    ylabelsize         = 18,
    xticklabelsize     = 15,
    yticklabelsize     = 15,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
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
    xminorgridvisible  = false,
    yminorgridvisible  = false,
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.12),
    xticks             = LinearTicks(5),
)

# True secondary x-axis: temperature reference in K (overlapping Axis at top)
ax_top = Axis(
    fig[1, 1];
    title              = title_str,
    titlesize          = title_size,
    titlecolor         = INK,
    titlegap           = 10,
    xaxisposition      = :top,
    yaxisposition      = :right,
    backgroundcolor    = :transparent,
    topspinevisible    = true,
    topspinecolor      = INK_SOFT,
    bottomspinevisible = false,
    leftspinevisible   = false,
    rightspinevisible  = false,
    xgridvisible       = false,
    ygridvisible       = false,
    yticksvisible      = false,
    yticklabelsvisible = false,
    xlabel             = TEMPERATURE,
    xlabelsize         = 16,
    xlabelcolor        = INK_SOFT,
    xticklabelsize     = 13,
    xticklabelcolor    = INK_SOFT,
    xtickcolor         = INK_SOFT,
    xticks             = (1000.0 ./ top_T, [string(round(Int, t)) for t in top_T]),
)
linkxaxes!(ax, ax_top)
linkyaxes!(ax, ax_top)

# Confidence band
band!(ax, x_fit, y_lower, y_upper;
    color = (IMPRINT_PALETTE[3], 0.15),
)

# Regression line (drawn before markers so they render on top)
lines!(ax, x_fit, y_fit;
    color     = IMPRINT_PALETTE[3],
    linewidth = 3,
    linestyle = :dash,
    label     = "Linear fit (Arrhenius)",
)

# Experimental data points
scatter!(ax, inv_T_scaled, ln_k;
    color       = IMPRINT_PALETTE[1],
    markersize  = 16,
    strokewidth = 1.5,
    strokecolor = PAGE_BG,
    label       = "Measured k(T)",
)

# Annotation: kinetic parameters, lower-left corner
x_range = maximum(inv_T_scaled) - minimum(inv_T_scaled)
y_range = maximum(ln_k) - minimum(ln_k)

x_note = x_bar + 0.04 * x_range
text!(ax, x_note, slope * x_note + intercept + 0.04 * y_range;
    text     = @sprintf("slope = -Ea/R = %d K\nEa = %.1f kJ mol⁻¹\nR² = %.4f",
                   round(Int, slope * 1000.0), ea_kJmol, r_sq),
    color    = INK,
    fontsize = 15,
    align    = (:left, :bottom),
)

axislegend(ax;
    position        = :rt,
    labelsize       = 15,
    framevisible    = true,
    framecolor      = INK_SOFT,
    backgroundcolor = ELEVATED_BG,
    labelcolor      = INK,
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
