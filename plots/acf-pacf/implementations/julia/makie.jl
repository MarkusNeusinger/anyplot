# anyplot.ai
# acf-pacf: Autocorrelation and Partial Autocorrelation (ACF/PACF) Plot
# Library: makie 0.22.10 | Julia 1.11.9
# Quality: pending | Created: 2026-06-10

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics

# Theme tokens
const THEME     = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG   = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK       = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT  = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
const MAX_LAG = 35  # lags shown, capped by the series length

# Columns: set these to your table's column names
const VALUE = "Monthly indicator value"  # role: value

# Data: replace this block with your own table, for example df = CSV.read("series.csv", DataFrame)
# AR(2) time series: x[t] = 0.7*x[t-1] + 0.2*x[t-2] + noise, so the PACF cuts off at lag 2
Random.seed!(42)
n_obs = 300
ar2 = zeros(n_obs)
ar2[1] = randn()
ar2[2] = 0.7 * ar2[1] + randn()
for t in 3:n_obs
    ar2[t] = 0.7 * ar2[t-1] + 0.2 * ar2[t-2] + randn()
end
df = DataFrame(VALUE => ar2)

# Plot: reads only df and the constants above
series  = Float64.(coalesce.(df[!, VALUE], NaN))
series  = series[.!isnan.(series)]
n       = length(series)
max_lag = min(MAX_LAG, n - 2)

# ACF (lags 0 through max_lag)
s_mean   = mean(series)
s_var    = sum((v - s_mean)^2 for v in series) / n
acf_vals = [sum((series[i] - s_mean) * (series[i-k] - s_mean) for i in (k+1):n) / (n * s_var)
            for k in 0:max_lag]

# PACF via Levinson-Durbin recursion
phi       = zeros(max_lag, max_lag)
phi[1, 1] = acf_vals[2]
pacf_vals = zeros(max_lag)
pacf_vals[1] = phi[1, 1]
for k in 2:max_lag
    numer = acf_vals[k + 1]
    denom = 1.0
    for j in 1:(k - 1)
        numer -= phi[k-1, j] * acf_vals[k - j + 1]
        denom -= phi[k-1, j] * acf_vals[j + 1]
    end
    phi[k, k] = numer / denom
    for j in 1:(k - 1)
        phi[k, j] = phi[k-1, j] - phi[k, k] * phi[k-1, k-j]
    end
    pacf_vals[k] = phi[k, k]
end

conf_bound = 1.96 / sqrt(n)
acf_lags   = Float64.(0:max_lag)
pacf_lags  = Float64.(1:max_lag)

# Stems as interleaved (base, tip) points per lag
acf_seg_x  = vcat([[lag, lag] for lag in acf_lags]...)
acf_seg_y  = vcat([[0.0, v] for v in acf_vals]...)
pacf_seg_x = vcat([[lag, lag] for lag in pacf_lags]...)
pacf_seg_y = vcat([[0.0, v] for v in pacf_vals]...)

# PACF: lags beyond the confidence bound in full green, the rest muted (same hue, lower opacity)
GREEN_FULL  = IMPRINT_PALETTE[1]
GREEN_MUTED = RGBAf(GREEN_FULL.r, GREEN_FULL.g, GREEN_FULL.b, 0.38f0)
pacf_sig    = abs.(pacf_vals) .> conf_bound
pacf_colors = [sig ? GREEN_FULL : GREEN_MUTED for sig in pacf_sig]

# Figure
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

# ACF axis (top)
ax_acf = Axis(
    fig[1, 1];
    title             = "AR(2) Process · acf-pacf · julia · makie · anyplot.ai",
    titlesize         = 20,
    titlecolor        = INK,
    ylabel            = "ACF",
    ylabelsize        = 14,
    ylabelcolor       = INK,
    xticklabelsize    = 12,
    yticklabelsize    = 12,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    xgridvisible      = false,
    ygridvisible      = true,
    ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.12f0),
)

# PACF axis (bottom)
ax_pacf = Axis(
    fig[2, 1];
    xlabel            = "Lag",
    ylabel            = "PACF",
    xlabelsize        = 14,
    ylabelsize        = 14,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    xticklabelsize    = 12,
    yticklabelsize    = 12,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    xgridvisible      = false,
    ygridvisible      = true,
    ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.12f0),
)

linkxaxes!(ax_acf, ax_pacf)
ax_acf.xticklabelsvisible = false
ax_acf.xlabelvisible      = false

# ACF stems, tips, and reference lines
linesegments!(ax_acf, acf_seg_x, acf_seg_y;
    color = GREEN_FULL, linewidth = 2.0)
scatter!(ax_acf, acf_lags, acf_vals;
    color = GREEN_FULL, markersize = 8, strokewidth = 0)
hlines!(ax_acf, [0.0]; color = INK_SOFT, linewidth = 1.0)
hlines!(ax_acf, [conf_bound, -conf_bound];
    color = INK_SOFT, linestyle = :dash, linewidth = 1.5)

# PACF stems and tips, one colour and width per lag
linesegments!(ax_pacf, pacf_seg_x, pacf_seg_y;
    color = repeat(pacf_colors; inner = 2), linewidth = repeat([sig ? 2.5 : 1.5 for sig in pacf_sig]; inner = 2))
scatter!(ax_pacf, pacf_lags, pacf_vals;
    color = pacf_colors, markersize = [sig ? 9 : 7 for sig in pacf_sig], strokewidth = 0)
hlines!(ax_pacf, [0.0]; color = INK_SOFT, linewidth = 1.0)
hlines!(ax_pacf, [conf_bound, -conf_bound];
    color = INK_SOFT, linestyle = :dash, linewidth = 1.5)

rowgap!(fig.layout, 1, 20)

save("plot-$(THEME).png", fig; px_per_unit = 2)
