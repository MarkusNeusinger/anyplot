# anyplot.ai
# line-annotated-events: Annotated Line Plot with Event Markers
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Dates
using Random

# --- Theme tokens -----------------------------------------------------------
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const DATE = "Date"                  # role: date
const PRICE = "Share Price (USD)"    # role: value
# Event date, Event and Event type are missing or empty on days without an event
const EVENT_DATE = "Event date"      # role: event_date
const EVENT = "Event"                # role: event_label
const EVENT_TYPE = "Event type"      # role: event_label

# Data: replace this block with your own table, for example df = CSV.read("prices.csv", DataFrame)
Random.seed!(42)
n_days = 365
day_index = 0:(n_days - 1)
price = 148.0 .+ 0.14 .* day_index .+ 6.0 .* sin.(2π .* day_index ./ 90) .+ cumsum(randn(n_days) .* 1.1)
event_rows = Dict(
    18 => ("Q4 Earnings Beat", "Positive event"),
    109 => ("Q1 Earnings Miss", "Negative event"),
    200 => ("Product Launch", "Positive event"),
    291 => ("Q3 Earnings Beat", "Positive event"),
    352 => ("Analyst Downgrade", "Negative event"),
)
df = DataFrame(
    DATE => Date(2024, 1, 1) .+ Day.(day_index),
    PRICE => price,
    EVENT_DATE => [haskey(event_rows, i + 1) ? Date(2024, 1, 1) + Day(i) : missing for i in day_index],
    EVENT => [haskey(event_rows, i + 1) ? event_rows[i + 1][1] : "" for i in day_index],
    EVENT_TYPE => [haskey(event_rows, i + 1) ? event_rows[i + 1][2] : "" for i in day_index],
)

# Plot: reads only df and the constants above
start_date = minimum(df[!, DATE])
x_days = Float64.(Dates.value.(df[!, DATE] .- start_date))
y_vals = coalesce.(df[!, PRICE], NaN)
event_text = coalesce.(df[!, EVENT], "")
event_kind = coalesce.(df[!, EVENT_TYPE], "")
ev = findall(!ismissing, df[!, EVENT_DATE])
event_x = x_days[ev]
event_y = y_vals[ev]
event_label = event_text[ev]
types = sort(unique(event_kind[ev]))

# One color per event type, in sorted order: matte red (palette position 5) first, then blue, ochre, cyan
type_order = [5, 3, 4, 6, 2, 7, 8, 1]
type_color = [IMPRINT_PALETTE[type_order[mod1(i, length(type_order))]] for i in eachindex(types)]
event_color = [type_color[findfirst(==(t), types)] for t in event_kind[ev]]

month_starts = [Date(2024, m, 1) for m in 1:12]
month_ticks = Float64.(Dates.value.(month_starts .- start_date))
month_labels = Dates.format.(month_starts, "u")

title_text = "line-annotated-events · julia · makie · anyplot.ai"

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = title_text,
    titlesize         = 20,
    titlecolor        = INK,
    xlabel            = "$(DATE) ($(Dates.year(start_date)))",
    ylabel            = PRICE,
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
    xgridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.15),
    ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xminorgridvisible = false,
    yminorgridvisible = false,
    xticks            = (month_ticks, month_labels),
)

y_low, y_high = extrema(filter(!isnan, y_vals))
price_range = y_high - y_low
ylims!(ax, y_low - 0.1 * price_range, y_high + 0.3 * price_range)
xlims!(ax, minimum(x_days), maximum(x_days))

# Dashed event rules behind the data line, colored by event type
vlines!(ax, event_x; color = event_color, linestyle = :dash, linewidth = 1.8)
lines!(ax, x_days, y_vals; color = IMPRINT_PALETTE[1], linewidth = 2.5)
scatter!(ax, event_x, event_y; color = event_color, markersize = 14,
         strokewidth = 1.5, strokecolor = PAGE_BG)

# Labels: beside their rule, alternating in two tiers, and always above the price
# line within the label's span. An event near the right edge puts its label on the
# left of its rule so it stays inside the axes.
label_span = 0.1 * (maximum(x_days) - minimum(x_days))
label_tier = [0.05, 0.14, 0.05, 0.14, 0.05] .* price_range
for (i, (ex, lbl)) in enumerate(zip(event_x, event_label))
    flip = ex + label_span > maximum(x_days)
    near = flip ? (x_days .>= ex - label_span) .& (x_days .<= ex) :
                  (x_days .>= ex) .& (x_days .<= ex + label_span)
    label_y = maximum(y_vals[near]) + label_tier[mod1(i, length(label_tier))]
    text!(ax, ex + (flip ? -3.0 : 3.0), label_y; text = lbl, color = INK, fontsize = 12,
          align = (flip ? :right : :left, :bottom))
end

legend_elements = vcat(
    [LineElement(color = IMPRINT_PALETTE[1], linewidth = 2.5)],
    [MarkerElement(color = c, marker = :circle, markersize = 14,
                   strokecolor = PAGE_BG, strokewidth = 1.5) for c in type_color],
)
Legend(fig[1, 1], legend_elements, vcat(["Share price"], types);
       tellwidth = false, tellheight = false, halign = :left, valign = :top,
       margin = (10, 10, 10, 10), framevisible = true,
       backgroundcolor = ELEVATED_BG, labelcolor = INK, framecolor = INK_SOFT)

# --- Save ----------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
