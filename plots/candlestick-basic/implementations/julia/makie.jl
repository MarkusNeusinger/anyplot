# anyplot.ai
# candlestick-basic: Basic Candlestick Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-11-27

using CairoMakie
using Makie
using Colors
using Random
using DataFrames
using Dates

const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Semantic colors: finance convention — green for gains, red for losses
const BULL_COLOR = colorant"#009E73"  # Imprint position 1 — bullish / price up
const BEAR_COLOR = colorant"#AE3030"  # Imprint position 5, semantic anchor: loss/down

# Columns: set these to your table's column names
const DATE  = "Date"          # role: date
const OPEN  = "Open (USD)"    # role: open
const HIGH  = "High (USD)"    # role: high
const LOW   = "Low (USD)"     # role: low
const CLOSE = "Close (USD)"   # role: close

# Data: 40 trading days of tech stock OHLC; replace this block with your own table,
# for example df = CSV.read("prices.csv", DataFrame)
Random.seed!(42)
n = 40
opens  = zeros(n)
closes = zeros(n)
highs  = zeros(n)
lows   = zeros(n)

opens[1]  = 182.50
closes[1] = opens[1] * (1.0 + 0.015 * randn())
highs[1]  = max(opens[1], closes[1]) * (1.0 + 0.007 * abs(randn()))
lows[1]   = min(opens[1], closes[1]) * (1.0 - 0.007 * abs(randn()))

for i in 2:n
    opens[i]  = closes[i-1] * (1.0 + 0.003 * randn())
    closes[i] = opens[i] * (1.0 + 0.020 * randn())
    highs[i]  = max(opens[i], closes[i]) * (1.0 + 0.008 * abs(randn()))
    lows[i]   = min(opens[i], closes[i]) * (1.0 - 0.008 * abs(randn()))
end

trading_dates = filter(x -> dayofweek(x) <= 5,
    [Date(2024, 6, 3) + Day(k) for k in 0:80])[1:n]

df = DataFrame(
    DATE  => trading_dates,
    OPEN  => opens,
    HIGH  => highs,
    LOW   => lows,
    CLOSE => closes,
)

# Plot: reads only df and the constants above
ohlc = dropmissing(df, [DATE, OPEN, HIGH, LOW, CLOSE])
rows = nrow(ohlc)
xs   = collect(1:rows)
is_bull     = ohlc[!, CLOSE] .>= ohlc[!, OPEN]
body_colors = [b ? BULL_COLOR : BEAR_COLOR for b in is_bull]

tick_idx    = unique(clamp.([1, 10, 20, 30, rows], 1, rows))
tick_labels = [string(Dates.monthabbr(Dates.month(ohlc[i, DATE])), " ", Dates.day(ohlc[i, DATE]))
               for i in tick_idx]

# Figure
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "candlestick-basic · julia · makie · anyplot.ai",
    titlesize         = 20,
    titlecolor        = INK,
    titlegap          = 12,
    xlabel            = "Date (2024)",
    ylabel            = "Price (USD)",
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
    xticksize         = 0,
    yticksize         = 0,
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    xticks            = (tick_idx, tick_labels),
    xgridvisible      = false,
    ygridvisible      = true,
    ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.15),
    yminorgridvisible = false,
    xminorgridvisible = false,
)

xlims!(ax, 0.5, rows + 0.5)

# Wicks: thin vertical lines spanning low to high
rangebars!(ax, xs, ohlc[!, LOW], ohlc[!, HIGH];
    color        = body_colors,
    linewidth    = 1.5,
    whiskerwidth = 0,
)

# Bodies: filled rectangles with thin CVD-friendly outline for deuteranopia robustness
half_w       = 0.32
body_bottoms = min.(ohlc[!, OPEN], ohlc[!, CLOSE])
body_heights = max.(abs.(ohlc[!, CLOSE] .- ohlc[!, OPEN]), 0.05)
body_rects   = [Rect2f(i - half_w, body_bottoms[i], 2 * half_w, body_heights[i]) for i in xs]
poly!(ax, body_rects;
    color       = body_colors,
    strokewidth = 0.5,
    strokecolor = RGBAf(INK.r, INK.g, INK.b, 0.3),
)

# Legend
elem_bull = PolyElement(
    color       = BULL_COLOR,
    strokecolor = RGBAf(INK.r, INK.g, INK.b, 0.3),
    strokewidth = 0.5,
)
elem_bear = PolyElement(
    color       = BEAR_COLOR,
    strokecolor = RGBAf(INK.r, INK.g, INK.b, 0.3),
    strokewidth = 0.5,
)
Legend(
    fig[1, 2],
    [elem_bull, elem_bear],
    ["Bullish (↑)", "Bearish (↓)"];
    framevisible    = false,
    backgroundcolor = ELEVATED_BG,
    labelcolor      = INK,
    labelsize       = 12,
    padding         = (10, 10, 8, 8),
    rowgap          = 6,
)

colsize!(fig.layout, 1, Relative(0.87))

save("plot-$(THEME).png", fig; px_per_unit = 2)
