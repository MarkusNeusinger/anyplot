# anyplot.ai
# ohlc-bar: OHLC Bar Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-08

using CairoMakie
using Colors
using DataFrames
using Dates
using Random

# --- Theme tokens -----------------------------------------------------------
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const UP_COLOR    = colorant"#009E73"  # Imprint position 1 — bullish (close >= open)
const DOWN_COLOR  = colorant"#AE3030"  # Imprint semantic anchor — bearish (close < open)

# Columns: set these to your table's column names
const DATE  = "2024 Trading Sessions" # role: date
const PRICE = "SLRA Share Price (USD)" # role: extra
const OPEN  = "Open (USD)"           # role: open
const HIGH  = "High (USD)"           # role: high
const LOW   = "Low (USD)"            # role: low
const CLOSE = "Close (USD)"          # role: close

# Data: replace this block with your own table, for example df = CSV.read("prices.csv", DataFrame)
Random.seed!(42)
start_date = Date(2024, 3, 1)
trading_dates = filter(d -> dayofweek(d) <= 5, collect(start_date:Day(1):(start_date + Day(90))))[1:45]
n_sessions = length(trading_dates)
opens = zeros(n_sessions)
highs = zeros(n_sessions)
lows = zeros(n_sessions)
closes = zeros(n_sessions)
price = 185.0
for i in 1:n_sessions
    # Sessions 20-27 simulate an earnings-reaction stretch with wider ranges
    vol_mult = (20 <= i <= 27) ? 2.6 : 1.0
    opens[i] = price
    closes[i] = max(price + randn() * 2.2 * vol_mult, 5.0)
    highs[i] = max(opens[i], closes[i]) + abs(randn()) * 1.6 * vol_mult
    lows[i] = min(opens[i], closes[i]) - abs(randn()) * 1.6 * vol_mult
    global price = closes[i]
end
df = DataFrame(DATE => trading_dates, OPEN => opens, HIGH => highs, LOW => lows, CLOSE => closes)

# Plot: reads only df and the constants above
dates = df[!, DATE]
n_days = length(dates)
open_prices = coalesce.(df[!, OPEN], NaN)
close_prices = coalesce.(df[!, CLOSE], NaN)
high_prices = coalesce.(df[!, HIGH], NaN)
low_prices = coalesce.(df[!, LOW], NaN)
bar_colors = [c >= o ? UP_COLOR : DOWN_COLOR for (o, c) in zip(open_prices, close_prices)]
peak_idx = argmax(replace(high_prices, NaN => -Inf))
trough_idx = argmin(replace(low_prices, NaN => Inf))
price_top = maximum(skipmissing(df[!, HIGH]))
price_bottom = minimum(skipmissing(df[!, LOW]))
price_pad = 0.18 * (price_top - price_bottom)

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "ohlc-bar · julia · makie · anyplot.ai",
    titlesize          = 25,
    titlecolor         = INK,
    xlabel             = DATE,
    ylabel             = PRICE,
    xlabelsize         = 14,
    ylabelsize         = 14,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticklabelsize     = 12,
    yticklabelsize     = 12,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xticklabelrotation = pi / 6,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridvisible       = false,
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
)

tick_width = 0.32
xs = Float32.(1:n_days)

open_points = Point2f[]
close_points = Point2f[]
for i in 1:n_days
    x = xs[i]
    push!(open_points, Point2f(x - tick_width, open_prices[i]), Point2f(x, open_prices[i]))
    push!(close_points, Point2f(x, close_prices[i]), Point2f(x + tick_width, close_prices[i]))
end
tick_colors = repeat(bar_colors, inner = 2)

rangebars!(ax, xs, low_prices, high_prices; color = bar_colors, linewidth = 2.5)
linesegments!(ax, open_points; color = tick_colors, linewidth = 2.5)
linesegments!(ax, close_points; color = tick_colors, linewidth = 2.5)

text!(
    ax, xs[peak_idx], high_prices[peak_idx];
    text = "Swing high", align = (:center, :bottom), offset = (0, 6),
    fontsize = 12, color = INK_SOFT,
)
text!(
    ax, xs[trough_idx], low_prices[trough_idx];
    text = "Swing low", align = (:center, :top), offset = (0, -6),
    fontsize = 12, color = INK_SOFT,
)

tick_step = max(1, round(Int, n_days / 9))
tick_positions = collect(1:tick_step:n_days)
ax.xticks = (Float32.(tick_positions), [Dates.format(dates[i], "u dd") for i in tick_positions])
xlims!(ax, 0, n_days + 1)
ylims!(ax, price_bottom - price_pad, price_top + price_pad)

legend_elements = [
    LineElement(color = UP_COLOR, linewidth = 2.5),
    LineElement(color = DOWN_COLOR, linewidth = 2.5),
]
axislegend(
    ax, legend_elements, ["Up (close ≥ open)", "Down (close < open)"];
    position = :lt, framevisible = false, labelcolor = INK_SOFT, labelsize = 12,
)

# --- Save ---------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
