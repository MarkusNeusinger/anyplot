# anyplot.ai
# indicator-macd: MACD Technical Indicator Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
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
const DAY = "Trading Day"          # role: date
const MACD = "MACD (12, 26)"       # role: macd
const SIGNAL = "Signal (9)"        # role: signal
const HISTOGRAM = "Histogram"      # role: histogram

# Data: replace this block with your own table, for example df = CSV.read("macd.csv", DataFrame)
Random.seed!(42)
n_days = 120
closing_prices = 150 .+ cumsum(randn(n_days) .* 1.2) .+ 8 .* sin.(range(0, 4π, length = n_days))
macd_values = ema(closing_prices, 12) .- ema(closing_prices, 26)
signal_values = ema(macd_values, 9)
df = DataFrame(
    DAY => 1:n_days,
    MACD => macd_values,
    SIGNAL => signal_values,
    HISTOGRAM => macd_values .- signal_values,
)

# Plot
trading_day = df[!, DAY]
macd_line = coalesce.(df[!, MACD], NaN)
signal_line = coalesce.(df[!, SIGNAL], NaN)
macd_histogram = coalesce.(df[!, HISTOGRAM], NaN)
bar_colors = [value >= 0 ? GAIN_COLOR : LOSS_COLOR for value in macd_histogram]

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
    xlabelsize        = 14,
    ylabelsize        = 14,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    xticklabelsize    = 12,
    yticklabelsize    = 12,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    xticks            = 0:20:maximum(trading_day),
    xgridvisible      = false,
    ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.15),
)

barplot!(ax, trading_day, macd_histogram; color = bar_colors, width = 0.8, strokewidth = 0)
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

axislegend(ax; position = :lt, framevisible = false, labelcolor = INK, labelsize = 12)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
