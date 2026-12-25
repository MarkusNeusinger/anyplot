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
const TITLE     = "Ocean Crossing · timeline-basic · julia · makie · anyplot.ai"
const AXIS_W    = 1440    # plot width in figure units; data x and y are in these units
const LABEL_PT  = 16      # size of event names and dates
const LABEL_H   = 44      # height of a two-line label
const CHAR_W    = 9.4     # estimated width of one label character
const LANE_BASE = 120     # distance from the time line to the nearest label
const LANE_STEP = 90      # distance between stacked label rows
const STEM_GAP  = 6       # the connector stops this far before its label
const PAD       = 10      # clear space kept between labels and connectors
const TICK_STEPS = [1, 2, 3, 5, 7, 10, 14, 30, 60, 90, 180, 365, 730, 1825, 3650]

# Columns: set these to your table's column names
const DATE     = "date"        # role: date
const EVENT    = "event"       # role: event
const CATEGORY = "category"    # role: category

# Data: replace this block with your own table, for example df = CSV.read("events.csv", DataFrame)
df = DataFrame(
    DATE => [
        Date(2026, 1, 10), Date(2026, 1, 12), Date(2026, 1, 16), Date(2026, 1, 17),
        Date(2026, 1, 18), Date(2026, 1, 19), Date(2026, 1, 21), Date(2026, 1, 23),
        Date(2026, 1, 30), Date(2026, 2, 2),
    ],
    EVENT => [
        "Leave harbor", "Dolphins at the bow", "Barometer falls", "Storm hits",
        "Mainsail torn", "Storm passes", "Engine repaired", "Turn south",
        "Whales breach", "Drop anchor",
    ],
    CATEGORY => [
        "Route", "Wildlife", "Weather", "Weather", "Boat", "Weather", "Boat", "Route",
        "Wildlife", "Route",
    ],
)

# Plot: reads only df and the constants above
rows       = sort(dropmissing(df, [DATE, EVENT]), DATE)
dates      = Date.(rows[!, DATE])
event_names = string.(rows[!, EVENT])
cat_values = string.(coalesce.(rows[!, CATEGORY], "Unknown"))
categories = unique(cat_values)
group      = [findfirst(==(c), categories) for c in cat_values]
event_color = IMPRINT_PALETTE[group]
labels     = [n * "\n" * Dates.format(d, "u d") for (n, d) in zip(event_names, dates)]
label_w    = [CHAR_W * maximum(length.(split(l, "\n"))) + 2PAD for l in labels]

# Horizontal position in figure units: markers keep their true spacing in time
span     = max(Dates.value(maximum(dates) - minimum(dates)), 1)
x_pad    = maximum(label_w) / 2 + PAD
px_day   = (AXIS_W - 2x_pad) / span
x_origin = length(dates) == 1 || maximum(dates) == minimum(dates) ? AXIS_W / 2 : x_pad
x_pos    = x_origin .+ px_day .* Dates.value.(dates .- minimum(dates))

# Label rows: nearest free row, alternating above and below the time line
placed = NamedTuple[]
for i in eachindex(dates)
    sides = isodd(i) ? (1, -1) : (-1, 1)
    chosen = nothing
    for level in 1:20, side in sides
        near = LANE_BASE + (level - 1) * LANE_STEP
        free = all(placed) do p
            p.side != side && return true
            label_clash = abs(x_pos[i] - p.x) < (label_w[i] + p.w) / 2 + PAD && abs(near - p.near) < LABEL_H + PAD
            stem_in_mine = abs(p.x - x_pos[i]) < label_w[i] / 2 + PAD && p.near > near - PAD
            mine_in_stem = abs(x_pos[i] - p.x) < p.w / 2 + PAD && near > p.near - PAD
            !(label_clash || stem_in_mine || mine_in_stem)
        end
        if free
            chosen = (side = side, near = near)
            break
        end
    end
    # A crowded table with no free row keeps drawing: rows then cycle through three heights
    isnothing(chosen) && (chosen = (side = sides[1], near = LANE_BASE + mod(i, 3) * LANE_STEP))
    push!(placed, (x = x_pos[i], w = label_w[i], side = chosen.side, near = chosen.near))
end
sides_i = [p.side for p in placed]
near_i  = [p.near for p in placed]

y_top    = maximum([0.0; [near_i[i] + LABEL_H for i in eachindex(near_i) if sides_i[i] > 0]])
y_bottom = -maximum([0.0; [near_i[i] + LABEL_H for i in eachindex(near_i) if sides_i[i] < 0]]) - 14

# Date ticks below the lowest labels: the smallest step that keeps them apart
tick_step  = TICK_STEPS[something(findfirst(s -> s * px_day >= 100, TICK_STEPS), length(TICK_STEPS))]
tick_days  = 0:tick_step:span
tick_dates = minimum(dates) .+ Day.(tick_days)
tick_fmt   = span <= 400 ? "u d" : span <= 3650 ? "u yyyy" : "yyyy"
x_ticks    = (x_origin .+ px_day .* tick_days, [Dates.format(d, tick_fmt) for d in tick_dates])
years      = sort(unique(year.(dates)))
date_label = span <= 400 ? "Date ($(join(string.(years), "–")))" : "Date"

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    width              = AXIS_W,
    height             = y_top - y_bottom,
    title              = TITLE,
    titlesize          = 28,
    titlecolor         = INK,
    titlegap           = 24,
    backgroundcolor    = PAGE_BG,
    xlabel             = date_label,
    xlabelsize         = 18,
    xlabelcolor        = INK,
    xticks             = x_ticks,
    xticklabelsize     = LABEL_PT,
    xticklabelcolor    = INK_SOFT,
    xtickcolor         = INK_SOFT,
    xticksize          = 8,
    yticksvisible      = false,
    yticklabelsvisible = false,
    xgridvisible       = false,
    ygridvisible       = false,
    xminorticksvisible = false,
    bottomspinevisible = false,
    leftspinevisible   = false,
    rightspinevisible  = false,
    topspinevisible    = false,
)
xlims!(ax, 0, AXIS_W)
ylims!(ax, y_bottom, y_top)

# The time line
hlines!(ax, [0]; color = INK_SOFT, linewidth = 3)

# Connectors end just before their label; the label holds the name and the date
for i in eachindex(dates)
    s = sides_i[i]
    lines!(ax, [x_pos[i], x_pos[i]], [0.0, s * (near_i[i] - STEM_GAP)]; color = event_color[i], linewidth = 2.5)
    text!(
        ax, x_pos[i], s * near_i[i];
        text       = labels[i],
        color      = INK,
        fontsize   = LABEL_PT,
        align      = (:center, s > 0 ? :bottom : :top),
        lineheight = 1.2,
    )
end

scatter!(
    ax, x_pos, zeros(length(x_pos));
    color = event_color, markersize = 20, strokewidth = 2, strokecolor = PAGE_BG,
)

# Legend for categories
Legend(
    fig[2, 1],
    [MarkerElement(color = IMPRINT_PALETTE[i], marker = :circle, markersize = 18) for i in eachindex(categories)],
    categories;
    orientation = :horizontal,
    framevisible = false,
    labelcolor = INK,
    labelsize = 16,
    patchlabelgap = 8,
    colgap = 28,
    tellwidth = false,
    tellheight = true,
    padding = (0, 0, 0, 0),
)
rowgap!(fig.layout, 1, 30)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
