# anyplot.ai
# network-force-directed: Force-Directed Graph
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: pending | Updated: 2026-12-26

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

const IMPRINT_PALETTE = [
    colorant"#009E73",
    colorant"#C475FD",
    colorant"#4467A3",
    colorant"#BD8233",
    colorant"#AE3030",
    colorant"#2ABCCD",
    colorant"#954477",
    colorant"#99B314",
]

# Columns: set these to your table's column names
const SOURCE       = "source"         # role: source
const TARGET       = "target"         # role: target
const SOURCE_GROUP = "source_group"   # role: source_group
const TARGET_GROUP = "target_group"   # role: target_group

# Data: academic research collaboration network (4 departments, 32 researchers),
# one row per edge. Replace this block with your own table, for example df = CSV.read("edges.csv", DataFrame)
Random.seed!(42)
dept_names = ["Machine Learning", "Networks", "Databases", "Systems"]
node_dept  = vcat([fill(d, 8) for d in 1:4]...)
surnames   = [
    "Aldren", "Brask", "Corvin", "Dalby", "Esker", "Fenrow", "Garrick", "Halvor",
    "Ivarsen", "Jessop", "Kestrel", "Lindqvist", "Marlow", "Nordby", "Orsini", "Penhale",
    "Quillan", "Rastrick", "Sorrel", "Tavish", "Ulmer", "Varga", "Wexley", "Yarrow",
    "Zeller", "Ashdown", "Bellamy", "Cardew", "Dunmore", "Eastwick", "Fairley", "Grimsby",
]
person(i)  = surnames[i]
edge_pairs = Tuple{Int,Int}[]

# Dense within-department edges
for d in 1:4
    members = findall(==(d), node_dept)
    for i in members, j in members
        if i < j && rand() < 0.65
            push!(edge_pairs, (i, j))
        end
    end
end

# Sparse cross-department bridges
for (d1, d2) in [(1, 2), (2, 3), (3, 4), (1, 3), (1, 4), (2, 4)]
    m1 = findall(==(d1), node_dept)
    m2 = findall(==(d2), node_dept)
    for _ in 1:2
        push!(edge_pairs, (rand(m1), rand(m2)))
    end
end

unique!(edge_pairs)

df = DataFrame(
    SOURCE       => [person(u) for (u, v) in edge_pairs],
    TARGET       => [person(v) for (u, v) in edge_pairs],
    SOURCE_GROUP => [dept_names[node_dept[u]] for (u, v) in edge_pairs],
    TARGET_GROUP => [dept_names[node_dept[v]] for (u, v) in edge_pairs],
)

# Plot: reads only df and the constants above

# Layout helpers
# Fruchterman-Reingold force simulation; returns positions normalised to [lo, hi]
function fr_layout(edges, n_nodes, seed, lo, hi)
    Random.seed!(seed)
    pos_x = randn(n_nodes) .* 3.0
    pos_y = randn(n_nodes) .* 3.0
    k = sqrt(100.0 / n_nodes)  # ideal spring length
    for iter in 0:299
        t_step = max(1.0 * 0.97^iter, 0.005)  # cooling schedule
        dx = zeros(n_nodes)
        dy = zeros(n_nodes)
        for i in 1:n_nodes, j in 1:n_nodes
            if i != j
                δx = pos_x[i] - pos_x[j]
                δy = pos_y[i] - pos_y[j]
                d  = max(sqrt(δx^2 + δy^2), 1e-4)
                f  = k^2 / d
                dx[i] += δx / d * f
                dy[i] += δy / d * f
            end
        end
        for (u, v) in edges
            δx = pos_x[u] - pos_x[v]
            δy = pos_y[u] - pos_y[v]
            d  = max(sqrt(δx^2 + δy^2), 1e-4)
            f  = d^2 / k
            dx[u] -= δx / d * f
            dy[u] -= δy / d * f
            dx[v] += δx / d * f
            dy[v] += δy / d * f
        end
        for i in 1:n_nodes
            disp = sqrt(dx[i]^2 + dy[i]^2)
            if disp > 0
                pos_x[i] += dx[i] / disp * min(disp, t_step)
                pos_y[i] += dy[i] / disp * min(disp, t_step)
            end
        end
    end
    return lo .+ (hi - lo) .* (pos_x .- minimum(pos_x)) ./ max(maximum(pos_x) - minimum(pos_x), 1e-9),
           lo .+ (hi - lo) .* (pos_y .- minimum(pos_y)) ./ max(maximum(pos_y) - minimum(pos_y), 1e-9)
