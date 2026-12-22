# anyplot.ai
# tree-classification: Fitted Classification Tree Diagram with Split Rules
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: 87/100 | Created: 2026-12-22

using CairoMakie
using Colors
using DataFrames
using Printf

# Theme tokens
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const DARK_INK = colorant"#1A1A17"
const LIGHT_INK = colorant"#F0EFE8"

# Imprint palette: one position per predicted class, in order of appearance
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
const YES_ANSWER = "yes"  # the branch answer drawn on the left
const MIN_TONE = 0.22  # fill strength of a node whose classes are evenly mixed; a pure node is the full hue
tone(color, t) = weighted_color_mean(t, RGB(color), RGB(PAGE_BG))
label_ink(fill) = Lab(RGB(fill)).l > 58 ? DARK_INK : LIGHT_INK

# Columns: set these to your table's column names
const NODE_ID = "Node"                   # role: node_id
const PARENT_ID = "Parent node"          # role: parent_id
const BRANCH = "Branch"                  # role: branch
const SPLIT_RULE = "Split rule"          # role: split_rule
const N_SAMPLES = "Customers"            # role: n_samples
const PREDICTION = "Predicted outcome"   # role: prediction
const CLASS_SHARE = "Class share"        # role: class_share

# Data: replace this block with your own table, for example df = CSV.read("tree_nodes.csv", DataFrame)
df = DataFrame(
    NODE_ID => ["n1", "n2", "n3", "n4", "n5", "n6", "n7", "n8", "n9", "n10", "n11", "n12", "n13"],
    PARENT_ID => ["", "n1", "n1", "n2", "n2", "n3", "n3", "n4", "n4", "n5", "n5", "n7", "n7"],
    BRANCH => ["", "yes", "no", "yes", "no", "yes", "no", "yes", "no", "yes", "no", "yes", "no"],
    SPLIT_RULE => [
        "days since last visit ≤ 45", "app sessions (30 d) ≥ 5", "loyalty points ≥ 200",
        "cart abandons (90 d) ≤ 1", "distance to store ≥ 10 km", "", "email opens (90 d) ≥ 3",
        "", "", "", "", "", "",
    ],
    N_SAMPLES => [1000, 620, 380, 410, 210, 150, 230, 352, 58, 124, 86, 96, 134],
    PREDICTION => [
        "online purchase", "online purchase", "no purchase", "online purchase", "online purchase",
        "in-store purchase", "no purchase", "online purchase", "in-store purchase", "online purchase",
        "in-store purchase", "in-store purchase", "no purchase",
    ],
    CLASS_SHARE => [0.49, 0.69, 0.46, 0.82, 0.44, 0.55, 0.63, 0.91, 0.52, 0.63, 0.60, 0.52, 0.84],
)

# Plot: reads only df and the constants above
n_nodes = nrow(df)
ids = string.(df[!, NODE_ID])
parents = [ismissing(p) ? "" : string(p) for p in df[!, PARENT_ID]]
branches = [ismissing(b) ? "" : lowercase(strip(string(b))) for b in df[!, BRANCH]]
rules = [ismissing(r) ? "" : strip(string(r)) for r in df[!, SPLIT_RULE]]
row_of = Dict(id => i for (i, id) in enumerate(ids))

# Children of each node, the yes branch first so it lands on the left
children = [Int[] for _ in 1:n_nodes]
for i in 1:n_nodes
    haskey(row_of, parents[i]) && push!(children[row_of[parents[i]]], i)
end
foreach(c -> sort!(c; by = j -> branches[j] != YES_ANSWER), children)
roots = [i for i in 1:n_nodes if !haskey(row_of, parents[i])]

# Tidy tree layout: leaves take consecutive slots in depth-first order, parents sit above their children
depth = zeros(Int, n_nodes)
xpos = zeros(Float64, n_nodes)
order = Int[]
stack = reverse(roots)
while !isempty(stack)
    node = pop!(stack)
    push!(order, node)
    for child in reverse(children[node])
        depth[child] = depth[node] + 1
        push!(stack, child)
    end
end
leaf_slot = 0
for node in order
    if isempty(children[node])
        xpos[node] = leaf_slot
        global leaf_slot += 1
    end
end
for node in reverse(order)
    isempty(children[node]) || (xpos[node] = sum(xpos[children[node]]) / length(children[node]))
end
ypos = -Float64.(depth)
is_leaf = isempty.(children)

# Node colour: the class hue, from a pale tone for mixed nodes to the full hue for pure ones
classes = unique(skipmissing(df[!, PREDICTION]))
class_color = Dict(c => IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))] for (i, c) in enumerate(classes))
chance = 1 / max(length(classes), 2)
shares = [ismissing(s) ? NaN : Float64(s) for s in df[!, CLASS_SHARE]]
purity = clamp.((shares .- chance) ./ (1 - chance), 0, 1)
strength = [isnan(p) ? MIN_TONE : MIN_TONE + (1 - MIN_TONE) * p for p in purity]
hues = [ismissing(c) ? INK_SOFT : class_color[c] for c in df[!, PREDICTION]]
fills = [tone(hues[i], strength[i]) for i in 1:n_nodes]
inks = label_ink.(fills)

