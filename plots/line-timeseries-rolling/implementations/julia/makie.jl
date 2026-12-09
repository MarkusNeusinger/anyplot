# anyplot.ai
# line-timeseries-rolling: Time Series with Rolling Average Overlay
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 82/100 | Updated: 2026-12-09

using CairoMakie
using Colors
using Random
using Statistics
using Dates
using DataFrames

# --- Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome") ---
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED   = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"
const BRAND       = colorant"#009E73"  # Imprint palette position 1 — ALWAYS first series

# --- Constants ---------------------------------------------------------------
const WINDOW = 30  # rolling-average window in days

# Columns: set these to your table's column names
const DATE  = "Date"                           # role: date
const USERS = "Daily Active Users (thousands)" # role: value

# Data: replace this block with your own table, for example df = CSV.read("dau.csv", DataFrame)
Random.seed!(42)
n_days = 220
dates = Date(2024, 1, 1) .+ Day.(0:(n_days - 1))
trend = range(52.0, 84.0; length = n_days)
weekend_dip = [dayofweek(d) in (6, 7) ? -6.0 : 0.0 for d in dates]
df = DataFrame(
    DATE => dates,
    USERS => collect(trend) .+ weekend_dip .+ randn(n_days) .* 3.5,
)

# Plot: reads only df and the constants above
n = nrow(df)
values = coalesce.(df[!, USERS], NaN)
win = min(WINDOW, n)  # a table shorter than the window still gets a line
rolling_days = win:n
rolling_avg = [mean(skipmissing(df[(i - win + 1):i, USERS])) for i in rolling_days]

tick_positions = collect(1:win:n)
if tick_positions[end] != n
    push!(tick_positions, n)
end
tick_labels = Dates.format.(df[tick_positions, DATE], "u dd")

# --- Plot ------------------------------------------------------------------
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
    ylabel             = USERS,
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

lines!(
    ax, 1:n, values;
    color = (INK_MUTED, 0.55), linewidth = 1.5, label = "Raw Data",
)
lines!(
    ax, rolling_days, rolling_avg;
    color = BRAND, linewidth = 3.5, label = "$(WINDOW)-Day Rolling Average",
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
