# anyplot.ai
# kagi-basic: Basic Kagi Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 79/100 | Updated: 2026-12-09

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

# Imprint palette: all eight positions in canonical order
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
const YANG_COLOR = IMPRINT_PALETTE[1]  # brand green, bullish
const YIN_COLOR  = IMPRINT_PALETTE[5]  # semantic red, bearish

# Constants
const REVERSAL = 0.04  # a leg turns only when the price retraces by this share

# Columns: set these to your table's column names
const DATE  = "Date"          # role: date
const CLOSE = "Close (USD)"   # role: close

# Data: replace this block with your own table, for example df = CSV.read("prices.csv", DataFrame)
Random.seed!(42)
n_days = 240
daily_returns = randn(n_days) .* 0.012 .+ 0.0004
df = DataFrame(
    DATE => Date(2025, 1, 2) .+ Day.(0:(n_days - 1)),
    CLOSE => 68.0 .* cumprod(1 .+ daily_returns),
)

# Plot: reads only df and the constants above
closes = collect(skipmissing(df[!, CLOSE]))

# Kagi construction: one new column only where the price reverses by REVERSAL
turn_x = Int[0]
turn_y = Float64[closes[1]]
direction = 0  # 0 = undetermined, 1 = up (yang), -1 = down (yin)

for price in closes[2:end]
    global direction
    last_y = turn_y[end]
    if direction == 0
        if price >= last_y * (1 + REVERSAL)
            direction = 1
            turn_y[end] = price
        elseif price <= last_y * (1 - REVERSAL)
            direction = -1
            turn_y[end] = price
        end
    elseif direction == 1
        if price > last_y
            turn_y[end] = price
        elseif price <= last_y * (1 - REVERSAL)
            push!(turn_x, turn_x[end] + 1)
            push!(turn_y, price)
            direction = -1
        end
    else
        if price < last_y
            turn_y[end] = price
        elseif price >= last_y * (1 + REVERSAL)
            push!(turn_x, turn_x[end] + 1)
            push!(turn_y, price)
            direction = 1
        end
    end
end

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "kagi-basic · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = "Line Index",
    ylabel             = CLOSE,
    xlabelsize         = 14,
    ylabelsize         = 14,
    xticklabelsize     = 12,
    yticklabelsize     = 12,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridvisible       = false,
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    yticks             = Makie.LinearTicks(7),
)

# Each leg is a stairs! step (shoulder/waist geometry via step = :post);
# color and thickness encode the leg's direction.
for i in 1:(length(turn_x) - 1)
    is_up = turn_y[i + 1] > turn_y[i]
    stairs!(
        ax,
        [turn_x[i], turn_x[i + 1]],
        [turn_y[i], turn_y[i + 1]];
        step = :post,
        color = is_up ? YANG_COLOR : YIN_COLOR,
        linewidth = is_up ? 5.0 : 2.0,
    )
end

lines!(ax, [NaN, NaN], [NaN, NaN]; color = YANG_COLOR, linewidth = 5.0, label = "Yang (bullish)")
lines!(ax, [NaN, NaN], [NaN, NaN]; color = YIN_COLOR, linewidth = 2.0, label = "Yin (bearish)")
axislegend(ax; position = :rb, framevisible = false, labelcolor = INK_SOFT)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
