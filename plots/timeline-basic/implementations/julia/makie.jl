# anyplot.ai
# timeline-basic: Event Timeline
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using DataFrames
using Dates
using Colors

# --- Theme tokens -----------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
const LABEL_SIZE = 16     # event names, dates and date ticks
const STEM_NEAR  = 0.30   # connector length of the short label slot
const STEM_FAR   = 0.62   # connector length of the long label slot
const Y_LIMIT    = 0.76   # half-height of the drawing, just past the lowest label

# Columns: set these to your table's column names
const DATE     = "date"        # role: date
const EVENT    = "event"       # role: event
const CATEGORY = "category"    # role: category

# Data: replace this block with your own table, for example df = CSV.read("events.csv", DataFrame)
df = DataFrame(
    DATE => [
        Date(2026, 1, 10), Date(2026, 1, 13), Date(2026, 1, 15), Date(2026, 1, 17),
        Date(2026, 1, 18), Date(2026, 1, 19), Date(2026, 1, 20), Date(2026, 1, 28),
        Date(2026, 1, 30), Date(2026, 2, 2),
    ],
    EVENT => [
        "Leave harbor", "Dolphins", "Fix the pump", "Gale warning", "Storm peak",
        "Sail torn", "Calm sea", "Humpback whales", "Land in sight", "Drop anchor",
    ],
    CATEGORY => [
        "Route", "Wildlife", "Boat", "Weather", "Weather",
        "Boat", "Weather", "Wildlife", "Route", "Route",
    ],
)

# Plot: reads only df and the constants above
dates       = df[!, DATE]
names       = string.(coalesce.(df[!, EVENT], ""))
cat_values  = string.(coalesce.(df[!, CATEGORY], "Unknown"))
categories  = unique(cat_values)
group       = [findfirst(==(c), categories) for c in cat_values]
event_color = IMPRINT_PALETTE[group]
day_numbers = Float64.(Dates.value.(dates .- minimum(dates)))
span        = maximum(day_numbers)
years       = sort(unique(year.(dates)))
year_label  = join(string.(years), "–")

# Date ticks: the smallest step that keeps about a dozen ticks across the story
step_days  = minimum(filter(s -> span / s <= 12, [1, 2, 3, 7, 14, 30, 61, 91, 182, 365, 730, 1825, 3650, 36500]))
tick_fmt   = step_days < 60 ? "u d" : step_days < 365 ? "u yyyy" : "yyyy"
tick_days  = collect(0.0:step_days:span)
tick_dates = minimum(dates) .+ Day.(round.(Int, tick_days))
tick_text  = [Dates.format(d, tick_fmt) for d in tick_dates]

title_str = "Ocean Crossing · timeline-basic · julia · makie · anyplot.ai"

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
    figure_padding  = (24, 24, 6, 8),
)

pad = max(span, 1.0) * 0.06
ax = Axis(
    fig[1, 1];
    title              = title_str,
    titlesize          = 27,
    titlecolor         = INK,
    titlegap           = 6,
    backgroundcolor    = PAGE_BG,
    xlabel             = "Date ($(year_label))",
    xlabelsize         = 16,
    xlabelcolor        = INK,
    xlabelpadding      = 4,
    xticks             = (tick_days, tick_text),
    xticklabelsize     = LABEL_SIZE,
    xticklabelcolor    = INK_SOFT,
    xtickcolor         = INK_SOFT,
    xticksize          = 6,
    xticklabelpad      = 3,
    bottomspinevisible = false,
    leftspinevisible   = false,
    rightspinevisible  = false,
    topspinevisible    = false,
    yticksvisible      = false,
    yticklabelsvisible = false,
    xgridvisible       = false,
    ygridvisible       = false,
)

xlims!(ax, -pad, max(span, 1.0) + pad)
ylims!(ax, -Y_LIMIT, Y_LIMIT)

# The time line: the only horizontal line
hlines!(ax, [0]; color = INK_SOFT, linewidth = 2)

# Connectors end right before the label; labels alternate above and below and
# take a short or a long slot in turn so neighbours stay clear of each other
for (i, day) in enumerate(day_numbers)
    above = isodd(i)
    slot  = isodd(cld(i, 2)) ? STEM_NEAR : STEM_FAR
    tip   = above ? slot : -slot

    lines!(ax, [day, day], [0.0, tip]; color = event_color[i], linewidth = 2.5)

    text!(
        ax, day, tip;
        text       = names[i] * "\n" * Dates.format(dates[i], "u d"),
        color      = INK,
        fontsize   = LABEL_SIZE,
        align      = (:center, above ? :bottom : :top),
        offset     = (0, above ? 4 : -4),
        lineheight = 1.1,
    )
end

scatter!(
    ax, day_numbers, zeros(length(day_numbers));
    color = event_color, markersize = 20, strokewidth = 2, strokecolor = PAGE_BG,
)

# Legend for categories
legend_elements = [
    MarkerElement(color = IMPRINT_PALETTE[i], marker = :circle, markersize = 18)
    for i in eachindex(categories)
]
Legend(
    fig[2, 1], legend_elements, categories;
    orientation  = :horizontal,
    framevisible = false,
    labelcolor   = INK_SOFT,
    labelsize    = 16,
    tellwidth    = false,
    tellheight   = true,
    padding      = (0, 0, 0, 0),
    margin       = (0, 0, 0, 0),
)
rowgap!(fig.layout, 1, 10)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
