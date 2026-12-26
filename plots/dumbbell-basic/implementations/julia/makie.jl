# anyplot.ai
# dumbbell-basic: Basic Dumbbell Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames

const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED   = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"

# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73",  # 1 — brand green (first series)
    colorant"#C475FD",  # 2 — lavender
    colorant"#4467A3",  # 3 — blue
    colorant"#BD8233",  # 4 — ochre
    colorant"#AE3030",  # 5 — matte red
    colorant"#2ABCCD",  # 6 — cyan
    colorant"#954477",  # 7 — rose
    colorant"#99B314",  # 8 — lime
]

# Columns: set these to your table's column names
const GAUGE       = "Gauge"            # role: category
const SPRING      = "Spring"           # role: start_value
const AUTUMN      = "Autumn"           # role: end_value
const LEVEL_LABEL = "River level (m)"  # role: extra

# Data: replace this block with your own table, for example df = CSV.read("gauges.csv", DataFrame)
# Ten invented gauges in table order, from the source down to the mouth
df = DataFrame(
    GAUGE  => ["Highmoor", "Alderbeck", "Stonebridge", "Kelder Weir", "Ashford",
               "Marlow Locks", "Penwick", "Corbridge", "Saltmarsh", "Tidewater"],
    SPRING => [5.1, 4.6, 4.0, 3.5, 3.0, 2.4, 1.9, 1.4, 0.9, 0.5],
    AUTUMN => [3.2, 3.1, 3.0, 2.6, 2.3, 2.8, 1.2, 1.3, 0.6, 0.2],
)

# Plot: reads only df and the constants above
rows          = dropmissing(df, [GAUGE, SPRING, AUTUMN])
gauges        = rows[!, GAUGE]
spring_levels = rows[!, SPRING]
autumn_levels = rows[!, AUTUMN]
changes       = autumn_levels .- spring_levels

n     = length(gauges)
y_pos = Float64.(n:-1:1)  # first table row (the source) on top

all_levels = vcat(spring_levels, autumn_levels)
lo_tick    = floor(Int, minimum(all_levels))
hi_tick    = ceil(Int, maximum(all_levels))

seg_x = reduce(vcat, [[spring_levels[i], autumn_levels[i]] for i in 1:n])
seg_y = reduce(vcat, [[y_pos[i],         y_pos[i]]         for i in 1:n])

title_str = "River Level in Spring and Autumn · dumbbell-basic · julia · makie · anyplot.ai"

# dots 45 px wide in the saved 3200 px PNG (Makie draws a marker about 0.7 of its nominal size)
dot_size = 32.5

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = title_str,
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = LEVEL_LABEL,
    xlabelcolor        = INK,
    xlabelsize         = 14,
    ylabel             = GAUGE,
    ylabelcolor        = INK,
    ylabelsize         = 14,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xticklabelsize     = 12,
    yticklabelsize     = 12,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    ytickwidth         = 0,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    yticks             = (y_pos, gauges),
    xticks             = lo_tick:hi_tick,
    xgridvisible       = true,
    ygridvisible       = false,
    xgridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.12),
    xminorgridvisible  = false,
    yminorgridvisible  = false,
)

# Connecting lines: thin and soft, so the dots dominate
linesegments!(ax, seg_x, seg_y; color = RGBAf(INK_MUTED.r, INK_MUTED.g, INK_MUTED.b, 0.55), linewidth = 1.5)

scatter!(ax, spring_levels, y_pos;
    color       = IMPRINT_PALETTE[1],
    markersize  = dot_size,
    strokewidth = 0,
    label       = SPRING,
)
scatter!(ax, autumn_levels, y_pos;
    color       = IMPRINT_PALETTE[2],
    markersize  = dot_size,
    strokewidth = 0,
    label       = AUTUMN,
)

# Change labels beside each autumn dot, on the side away from its line
for i in 1:n
    falls  = changes[i] < 0
    amount = round(abs(changes[i]); digits = 1)
    label  = "$(falls ? "−" : "+")$(amount) m"
    for (layer_color, layer_stroke) in ((PAGE_BG, 5), (INK_SOFT, 0))
        # page-coloured halo layer first, so the grid never runs through the text
        text!(ax, autumn_levels[i], y_pos[i];
            text        = label,
            color       = layer_color,
            fontsize    = 13,
            align       = (falls ? :right : :left, :center),
            offset      = (falls ? -(dot_size / 2 + 6) : dot_size / 2 + 6, 0),
            strokewidth = layer_stroke,
            strokecolor = PAGE_BG,
        )
    end
end

# Legend above the rows, no frame, inside the full-width axis
axislegend(ax;
    position        = :ct,
    orientation     = :horizontal,
    framevisible    = false,
    backgroundcolor = :transparent,
    labelcolor      = INK_SOFT,
    labelsize       = 14,
    markersize      = 18,
)

xlims!(ax, lo_tick - 0.5, hi_tick + 0.3)
ylims!(ax, 0.5, n + 1.0)

save("plot-$(THEME).png", fig; px_per_unit = 2)
