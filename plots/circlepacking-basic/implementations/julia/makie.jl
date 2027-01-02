# anyplot.ai
# circlepacking-basic: Circle Packing Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-08

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens -------------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const IMPRINT_PALETTE = [
    colorant"#009E73",  # 1 — brand green
    colorant"#C475FD",  # 2 — lavender
    colorant"#4467A3",  # 3 — blue
    colorant"#BD8233",  # 4 — ochre
    colorant"#AE3030",  # 5 — matte red
    colorant"#2ABCCD",  # 6 — cyan
    colorant"#954477",  # 7 — rose
    colorant"#99B314",  # 8 — lime
]

# Columns: set these to your table's column names
const ID = "id"          # role: id
const PARENT = "parent"  # role: parent
const LABEL = "label"    # role: label
const VALUE = "value"    # role: value

# Data: disk storage as a node table (leaf value = size in MB); replace with your own table
Random.seed!(42)
spec = [
    "Documents" => ["Reports" => (["Q1", "Q2", "Q3", "Q4"], 4.0, 60.0),
                    "Spreadsheets" => (["Budget", "Forecast", "Payroll"], 2.0, 40.0),
                    "Presentations" => (["Kickoff", "Roadmap"], 8.0, 90.0)],
    "Media" => ["Photos" => (["Trip", "Family", "Events", "Pets"], 20.0, 320.0),
                "Videos" => (["Vacation", "Tutorial"], 200.0, 1400.0),
                "Audio" => (["Podcasts", "Music", "Voice Memos"], 15.0, 260.0),
                "Design Files" => (["Logos", "Mockups"], 10.0, 150.0)],
    "Code" => ["Frontend" => (["Components", "Styles", "Assets"], 3.0, 55.0),
               "Backend" => (["API", "Services", "Migrations"], 3.0, 50.0),
               "Scripts" => (["Automation", "CI"], 1.0, 20.0),
               "Tests" => (["Unit", "Integration", "Fixtures"], 1.0, 30.0)],
    "System" => ["Cache" => (["Browser", "Build", "Package"], 10.0, 200.0),
                 "Logs" => (["App", "Access", "Crash"], 2.0, 45.0),
                 "Config" => (["User", "Network"], 0.5, 6.0),
                 "Temp" => (["Downloads", "Swap", "Recovery"], 5.0, 90.0)],
]
nodes = Tuple{String,Union{Missing,String},String,Union{Missing,Float64}}[]
for (cat, subs) in spec
    push!(nodes, (cat, missing, cat, missing))
    for (sub, (items, lo, hi)) in subs
        push!(nodes, ("$cat/$sub", cat, sub, missing))
        for item in items
            push!(nodes, ("$cat/$sub/$item", "$cat/$sub", item, lo + rand() * (hi - lo)))
        end
    end
end
df = DataFrame(
    ID => [n[1] for n in nodes],
    PARENT => [n[2] for n in nodes],
    LABEL => [n[3] for n in nodes],
    VALUE => [n[4] for n in nodes],
)

# Plot: reads only df and the constants above
# --- Hierarchy node + recursive circle packing ---------------------------------
mutable struct PackNode
    label::String
    depth::Int
    value::Float64
    category_idx::Int
    children::Vector{PackNode}
    rel_x::Float64
    rel_y::Float64
    abs_x::Float64
    abs_y::Float64
    r::Float64
end

PackNode(label, depth, category_idx) =
    PackNode(label, depth, 0.0, category_idx, PackNode[], 0.0, 0.0, 0.0, 0.0, 0.0)

# Position of a circle with radius r3, externally tangent to two placed circles.
function tangent_points(x1, y1, r1, x2, y2, r2, r3)
    d = hypot(x2 - x1, y2 - y1)
    R1, R2 = r1 + r3, r2 + r3
    if d < 1e-9 || d > R1 + R2 || d < abs(R1 - R2)
        return Tuple{Float64,Float64}[]
    end
    a = (R1^2 - R2^2 + d^2) / (2d)
    h2 = R1^2 - a^2
    h2 < 0 && return Tuple{Float64,Float64}[]
    h = sqrt(h2)
    xm = x1 + a * (x2 - x1) / d
    ym = y1 + a * (y2 - y1) / d
    ux, uy = -(y2 - y1) / d, (x2 - x1) / d
    return [(xm + h * ux, ym + h * uy), (xm - h * ux, ym - h * uy)]
end