end

# Distance from point (px, py) to the segment (ax, ay)-(bx, by)
function dist_to_segment(px, py, ax, ay, bx, by)
    vx, vy = bx - ax, by - ay
    len2 = vx^2 + vy^2
    t = len2 > 0 ? clamp(((px - ax) * vx + (py - ay) * vy) / len2, 0.0, 1.0) : 0.0
    return sqrt((px - (ax + t * vx))^2 + (py - (ay + t * vy))^2)
end

# Overlap of a circle (cx, cy, r) with a rectangle (x0, y0, x1, y1): 0 when clear, else the depth
function circle_rect_overlap(cx, cy, r, x0, y0, x1, y1)
    nx = clamp(cx, x0, x1)
    ny = clamp(cy, y0, y1)
    return max(r - sqrt((cx - nx)^2 + (cy - ny)^2), 0.0)
end

df = dropmissing(df, [SOURCE, TARGET, SOURCE_GROUP, TARGET_GROUP])
nodes     = sort(unique(vcat(df[!, SOURCE], df[!, TARGET])))
n_nodes   = length(nodes)
node_idx  = Dict(name => i for (i, name) in enumerate(nodes))
groups    = unique(vcat(df[!, SOURCE_GROUP], df[!, TARGET_GROUP]))
group_of  = Dict{String,String}()
for r in eachrow(df)
    group_of[r[SOURCE]] = r[SOURCE_GROUP]
    group_of[r[TARGET]] = r[TARGET_GROUP]
end
node_dept = [findfirst(==(group_of[name]), groups) for name in nodes]
edges     = [(node_idx[s], node_idx[t]) for (s, t) in zip(df[!, SOURCE], df[!, TARGET])]

degree = zeros(Int, n_nodes)
for (u, v) in edges
    degree[u] += 1
    degree[v] += 1
end

node_colors = [IMPRINT_PALETTE[mod1(d, length(IMPRINT_PALETTE))] for d in node_dept]
node_sizes  = 12.0 .+ degree .* 2.5
node_radius = node_sizes ./ 2 .+ 2.0  # marker radius plus its outline, in figure units

# Title — 51 chars, below the 67-char baseline so no scaling needed
const TITLE        = "network-force-directed · julia · makie · anyplot.ai"
const TITLE_SIZE   = 22
const CAPTION      = "Line = two researchers with joint papers · node size = number of links"
const LABEL_SIZE   = 16

# Figure
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = TITLE,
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

limits!(ax, 0, 1, 0, 1)

# Legend
legend_elems = [
    MarkerElement(
        color       = IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))],
        marker      = :circle,
        markersize  = 24,
        strokewidth = 0,
    )
    for i in eachindex(groups)
]

Legend(
    fig[1, 2], legend_elems, groups, "Department";
    titlesize       = 19.5,
    titlecolor      = INK,
    labelsize       = 18,
    labelcolor      = INK,
    framevisible    = true,
    framecolor      = (INK_SOFT, 0.3),
    backgroundcolor = ELEVATED_BG,
    padding         = (14, 14, 12, 12),
    tellheight      = false,
    valign          = :center,
)

# Caption: what lines and node size stand for
Label(fig[2, 1], CAPTION; fontsize = 18, color = INK_SOFT, halign = :center, tellwidth = false)

colsize!(fig.layout, 1, Relative(0.76))

# Axis size in figure units, so the layout can be judged in pixels
Makie.update_state_before_display!(fig)
ax_w, ax_h = Makie.widths(ax.scene.viewport[])

# Force-directed layout: of several seeds keep the one where no line runs behind a node it does not join
# and no two nodes touch (positions in figure units)
function layout_faults(cx, cy, edges, radius, w_px, h_px)
    faults = 0.0
    for (u, v) in edges, w in eachindex(cx)
        if w != u && w != v
            d = dist_to_segment(cx[w] * w_px, cy[w] * h_px, cx[u] * w_px, cy[u] * h_px, cx[v] * w_px, cy[v] * h_px)
            faults += d < radius[w] + 4.0 ? 1.0 + (radius[w] + 4.0 - d) / 10 : 0.0
        end
    end
    for i in eachindex(cx), j in (i + 1):length(cx)
        gap = sqrt(((cx[i] - cx[j]) * w_px)^2 + ((cy[i] - cy[j]) * h_px)^2) - radius[i] - radius[j]
        faults += gap < 4.0 ? 1.0 : 0.0
    end
    return faults
