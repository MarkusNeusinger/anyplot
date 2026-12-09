# anyplot.ai
# network-weighted: Weighted Network Graph with Edge Thickness
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-02

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics

# --- Theme tokens -----------------------------------------------------------
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const SOURCE       = "source"        # role: source
const TARGET       = "target"        # role: target
const WEIGHT       = "weight"        # role: weight
const SOURCE_GROUP = "source_group"  # role: source_group
const TARGET_GROUP = "target_group"  # role: target_group

# Data: bilateral trade network, annual volume in billions USD; replace this block with your own edge table, for example df = CSV.read("edges.csv", DataFrame)
Random.seed!(42)
Americas, Europe, Asia = "Americas", "Europe", "Asia"
edge_rows = [
    ("USA", "Germany", 200, Americas, Europe), ("USA", "China", 575, Americas, Asia),
    ("USA", "Canada", 520, Americas, Americas), ("USA", "Mexico", 460, Americas, Americas),
    ("USA", "Japan", 240, Americas, Asia), ("USA", "UK", 175, Americas, Europe),
    ("China", "Germany", 265, Asia, Europe), ("China", "Japan", 330, Asia, Asia),
    ("China", "South Korea", 285, Asia, Asia), ("China", "Netherlands", 155, Asia, Europe),
    ("Germany", "France", 220, Europe, Europe), ("Germany", "Netherlands", 185, Europe, Europe),
    ("Germany", "UK", 165, Europe, Europe), ("France", "UK", 140, Europe, Europe),
    ("UK", "Netherlands", 120, Europe, Europe), ("Japan", "South Korea", 130, Asia, Asia),
    ("India", "China", 110, Asia, Asia), ("India", "USA", 95, Asia, Americas),
    ("Brazil", "USA", 80, Americas, Americas), ("Brazil", "China", 90, Americas, Asia),
    ("Mexico", "China", 65, Americas, Asia), ("Canada", "China", 75, Americas, Asia),
    ("Netherlands", "France", 90, Europe, Europe), ("South Korea", "USA", 105, Asia, Americas),
]
df = DataFrame(
    SOURCE => [r[1] for r in edge_rows],
    TARGET => [r[2] for r in edge_rows],
    WEIGHT => [r[3] for r in edge_rows],
    SOURCE_GROUP => [r[4] for r in edge_rows],
    TARGET_GROUP => [r[5] for r in edge_rows],
)

# Plot: reads only df and the constants above
# --- Derived from df ----------------------------------------------------------
countries = unique(vec(permutedims(hcat(df[!, SOURCE], df[!, TARGET]))))
n = length(countries)
node_index = Dict(c => i for (i, c) in enumerate(countries))
region_names = unique(vec(permutedims(hcat(df[!, SOURCE_GROUP], df[!, TARGET_GROUP]))))
node_group = Dict{String,String}()
for row in eachrow(df)
    node_group[row[SOURCE]] = row[SOURCE_GROUP]
    node_group[row[TARGET]] = row[TARGET_GROUP]
end
region = [findfirst(==(node_group[c]), region_names) for c in countries]

edges = [(node_index[r[SOURCE]], node_index[r[TARGET]], r[WEIGHT]) for r in eachrow(df)]
weights = df[!, WEIGHT]
min_weight, max_weight = extrema(weights)
mean_weight = mean(weights)

weighted_degree = zeros(Float64, n)
for (a, b, w) in edges
    weighted_degree[a] += w
    weighted_degree[b] += w
end

# --- Force-directed layout, weight-scaled attraction (hand-rolled
#     Fruchterman-Reingold — no NetworkLayout.jl, which is not installed
#     in the CI runtime). Heavier edges pull their endpoints closer. --------
pos_x = randn(n) .* 3.0
pos_y = randn(n) .* 3.0
k = sqrt(180.0 / n)

