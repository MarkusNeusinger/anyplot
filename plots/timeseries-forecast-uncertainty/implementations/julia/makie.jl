# anyplot.ai
# timeseries-forecast-uncertainty: Time Series Forecast with Uncertainty Band
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 85/100 | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random
using Dates

# --- Theme tokens -----------------------------------------------------------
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
const DATE     = "Date"           # role: date
const ACTUAL   = "Actual"         # role: actual
const FORECAST = "Forecast"       # role: forecast
const LOWER_80 = "Lower 80%"      # role: lower_80
const UPPER_80 = "Upper 80%"      # role: upper_80
const LOWER_95 = "Lower 95%"      # role: lower_95
const UPPER_95 = "Upper 95%"      # role: upper_95

# Data: replace this block with your own table, for example df = CSV.read("forecast.csv", DataFrame)
# Monthly sales, 3 years of history plus a 6-month forecast with 80/95% bands.
Random.seed!(42)
n_hist = 36
n_fcst = 6
n_total = n_hist + n_fcst

months = collect(0:(n_total - 1))
series = (1000.0 .+ 12.0 .* months) .+ 120.0 .* sin.(2π .* months ./ 12) .+ randn(n_total) .* 35.0

horizon = 1:n_fcst
spread_80 = 40.0 .+ 14.0 .* horizon
spread_95 = 65.0 .+ 22.0 .* horizon

actual = fill(NaN, n_total)
actual[1:n_hist] .= series[1:n_hist]

forecast = fill(NaN, n_total)
forecast[n_hist:n_total] .= series[n_hist:n_total]

lower_80 = fill(NaN, n_total)
upper_80 = fill(NaN, n_total)
lower_95 = fill(NaN, n_total)
upper_95 = fill(NaN, n_total)
lower_80[n_hist:n_total] .= [series[n_hist]; series[(n_hist + 1):n_total] .- spread_80]
upper_80[n_hist:n_total] .= [series[n_hist]; series[(n_hist + 1):n_total] .+ spread_80]
lower_95[n_hist:n_total] .= [series[n_hist]; series[(n_hist + 1):n_total] .- spread_95]
upper_95[n_hist:n_total] .= [series[n_hist]; series[(n_hist + 1):n_total] .+ spread_95]

df = DataFrame(
    DATE => [Date(2023, 1, 1) + Month(m) for m in months],
    ACTUAL => actual,
    FORECAST => forecast,
    LOWER_80 => lower_80,
    UPPER_80 => upper_80,
    LOWER_95 => lower_95,
    UPPER_95 => upper_95,
)

# Plot: reads only df and the constants above
x = Float64.(0:(nrow(df) - 1))
actual_y = coalesce.(df[!, ACTUAL], NaN)
forecast_y = coalesce.(df[!, FORECAST], NaN)
lo80 = coalesce.(df[!, LOWER_80], NaN)
hi80 = coalesce.(df[!, UPPER_80], NaN)
lo95 = coalesce.(df[!, LOWER_95], NaN)
hi95 = coalesce.(df[!, UPPER_95], NaN)

last_actual = findlast(!isnan, actual_y)
forecast_x = x[last_actual]
tick_idx = 1:6:nrow(df)
tick_labels = Dates.format.(df[tick_idx, DATE], "yyyy-mm")

FORECAST_COLOR = IMPRINT_PALETTE[2]

title_str = "timeseries-forecast-uncertainty · julia · makie · anyplot.ai"

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = title_str,
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = DATE,
    ylabel             = "Sales (units)",
    xlabelsize         = 14,
    ylabelsize         = 14,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticklabelsize     = 12,
    yticklabelsize     = 12,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xminorgridvisible  = false,
    yminorgridvisible  = false,
    xticks             = (x[tick_idx], tick_labels),
    xticklabelrotation = π / 6,
)

# Forecast start marker
vlines!(ax, [forecast_x]; color = INK_SOFT, linestyle = :dot, linewidth = 1.5)

# 95% band (lighter), then 80% band (darker) nested on top
band!(ax, x, lo95, hi95; color = (FORECAST_COLOR, 0.20), label = "95% interval")
band!(ax, x, lo80, hi80; color = (FORECAST_COLOR, 0.38), label = "80% interval")

# Thin edge strokes distinguish the 80%/95% band boundaries from each other
lines!(ax, x, lo95; color = (FORECAST_COLOR, 0.45), linewidth = 1, linestyle = :dash)
lines!(ax, x, hi95; color = (FORECAST_COLOR, 0.45), linewidth = 1, linestyle = :dash)
lines!(ax, x, lo80; color = (FORECAST_COLOR, 0.75), linewidth = 1)
lines!(ax, x, hi80; color = (FORECAST_COLOR, 0.75), linewidth = 1)

lines!(ax, x, actual_y; color = IMPRINT_PALETTE[1], linewidth = 3, label = "Historical")
lines!(ax, x, forecast_y; color = FORECAST_COLOR, linewidth = 3, linestyle = :dash, label = FORECAST)

# Callout labeling the historical/forecast transition point
y_max = maximum(filter(!isnan, vcat(actual_y, forecast_y, hi95)))
text!(
    ax, forecast_x, y_max;
    text     = "Forecast start",
    color    = INK_SOFT,
    fontsize = 11,
    align    = (:left, :top),
    offset   = (6, -2),
)

axislegend(ax; position = :lt, framevisible = false, labelcolor = INK_SOFT, labelsize = 12)

# --- Save ----------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
