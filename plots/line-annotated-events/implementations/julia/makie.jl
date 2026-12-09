# anyplot.ai
# line-annotated-events: Annotated Line Plot with Event Markers
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-05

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
const DATE = "Date"                    # role: date
const PRICE = "Share Price (USD)"      # role: value
const EVENT_DATE = "Event date"        # role: event_date
const EVENT_LABEL = "Event"            # role: event_label

# Data: event_date and event_label are missing on days without an event; replace this block with your own table, for example df = CSV.read("prices.csv", DataFrame)
Random.seed!(42)
n_days = 365
day_index = 0:(n_days - 1)
dates = Date(2024, 1, 1) .+ Day.(day_index)
price = 148.0 .+ 0.14 .* day_index .+ 6.0 .* sin.(2π .* day_index ./ 90) .+ cumsum(randn(n_days) .* 1.1)
event_rows = [17, 108, 199, 290, 351]
event_dates = Vector{Union{Missing, Date}}(missing, n_days)
event_labels = Vector{Union{Missing, String}}(missing, n_days)
event_dates[event_rows] = dates[event_rows]
event_labels[event_rows] = ["Q4 Earnings Beat", "Q1 Earnings Miss", "Product Launch", "Q3 Earnings Beat", "Analyst Downgrade"]
df = DataFrame(DATE => dates, PRICE => price, EVENT_DATE => event_dates, EVENT_LABEL => event_labels)

# Plot: reads only df and the constants above
first_date = minimum(df[!, DATE])
x_days = Float64.(Dates.value.(df[!, DATE] .- first_date))
price_values = coalesce.(df[!, PRICE], NaN)
price_lo, price_hi = extrema(skipmissing(df[!, PRICE]))
price_range = price_hi - price_lo

events = findall(!ismissing, df[!, EVENT_DATE])
event_x = x_days[events]
event_values = price_values[events]
event_texts = df[events, EVENT_LABEL]

# One colour for every event (Imprint blue): green stays the price line, and the
# dashed rule keeps events distinct from it
EVENT_COLOR = IMPRINT_PALETTE[3]
event_colors = fill(EVENT_COLOR, length(events))

month_starts = [d for d in Date(year(first_date), month(first_date), 1):Month(1):maximum(df[!, DATE]) if d >= first_date]
month_ticks = Float64.(Dates.value.(month_starts .- first_date))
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
    xlabel            = "$(DATE) ($(year(first_date)))",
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

ylims!(ax, price_lo - 0.1 * price_range, price_hi + 0.28 * price_range)

# Event markers: dashed vertical rules behind the data line, colored by sentiment
for (ex, col) in zip(event_x, event_colors)
    vlines!(ax, [ex]; color = col, linestyle = :dash, linewidth = 1.5)
end

# Main price series drawn on top of the event rules
lines!(ax, x_days, price_values; color = IMPRINT_PALETTE[1], linewidth = 2.5)

# Event point markers and alternating, close-in label offsets so each label stays
# visually tethered to its marker via a short leader
label_offsets = [(isodd(i) ? 0.14 : 0.24) * price_range for i in eachindex(events)]
label_offsets[1] = 0.5 * price_range  # lifted clear of the February peak
label_offsets[end] = 0.34 * price_range  # lifted clear of the December price swings
# the last label sits left of its marker so it stays inside the axes
label_sides = [i == lastindex(events) ? -1 : 1 for i in eachindex(events)]
for (ex, ey, lbl, off, col, side) in zip(event_x, event_values, event_texts, label_offsets, event_colors, label_sides)
    scatter!(ax, [ex], [ey]; color = col, markersize = 14,
             strokewidth = 1.5, strokecolor = PAGE_BG)
    lines!(ax, [ex, ex], [ey, ey + off - 2.5]; color = col, linewidth = 1.0)
    text!(ax, ex + 5.0 * side, ey + off; text = lbl, color = INK, fontsize = 12,
          align = (side > 0 ? :left : :right, :bottom))
end

# Inset legend: the price line and the event markers
legend_elements = [
    LineElement(color = IMPRINT_PALETTE[1], linewidth = 2.5),
    MarkerElement(color = EVENT_COLOR, marker = :circle, markersize = 14,
                  strokecolor = PAGE_BG, strokewidth = 1.5),
]
legend_labels = [PRICE, EVENT_LABEL]
Legend(fig[1, 1], legend_elements, legend_labels;
       tellwidth = false, tellheight = false, halign = :left, valign = :top,
       margin = (10, 10, 10, 10), framevisible = true,
       backgroundcolor = ELEVATED_BG, labelcolor = INK, framecolor = INK_SOFT)

# --- Save ----------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
