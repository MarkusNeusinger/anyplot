# anyplot.ai
# network-weighted: Weighted Network Graph with Edge Thickness
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-26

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
const EDGE_GRAY   = THEME == "light" ? colorant"#8A8983" : colorant"#8C8B84"

# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const NAME_A  = "Dolphin A"        # role: source
const NAME_B  = "Dolphin B"        # role: target
const HOURS   = "Hours together"   # role: weight
const GROUP_A = "Group A"          # role: source_group
const GROUP_B = "Group B"          # role: target_group

# Data: replace this block with your own edge table, for example df = CSV.read("pairs.csv", DataFrame)
Random.seed!(42)
group_of_name = Dict(
    "Aria" => "Mothers with calves", "Coral" => "Mothers with calves", "Nerina" => "Mothers with calves",
    "Pip" => "Mothers with calves", "Wave" => "Mothers with calves", "Spray" => "Mothers with calves",
    "Finn" => "Young males", "Rio" => "Young males", "Zephyr" => "Young males", "Kai" => "Young males",
    "Luna" => "Other adults", "Marlo" => "Other adults", "Sage" => "Other adults",
    "Delta" => "Other adults", "Echo" => "Other adults",
)
seen_together = [
    ("Aria", "Pip", 46), ("Coral", "Wave", 43), ("Nerina", "Spray", 40),
    ("Aria", "Coral", 21), ("Coral", "Nerina", 18), ("Aria", "Nerina", 12),
    ("Pip", "Wave", 15), ("Wave", "Spray", 9),
    ("Finn", "Rio", 34), ("Rio", "Zephyr", 29), ("Finn", "Zephyr", 24),
    ("Zephyr", "Kai", 31), ("Rio", "Kai", 17),
    ("Luna", "Marlo", 26), ("Marlo", "Sage", 14), ("Sage", "Delta", 19),
    ("Delta", "Echo", 22), ("Luna", "Echo", 8),
    ("Aria", "Luna", 6), ("Nerina", "Sage", 4), ("Coral", "Marlo", 5),
    ("Finn", "Marlo", 11), ("Kai", "Echo", 3), ("Rio", "Luna", 7),
    ("Zephyr", "Delta", 8), ("Spray", "Delta", 5), ("Wave", "Sage", 4),
]
df = DataFrame(
    NAME_A  => [a for (a, _, _) in seen_together],
    NAME_B  => [b for (_, b, _) in seen_together],
    HOURS   => [h for (_, _, h) in seen_together],
    GROUP_A => [group_of_name[a] for (a, _, _) in seen_together],
    GROUP_B => [group_of_name[b] for (_, b, _) in seen_together],
)

# Plot: reads only df and the constants above
rows = dropmissing(df, [NAME_A, NAME_B, HOURS, GROUP_A, GROUP_B])
nodes = unique(vcat(rows[!, NAME_A], rows[!, NAME_B]))
n = length(nodes)
node_index = Dict(name => i for (i, name) in enumerate(nodes))
node_group = Dict(vcat(rows[!, NAME_A] .=> rows[!, GROUP_A], rows[!, NAME_B] .=> rows[!, GROUP_B]))
groups = unique(vcat(rows[!, GROUP_A], rows[!, GROUP_B]))
group_of = [findfirst(==(node_group[name]), groups) for name in nodes]

# One line per pair: rows of the same pair, in either order, add up
pair_table = combine(
    groupby(
        DataFrame(
            a = min.(rows[!, NAME_A], rows[!, NAME_B]),
            b = max.(rows[!, NAME_A], rows[!, NAME_B]),
            w = Float64.(rows[!, HOURS]),
        ),
        [:a, :b],
    ),
    :w => sum => :w,
)
src = [node_index[a] for a in pair_table.a]
dst = [node_index[b] for b in pair_table.b]
weights = pair_table.w
n_edges = length(weights)
min_weight, max_weight = extrema(weights)
mean_weight = mean(weights)

total_hours = zeros(n)
for e in 1:n_edges
    total_hours[src[e]] += weights[e]
    total_hours[dst[e]] += weights[e]
end
deg_lo, deg_hi = extrema(total_hours)

node_size(d) = 28.0 + 32.0 * (d - deg_lo) / max(deg_hi - deg_lo, 1e-9)
edge_width(w) = 1.8 + (w - min_weight) / max(max_weight - min_weight, 1e-9) * (11.0 - 1.8)
node_sizes = node_size.(total_hours)
edge_widths = edge_width.(weights)

group_color(g) = IMPRINT_PALETTE[g]
node_colors = group_color.(group_of)

# Text sizes (1.5 x the base sizes of the style guide)
TITLE_SIZE  = 30
LABEL_SIZE  = 20
LEGEND_TITLE_SIZE = 20
LEGEND_LABEL_SIZE = 18

