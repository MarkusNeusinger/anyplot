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
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const TRADING_DAY = "Trading Day"            # role: x
const PRICE = "Price (USD)"                  # role: y
const VOLUME = "Volume (shares)"             # role: extra
const DAILY_RETURN = "Daily Return (%)"      # role: extra

# Data: replace this block with your own table, for example df = CSV.read("market.csv", DataFrame)
# Financial dashboard: closing price, trading volume, return distribution,
# and how daily volume relates to the size of the day's price move.
Random.seed!(42)
n_days = 90
daily_pct_change = randn(n_days) .* 0.015
sample_price = 150 .* cumprod(1 .+ daily_pct_change)
sample_volume = max.(1.2e6 .+ 4.5e6 .* abs.(daily_pct_change) .+ 3e5 .* randn(n_days), 2e5)
df = DataFrame(
    TRADING_DAY => 1:n_days,
    PRICE => sample_price,
    VOLUME => sample_volume,
    DAILY_RETURN => [missing; diff(sample_price) ./ sample_price[1:(end - 1)] .* 100],
)

# Plot: reads only df and the constants above
trading_day = df[!, TRADING_DAY]
price = coalesce.(df[!, PRICE], NaN)    # a missing cell draws as a gap
volume = coalesce.(df[!, VOLUME], NaN)
returns = dropmissing(df, [DAILY_RETURN, VOLUME])

# Focal points for the dashboard's two linked panels, highlighted via color/size
# emphasis rather than text callouts (the spec doesn't request annotations).
peak_day = argmax(coalesce.(df[!, PRICE], -Inf))
spike_day = argmax(coalesce.(df[!, VOLUME], -Inf))
price_floor = minimum(skipmissing(df[!, PRICE])) * 0.985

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
    xlabel       = TRADING_DAY,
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
    ax_price, trading_day, fill(price_floor, length(trading_day)), price;
    color = (IMPRINT_PALETTE[1], 0.12),
)
lines!(ax_price, trading_day, price; color = IMPRINT_PALETTE[1], linewidth = 2.5)
scatter!(
    ax_price, [peak_day], [price[peak_day]];
    color = IMPRINT_PALETTE[1], markersize = 15,
    strokewidth = 2, strokecolor = PAGE_BG,
)

hist!(
    ax_hist, returns[!, DAILY_RETURN];
    bins = 16, color = IMPRINT_PALETTE[2],
    strokewidth = 1, strokecolor = PAGE_BG,
)

volume_colors = [
    d == spike_day ? IMPRINT_PALETTE[3] : RGBAf(IMPRINT_PALETTE[3].r, IMPRINT_PALETTE[3].g, IMPRINT_PALETTE[3].b, 0.6)
    for d in trading_day
]
barplot!(
    ax_volume, trading_day, volume;
    color = volume_colors, width = 0.8,
    strokewidth = 0.5, strokecolor = PAGE_BG,
)

scatter!(
    ax_scatter, returns[!, DAILY_RETURN], returns[!, VOLUME];
    color = IMPRINT_PALETTE[4], markersize = 10, strokewidth = 0,
)

colgap!(fig.layout, 40)
rowgap!(fig.layout, 28)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
