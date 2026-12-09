# anyplot.ai
# indicator-ema: Exponential Moving Average (EMA) Indicator Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 84/100 | Updated: 2026-12-09

using CairoMakie
using Colors
using Random
using Dates
using DataFrames

# --- Theme tokens -------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# --- Constants ----------------------------------------------------------
const SHORT_PERIOD = 12  # fast EMA window
const LONG_PERIOD  = 50  # slow EMA window

# Columns: set these to your table's column names
const DATE      = "Trading Date"          # role: date
const CLOSE     = "Closing Price (USD)"   # role: close
const EMA_SHORT = "EMA (12)"              # role: ema_short
const EMA_LONG  = "EMA (50)"              # role: ema_long

# Data: replace this block with your own table, for example df = CSV.read("prices.csv", DataFrame)
Random.seed!(42)
n_days = 140
close_price = 150.0 .+ cumsum(randn(n_days) .* 1.8 .+ 0.08)

# Exponential moving average: alpha = 2 / (period + 1), seeded with the first price
ema_of_close(period) = accumulate(
    (prev, price) -> 2 / (period + 1) * price + (1 - 2 / (period + 1)) * prev,
    close_price,
)

df = DataFrame(
    DATE => [Date(2024, 1, 2) + Day(round(Int, 1.4 * (i - 1))) for i in 1:n_days],
    CLOSE => close_price,
    EMA_SHORT => ema_of_close(SHORT_PERIOD),
    EMA_LONG => ema_of_close(LONG_PERIOD),
)

# Plot: reads only df and the constants above
n_rows = nrow(df)
trading_days = 1:n_rows
close_line = coalesce.(df[!, CLOSE], NaN)
short_line = coalesce.(df[!, EMA_SHORT], NaN)
long_line = coalesce.(df[!, EMA_LONG], NaN)

# Crossover points: sign changes of (short - long)
diff_ema = short_line .- long_line
crossover_idx = [i for i in 2:n_rows if sign(diff_ema[i]) != sign(diff_ema[i - 1])]

# Golden cross (bullish, short EMA moves above long EMA) vs. death cross (bearish)
golden_idx = filter(i -> diff_ema[i] > 0, crossover_idx)
death_idx = filter(i -> diff_ema[i] < 0, crossover_idx)

# Trend-regime segments (for band shading): contiguous runs of one sign
regime_bounds = sort(unique(vcat(1, crossover_idx, n_rows + 1)))

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "indicator-ema · julia · makie · anyplot.ai",
    titlesize         = 32,
    titlecolor        = INK,
    xlabel            = DATE,
    ylabel            = CLOSE,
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
    ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.12),
)

tick_positions = round.(Int, range(1, n_rows; length = 6))
ax.xticks = (tick_positions, [Dates.format(df[!, DATE][i], "u d") for i in tick_positions])

# Trend-regime shading: tint the band between the two EMAs by prevailing
# direction (bullish short-over-long vs. bearish), so the golden/death cross
# story reads at a glance before you even spot the marker.
bullish_fill = RGBAf(IMPRINT_PALETTE[1].r, IMPRINT_PALETTE[1].g, IMPRINT_PALETTE[1].b, 0.10)
bearish_fill = RGBAf(IMPRINT_PALETTE[5].r, IMPRINT_PALETTE[5].g, IMPRINT_PALETTE[5].b, 0.10)
for k in 1:(length(regime_bounds) - 1)
    seg_start = regime_bounds[k]
    seg_end = regime_bounds[k + 1] - 1
    seg_end < seg_start && continue
    seg = seg_start:seg_end
    band!(
        ax, trading_days[seg], long_line[seg], short_line[seg];
        color = diff_ema[seg_start] >= 0 ? bullish_fill : bearish_fill,
    )
end

lines!(ax, trading_days, close_line; color = IMPRINT_PALETTE[1], linewidth = 3.0, label = "Close price")
lines!(ax, trading_days, short_line; color = IMPRINT_PALETTE[2], linewidth = 2.0, label = EMA_SHORT)
lines!(ax, trading_days, long_line; color = IMPRINT_PALETTE[3], linewidth = 2.0, label = EMA_LONG)

scatter!(
    ax, trading_days[golden_idx], short_line[golden_idx];
    color = IMPRINT_PALETTE[1], markersize = 14, marker = :utriangle,
    strokewidth = 1.5, strokecolor = PAGE_BG, label = "Golden cross",
)
scatter!(
    ax, trading_days[death_idx], short_line[death_idx];
    color = IMPRINT_PALETTE[5], markersize = 14, marker = :dtriangle,
    strokewidth = 1.5, strokecolor = PAGE_BG, label = "Death cross",
)

axislegend(ax; position = :lt, framevisible = false, labelcolor = INK, backgroundcolor = :transparent)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
