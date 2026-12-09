# anyplot.ai
# frequency-polygon-basic: Frequency Polygon for Distribution Comparison
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens (Imprint palette)
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const REACTION_TIME = "Reaction Time (ms)"  # role: values
const CONDITION = "Condition"               # role: group

# Data: replace this block with your own table, for example df = CSV.read("reaction_times.csv", DataFrame)
Random.seed!(42)
n_per_group = 300
conditions = ["Control", "Caffeine", "Sleep-deprived"]
df = DataFrame(
    CONDITION => repeat(conditions; inner = n_per_group),
    REACTION_TIME => vcat(
        280 .+ 45 .* randn(n_per_group),
        250 .+ 38 .* randn(n_per_group),
        340 .+ 60 .* randn(n_per_group),
    ),
)

# Plot: reads only df and the constants above
rows = dropmissing(df, [CONDITION, REACTION_TIME])
groups = unique(rows[!, CONDITION])

# Shared bin edges across all groups for accurate comparison
n_bins = 24
values_all = rows[!, REACTION_TIME]
edges = range(minimum(values_all), maximum(values_all); length = n_bins + 1)
bin_width = step(edges)
midpoints = [(edges[i] + edges[i + 1]) / 2 for i in 1:n_bins]

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "frequency-polygon-basic · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = REACTION_TIME,
    ylabel             = "Frequency",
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
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridvisible       = false,
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
)

# Close each polygon to zero one bin beyond each end
xs = vcat(midpoints[1] - bin_width, midpoints, midpoints[end] + bin_width)
polygons = map(groups) do group
    counts = zeros(Int, n_bins)
    for v in rows[rows[!, CONDITION] .== group, REACTION_TIME]
        counts[clamp(searchsortedlast(edges, v), 1, n_bins)] += 1
    end
    vcat(0, counts, 0)
end

# Fills first, strokes on top, so no fill tints another group's line
for (i, ys) in enumerate(polygons)
    color = IMPRINT_PALETTE[i]
    band!(ax, xs, zeros(length(ys)), ys; color = RGBAf(color.r, color.g, color.b, 0.15))
end
for (i, ys) in enumerate(polygons)
    lines!(ax, xs, ys; color = IMPRINT_PALETTE[i], linewidth = 3, label = groups[i])
end

axislegend(ax; position = :rt, framevisible = false, labelcolor = INK_SOFT)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
