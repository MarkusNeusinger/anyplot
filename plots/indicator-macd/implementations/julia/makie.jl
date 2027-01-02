# anyplot.ai
# indicator-macd: MACD Technical Indicator Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Dates
using Random

# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette — MACD line uses blue so it never blends into the green
# gain bars; histogram keeps the sanctioned green/red finance semantic.
const MACD_COLOR   = colorant"#4467A3"  # Imprint position 3 — blue
const SIGNAL_COLOR = colorant"#C475FD"  # Imprint position 2 — lavender
const GAIN_COLOR   = colorant"#009E73"  # semantic: bullish histogram bars (finance profit/up → green)
const LOSS_COLOR   = colorant"#AE3030"  # semantic: bearish histogram bars (finance loss/down → red)

# Exponential moving average with smoothing 2 / (span + 1)
function ema(values, span)
    alpha = 2 / (span + 1)
    smoothed = similar(values, Float64)
    smoothed[1] = values[1]
    for i in 2:length(values)
        smoothed[i] = alpha * values[i] + (1 - alpha) * smoothed[i - 1]
    end
    return smoothed
end

# Columns: set these to your table's column names
const DAY = "Date"                 # role: date
const MACD = "MACD (12, 26)"       # role: macd
const SIGNAL = "Signal (9)"        # role: signal
const HISTOGRAM = "Histogram"      # role: histogram

# Data: replace this block with your own table, for example df = CSV.read("macd.csv", DataFrame)
Random.seed!(42)
warmup_days = 35   # 26-day slow EMA plus 9-day signal EMA: computed, not drawn
n_days = 120
n_total = warmup_days + n_days
trading_dates = filter(d -> dayofweek(d) <= 5, Date(2024, 1, 2):Day(1):Date(2024, 12, 31))[1:n_total]
closing_prices = 150 .+ cumsum(randn(n_total) .* 1.2) .+ 8 .* sin.(range(0, 4π, length = n_total))
macd_values = ema(closing_prices, 12) .- ema(closing_prices, 26)
signal_values = ema(macd_values, 9)
shown = (warmup_days + 1):n_total
df = DataFrame(
    DAY => trading_dates[shown],
    MACD => macd_values[shown],
    SIGNAL => signal_values[shown],
    HISTOGRAM => (macd_values .- signal_values)[shown],
)

# Plot
trading_day = 1:nrow(df)  # trading days are evenly spaced: no weekend gaps
trading_dates_shown = df[!, DAY]
macd_line = coalesce.(df[!, MACD], NaN)
signal_line = coalesce.(df[!, SIGNAL], NaN)
macd_histogram = coalesce.(df[!, HISTOGRAM], NaN)
is_gain = macd_histogram .>= 0
month_starts = [i for i in eachindex(trading_dates_shown) if i > 1 && month(trading_dates_shown[i]) != month(trading_dates_shown[i - 1])]
month_labels = [Dates.format(trading_dates_shown[i], "u yyyy") for i in month_starts]

# Crossover points (MACD line crosses the signal line) reinforce the
# buy/sell-signal narrative called out in the spec's Applications section.
crossover_idx = [i for i in 2:length(trading_day) if isfinite(macd_histogram[i - 1]) && isfinite(macd_histogram[i]) && sign(macd_histogram[i - 1]) != sign(macd_histogram[i])]
crossover_x = trading_day[crossover_idx]
crossover_y = macd_line[crossover_idx]
crossover_bullish = [macd_histogram[i] >= 0 for i in crossover_idx]

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "indicator-macd · julia · makie · anyplot.ai",
    titlesize         = 20,
    titlecolor        = INK,
    xlabel            = DAY,
    ylabel            = "MACD Value",
    xlabelsize        = 16,
    ylabelsize        = 16,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    xticklabelsize    = 14,
    yticklabelsize    = 14,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    xticks            = (month_starts, month_labels),
    xgridvisible      = false,
    ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.15),
)

for (mask, color, name) in ((is_gain, GAIN_COLOR, "Histogram above zero"), (.!is_gain, LOSS_COLOR, "Histogram below zero"))
    barplot!(ax, trading_day[mask], macd_histogram[mask]; color = color, width = 0.8, strokewidth = 0, label = name)
end
hlines!(ax, [0]; color = INK_SOFT, linewidth = 1.5, linestyle = :dash)
lines!(ax, trading_day, macd_line; color = MACD_COLOR, linewidth = 3, label = MACD)
lines!(ax, trading_day, signal_line; color = SIGNAL_COLOR, linewidth = 3, label = SIGNAL)
for (bullish, marker, color, name) in ((true, :utriangle, GAIN_COLOR, "Bullish crossover"), (false, :dtriangle, LOSS_COLOR, "Bearish crossover"))
    pick = crossover_bullish .== bullish
    scatter!(
        ax, crossover_x[pick], crossover_y[pick];
        color = color, marker = marker, label = name,
        markersize = 16, strokewidth = 1.5, strokecolor = PAGE_BG,
    )
end

Legend(fig[2, 1], ax; orientation = :horizontal, framevisible = false, labelcolor = INK, labelsize = 14, patchlabelgap = 6, colgap = 20)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