for iter in 0:299
    t_step = max(1.0 * 0.97^iter, 0.005)
    dx = zeros(n)
    dy = zeros(n)

    for i in 1:n, j in 1:n
        if i != j
            δx = pos_x[i] - pos_x[j]
            δy = pos_y[i] - pos_y[j]
            d  = max(sqrt(δx^2 + δy^2), 1e-4)
            f  = k^2 / d
            dx[i] += δx / d * f
            dy[i] += δy / d * f
        end
    end

    for (a, b, w) in edges
        δx = pos_x[a] - pos_x[b]
        δy = pos_y[a] - pos_y[b]
        d  = max(sqrt(δx^2 + δy^2), 1e-4)
        f  = (w / mean_weight) * d^2 / k
        dx[a] -= δx / d * f
        dy[a] -= δy / d * f
        dx[b] += δx / d * f
        dy[b] += δy / d * f
    end

    for i in 1:n
        disp = sqrt(dx[i]^2 + dy[i]^2)
        if disp > 0
            pos_x[i] += dx[i] / disp * min(disp, t_step)
            pos_y[i] += dy[i] / disp * min(disp, t_step)
        end
    end
end

pos_x = 0.06 .+ 0.88 .* (pos_x .- minimum(pos_x)) ./ (maximum(pos_x) - minimum(pos_x))
pos_y = 0.10 .+ 0.82 .* (pos_y .- minimum(pos_y)) ./ (maximum(pos_y) - minimum(pos_y))

node_colors = [IMPRINT_PALETTE[region[i]] for i in 1:n]
node_sizes  = 20.0 .+ 40.0 .* (weighted_degree .- minimum(weighted_degree)) ./
              (maximum(weighted_degree) - minimum(weighted_degree))

# --- Plot ---------------------------------------------------------------
title_text = "Global Trade Network · network-weighted · julia · makie · anyplot.ai"
title_size = length(title_text) > 67 ? round(Int, 20 * 67 / length(title_text)) : 20

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = title_text,
    titlesize          = title_size,
    titlecolor         = INK,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinevisible   = false,
    bottomspinevisible = false,
    xgridvisible       = false,
    ygridvisible       = false,
    xticksvisible      = false,
    yticksvisible      = false,
    xticklabelsvisible = false,
    yticklabelsvisible = false,
)

limits!(ax, 0, 1, 0, 1)

# Edges — linewidth encodes trade volume, the spec's primary signal. Each
# edge is a 2-segment polyline bowed through a perpendicular-offset midpoint
# (sign alternating by index) so near-parallel edges converging on the same
# hub node stay visually separable instead of overlapping — still a single
# batched linesegments! call.
# Distance from a node to a segment, in rough pixel-proportional units
# (x spans about 1300 px, y about 740 px)
seg_dist(px, py, x1, y1, x2, y2) = begin
    sx, sy = 1300.0, 740.0
    vx, vy = (x2 - x1) * sx, (y2 - y1) * sy
    wx, wy = (px - x1) * sx, (py - y1) * sy
    t = clamp((wx * vx + wy * vy) / max(vx^2 + vy^2, 1e-9), 0.0, 1.0)
    sqrt((wx - t * vx)^2 + (wy - t * vy)^2) / 1300.0
end

edge_points = Vector{Point2f}(undef, 4 * length(edges))
edge_widths = Vector{Float32}(undef, 4 * length(edges))
edge_mid    = Vector{Point2f}(undef, length(edges))
top_idx     = argmax(weights)
for (idx, (a, b, w)) in enumerate(edges)
    p1 = Point2f(pos_x[a], pos_y[a])
    p2 = Point2f(pos_x[b], pos_y[b])
    edx, edy = pos_x[b] - pos_x[a], pos_y[b] - pos_y[a]
    ed = max(sqrt(edx^2 + edy^2), 1e-4)
    perp_x, perp_y = -edy / ed, edx / ed
    curve_sign = isodd(idx) ? 1.0 : -1.0
    mx, my = (pos_x[a] + pos_x[b]) / 2, (pos_y[a] + pos_y[b]) / 2
    # Try bow offsets from small to large, alternating side, and keep the first
    # one whose path stays clear of every node that is not an endpoint
    mid = Point2f(mx, my)
    for bow in (0.028, 0.06, 0.09, 0.12, 0.16, 0.2), side in (curve_sign, -curve_sign)
        mid = Point2f(mx + perp_x * bow * side, my + perp_y * bow * side)
        clear = all(
            min(seg_dist(pos_x[c], pos_y[c], pos_x[a], pos_y[a], mid[1], mid[2]),
                seg_dist(pos_x[c], pos_y[c], mid[1], mid[2], pos_x[b], pos_y[b])) > 0.05
            for c in 1:n if c != a && c != b
        )
        clear && break
    end
    edge_mid[idx] = mid

    width = 1.4 + (w - min_weight) / (max_weight - min_weight) * (9.0 - 1.4)
    edge_points[4idx - 3] = p1
    edge_points[4idx - 2] = mid
    edge_points[4idx - 1] = mid
    edge_points[4idx]     = p2
    edge_widths[4idx - 3] = width
    edge_widths[4idx - 2] = width
    edge_widths[4idx - 1] = width
    edge_widths[4idx]     = width