# Legend: group color, node size, edge width, with round sample values
region_elems = [
    MarkerElement(color = group_color(i), marker = :circle, markersize = 24, strokewidth = 0)
    for i in eachindex(groups)
]
degree_samples = unique(round.(Int, range(deg_lo, deg_hi; length = 3) ./ 10) .* 10)
degree_elems = [
    MarkerElement(color = EDGE_GRAY, marker = :circle, markersize = node_size(d), strokewidth = 0)
    for d in degree_samples
]
weight_samples = unique(round.(Int, range(min_weight, max_weight; length = 3) ./ 5) .* 5)
weight_elems = [LineElement(color = EDGE_GRAY, linewidth = edge_width(w)) for w in weight_samples]

title_text = "Dolphin Pod · network-weighted · julia · makie · anyplot.ai"
fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)

ax = Axis(
    fig[1, 1];
    title              = title_text,
    titlesize          = TITLE_SIZE,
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

Legend(
    fig[1, 2],
    [region_elems, degree_elems, weight_elems],
    [groups, ["$(d) h" for d in degree_samples], ["$(w) h" for w in weight_samples]],
    ["Group", "Node size: total hours", "Edge width: hours together"];
    titlesize       = LEGEND_TITLE_SIZE,
    titlecolor      = INK,
    labelsize       = LEGEND_LABEL_SIZE,
    labelcolor      = INK,
    framevisible    = true,
    framecolor      = (INK_SOFT, 0.3),
    backgroundcolor = ELEVATED_BG,
    rowgap          = 6,
    patchsize       = (60, 44),
)

# The axis takes the space left of the legend; one data unit is one figure pixel
Makie.update_state_before_display!(fig)
AX_W, AX_H = Tuple(ax.scene.viewport[].widths)
limits!(ax, 0, AX_W, 0, AX_H)

# Force-directed layout (Fruchterman-Reingold, hand-rolled because NetworkLayout.jl
# is not installed): heavier pairs pull their dolphins closer. Several seeds are
# tried and the layout with the fewest edges behind other nodes is kept.
MARGIN_X, MARGIN_Y = 80.0, 70.0

function fr_layout(seed)
    rng = MersenneTwister(seed)
    x = randn(rng, n) .* 3.0
    y = randn(rng, n) .* 3.0
    k = sqrt(180.0 / n)
    for iter in 0:199
        t_step = max(0.96^iter, 0.005)
        dx = zeros(n)
        dy = zeros(n)
        for i in 1:n, j in 1:n
            if i != j
                δx = x[i] - x[j]
                δy = y[i] - y[j]
                d = max(sqrt(δx^2 + δy^2), 1e-4)
                f = k^2 / d
                dx[i] += δx / d * f
                dy[i] += δy / d * f
            end
        end
        for e in 1:n_edges
            a, b = src[e], dst[e]
            δx = x[a] - x[b]
            δy = y[a] - y[b]
            d = max(sqrt(δx^2 + δy^2), 1e-4)
            f = (weights[e] / mean_weight)^1.5 * d^2 / k
            dx[a] -= δx / d * f
            dy[a] -= δy / d * f
            dx[b] += δx / d * f
            dy[b] += δy / d * f
        end
        for i in 1:n
            disp = sqrt(dx[i]^2 + dy[i]^2)
            if disp > 0
                x[i] += dx[i] / disp * min(disp, t_step)
                y[i] += dy[i] / disp * min(disp, t_step)
            end
        end
    end
    sx = MARGIN_X .+ (AX_W - 2 * MARGIN_X) .* (x .- minimum(x)) ./ max(maximum(x) - minimum(x), 1e-9)
    sy = MARGIN_Y .+ (AX_H - 2 * MARGIN_Y) .* (y .- minimum(y)) ./ max(maximum(y) - minimum(y), 1e-9)
    return sx, sy
end

function seg_dist(px, py, ax_, ay_, bx, by)
    abx, aby = bx - ax_, by - ay_
    t = clamp(((px - ax_) * abx + (py - ay_) * aby) / max(abx^2 + aby^2, 1e-9), 0.0, 1.0)
    return hypot(px - ax_ - t * abx, py - ay_ - t * aby)
end

function segments_cross(p1, p2, p3, p4)
    orient(a, b, c) = (b[1] - a[1]) * (c[2] - a[2]) - (b[2] - a[2]) * (c[1] - a[1])
    return orient(p1, p2, p3) * orient(p1, p2, p4) < 0 && orient(p3, p4, p1) * orient(p3, p4, p2) < 0
end

function layout_cost(x, y)
    behind = 0
    for e in 1:n_edges, i in 1:n
        if i != src[e] && i != dst[e]
            clearance = node_sizes[i] / 2 + edge_widths[e] / 2 + 5
            behind += seg_dist(x[i], y[i], x[src[e]], y[src[e]], x[dst[e]], y[dst[e]]) < clearance
        end
    end
    crossings = 0
    for e in 1:n_edges, f in (e + 1):n_edges
        if allunique((src[e], dst[e], src[f], dst[f]))
            crossings += segments_cross((x[src[e]], y[src[e]]), (x[dst[e]], y[dst[e]]), (x[src[f]], y[src[f]]), (x[dst[f]], y[dst[f]]))
        end
    end
    lengths = [hypot(x[src[e]] - x[dst[e]], y[src[e]] - y[dst[e]]) for e in 1:n_edges]
    return 1000 * behind + 10 * crossings + cor(lengths, weights)
end

candidates = [fr_layout(seed) for seed in 1:clamp(1500 ÷ n_edges, 4, 60)]
pos_x, pos_y = candidates[argmin([layout_cost(c...) for c in candidates])]

# Labels: each name goes to the side of its node where it touches no edge, node or other label
label_w = [0.58 * LABEL_SIZE * length(name) for name in nodes]
label_h = 1.25 * LABEL_SIZE
sides = [
    (1, 0, :left, :center), (-1, 0, :right, :center), (0, 1, :center, :bottom), (0, -1, :center, :top),
    (1, 1, :left, :bottom), (-1, 1, :right, :bottom), (1, -1, :left, :top), (-1, -1, :right, :top),
]
label_rect(i, s) = begin
    dx, dy, ha, va = s
    gap = node_sizes[i] / 2 + 7
    ox = pos_x[i] + dx * gap * (dy == 0 ? 1.0 : 0.72)
    oy = pos_y[i] + dy * gap * (dx == 0 ? 1.0 : 0.72)
    x0 = ha == :left ? ox : ha == :right ? ox - label_w[i] : ox - label_w[i] / 2
    y0 = va == :bottom ? oy : va == :top ? oy - label_h : oy - label_h / 2
    (x0, y0, x0 + label_w[i], y0 + label_h)
end
label_offsets = Vector{Tuple{Float32,Float32}}(undef, n)
label_aligns = Vector{Tuple{Symbol,Symbol}}(undef, n)
placed = Dict{Int,NTuple{4,Float64}}()
for i in sortperm(total_hours; rev = true)
    best_cost, best_side = Inf, sides[1]
    for s in sides
        r = label_rect(i, s)
        cost = 0.0
        for e in 1:n_edges
            for t in range(0, 1; length = 30)
                qx = pos_x[src[e]] + t * (pos_x[dst[e]] - pos_x[src[e]])
                qy = pos_y[src[e]] + t * (pos_y[dst[e]] - pos_y[src[e]])
                pad = edge_widths[e] / 2 + 2
                cost += (r[1] - pad < qx < r[3] + pad && r[2] - pad < qy < r[4] + pad) ? 1.0 : 0.0
            end
        end
        for j in 1:n
            if j != i
                cx = clamp(pos_x[j], r[1], r[3])
                cy = clamp(pos_y[j], r[2], r[4])
                cost += hypot(pos_x[j] - cx, pos_y[j] - cy) < node_sizes[j] / 2 + 3 ? 60.0 : 0.0
            end
        end
        for q in values(placed)
            cost += (r[1] < q[3] + 4 && q[1] < r[3] + 4 && r[2] < q[4] + 2 && q[2] < r[4] + 2) ? 200.0 : 0.0
        end
        cost += (r[1] < 0 || r[2] < 0 || r[3] > AX_W || r[4] > AX_H) ? 500.0 : 0.0
        if cost < best_cost
            best_cost, best_side = cost, s
        end
    end
    r = label_rect(i, best_side)
    placed[i] = r
    label_aligns[i] = (best_side[3], best_side[4])
    label_offsets[i] = (Float32(r[1] + (best_side[3] == :left ? 0 : best_side[3] == :right ? label_w[i] : label_w[i] / 2) - pos_x[i]),
                        Float32(r[2] + (best_side[4] == :bottom ? 0 : best_side[4] == :top ? label_h : label_h / 2) - pos_y[i]))
end

# Edges: straight gray lines, one batched call, width encodes hours together
edge_points = Vector{Point2f}(undef, 2 * n_edges)
edge_seg_widths = Vector{Float32}(undef, 2 * n_edges)
for e in 1:n_edges
    edge_points[2 * e - 1] = Point2f(pos_x[src[e]], pos_y[src[e]])
    edge_points[2 * e] = Point2f(pos_x[dst[e]], pos_y[dst[e]])
    edge_seg_widths[(2 * e - 1):(2 * e)] .= edge_widths[e]
end
linesegments!(ax, edge_points; color = EDGE_GRAY, linewidth = edge_seg_widths)

# Nodes: size encodes total hours, color encodes group
scatter!(
    ax, pos_x, pos_y;
    color       = node_colors,
    markersize  = node_sizes,
    strokewidth = 2.0,
    strokecolor = PAGE_BG,
)
for halo in (true, false)
    text!(
        ax, pos_x, pos_y;
        text        = nodes,
        align       = label_aligns,
        offset      = label_offsets,
        fontsize    = LABEL_SIZE,
        color       = halo ? PAGE_BG : INK,
        strokewidth = halo ? 4 : 0,
        strokecolor = PAGE_BG,
    )
end

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
