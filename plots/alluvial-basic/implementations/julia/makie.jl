# anyplot.ai
# alluvial-basic: Basic Alluvial Diagram
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-02

using CairoMakie
using Colors
using DataFrames

# Theme tokens
const THEME     = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG   = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK       = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT  = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"
# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const FROM_STAGE = "From stage"     # role: x
const TO_STAGE   = "To stage"       # role: x
const FROM_TRACK = "From track"     # role: group
const TO_TRACK   = "To track"       # role: group
const STUDENTS   = "Students"       # role: value

# Data: academic track transitions across four semesters; replace with your own table
semesters = ["Semester 1", "Semester 2", "Semester 3", "Semester 4"]
tracks    = ["STEM", "Business", "Humanities", "Undecided"]
# flows[t][i, j]: students moving from track i (stage t) to track j (stage t+1)
flows = [
    Float64[110 15 10  5; 10 70 15  5;  5 10 60  5; 20 15 10 15],
    Float64[120 15  5  5; 10 80 15  5;  5 10 70 10; 10  8  5  7],
    Float64[130 10  3  2;  8 90 10  5;  3  7 80  5;  5  5  5 12],
]
rows = [(semesters[t], semesters[t + 1], tracks[i], tracks[j], flows[t][i, j])
        for t in eachindex(flows) for i in eachindex(tracks) for j in eachindex(tracks)]
df = DataFrame(
    FROM_STAGE => [r[1] for r in rows],
    TO_STAGE   => [r[2] for r in rows],
    FROM_TRACK => [r[3] for r in rows],
    TO_TRACK   => [r[4] for r in rows],
    STUDENTS   => [r[5] for r in rows],
)

# Plot: reads only df and the constants above
stages = unique(vcat(df[!, FROM_STAGE], df[!, TO_STAGE]))
cats   = unique(vcat(df[!, FROM_TRACK], df[!, TO_TRACK]))
nt     = length(stages)
ncat   = length(cats)
# The last-listed track is the neutral, uncommitted state: it takes the muted anchor, not a categorical slot
category_colors = [k == ncat ? INK_MUTED : IMPRINT_PALETTE[mod1(k, length(IMPRINT_PALETTE))] for k in 1:ncat]

# flow[t][i, j] from df; value[t, k] is the size of track k at stage t
flow = [zeros(ncat, ncat) for _ in 1:(nt - 1)]
for r in eachrow(dropmissing(df))
    t = findfirst(==(r[FROM_STAGE]), stages)
    flow[t][findfirst(==(r[FROM_TRACK]), cats), findfirst(==(r[TO_TRACK]), cats)] += r[STUDENTS]
end
value = zeros(nt, ncat)
for t in 1:(nt - 1)
    value[t, :] = vec(sum(flow[t]; dims = 2))
end
value[nt, :] = vec(sum(flow[nt - 1]; dims = 1))

# Stack each column's tracks top-to-bottom with a fixed gap
gap = maximum(value) * 0.04
node_top = zeros(nt, ncat)
node_bot = zeros(nt, ncat)
for t in 1:nt
    cursor = 0.0
    for k in 1:ncat
        node_top[t, k] = cursor
        node_bot[t, k] = cursor - value[t, k]
        cursor = node_bot[t, k] - gap
    end
end

node_halfwidth = 0.06
npts = 40

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
    figure_padding  = (130, 130, 10, 10),
)

ax = Axis(
    fig[1, 1];
    title              = "alluvial-basic · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xticks             = (1:nt, stages),
    xticklabelsize     = 16,
    xticklabelcolor    = INK,
    xticksvisible      = false,
    yticksvisible      = false,
    yticklabelsvisible = false,
    ylabelvisible      = false,
    xgridvisible       = false,
    ygridvisible       = false,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinevisible   = false,
    bottomspinecolor   = INK_SOFT,
    backgroundcolor    = PAGE_BG,
)

# Flow bands (drawn first, beneath the nodes). Sub-segments within a source
# node are ordered by destination, and within a destination node by source.
for t in 1:(nt - 1)
    out_cursor = copy(node_top[t, :])
    in_cursor  = copy(node_top[t + 1, :])
    for i in 1:ncat, j in 1:ncat
        f = flow[t][i, j]
        f <= 0 && continue

        src_top = out_cursor[i]
        src_bot = src_top - f
        out_cursor[i] = src_bot

        dst_top = in_cursor[j]
        dst_bot = dst_top - f
        in_cursor[j] = dst_bot

        x_left  = t + node_halfwidth
        x_right = (t + 1) - node_halfwidth
        xs = range(x_left, x_right, length = npts)
        ease = [(1 - cos(pi * (x - x_left) / (x_right - x_left))) / 2 for x in xs]
        ys_top = src_top .+ (dst_top - src_top) .* ease
        ys_bot = src_bot .+ (dst_bot - src_bot) .* ease

        band_pts = vcat(Point2f.(xs, ys_top), Point2f.(reverse(xs), reverse(ys_bot)))
        poly!(ax, band_pts; color = (category_colors[i], 0.55), strokewidth = 0)
    end
end

# Nodes (stacked track blocks per stage)
for t in 1:nt, k in 1:ncat
    corners = Point2f[
        (t - node_halfwidth, node_top[t, k]),
        (t + node_halfwidth, node_top[t, k]),
        (t + node_halfwidth, node_bot[t, k]),
        (t - node_halfwidth, node_bot[t, k]),
    ]
    poly!(ax, corners; color = category_colors[k], strokecolor = PAGE_BG, strokewidth = 2)
end

# Track labels with counts at the first and last column
for k in 1:ncat
    y_first = (node_top[1, k] + node_bot[1, k]) / 2
    text!(ax, 1 - node_halfwidth - 0.04, y_first;
          text = "$(cats[k]) ($(round(Int, value[1, k])))",
          align = (:right, :center), color = INK, fontsize = 14)

    y_last = (node_top[nt, k] + node_bot[nt, k]) / 2
    text!(ax, nt + node_halfwidth + 0.04, y_last;
          text = "$(cats[k]) ($(round(Int, value[nt, k])))",
          align = (:left, :center), color = INK, fontsize = 14)
end

xlims!(ax, 1 - 0.9, nt + 0.9)

legend_elems = [PolyElement(color = c) for c in category_colors]
Legend(
    fig[2, 1], legend_elems, cats, "Track";
    orientation = :horizontal, tellwidth = false, framevisible = false,
    labelcolor = INK, titlecolor = INK, labelsize = 16, titlesize = 16,
)
rowsize!(fig.layout, 2, Relative(0.08))

save("plot-$(THEME).png", fig; px_per_unit = 2)
