# anyplot.ai
# candlestick-volume: Stock Candlestick Chart with Volume
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-08

using CairoMakie
using Colors
using DataFrames
using Random
using Dates

# Theme tokens
THEME       = get(ENV, "ANYPLOT_THEME", "light")
PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
UP_COLOR   = IMPRINT_PALETTE[1]  # bullish/up (finance semantic exception)
DOWN_COLOR = IMPRINT_PALETTE[5]  # bearish/down (semantic anchor for loss)

# Columns: set these to your table's column names
const DATE   = "Date"              # role: date
const OPEN   = "Open (USD)"        # role: open
const HIGH   = "High (USD)"        # role: high
const LOW    = "Low (USD)"         # role: low
const CLOSE  = "Close (USD)"       # role: close
const VOLUME = "Volume (shares)"   # role: volume

# Data: replace this block with your own table, for example df = CSV.read("prices.csv", DataFrame)
Random.seed!(42)
n_days = 60
opens  = Float64[]
closes = Float64[]
highs  = Float64[]
lows   = Float64[]
vols   = Float64[]
price = 182.0
for i in 1:n_days
    o = price
    c = max(o + randn() * 2.4, 5.0)
    h = max(o, c) + abs(randn()) * 1.6
    l = min(o, c) - abs(randn()) * 1.6
    push!(opens, o)
    push!(closes, c)
    push!(highs, h)
    push!(lows, l)
    push!(vols, 2.4e6 + abs(randn()) * 1.1e6 + abs(c - o) * 3.5e5)
    global price = c
end
df = DataFrame(
    DATE   => Date(2024, 3, 1) .+ Day.(0:(n_days - 1)),
    OPEN   => opens,
    HIGH   => highs,
    LOW    => lows,
    CLOSE  => closes,
    VOLUME => vols,
)

# Plot: reads only df and the constants above
n = nrow(df)
x = collect(1:n)
opens  = coalesce.(df[!, OPEN], NaN)
highs  = coalesce.(df[!, HIGH], NaN)
lows   = coalesce.(df[!, LOW], NaN)
closes = coalesce.(df[!, CLOSE], NaN)
vols   = coalesce.(df[!, VOLUME], NaN)
is_up = closes .>= opens
bar_colors = [up ? UP_COLOR : DOWN_COLOR for up in is_up]
# Hollow-vs-filled bodies: up candles are outlined only, down candles are solid,
# a shape cue for color-vision deficiency on top of the green/red hue.
body_fill_colors = [up ? PAGE_BG : DOWN_COLOR for up in is_up]

wick_points = Vector{Point2f}(undef, 2n)
for i in 1:n
    wick_points[2i - 1] = Point2f(x[i], lows[i])
    wick_points[2i]     = Point2f(x[i], highs[i])
end
wick_colors = repeat(bar_colors, inner = 2)

grid_rgba = RGBAf(INK.r, INK.g, INK.b, 0.15)
tick_idx = 1:7:n

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax_price = Axis(
    fig[1, 1];
    title               = "candlestick-volume · julia · makie · anyplot.ai",
    titlesize           = 20,
    titlecolor          = INK,
    ylabel              = "Price (USD)",
    ylabelsize          = 14,
    ylabelcolor         = INK,
    yticklabelsize      = 12,
    yticklabelcolor     = INK_SOFT,
    ytickcolor          = INK_SOFT,
    backgroundcolor     = PAGE_BG,
    topspinevisible     = false,
    rightspinevisible   = false,
    bottomspinevisible  = false,
    leftspinecolor      = INK_SOFT,
    xticksvisible       = false,
    xticklabelsvisible  = false,
    xgridcolor          = grid_rgba,
    ygridcolor          = grid_rgba,
    xminorgridvisible   = false,
    yminorgridvisible   = false,
    xticks              = (x[tick_idx], Dates.format.(df[tick_idx, DATE], "u dd")),
)

ax_volume = Axis(
    fig[2, 1];
    xlabel              = DATE,
    xlabelsize          = 14,
    xlabelcolor         = INK,
    ylabel              = "Volume (millions)",
    ylabelsize          = 14,
    ylabelcolor         = INK,
    xticklabelsize      = 12,
    yticklabelsize      = 12,
    xticklabelcolor     = INK_SOFT,
    yticklabelcolor     = INK_SOFT,
    xtickcolor          = INK_SOFT,
    ytickcolor          = INK_SOFT,
    backgroundcolor     = PAGE_BG,
    topspinevisible     = false,
    rightspinevisible   = false,
    leftspinecolor      = INK_SOFT,
    bottomspinecolor    = INK_SOFT,
    xgridcolor          = grid_rgba,
    ygridcolor          = grid_rgba,
    xminorgridvisible   = false,
    yminorgridvisible   = false,
    xticks              = (x[tick_idx], Dates.format.(df[tick_idx, DATE], "u dd")),
    xticklabelrotation  = pi / 6,
    ytickformat         = vals -> [string(round(v / 1e6, digits = 1), "M") for v in vals],
)

linkxaxes!(ax_price, ax_volume)
xlims!(ax_price, 0.3, n + 0.7)
xlims!(ax_volume, 0.3, n + 0.7)

# Headroom above the highest wick keeps the top-left legend clear of the candles.
price_low  = minimum(skipmissing(df[!, LOW]))
price_high = maximum(skipmissing(df[!, HIGH]))
price_span = price_high - price_low
ylims!(ax_price, price_low - 0.05 * price_span, price_high + 0.22 * price_span)

linesegments!(ax_price, wick_points; color = wick_colors, linewidth = 2.2)
barplot!(
    ax_price, x, closes;
    fillto = opens, color = body_fill_colors,
    strokecolor = bar_colors, strokewidth = 2.2, width = 0.6,
)
barplot!(ax_volume, x, vols; color = bar_colors, width = 0.6)

rowsize!(fig.layout, 1, Relative(0.72))
rowsize!(fig.layout, 2, Relative(0.28))
rowgap!(fig.layout, 12)

legend_elements = [
    PolyElement(color = PAGE_BG, strokecolor = UP_COLOR, strokewidth = 2.2),
    PolyElement(color = DOWN_COLOR, strokecolor = DOWN_COLOR, strokewidth = 2.2),
]
Legend(
    fig[1, 1], legend_elements, ["Up", "Down"];
    tellwidth = false, tellheight = false,
    halign = :left, valign = :top,
    labelcolor = INK_SOFT, labelsize = 12,
    backgroundcolor = (ELEVATED_BG, 0.85),
    framevisible = false,
    padding = (8, 8, 6, 6),
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
