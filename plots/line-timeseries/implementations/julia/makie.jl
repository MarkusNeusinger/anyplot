# anyplot.ai
# line-timeseries: Time Series Line Plot
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 82/100 | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Dates
using Random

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
const DATE = "Date"                    # role: date
const TEMPERATURE = "Temperature (°C)" # role: value

# Data: replace this block with your own table, for example df = CSV.read("temperature.csv", DataFrame)
Random.seed!(42)
n_days = 365
dates = Date(2024, 1, 1) .+ Day.(0:(n_days - 1))
day_index = Float64.(0:(n_days - 1))
df = DataFrame(
    DATE => dates,
    TEMPERATURE => 14.0 .+ 11.0 .* sin.(2π .* day_index ./ 365 .- (π / 2)) .+ randn(n_days) .* 2.2,
)

# Plot: reads only df and the constants above
x_days = Float64.(Dates.value.(df[!, DATE] .- minimum(df[!, DATE])))
y_values = coalesce.(df[!, TEMPERATURE], NaN)
y_valid = collect(skipmissing(df[!, TEMPERATURE]))

# One tick per month start, labeled with the abbreviated month name
month_starts = unique(firstdayofmonth.(df[!, DATE]))
tick_positions = Float64.(Dates.value.(month_starts .- minimum(df[!, DATE])))
tick_labels = Dates.format.(month_starts, "u")

title_str = "Average Daily Temperature ($(year(minimum(df[!, DATE])))) · line-timeseries · julia · makie · anyplot.ai"
n_chars = length(title_str)
title_fontsize = n_chars > 67 ? max(14, round(Int, 26 * 67 / n_chars)) : 26

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = title_str,
    titlesize         = title_fontsize,
    titlecolor        = INK,
    xlabel            = "Month",
    ylabel            = TEMPERATURE,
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
    xticksvisible     = false,
    yticksvisible     = false,
    xticks            = (tick_positions, tick_labels),
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    xgridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.15),
    ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xminorgridvisible = false,
    yminorgridvisible = false,
)

lines!(ax, x_days, y_values; color = IMPRINT_PALETTE[1], linewidth = 2.5)
ylims!(ax, minimum(y_valid) - 2, maximum(y_valid) + 2)
xlims!(ax, minimum(x_days), maximum(x_days))

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
