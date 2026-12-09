# anyplot.ai
# line-stock-comparison: Stock Price Comparison Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-11-26

using CairoMakie
using Colors
using DataFrames
using Dates
using Random

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
const BASE = 100.0  # common starting value of every series

# Columns: set these to your table's column names
const DATE   = "Date"                      # role: date
const SYMBOL = "Symbol"                    # role: symbol
const PRICE  = "Rebased performance (start = 100)"  # role: price

# Data: replace this block with your own table, for example df = CSV.read("prices.csv", DataFrame)
Random.seed!(42)
n_days = 252
weekdays = filter(d -> dayofweek(d) <= 5, Date(2024, 1, 1):Day(1):Date(2024, 12, 31))[1:n_days]

# (daily drift, daily volatility) per symbol — geometric Brownian motion
gbm_params = [
    ("NVDA", 0.0018, 0.038),   # elevated volatility
    ("AAPL", 0.0007, 0.019),   # steady large-cap
    ("AMZN", 0.0005, 0.023),   # moderate growth, higher volatility
    ("SPY",  0.0003, 0.012),   # broad-market benchmark
]
dates = Date[]
symbols = String[]
prices = Float64[]
for (sym, μ, σ) in gbm_params
    p = fill(BASE, n_days)
    for i in 2:n_days
        p[i] = p[i-1] * (1.0 + μ + σ * randn())
    end
    append!(dates, weekdays)
    append!(symbols, fill(sym, n_days))
    append!(prices, p ./ p[1] .* BASE)
end
df = DataFrame(DATE => dates, SYMBOL => symbols, PRICE => prices)

# Plot: reads only df and the constants above
tickers = unique(skipmissing(df[!, SYMBOL]))
first_date = minimum(skipmissing(df[!, DATE]))
x_of(d) = Dates.value.(d .- first_date)
all_dates = sort(unique(skipmissing(df[!, DATE])))
month_starts = [findfirst(d -> month(d) == m && year(d) == y, all_dates) for (y, m) in unique(zip(year.(all_dates), month.(all_dates)))]
month_ticks = x_of(all_dates[month_starts])
month_labels = [Dates.monthabbr(all_dates[i]) for i in month_starts]
x_max = maximum(x_of(all_dates))

# Semi-transparent colors for grid and reference line
ink_r = Float32(red(INK))
ink_g = Float32(green(INK))
ink_b = Float32(blue(INK))
grid_col = RGBAf(ink_r, ink_g, ink_b, 0.15f0)
ref_col  = RGBAf(ink_r, ink_g, ink_b, 0.40f0)

# Figure
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "line-stock-comparison · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = "Date (calendar days, labelled by month)",
    ylabel             = PRICE,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xlabelsize         = 14,
    ylabelsize         = 14,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xticklabelsize     = 12,
    yticklabelsize     = 12,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridvisible       = false,
    ygridcolor         = grid_col,
    xminorgridvisible  = false,
    yminorgridvisible  = false,
    xticks             = (month_ticks, month_labels),
)

# Horizontal reference line at 100 (common starting point)
hlines!(ax, [BASE]; color = ref_col, linewidth = 1.2, linestyle = :dash)

# Stock series lines
for (j, sym) in enumerate(tickers)
    in_group = coalesce.(df[!, SYMBOL] .== sym, false)
    rows = df[in_group, :]
    lines!(ax, x_of(rows[!, DATE]), coalesce.(rows[!, PRICE], NaN);
        color     = IMPRINT_PALETTE[mod1(j, length(IMPRINT_PALETTE))],
        linewidth = 2.5,
        label     = sym,
    )
end

# End-of-series value labels (final rebased performance)
xlims!(ax, 0, x_max * 1.08)
for (j, sym) in enumerate(tickers)
    in_group = coalesce.(df[!, SYMBOL] .== sym, false)
    final_val = last(collect(skipmissing(df[in_group, PRICE])))
    text!(ax, x_max * 1.01, final_val;
        text     = string(round(Int, final_val)),
        color    = IMPRINT_PALETTE[mod1(j, length(IMPRINT_PALETTE))],
        fontsize = 13,
        align    = (:left, :center),
    )
end

# Legend (right column, external to plot)
Legend(fig[1, 2], ax;
    labelcolor      = INK,
    framevisible    = false,
    backgroundcolor = ELEVATED_BG,
    labelsize       = 12,
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