# Greedy sibling packer: places circles (by descending radius) tangent to two
# already-placed neighbors, minimizing distance from the current centroid.
function pack_siblings(radii::Vector{Float64})
    n = length(radii)
    n == 0 && return Float64[], Float64[]
    xs, ys = zeros(n), zeros(n)
    order = sortperm(radii, rev = true)
    placed = Int[order[1]]
    if n >= 2
        i2 = order[2]
        xs[i2] = radii[order[1]] + radii[i2]
        push!(placed, i2)
    end
    for k in 3:n
        i = order[k]
        r = radii[i]
        best, best_dist = nothing, Inf
        for ai in 1:length(placed), bi in (ai + 1):length(placed)
            a, b = placed[ai], placed[bi]
            for p in tangent_points(xs[a], ys[a], radii[a], xs[b], ys[b], radii[b], r)
                ok = true
                for c in placed
                    if hypot(p[1] - xs[c], p[2] - ys[c]) < radii[c] + r - 1e-6
                        ok = false
                        break
                    end
                end
                if ok
                    dist = hypot(p[1], p[2]) + r
                    if dist < best_dist
                        best_dist, best = dist, p
                    end
                end
            end
        end
        if best === nothing
            angle = 2pi * k / n
            reach = sum(radii) + r
            best = (reach * cos(angle), reach * sin(angle))
        end
        xs[i], ys[i] = best
        push!(placed, i)
    end
    return xs, ys
end

# Bottom-up: pack each node's children, then set node.r to their enclosing
# circle (plus padding) and store each child's offset relative to this node.
function pack!(node::PackNode; padding_ratio = 0.10)
    if isempty(node.children)
        node.r = sqrt(node.value)
        return
    end
    for c in node.children
        pack!(c; padding_ratio = padding_ratio)
    end
    radii = [c.r for c in node.children]
    xs, ys = pack_siblings(radii)
    lefts = xs .- radii
    rights = xs .+ radii
    tops = ys .- radii
    bottoms = ys .+ radii
    cx = (minimum(lefts) + maximum(rights)) / 2
    cy = (minimum(tops) + maximum(bottoms)) / 2
    for it in 1:400
        far = argmax(hypot.(xs .- cx, ys .- cy) .+ radii)
        step = 1 / (it + 1)
        cx += (xs[far] - cx) * step * 0.5
        cy += (ys[far] - cy) * step * 0.5
    end
    xs .-= cx
    ys .-= cy
    enclosing_r = maximum(hypot.(xs, ys) .+ radii)
    node.r = enclosing_r * (1 + padding_ratio)
    for (c, x, y) in zip(node.children, xs, ys)
        c.rel_x, c.rel_y = x, y
    end
end

function locate!(node::PackNode, parent_x, parent_y)
    node.abs_x = parent_x + node.rel_x
    node.abs_y = parent_y + node.rel_y
    for c in node.children
        locate!(c, node.abs_x, node.abs_y)
    end
end

function collect_nodes!(node::PackNode, acc::Vector{PackNode})
    push!(acc, node)
    for c in node.children
        collect_nodes!(c, acc)
    end
end

# --- Build the tree from the node table ------------------------------------------
root = PackNode("Storage", 0, 0)
by_id = Dict{String,PackNode}()
for row in eachrow(df)
    by_id[string(row[ID])] = PackNode(string(coalesce(row[LABEL], "")), 0, 0)
    ismissing(row[VALUE]) || (by_id[string(row[ID])].value = row[VALUE])
end
for row in eachrow(df)
    parent_id = ismissing(row[PARENT]) ? "" : string(row[PARENT])
    parent = get(by_id, parent_id, root)
    push!(parent.children, by_id[string(row[ID])])
end
function set_depth!(node, depth, cat_idx)
    node.depth, node.category_idx = depth, cat_idx
    for (i, c) in enumerate(node.children)
        set_depth!(c, depth + 1, depth == 0 ? i : cat_idx)
    end
end
set_depth!(root, 0, 0)

pack!(root)
root.rel_x, root.rel_y = 0.0, 0.0
locate!(root, 0.0, 0.0)

# Rescale so the root circle lands on a fixed size in figure data units.
const TARGET_ROOT_R = 540.0
scale = TARGET_ROOT_R / root.r
all_nodes = PackNode[]
collect_nodes!(root, all_nodes)
for node in all_nodes
    node.abs_x *= scale
    node.abs_y *= scale
    node.r *= scale
end

# --- Plot ------------------------------------------------------------------------
fig = Figure(
    size = (1200, 1200),
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title = "circlepacking-basic · julia · makie · anyplot.ai",
    titlesize = 30,
    titlecolor = INK,
    aspect = DataAspect(),
    backgroundcolor = PAGE_BG,
)
hidedecorations!(ax)
hidespines!(ax)

circle_shape(n) = Point2f[(n.abs_x + n.r * cos(t), n.abs_y + n.r * sin(t)) for t in range(0, 2pi; length = 241)]

# Root: faint container circle showing the encompassing boundary.
poly!(ax, circle_shape(root);
    color = (PAGE_BG, 0.0), strokecolor = INK_SOFT, strokewidth = 1.5)

