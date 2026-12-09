# anyplot.ai
# kagi-basic: Basic Kagi Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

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

# Kagi construction: extremes[1] is the first close, each later entry the end of a leg;
# a leg reverses only where the price retraces by REVERSAL from its current extreme
extremes = Float64[closes[1]]
direction = 0  # 0 = undetermined, 1 = up, -1 = down

for price in closes[2:end]
    global direction
    if direction == 0
        if price >= extremes[1] * (1 + REVERSAL)
            direction = 1
            push!(extremes, price)
        elseif price <= extremes[1] * (1 - REVERSAL)
            direction = -1
            push!(extremes, price)
        end
    elseif direction == 1
        if price > extremes[end]
            extremes[end] = price
        elseif price <= extremes[end] * (1 - REVERSAL)
            push!(extremes, price)
            direction = -1
        end
    else
        if price < extremes[end]
            extremes[end] = price
        elseif price >= extremes[end] * (1 + REVERSAL)
            push!(extremes, price)
            direction = 1
        end
    end
end

# Yang/yin state: the line turns yang where it rises above the previous shoulder and
# yin where it falls below the previous waist. Pieces are (x1, y1, x2, y2, yang).
pieces = Tuple{Int,Float64,Int,Float64,Bool}[]
yang = extremes[2] > extremes[1]
for k in 0:(length(extremes) - 2)
    global yang
    y_from, y_to = extremes[k + 1], extremes[k + 2]
    if k > 0  # shoulder or waist joining the previous column, in the current state
        push!(pieces, (k - 1, y_from, k, y_from, yang))
    end
    ref = k >= 1 ? extremes[k] : y_from  # previous extreme in this direction
    if k >= 1 && y_to > y_from && !yang && y_to > ref
        push!(pieces, (k, y_from, k, ref, false))
        push!(pieces, (k, ref, k, y_to, true))
        yang = true
    elseif k >= 1 && y_to < y_from && yang && y_to < ref
        push!(pieces, (k, y_from, k, ref, true))
        push!(pieces, (k, ref, k, y_to, false))
        yang = false
    else
        if k == 0
            yang = y_to > y_from
        end
        push!(pieces, (k, y_from, k, y_to, yang))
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

# Each piece is a straight segment; color and thickness encode the yang/yin state.
for (x1, y1, x2, y2, is_yang) in pieces
    lines!(
        ax,
        [x1, x2],
        [y1, y2];
        color = is_yang ? YANG_COLOR : YIN_COLOR,
        linewidth = is_yang ? 5.0 : 2.0,
    )
end

lines!(ax, [NaN, NaN], [NaN, NaN]; color = YANG_COLOR, linewidth = 5.0, label = "Yang (bullish)")
lines!(ax, [NaN, NaN], [NaN, NaN]; color = YIN_COLOR, linewidth = 2.0, label = "Yin (bearish)")
axislegend(ax; position = :rb, framevisible = false, labelcolor = INK_SOFT)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