end

margin   = 0.07
layouts  = [fr_layout(edges, n_nodes, seed, margin, 1 - margin) for seed in 1:60]
faults   = [layout_faults(cx, cy, edges, node_radius, ax_w, ax_h) for (cx, cy) in layouts]
pos_x, pos_y = layouts[argmin(faults)]

# Names for the three best-connected researchers of each department
label_ids = Int[]
for g in eachindex(groups)
    members = [i for i in 1:n_nodes if node_dept[i] == g]
    sort!(members; by = i -> (-degree[i], nodes[i]))
    append!(label_ids, members[1:min(3, length(members))])
end
sort!(label_ids; by = i -> (-degree[i], nodes[i]))

# Place each name beside its node in the free spot among eight directions
label_rects  = NTuple{4,Float64}[]
label_places = Tuple{Int,Float64,Float64,Tuple{Symbol,Symbol}}[]
dirs = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1)]
px = pos_x .* ax_w
py = pos_y .* ax_h
for i in label_ids
    text_w = length(nodes[i]) * LABEL_SIZE * 0.6
    text_h = LABEL_SIZE * 1.2
    best = (Inf, 0.0, 0.0, (:left, :center), (0.0, 0.0, 0.0, 0.0))
    for (dxu, dyu) in dirs
        norm_d = sqrt(dxu^2 + dyu^2)
        gap = node_radius[i] + 3.0
        ax0 = px[i] + dxu / norm_d * gap
        ay0 = py[i] + dyu / norm_d * gap
        halign = dxu > 0 ? :left : dxu < 0 ? :right : :center
        valign = dyu > 0 ? :bottom : dyu < 0 ? :top : :center
        x0 = halign == :left ? ax0 : halign == :right ? ax0 - text_w : ax0 - text_w / 2
        y0 = valign == :bottom ? ay0 : valign == :top ? ay0 - text_h : ay0 - text_h / 2
        rect = (x0, y0, x0 + text_w, y0 + text_h)
        cost = 0.0
        for w in 1:n_nodes
            cost += 40.0 * circle_rect_overlap(px[w], py[w], node_radius[w] + 2.0, rect...)
            if w != i
                cost += 4.0 * circle_rect_overlap(px[w], py[w], node_radius[w] + 14.0, rect...)
            end
        end
        for other in label_rects
            if rect[1] < other[3] + 4 && rect[3] > other[1] - 4 && rect[2] < other[4] + 2 && rect[4] > other[2] - 2
                cost += 400.0
            end
        end
        if rect[1] < 0 || rect[2] < 0 || rect[3] > ax_w || rect[4] > ax_h
            cost += 1000.0
        end
        for (u, v) in edges
            mid_d = dist_to_segment((rect[1] + rect[3]) / 2, (rect[2] + rect[4]) / 2, px[u], py[u], px[v], py[v])
            cost += mid_d < text_h / 2 ? 3.0 : 0.0
        end
        if cost < best[1]
            best = (cost, ax0 / ax_w, ay0 / ax_h, (halign, valign), rect)
        end
    end
    push!(label_rects, best[5])
    push!(label_places, (i, best[2], best[3], best[4]))
end

# Draw edges (one call; thin and quiet, still visible in both themes)
segments = Point2f[]
for (u, v) in edges
    push!(segments, Point2f(pos_x[u], pos_y[u]), Point2f(pos_x[v], pos_y[v]))
end
linesegments!(ax, segments; color = (INK_SOFT, 0.6), linewidth = 1.6)

# Draw nodes (size scales with degree)
scatter!(ax, pos_x, pos_y;
         color       = node_colors,
         markersize  = node_sizes,
         strokewidth = 2.0,
         strokecolor = PAGE_BG)

# Names with a page-colored halo where a line passes
for (i, x, y, al) in label_places
    for (ox, oy) in [(2, 0), (-2, 0), (0, 2), (0, -2), (1.5, 1.5), (-1.5, 1.5), (1.5, -1.5), (-1.5, -1.5)]
        text!(ax, x, y; text = nodes[i], fontsize = LABEL_SIZE, color = PAGE_BG, align = al, offset = (ox, oy))
    end
    text!(ax, x, y; text = nodes[i], fontsize = LABEL_SIZE, color = INK, align = al)
end

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
