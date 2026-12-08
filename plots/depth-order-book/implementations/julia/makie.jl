# anyplot.ai
# depth-order-book: Order Book Depth Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-08

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED   = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"

# Imprint palette — position 1 (brand green) for bids; position 5 (matte red) for asks
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const PRICE    = "Price (USD)"             # role: price
const QUANTITY = "Quantity (BTC)"          # role: quantity
const SIDE     = "Side"                    # role: side

# Semantic colours and legend labels for the two sides of the book
const SIDE_COLOR = Dict("bid" => IMPRINT_PALETTE[1], "ask" => IMPRINT_PALETTE[5])
const SIDE_LABEL = Dict("bid" => "Bids (Buy)", "ask" => "Asks (Sell)")

# Data: replace this block with your own order book, for example df = CSV.read("book.csv", DataFrame)
Random.seed!(42)
n_levels = 50
tick = 10.0
best_bid = 59_995.0
best_ask = 60_005.0
bid_qty = max.(0.05, 0.8 .+ collect(0:n_levels-1) .* 0.04 .+ randn(n_levels) .* 0.25)
ask_qty = max.(0.05, 0.9 .+ collect(0:n_levels-1) .* 0.04 .+ randn(n_levels) .* 0.25)

# Large resting limit orders acting as support / resistance walls
bid_qty[12] += 6.5
bid_qty[28] += 9.0
ask_qty[18] += 7.5
ask_qty[35] += 8.5

df = DataFrame(
    PRICE => vcat([best_bid - (i - 1) * tick for i in 1:n_levels], [best_ask + (i - 1) * tick for i in 1:n_levels]),
    QUANTITY => vcat(bid_qty, ask_qty),
    SIDE => vcat(fill("bid", n_levels), fill("ask", n_levels)),
)

# Plot: reads only df and the constants above
book = dropmissing(df, [PRICE, QUANTITY, SIDE])
sides = unique(book[!, SIDE])
mid_price = median(book[!, PRICE])                      # the book is centred on the mid price
spread = 2 * minimum(abs.(book[!, PRICE] .- mid_price))  # gap between best bid and best ask

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "depth-order-book · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = PRICE,
    ylabel             = "Cumulative Volume (BTC)",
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
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridvisible       = false,
    ygridcolor         = RGBAf(Float32(INK.r), Float32(INK.g), Float32(INK.b), 0.12f0),
    yminorgridvisible  = false,
    xminorgridvisible  = false,
)

max_cum = 0.0
max_offset = 0.0
for (k, side) in enumerate(sides)
    rows = book[book[!, SIDE] .== side, :]
    order = sortperm(abs.(rows[!, PRICE] .- mid_price))   # best price first, then outward
    prices = rows[!, PRICE][order]
    cum = cumsum(rows[!, QUANTITY][order])
    n = length(prices)
    side_color = get(SIDE_COLOR, side, IMPRINT_PALETTE[mod1(k, length(IMPRINT_PALETTE))])

    # Staircase from the best price outward
    xs = Float64[prices[1]]
    ys = Float64[0.0]
    for i in 1:n
        push!(xs, prices[i])
        push!(ys, cum[i])
        if i < n
            push!(xs, prices[i + 1])
            push!(ys, cum[i])
        end
    end

    # Fill polygon closes the staircase back onto the x-axis
    poly_pts = [Point2f(x, y) for (x, y) in zip(vcat(xs, [xs[end], xs[1]]), vcat(ys, [0.0, 0.0]))]
    poly!(ax, poly_pts; color = (side_color, 0.25), strokewidth = 0)
    lines!(ax, xs, ys; color = side_color, linewidth = 2.5, label = get(SIDE_LABEL, side, side))

    global max_cum = max(max_cum, maximum(cum))
    global max_offset = max(max_offset, maximum(abs.(prices .- mid_price)))
end

# Dashed vertical line at mid price
vlines!(ax, [mid_price]; color = (INK_MUTED, 0.65), linestyle = :dash, linewidth = 1.5)

# Spread annotation
text!(ax, mid_price + max_offset * 0.02, max_cum * 0.87;
    text     = "Spread: \$$(round(Int, spread))",
    align    = (:left, :center),
    fontsize = 12,
    color    = INK_MUTED,
)

# Legend in right column
Legend(
    fig[1, 2], ax;
    framecolor      = INK_SOFT,
    framevisible    = true,
    backgroundcolor = ELEVATED_BG,
    labelcolor      = INK,
    labelsize       = 13,
    padding         = (8f0, 8f0, 8f0, 8f0),
)
colsize!(fig.layout, 2, Fixed(140))

# Axis limits — symmetric x range around mid price, y from zero
xlims!(ax, mid_price - max_offset * 1.05, mid_price + max_offset * 1.05)
ylims!(ax, 0.0, max_cum * 1.1)

save("plot-$(THEME).png", fig; px_per_unit = 2)
