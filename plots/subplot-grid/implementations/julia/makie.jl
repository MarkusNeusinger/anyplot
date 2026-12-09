# anyplot.ai
# subplot-grid: Subplot Grid Layout
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-09

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens ------------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const GRID_RGBA = RGBAf(INK.r, INK.g, INK.b, 0.15)
# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const DAY = "Trading Day"                # role: x
const PRICE = "Price (USD)"              # role: y
const VOLUME = "Volume (shares)"         # role: y
const DAILY_RETURN = "Daily Return (%)"  # role: y

# Data: replace this block with your own table, for example df = CSV.read("prices.csv", DataFrame)
# Financial dashboard: closing price, trading volume, return distribution,
# and how daily volume relates to the size of the day's price move.
Random.seed!(42)
n_days = 90
daily_pct_change = randn(n_days) .* 0.015
price = 150 .* cumprod(1 .+ daily_pct_change)
daily_return = diff(price) ./ price[1:(end - 1)] .* 100
volume = 1.2e6 .+ 4.5e6 .* abs.(daily_pct_change) .+ 3e5 .* randn(n_days)
df = DataFrame(
    DAY => 1:n_days,
    PRICE => price,
    VOLUME => max.(volume, 2e5),
    DAILY_RETURN => [missing; daily_return],
)

# Plot: reads only df and the constants above
# Focal points for the dashboard's two linked panels, highlighted via color/size
# emphasis rather than text callouts.
priced = dropmissing(df, [DAY, PRICE])
traded = dropmissing(df, [DAY, VOLUME])
trading_day = traded[!, DAY]
volume_vals = traded[!, VOLUME]
peak_day = argmax(priced[!, PRICE])
spike_day = argmax(volume_vals)
price_floor = minimum(priced[!, PRICE]) * 0.985
# Return exists from the second day on; rows without one drop out of both return panels
rows = dropmissing(df, [DAILY_RETURN, VOLUME])

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

Label(
    fig[0, 1:2],
    "subplot-grid · julia · makie · anyplot.ai";
    fontsize = 22,
    color    = INK,
    font     = :bold,
    padding  = (0, 0, 8, 0),
)

chrome = (;
    backgroundcolor   = PAGE_BG,
    titlecolor        = INK,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    topspinevisible   = false,
    rightspinevisible = false,
    xminorgridvisible = false,
    yminorgridvisible = false,
)

ax_price = Axis(
    fig[1, 1];
    title               = "Price Trend",
    titlesize           = 15,
    ylabel              = PRICE,
    ylabelsize          = 14,
    xticklabelsvisible  = false,
    xgridvisible        = false,
    ygridcolor          = GRID_RGBA,
    chrome...,
)

ax_hist = Axis(
    fig[1, 2];
    title        = "Return Distribution",
    titlesize    = 15,
    xlabel       = DAILY_RETURN,
    ylabel       = "Trading Days",
    xlabelsize   = 14,
    ylabelsize   = 14,
    xgridvisible = false,
    ygridcolor   = GRID_RGBA,
    chrome...,
)

ax_volume = Axis(
    fig[2, 1];
    title        = "Trading Volume",
    titlesize    = 15,
    xlabel       = DAY,
    ylabel       = VOLUME,
    xlabelsize   = 14,
    ylabelsize   = 14,
    xgridvisible = false,
    ygridcolor   = GRID_RGBA,
    chrome...,
)

ax_scatter = Axis(
    fig[2, 2];
    title         = "Volume vs. Return",
    titlesize     = 15,
    xlabel        = DAILY_RETURN,
    ylabel        = VOLUME,
    xlabelsize    = 14,
    ylabelsize    = 14,
    xgridcolor    = GRID_RGBA,
    ygridcolor    = GRID_RGBA,
    chrome...,
)

# Price and volume share the trading-day axis — a real dashboard comparison.
linkxaxes!(ax_price, ax_volume)

band!(
    ax_price, priced[!, DAY], fill(price_floor, nrow(priced)), priced[!, PRICE];
    color = (IMPRINT_PALETTE[1], 0.12),
)
lines!(ax_price, priced[!, DAY], priced[!, PRICE]; color = IMPRINT_PALETTE[1], linewidth = 2.5)
scatter!(
    ax_price, [priced[peak_day, DAY]], [priced[peak_day, PRICE]];
    color = IMPRINT_PALETTE[1], markersize = 15,
    strokewidth = 2, strokecolor = PAGE_BG,
)

hist!(
    ax_hist, rows[!, DAILY_RETURN];
    bins = 16, color = IMPRINT_PALETTE[2],
    strokewidth = 1, strokecolor = PAGE_BG,
)

volume_colors = [
    d == spike_day ? IMPRINT_PALETTE[3] : RGBAf(IMPRINT_PALETTE[3].r, IMPRINT_PALETTE[3].g, IMPRINT_PALETTE[3].b, 0.6)
    for d in eachindex(trading_day)
]
barplot!(
    ax_volume, trading_day, volume_vals;
    color = volume_colors, width = 0.8,
    strokewidth = 0.5, strokecolor = PAGE_BG,
)

scatter!(
    ax_scatter, rows[!, DAILY_RETURN], rows[!, VOLUME];
    color = IMPRINT_PALETTE[4], markersize = 10, strokewidth = 0,
)

colgap!(fig.layout, 40)
rowgap!(fig.layout, 28)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
