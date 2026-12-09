# anyplot.ai
# line-stepwise: Step Line Plot
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 86/100 | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens -----------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette — first series is always brand green
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const HOUR  = "Hour of Day"       # role: x
const STOCK = "Pallets in Stock"  # role: y

# Data: replace this block with your own table, for example df = CSV.read("stock.csv", DataFrame)
# Warehouse pallet inventory over a 24h operating day: each delivery or
# outgoing shipment nudges the stock level, which then holds constant until
# the next event — a natural fit for a post-aligned step plot.
Random.seed!(42)
n_events = 46
min_gap = 0.18
gaps = min_gap .+ rand(n_events) .* (24 / n_events - min_gap) * 1.8
event_hours = cumsum(gaps)
event_hours = event_hours[event_hours .< 24]
hours = vcat(0.0, event_hours, 24.0)

levels = zeros(Int, length(hours))
levels[1] = 950
for i in 2:length(levels)-1
    jump = rand() < 0.55 ? rand(20:80) : -rand(20:80)
    levels[i] = clamp(levels[i-1] + jump, 400, 1600)
end
levels[end] = levels[end-1]

df = DataFrame(HOUR => hours, STOCK => levels)

# Plot: reads only df and the constants above
stock_vals = coalesce.(df[!, STOCK], NaN)
peak_idx = argmax(replace(stock_vals, NaN => -Inf))
peak_hour, peak_stock = df[peak_idx, HOUR], df[peak_idx, STOCK]
last_hour = maximum(skipmissing(df[!, HOUR]))

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "line-stepwise · julia · makie · anyplot.ai",
    titlesize          = 25,
    titlecolor         = INK,
    xlabel             = HOUR,
    ylabel             = STOCK,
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
    xticks             = 0:6:ceil(Int, last_hour),
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridvisible       = false,
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    yminorgridvisible  = false,
)

stairs!(ax, coalesce.(df[!, HOUR], NaN), stock_vals; step = :post, color = IMPRINT_PALETTE[1], linewidth = 3.0)

# Focal point: call out the peak stock level reached during the day
scatter!(ax, [peak_hour], [peak_stock]; color = IMPRINT_PALETTE[1], markersize = 12, strokewidth = 2, strokecolor = PAGE_BG)
text!(
    ax, peak_hour, peak_stock;
    text = "Peak: $(peak_stock) pallets",
    color = INK,
    fontsize = 13,
    align = (peak_hour > 0.8 * last_hour ? :right : :left, :bottom),
    offset = (peak_hour > 0.8 * last_hour ? -10 : 10, 8),
)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