stat_text = [
    @sprintf("%s = %s\n%s · %s", N_SAMPLES, ismissing(df[i, N_SAMPLES]) ? "–" : string(df[i, N_SAMPLES]),
        ismissing(df[i, PREDICTION]) ? "–" : df[i, PREDICTION], isnan(shares[i]) ? "–" : @sprintf("%.2f", shares[i]))
    for i in 1:n_nodes
]

title = "Customer Purchase Model · tree-classification · julia · makie · anyplot.ai"
fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)
ax = Axis(
    fig[1, 1];
    title = title,
    titlesize = round(Int, 20 * min(1, 67 / length(title))),
    titlecolor = INK,
    titlegap = 14,
    backgroundcolor = PAGE_BG,
)
hidedecorations!(ax)
hidespines!(ax)

box_w = [is_leaf[i] ? 0.86 : 1.42 for i in 1:n_nodes]
box_h = [is_leaf[i] ? 0.40 : 0.52 for i in 1:n_nodes]

# Edges from the bottom of each parent to the top of each child, labelled with the branch answer
edge_points = Point2f[]
for (i, p) in enumerate(parents)
    haskey(row_of, p) || continue
    j = row_of[p]
    push!(edge_points, Point2f(xpos[j], ypos[j] - box_h[j] / 2), Point2f(xpos[i], ypos[i] + box_h[i] / 2))
end
linesegments!(ax, edge_points; color = INK_SOFT, linewidth = 2.2)

edge_nodes = [i for i in 1:n_nodes if haskey(row_of, parents[i]) && !isempty(branches[i])]
label_pos = [
    Point2f(
        (xpos[row_of[parents[i]]] + xpos[i]) / 2,
        (ypos[row_of[parents[i]]] - box_h[row_of[parents[i]]] / 2 + ypos[i] + box_h[i] / 2) / 2,
    ) for i in edge_nodes
]
text!(
    ax, label_pos;
    text = branches[edge_nodes],
    align = [xpos[i] <= xpos[row_of[parents[i]]] ? (:right, :bottom) : (:left, :bottom) for i in edge_nodes],
    offset = [xpos[i] <= xpos[row_of[parents[i]]] ? (-6, 6) : (6, 6) for i in edge_nodes],
    fontsize = 16,
    font = :bold,
    color = INK,
)

# Node boxes, outlined in the full class hue
boxes = [Rect2f(xpos[i] - box_w[i] / 2, ypos[i] - box_h[i] / 2, box_w[i], box_h[i]) for i in 1:n_nodes]
poly!(ax, boxes; color = fills, strokecolor = hues, strokewidth = 2.5)

inner = findall(.!is_leaf)
text!(
    ax, [Point2f(xpos[i], ypos[i] + box_h[i] / 2 - 0.06) for i in inner];
    text = rules[inner],
    align = (:center, :top),
    fontsize = 17,
    font = :bold,
    color = inks[inner],
)
text!(
    ax, [Point2f(xpos[i], is_leaf[i] ? ypos[i] : ypos[i] - 0.08) for i in 1:n_nodes];
    text = stat_text,
    align = (:center, :center),
    fontsize = 15,
    lineheight = 1.15,
    color = inks,
)

xlims!(ax, minimum(xpos .- box_w ./ 2) - 0.1, maximum(xpos .+ box_w ./ 2) + 0.1)
ylims!(ax, minimum(ypos .- box_h ./ 2) - 0.05, maximum(ypos .+ box_h ./ 2) + 0.05)

# Key: one swatch per predicted class, and the tone scale of class share
share_steps = [chance + (1 - chance) * f for f in (0.0, 0.5, 1.0)]
Legend(
    fig[2, 1],
    [
        [PolyElement(color = class_color[c], strokecolor = class_color[c]) for c in classes],
        [PolyElement(color = tone(INK_SOFT, MIN_TONE + (1 - MIN_TONE) * f), strokecolor = INK_SOFT) for f in (0.0, 0.5, 1.0)],
    ],
    [string.(classes), [@sprintf("%.2f", s) for s in share_steps]],
    [PREDICTION, "$CLASS_SHARE (stronger tone = purer node)"];
    orientation = :horizontal,
    titleposition = :left,
    nbanks = 1,
    framevisible = false,
    backgroundcolor = PAGE_BG,
    labelcolor = INK,
    titlecolor = INK,
    labelsize = 14,
    titlesize = 14,
    patchsize = (26, 16),
    groupgap = 50,
    tellwidth = false,
)
rowgap!(fig.layout, 1, 10)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