end
linesegments!(ax, edge_points; color = (INK_SOFT, 0.4), linewidth = edge_widths)

# Highlight the single strongest trade corridor as a sharper storytelling focal point
top_a, top_b, top_w = edges[top_idx]
top_width = 1.4 + (top_w - min_weight) / (max_weight - min_weight) * (9.0 - 1.4)
lines!(
    ax,
    [Point2f(pos_x[top_a], pos_y[top_a]), edge_mid[top_idx], Point2f(pos_x[top_b], pos_y[top_b])];
    color     = (IMPRINT_PALETTE[1], 0.85),
    linewidth = top_width + 1.5,
)
# Label position: scan beside the corridor, nearest first, and keep the first
# spot whose text box clears every other edge segment and every node
label_pos = Point2f(edge_mid[top_idx][1], edge_mid[top_idx][2])
ta, tb = Point2f(pos_x[top_a], pos_y[top_a]), Point2f(pos_x[top_b], pos_y[top_b])
found = false
mid_top = edge_mid[top_idx]
grid = [Point2f(gx, gy) for gx in 0.05:0.01:0.95, gy in 0.08:0.01:0.94]
sort!(vec(grid); by = g -> hypot((g[1] - mid_top[1]) * 1300, (g[2] - mid_top[2]) * 740))
for cand in vec(grid)
    found && break
    boxes = [(cand[1] + dx / 1300.0, cand[2] + dy / 740.0) for dx in -120:20:120, dy in (-10, 0, 10)]
    clear_edges = all(
        seg_dist(bx, by, edge_points[2j - 1][1], edge_points[2j - 1][2], edge_points[2j][1], edge_points[2j][2]) > 0.009
        for (bx, by) in boxes for j in 1:(2 * length(edges))
    )
    clear_nodes = all(seg_dist(pos_x[c], pos_y[c], cand[1], cand[2], cand[1], cand[2]) > 0.045 for c in 1:n)
    if clear_edges && clear_nodes
        global label_pos = cand
        global found = true
    end
end
text!(
    ax, [label_pos[1]], [label_pos[2]];
    text     = ["Top corridor (green): $(countries[top_a])–$(countries[top_b]) \$$(top_w)B"],
    fontsize = 12,
    font     = :bold,
    color    = IMPRINT_PALETTE[1],
    align    = (:center, :center),
)

# Nodes — size encodes weighted degree (total trade volume), color encodes region
scatter!(
    ax, pos_x, pos_y;
    color       = node_colors,
    markersize  = node_sizes,
    strokewidth = 2.0,
    strokecolor = PAGE_BG,
)

text!(
    ax, pos_x, pos_y;
    text     = countries,
    align    = (:center, :top),
    fontsize = 13,
    color    = INK,
    offset   = [(0.0f0, -(node_sizes[i] / 2 + 9)) for i in 1:n],
)

# Legend — region color + trade-volume line-width scale
region_elems = [
    MarkerElement(color = IMPRINT_PALETTE[i], marker = :circle, markersize = 16, strokewidth = 0)
    for i in 1:3
]
weight_samples = [90, 300, 550]
weight_elems = [
    LineElement(color = INK_SOFT, linewidth = 1.4 + (w - min_weight) / (max_weight - min_weight) * (9.0 - 1.4))
    for w in weight_samples
]
weight_labels = ["\$$(w)B" for w in weight_samples]

Legend(
    fig[1, 2],
    [region_elems, weight_elems],
    [region_names, weight_labels],
    ["Region", "Trade volume"];
    titlesize       = 13,
    titlecolor      = INK,
    labelsize       = 12,
    labelcolor      = INK,
    framevisible    = true,
    framecolor      = (INK_SOFT, 0.3),
    backgroundcolor = ELEVATED_BG,
)

colsize!(fig.layout, 1, Relative(0.82))

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