fill_alpha = Dict(1 => 0.16, 2 => 0.38, 3 => 0.88)
for depth in 1:3
    for node in all_nodes
        node.depth == depth || continue
        base = IMPRINT_PALETTE[mod1(node.category_idx, length(IMPRINT_PALETTE))]
        poly!(ax, circle_shape(node);
            color = (base, fill_alpha[depth]), strokecolor = PAGE_BG, strokewidth = 2.0)
    end
end

# Labels: categories placed just below the actual bottom of their own child
# cluster (not a fixed fraction of the category radius, which can collide
# with a child that happens to sit near the category's edge); subcategories
# at their own center, only when large relative to their own category (not
# the global root) so every category gets comparable coverage.
#
# Each tier is drawn with a single vectorized text!() call (positions/text as
# arrays) rather than one text!() per node: a per-node loop of individual
# text!() calls was silently dropping a subset of glyphs in CairoMakie even
# though their positions and the labeling threshold were correct.
category_r = Dict(node.category_idx => node.r for node in all_nodes if node.depth == 1)
label_margin = 0.05 * root.r

cat_nodes = filter(n -> n.depth == 1, all_nodes)
cat_positions = [
    Point2f(n.abs_x, minimum(c.abs_y - c.r for c in n.children) - label_margin) for
    n in cat_nodes
]
text!(ax, cat_positions; text = [n.label for n in cat_nodes],
    align = (:center, :center), fontsize = 22, color = INK, font = :bold)

# A folder name is drawn only where it fits: inside its own circle, or (for a
# subcategory) directly above it. Widths are estimated from the font size and
# converted to data units with the axis scale, so a name wider than its circle
# never runs across a neighbor's outline. Names that fit nowhere are left out.
Makie.update_state_before_display!(fig)
px_per_data = ax.scene.viewport[].widths[1] / ax.finallimits[].widths[1]
text_width(label, fontsize) = 0.58 * fontsize * length(label) / px_per_data
fits_inside(n, fontsize) = text_width(n.label, fontsize) <= 1.15 * n.r

# Leaves that clear a size threshold carry their own name at their center.
leaf_nodes = filter(n -> n.depth == 3 && n.r >= 0.055 * root.r && fits_inside(n, 13), all_nodes)
leaf_label_xy = Set((n.abs_x, n.abs_y) for n in leaf_nodes)
function has_named_leaf(sub)
    any(c -> (c.abs_x, c.abs_y) in leaf_label_xy, sub.children)
end
sub_all = filter(n -> n.depth == 2 && n.r >= 0.18 * category_r[n.category_idx], all_nodes)
# A subcategory whose leaves are named, or whose name is wider than its circle,
# sits just above its circle; the rest are named at their center.
sub_above = filter(n -> has_named_leaf(n) || !fits_inside(n, 15), sub_all)
sub_inside = filter(n -> !(n in sub_above), sub_all)

# Keep an above-circle name only if its box clears every circle of another
# branch's siblings and the labels already kept.
function above_box(n)
    w = text_width(n.label, 15)
    y0 = n.abs_y + n.r + 0.025 * root.r
    return (n.abs_x - w / 2, n.abs_x + w / 2, y0, y0 + 15 / px_per_data * 1.2)
end
function boxes_overlap(a, b)
    a[1] < b[2] && b[1] < a[2] && a[3] < b[4] && b[3] < a[4]
end
kept_boxes = NTuple{4,Float64}[]
sub_above = filter(sub_above) do n
    box = above_box(n)
    clash = any(boxes_overlap(box, other) for other in kept_boxes) ||
            any(o -> o !== n && o.depth == 2 && hypot(o.abs_x - clamp(o.abs_x, box[1], box[2]), o.abs_y - clamp(o.abs_y, box[3], box[4])) < o.r, all_nodes)
    clash || push!(kept_boxes, box)
    !clash
end

# Each label is drawn twice: first a stroke-only halo in the page color (a
# stroke on a single call is painted over the glyphs), then the plain ink text.
for (halo_color, halo_width, text_color) in
    ((PAGE_BG, 4, PAGE_BG), (INK, 0, INK))
    text!(ax, [Point2f(n.abs_x, n.abs_y) for n in leaf_nodes]; text = [n.label for n in leaf_nodes],
        align = (:center, :center), fontsize = 13, color = text_color,
        strokecolor = halo_color, strokewidth = halo_width)
    text!(ax, [Point2f(n.abs_x, n.abs_y) for n in sub_inside]; text = [n.label for n in sub_inside],
        align = (:center, :center), fontsize = 15, color = text_color,
        strokecolor = halo_color, strokewidth = halo_width)
    text!(ax, [Point2f(n.abs_x, n.abs_y + n.r + 0.025 * root.r) for n in sub_above];
        text = [n.label for n in sub_above],
        align = (:center, :bottom), fontsize = 15, color = text_color,
        strokecolor = halo_color, strokewidth = halo_width)
end

# --- Save --------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
