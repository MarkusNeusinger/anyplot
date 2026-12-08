# anyplot.ai
# line-timeseries-rolling: Time Series with Rolling Average Overlay
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-05

using CairoMakie
using Colors
using Random
using Statistics
using DataFrames
using Dates

# --- Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome") ---
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED   = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"
const BRAND       = colorant"#009E73"  # Imprint palette position 1 — ALWAYS first series

# Constants
const WINDOW = 30  # rolling-average window, in observations (days)

# Columns: set these to your table's column names
const DATE  = "Date"                          # role: date
const VALUE = "Daily Active Users (thousands)"  # role: value

# Data: replace this block with your own table, for example df = CSV.read("traffic.csv", DataFrame)
Random.seed!(42)
n_days = 220
dates = Date(2024, 1, 1) .+ Day.(0:(n_days - 1))
trend = range(52.0, 84.0; length = n_days)
weekend_dip = [dayofweek(d) in (6, 7) ? -6.0 : 0.0 for d in dates]
df = DataFrame(
    DATE => dates,
    VALUE => collect(trend) .+ weekend_dip .+ randn(n_days) .* 3.5,
)

# Plot: reads only df and the constants above
n = nrow(df)
values = Float64.(coalesce.(df[!, VALUE], NaN))
window = min(WINDOW, n)  # a short table still gets a rolling line
rolling_days = window:n
windows = [filter(!isnan, values[(i - window + 1):i]) for i in rolling_days]
rolling_avg = mean.(windows)
rolling_std = std.(windows)
growth_pct = round(Int, (rolling_avg[end] - rolling_avg[1]) / rolling_avg[1] * 100)

tick_positions = collect(1:30:n)
if tick_positions[end] != n
    push!(tick_positions, n)
end
tick_labels = Dates.format.(df[tick_positions, DATE], "u dd")

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "line-timeseries-rolling · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = DATE,
    ylabel             = VALUE,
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
    xticks             = (tick_positions, tick_labels),
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridvisible       = true,
    ygridvisible       = true,
    xgridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xminorgridvisible  = false,
    yminorgridvisible  = false,
)

band!(
    ax, rolling_days, rolling_avg .- rolling_std, rolling_avg .+ rolling_std;
    color = (BRAND, 0.12),
)
lines!(
    ax, 1:n, values;
    color = (INK_MUTED, 0.55), linewidth = 1.5, label = "Raw Data",
)
lines!(
    ax, rolling_days, rolling_avg;
    color = BRAND, linewidth = 3.5, label = "$(window)-Day Rolling Average",
)
scatter!(ax, [rolling_days[end]], [rolling_avg[end]]; color = BRAND, markersize = 10, strokewidth = 0)
text!(
    ax, rolling_days[end], rolling_avg[end];
    text     = "+$(growth_pct)% growth",
    color    = INK,
    fontsize = 13,
    font     = :bold,
    align    = (:right, :bottom),
    offset   = (-8, 10),
)

axislegend(
    ax;
    position        = :lt,
    labelcolor      = INK,
    backgroundcolor = ELEVATED_BG,
    framevisible    = false,
)

# --- Save --------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
