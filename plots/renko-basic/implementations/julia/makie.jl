# anyplot.ai
# renko-basic: Basic Renko Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 83/100 | Updated: 2026-12-08

using CairoMakie
using Colors
using DataFrames
using Dates
using Random

# Theme tokens
THEME    = get(ENV, "ANYPLOT_THEME", "light")
PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

BULLISH = colorant"#009E73"  # Imprint position 1 — semantic exception: gain/up
BEARISH = colorant"#AE3030"  # Imprint position 5 — semantic exception: loss/down

# Constants
BRICK_SIZE = 3.0  # price move that adds one brick

# Columns: set these to your table's column names
const DATE = "Date"           # role: date
const CLOSE = "Close price"   # role: close

# Data: replace this block with your own table, for example df = CSV.read("prices.csv", DataFrame)
Random.seed!(42)
segment_drifts = [0.35, -0.30, 0.25, -0.20]  # uptrend, downtrend, uptrend, downtrend
segment_length = 60
daily_sigma = 1.6

closes = Float64[140.0]
for drift in segment_drifts
    for _ in 1:segment_length
        push!(closes, closes[end] + randn() * daily_sigma + drift)
    end
end
df = DataFrame(DATE => Date(2026, 1, 5) .+ Day.(0:(length(closes) - 1)), CLOSE => closes)

# Plot: reads only df and the constants above
# Renko bricks: a brick is added once price moves by BRICK_SIZE
brick_low = Float64[]
brick_high = Float64[]
brick_up = Bool[]

prices = collect(skipmissing(df[!, CLOSE]))
reference = prices[1]

for price in prices[2:end]
    global reference
    diff = price - reference
    while diff >= BRICK_SIZE
        push!(brick_low, reference)
        reference += BRICK_SIZE
        push!(brick_high, reference)
        push!(brick_up, true)
        diff -= BRICK_SIZE
    end
    while diff <= -BRICK_SIZE
        push!(brick_high, reference)
        reference -= BRICK_SIZE
        push!(brick_low, reference)
        push!(brick_up, false)
        diff += BRICK_SIZE
    end
end

brick_index = collect(1:length(brick_up))
brick_colors = [up ? BULLISH : BEARISH for up in brick_up]

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "renko-basic · julia · makie · anyplot.ai",
    titlesize         = 20,
    titlecolor        = INK,
    xlabel            = "Brick Index",
    ylabel            = "Price (\$)",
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
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    xgridvisible      = false,
    ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.15),
)

barplot!(
    ax, brick_index, brick_high;
    fillto      = brick_low,
    width       = 0.8,
    color       = brick_colors,
    strokewidth = 0,
)

axislegend(
    ax,
    [PolyElement(color = BULLISH), PolyElement(color = BEARISH)],
    ["Bullish", "Bearish"];
    labelcolor = INK_SOFT,
    framevisible = false,
    position = :lt,
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
