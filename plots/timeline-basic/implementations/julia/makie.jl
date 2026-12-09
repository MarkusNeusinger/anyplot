# anyplot.ai
# timeline-basic: Event Timeline
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-09

using CairoMakie
using DataFrames
using Dates
using Colors
using Random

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
const LANE_LIMIT = 1.6    # half-height of the label lanes above and below the baseline

# Columns: set these to your table's column names
const DATE     = "date"        # role: date
const EVENT    = "event"       # role: event
const CATEGORY = "category"    # role: category

# Data: replace this block with your own table, for example df = CSV.read("events.csv", DataFrame)
Random.seed!(42)
df = DataFrame(
    DATE => [
        Date(2024, 1, 15), Date(2024, 2, 20), Date(2024, 3, 10), Date(2024, 4, 5),
        Date(2024, 5, 18), Date(2024, 6, 22), Date(2024, 7, 30), Date(2024, 9, 2),
        Date(2024, 10, 14), Date(2024, 11, 25),
    ],
    EVENT => [
        "Kickoff & Planning", "Requirements Signed Off", "Architecture Design",
        "UI Prototype Approved", "Core API Complete", "Database Migration",
        "Feature Freeze", "Beta Release", "Security Audit Passed", "General Availability",
    ],
    CATEGORY => [
        "Planning", "Planning", "Design", "Design", "Build", "Build", "Build",
        "Testing", "Testing", "Launch",
    ],
)

# Plot: reads only df and the constants above
dates       = df[!, DATE]
cat_values  = string.(coalesce.(df[!, CATEGORY], "Unknown"))
categories  = unique(cat_values)
group       = [findfirst(==(c), categories) for c in cat_values]
palette_idx = mod1.(group, length(IMPRINT_PALETTE))
event_color = IMPRINT_PALETTE[palette_idx]
day_numbers = Float64.(Dates.value.(dates .- minimum(dates)))
years       = sort(unique(year.(dates)))
year_label  = join(string.(years), "–")

title_str = "timeline-basic · julia · makie · anyplot.ai"

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = title_str,
    titlesize          = 27,
    titlecolor         = INK,
    backgroundcolor    = PAGE_BG,
    xlabel             = year_label,
    xlabelsize         = 14,
    xlabelcolor        = INK,
    xticksvisible      = false,
    xticklabelsvisible = false,
    leftspinevisible   = false,
    rightspinevisible  = false,
    topspinevisible    = false,
    bottomspinecolor   = INK_SOFT,
    yticksvisible      = false,
    yticklabelsvisible = false,
    xgridvisible       = false,
    ygridvisible       = false,
)

hidespines!(ax, :l, :r, :t)
ylims!(ax, -LANE_LIMIT, LANE_LIMIT)

# Baseline axis
hlines!(ax, [0]; color = INK_SOFT, linewidth = 2)

# Stems + alternating labels above/below to prevent overlap
for (i, day) in enumerate(day_numbers)
    above = isodd(i)
    stem_top = above ? 0.9 : -0.9
    label_y = above ? 1.1 : -1.1

    lines!(ax, [day, day], [0.0, stem_top]; color = event_color[i], linewidth = 2)

    label = df[i, EVENT] * "\n" * Dates.format(dates[i], "u d")
    text!(
        ax, day, label_y;
        text  = label,
        color = INK,
        fontsize = 13,
        align = (:center, above ? :bottom : :top),
        lineheight = 1.3,
    )
end

scatter!(
    ax, day_numbers, zeros(length(day_numbers));
    color = event_color, markersize = 20, strokewidth = 2, strokecolor = PAGE_BG,
)

# Legend for categories
legend_elements = [
    MarkerElement(color = IMPRINT_PALETTE[palette_idx[findfirst(==(c), cat_values)]], marker = :circle, markersize = 16)
    for c in categories
]
Legend(
    fig[2, 1], legend_elements, categories;
    orientation = :horizontal,
    framevisible = false,
    labelcolor = INK_SOFT,
    labelsize = 12,
    tellwidth = false,
    tellheight = true,
)
rowsize!(fig.layout, 2, Relative(0.08))

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
