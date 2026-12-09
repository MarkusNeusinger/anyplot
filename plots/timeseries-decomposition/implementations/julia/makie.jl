# anyplot.ai
# timeseries-decomposition: Time Series Decomposition Plot
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 85/100 | Updated: 2026-12-09

using CairoMakie
using Colors
using Random
using Statistics
using Dates
using DataFrames

Random.seed!(42)

# --- Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome") --
THEME     = get(ENV, "ANYPLOT_THEME", "light")
PAGE_BG   = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
INK       = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
INK_SOFT  = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
INK_MUTED = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"

# Imprint palette (see prompts/default-style-guide.md "Categorical Palette")
IMPRINT_PALETTE = [
    colorant"#009E73",  # 1 — brand green (Original)
    colorant"#C475FD",  # 2 — lavender (Trend)
    colorant"#4467A3",  # 3 — blue (Seasonal)
]

# Columns: set these to your table's column names
const DATE  = "Date"                    # role: date
const SALES = "Sales (thousand USD)"    # role: value
const PERIOD = 12                       # seasonal period, in rows (monthly data, yearly cycle)

# Data: replace this block with your own table, for example df = CSV.read("sales.csv", DataFrame)
Random.seed!(42)
n_months = 9 * 12
t        = collect(1:n_months)
df = DataFrame(
    DATE  => [Date(2019, 1, 1) + Month(i) for i in 0:(n_months - 1)],
    SALES => 240.0 .+ 3.4 .* t .+ 42.0 .* sin.(2π .* t ./ PERIOD) .+ 14.0 .* sin.(4π .* t ./ PERIOD) .+ 11.0 .* randn(n_months),
)

# Plot: reads only df and the constants above
# --- Decomposition: classical additive, centered 2xN moving average -------
dates    = df[!, DATE]
sales    = coalesce.(df[!, SALES], NaN)
n_months = length(sales)
xs       = collect(1:n_months)
period   = PERIOD
half     = period ÷ 2
trend = fill(NaN, n_months)
for i in (half + 1):(n_months - half)
    window   = sales[(i - half):(i + half)]
    trend[i] = (sum(window) - 0.5 * window[1] - 0.5 * window[end]) / period
end

detrended    = sales .- trend
seasonal_avg = zeros(period)
for m in 1:period
    vals = Float64[detrended[i] for i in 1:n_months if !isnan(detrended[i]) && ((i - 1) % period + 1) == m]
    seasonal_avg[m] = isempty(vals) ? 0.0 : mean(vals)
end
seasonal_avg .-= mean(seasonal_avg)
seasonal = [seasonal_avg[(i - 1) % period + 1] for i in 1:n_months]
residual = sales .- trend .- seasonal
valid    = .!isnan.(residual)

# --- Title (fontsize scaled per prompts/plot-generator.md formula) --------
title_text     = "Monthly Retail Sales · timeseries-decomposition · julia · makie · anyplot.ai"
title_fontsize = length(title_text) > 67 ? round(Int, 23 * 67 / length(title_text)) : 23

# --- Figure -----------------------------------------------------------------
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

Label(fig[0, 0:1], title_text; fontsize = title_fontsize, color = INK, font = :bold)
Label(fig[1:4, 0], SALES; rotation = pi / 2, color = INK_SOFT,
      fontsize = 13, tellheight = false)

year_ticks  = findall(d -> month(d) == 1, dates)
year_labels = string.(year.(dates[year_ticks]))
grid_light  = RGBAf(INK.r, INK.g, INK.b, 0.12)

ax_original = Axis(
    fig[1, 1];
    title = "Original", titlealign = :left, titlesize = 16, titlecolor = INK,
    backgroundcolor = PAGE_BG,
    yticklabelcolor = INK_SOFT, xticklabelcolor = INK_SOFT,
    topspinevisible = false, rightspinevisible = false,
    leftspinecolor = INK_SOFT, bottomspinecolor = INK_SOFT,
    xgridcolor = grid_light, ygridcolor = grid_light,
    xticks = (year_ticks, year_labels), xticklabelsvisible = false, xticksvisible = false,
)
ax_trend = Axis(
    fig[2, 1];
    title = "Trend", titlealign = :left, titlesize = 16, titlecolor = INK,
    backgroundcolor = PAGE_BG,
    yticklabelcolor = INK_SOFT, xticklabelcolor = INK_SOFT,
    topspinevisible = false, rightspinevisible = false,
    leftspinecolor = INK_SOFT, bottomspinecolor = INK_SOFT,
    xgridcolor = grid_light, ygridcolor = grid_light,
    xticks = (year_ticks, year_labels), xticklabelsvisible = false, xticksvisible = false,
)
ax_seasonal = Axis(
    fig[3, 1];
    title = "Seasonal", titlealign = :left, titlesize = 16, titlecolor = INK,
    backgroundcolor = PAGE_BG,
    yticklabelcolor = INK_SOFT, xticklabelcolor = INK_SOFT,
    topspinevisible = false, rightspinevisible = false,
    leftspinecolor = INK_SOFT, bottomspinecolor = INK_SOFT,
    xgridcolor = grid_light, ygridcolor = grid_light,
    xticks = (year_ticks, year_labels), xticklabelsvisible = false, xticksvisible = false,
)
ax_residual = Axis(
    fig[4, 1];
    title = "Residual", titlealign = :left, titlesize = 16, titlecolor = INK,
    xlabel = DATE, xlabelcolor = INK,
    backgroundcolor = PAGE_BG,
    yticklabelcolor = INK_SOFT, xticklabelcolor = INK_SOFT,
    topspinevisible = false, rightspinevisible = false,
    leftspinecolor = INK_SOFT, bottomspinecolor = INK_SOFT,
    xgridcolor = grid_light, ygridcolor = grid_light,
    xticks = (year_ticks, year_labels), xticklabelsvisible = true, xticksvisible = true,
)

lines!(ax_original, xs, sales; color = IMPRINT_PALETTE[1], linewidth = 2.5)
lines!(ax_trend, xs, trend; color = IMPRINT_PALETTE[2], linewidth = 2.5)
lines!(ax_seasonal, xs, seasonal; color = IMPRINT_PALETTE[3], linewidth = 2.5)

hlines!(ax_residual, [0.0]; color = INK_SOFT, linewidth = 1, linestyle = :dash)
for (xi, yi) in zip(xs[valid], residual[valid])
    lines!(ax_residual, [xi, xi], [0.0, yi]; color = INK_MUTED, linewidth = 1.3)
end
scatter!(ax_residual, xs[valid], residual[valid]; color = INK_MUTED, markersize = 7, strokewidth = 0)

linkxaxes!(ax_original, ax_trend, ax_seasonal, ax_residual)
rowgap!(fig.layout, 8)
colgap!(fig.layout, 10)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
