# anyplot.ai
# alluvial-basic: Basic Alluvial Diagram
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-02

using CairoMakie
using Colors
using DataFrames

# --- Theme tokens -------------------------------------------------------------
const THEME     = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG   = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK       = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT  = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"
const IMPRINT_PALETTE = [
    colorant"#009E73",  # 1 - brand green
    colorant"#C475FD",  # 2 - lavender
    colorant"#4467A3",  # 3 - blue
    colorant"#BD8233",  # 4 - ochre
    colorant"#AE3030",  # 5 - matte red
    colorant"#2ABCCD",  # 6 - cyan
    colorant"#954477",  # 7 - rose
    colorant"#99B314",  # 8 - lime
]

# Constants
# Undecided is a neutral, uncommitted state: it takes the theme-adaptive muted anchor.
const SEMANTIC = Dict("Undecided" => INK_MUTED)

# Columns: set these to your table's column names
const SEMESTER = "Semester"      # role: time_point
const TRACK    = "Track"         # role: category
const STUDENTS = "Students"      # role: value
const NEXT     = "Next track"    # role: extra
const MOVED    = "Moved"         # role: flow

# Data: academic track transitions across four semesters, one row per flow
# (students moving from TRACK in one semester to NEXT in the next); the last
# semester has no outgoing flow, so its rows carry NEXT = "" and MOVED = 0.
# Replace this block with your own table, for example df = CSV.read("tracks.csv", DataFrame)
tracks    = ["STEM", "Business", "Humanities", "Undecided"]
semesters = ["Semester 1", "Semester 2", "Semester 3", "Semester 4"]
# counts[t, k]: students in track k at semester t
counts = [
    140 100  80 60
    145 110  95 30
    145 113  95 27
    146 112  98 24
]
# moves[t][i, j]: students moving from track i (semester t) to track j (semester t + 1)
moves = [
    [110 15 10  5; 10 70 15  5;  5 10 60  5; 20 15 10 15],
    [120 15  5  5; 10 80 15  5;  5 10 70 10; 10  8  5  7],
    [130 10  3  2;  8 90 10  5;  3  7 80  5;  5  5  5 12],
]
rows = [(semesters[t], tracks[i], counts[t, i], tracks[j], moves[t][i, j])
        for t in 1:3 for i in 1:4 for j in 1:4]
append!(rows, [(semesters[4], tracks[i], counts[4, i], "", 0) for i in 1:4])
df = DataFrame(
    SEMESTER => [r[1] for r in rows],
    TRACK    => [r[2] for r in rows],
    STUDENTS => [r[3] for r in rows],
    NEXT     => [r[4] for r in rows],
    MOVED    => [r[5] for r in rows],
)

# Plot: reads only df and the constants above
time_labels = unique(df[!, SEMESTER])
categories  = unique(df[!, TRACK])
nt   = length(time_labels)
ncat = length(categories)
category_colors = [get(SEMANTIC, c, IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))]) for (i, c) in enumerate(categories)]

# values[t, k]: students in category k at time point t
values = zeros(Float64, nt, ncat)
for r in eachrow(df)
    ismissing(r[STUDENTS]) && continue
    values[findfirst(==(r[SEMESTER]), time_labels), findfirst(==(r[TRACK]), categories)] = r[STUDENTS]
end

# Stack each column's categories top-to-bottom with a fixed gap
gap = maximum(values) * 0.04
node_top = zeros(Float64, nt, ncat)
node_bot = zeros(Float64, nt, ncat)
for t in 1:nt
    cursor = 0.0
    for k in 1:ncat
        node_top[t, k] = cursor
        node_bot[t, k] = cursor - values[t, k]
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
    xticks             = (1:nt, time_labels),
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

# Flow bands (drawn first, beneath the blocks). Sub-segments within a source
# block are ordered by destination category, and within a destination block by
# source category, so bands never cross their own siblings.
out_cursor = copy(node_top)
in_cursor  = copy(node_top)
flow_rows = filter(r -> !ismissing(r[MOVED]) && !ismissing(r[NEXT]) && r[MOVED] > 0, df)
flow_t = [findfirst(==(x), time_labels) for x in flow_rows[!, SEMESTER]]
flow_i = [findfirst(==(x), categories) for x in flow_rows[!, TRACK]]
flow_j = [findfirst(==(x), categories) for x in flow_rows[!, NEXT]]
for n in sortperm(collect(zip(flow_t, flow_i, something.(flow_j, 0))))
    t, i, j = flow_t[n], flow_i[n], flow_j[n]
    (isnothing(j) || t >= nt) && continue
    f = flow_rows[n, MOVED]

    src_top = out_cursor[t, i]
    src_bot = src_top - f
    out_cursor[t, i] = src_bot

    dst_top = in_cursor[t + 1, j]
    dst_bot = dst_top - f
    in_cursor[t + 1, j] = dst_bot

    x_left  = t + node_halfwidth
    x_right = (t + 1) - node_halfwidth
    xs = range(x_left, x_right, length = npts)
    ease = [(1 - cos(pi * (x - x_left) / (x_right - x_left))) / 2 for x in xs]
    ys_top = src_top .+ (dst_top - src_top) .* ease
    ys_bot = src_bot .+ (dst_bot - src_bot) .* ease

    band_pts = vcat(Point2f.(xs, ys_top), Point2f.(reverse(xs), reverse(ys_bot)))
    poly!(ax, band_pts; color = (category_colors[i], 0.55), strokewidth = 0)
end

# Blocks (stacked category blocks per time point)
for t in 1:nt, k in 1:ncat
    corners = Point2f[
        (t - node_halfwidth, node_top[t, k]),
        (t + node_halfwidth, node_top[t, k]),
        (t + node_halfwidth, node_bot[t, k]),
        (t - node_halfwidth, node_bot[t, k]),
    ]
    poly!(ax, corners; color = category_colors[k], strokecolor = PAGE_BG, strokewidth = 2)
end

# Category labels with counts at every block: outside the first and last
# columns, just right of the block in the middle columns
for t in 1:nt, k in 1:ncat
    y_mid = (node_top[t, k] + node_bot[t, k]) / 2
    label = "$(categories[k]) ($(round(Int, values[t, k])))"
    if t == 1
        text!(ax, t - node_halfwidth - 0.04, y_mid; text = label,
              align = (:right, :center), color = INK, fontsize = 14)
    else
        text!(ax, t + node_halfwidth + 0.03, y_mid; text = label,
              align = (:left, :center), color = INK, fontsize = 14)
    end
end

xlims!(ax, 1 - 0.9, nt + 0.9)

legend_elems = [PolyElement(color = c) for c in category_colors]
Legend(
    fig[2, 1], legend_elems, categories, TRACK;
    orientation = :horizontal, tellwidth = false, framevisible = false,
    labelcolor = INK, titlecolor = INK, labelsize = 16, titlesize = 16,
)
rowsize!(fig.layout, 2, Relative(0.08))

# --- Save -----------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
