# anyplot.ai
# mindmap-basic: Mind Map with Colored Branches
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: 89/100 | Created: 2026-12-23

using CairoMakie
using Colors
using DataFrames
using LinearAlgebra

# Theme tokens
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette: one hue per main branch, in sibling order
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
const LINE_WIDTHS = [9.0, 5.0, 3.0, 2.0]   # branch width by depth, thinner outward
const LABEL_SIZES = [21, 17, 15, 14]        # label size by depth
const REGULAR = Makie.to_font("TeX Gyre Heros Makie")
const BOLD = Makie.to_font("TeX Gyre Heros Makie Bold")
# S-curve with horizontal ends: x runs linearly, y eases in and out
s_curve(p, q) = [Point2f(p[1] + (q[1] - p[1]) * t, p[2] + (q[2] - p[2]) * (3t^2 - 2t^3)) for t in range(0, 1; length = 40)]
# Outline of a curve whose width tapers from w_from to w_to, as a closed polygon
function taper(curve, w_from, w_to)
    k = length(curve)
    tangents = [normalize(curve[min(j + 1, k)] - curve[max(j - 1, 1)]) for j in 1:k]
    normals = [Point2f(-t[2], t[1]) for t in tangents]
    half = [(w_from + (w_to - w_from) * (j - 1) / (k - 1)) / 2 for j in 1:k]
    return vcat(curve .+ normals .* half, reverse(curve .- normals .* half))
end

# Columns: set these to your table's column names
const NODE = "Node"                    # role: node
const PARENT = "Parent"                # role: parent
const LABEL = "Label"                  # role: label
const SIBLING_ORDER = "Sibling order"  # role: sibling_order

# Data: replace this block with your own table, for example df = CSV.read("mindmap.csv", DataFrame)
rows = [
    ("dark_matter", "", "Dark matter", missing),
    ("evidence", "dark_matter", "Evidence", 1),
    ("rotation_curves", "evidence", "Galaxy rotation curves", 1),
    ("lensing", "evidence", "Gravitational lensing", 2),
    ("strong_lensing", "lensing", "Strong lensing arcs", 1),
    ("weak_lensing", "lensing", "Weak lensing shear", 2),
    ("cmb", "evidence", "CMB acoustic peaks", 3),
    ("cluster_dynamics", "evidence", "Cluster dynamics", 4),
    ("candidates", "dark_matter", "Candidates", 2),
    ("wimps", "candidates", "WIMPs", 1),
    ("axions", "candidates", "Axions", 2),
    ("sterile_nu", "candidates", "Sterile neutrinos", 3),
    ("pbh", "candidates", "Primordial black holes", 4),
    ("direct", "dark_matter", "Direct detection", 3),
    ("xenon", "direct", "Liquid xenon TPCs", 1),
    ("cryo", "direct", "Cryogenic crystals", 2),
    ("modulation", "direct", "Annual modulation", 3),
    ("indirect", "dark_matter", "Indirect detection", 4),
    ("gamma", "indirect", "Gamma-ray excess", 1),
    ("galactic_center", "gamma", "Galactic center", 1),
    ("dwarfs", "gamma", "Dwarf spheroidals", 2),
    ("positrons", "indirect", "Cosmic positrons", 2),
    ("solar_nu", "indirect", "Neutrinos from the Sun", 3),
    ("simulations", "dark_matter", "Simulations", 5),
    ("nbody", "simulations", "N-body runs", 1),
    ("halos", "simulations", "Halo density profiles", 2),
    ("nfw", "halos", "NFW cusp", 1),
    ("cored", "halos", "Cored halos", 2),
    ("small_scale", "simulations", "Small-scale problems", 3),
    ("alternatives", "dark_matter", "Alternatives", 6),
    ("mond", "alternatives", "MOND", 1),
    ("modified_gravity", "alternatives", "Modified gravity", 2),
]
df = DataFrame(
    NODE => [r[1] for r in rows],
    PARENT => [r[2] for r in rows],
    LABEL => [r[3] for r in rows],
    SIBLING_ORDER => [r[4] for r in rows],
)

# Plot: reads only df and the constants above
n = nrow(df)
ids = [ismissing(v) ? "row $i" : string(v) for (i, v) in enumerate(df[!, NODE])]
parent_ids = [ismissing(v) ? "" : string(v) for v in df[!, PARENT]]
labels = [ismissing(v) ? ids[i] : string(v) for (i, v) in enumerate(df[!, LABEL])]
orders = [ismissing(v) ? Inf : Float64(v) for v in df[!, SIBLING_ORDER]]
root = something(findfirst(==(""), parent_ids), 1)
row_of = Dict(ids[i] => i for i in n:-1:1)

# Tree: a row whose parent is unknown hangs from the central topic
parent_of = [i == root ? 0 : get(row_of, parent_ids[i], root) for i in 1:n]
parent_of = [p == i ? root : p for (i, p) in enumerate(parent_of)]
children = [Int[] for _ in 1:n]
for i in 1:n
    i == root || push!(children[parent_of[i]], i)
end
for c in children
    sort!(c; by = i -> (orders[i], i))
end

# Depth, branch and side, walking outward from the center
depth = zeros(Int, n)
branch = zeros(Int, n)
side = zeros(Int, n)
mains = children[root]
n_right = cld(length(mains), 2)
for (k, m) in enumerate(mains)
    branch[m] = k
    side[m] = k <= n_right ? 1 : -1
end
queue = copy(mains)
foreach(m -> depth[m] = 1, mains)
visit_order = Int[]
while !isempty(queue)
    i = popfirst!(queue)
    push!(visit_order, i)
    for c in children[i]
        depth[c] == 0 || continue
        depth[c], branch[c], side[c] = depth[i] + 1, branch[i], side[i]
        push!(queue, c)
    end
end

# Vertical slots: leaves stacked per side, a half slot between main branches;
# the left side runs bottom to top so the branches read clockwise
slot = zeros(n)
side_slots = Dict(1 => 0.0, -1 => 0.0)
for s in (1, -1)
    side_mains = filter(m -> side[m] == s, mains)
    s == -1 && reverse!(side_mains)
    cursor = 0.0
    for (k, m) in enumerate(side_mains)
        k > 1 && (cursor += 0.5)
        stack = [m]
        while !isempty(stack)
            i = pop!(stack)
            kids = filter(c -> depth[c] == depth[i] + 1, children[i])
            if isempty(kids)
                slot[i] = cursor
                cursor += 1
            else
                append!(stack, reverse(kids))
            end
        end
    end
    side_slots[s] = max(cursor - 1, 0.0)
end
for i in reverse(visit_order)
    kids = filter(c -> depth[c] == depth[i] + 1, children[i])
    isempty(kids) || (slot[i] = (slot[first(kids)] + slot[last(kids)]) / 2)
end

# Canvas in pixel units: 1 data unit is 1 figure pixel, so measured text widths fit
plot_w, plot_h = 1560.0, 800.0
spacing = min(60.0, (plot_h - 50) /max(1.0, side_slots[1], side_slots[-1]))
ypos = [depth[i] == 0 ? 0.0 : (side_slots[side[i]] / 2 - slot[i]) * spacing for i in 1:n]

level(i) = min(depth[i], length(LINE_WIDTHS))
text_width = [depth[i] == 0 ? 0.0 :
              Makie.text_bb(labels[i], depth[i] == 1 ? BOLD : REGULAR, LABEL_SIZES[level(i)]).widths[1] for i in 1:n]
center_bb = Makie.text_bb(labels[root], BOLD, 26)
center_rx, center_ry = center_bb.widths[1] / 2 + 30, center_bb.widths[2] / 2 + 22
pad, gap = 8.0, 46.0
max_depth = maximum(depth)
col_start = zeros(max_depth)
col_start[1] = center_rx + gap
for d in 2:max_depth
    col_start[d] = col_start[d - 1] + maximum(text_width[depth .== d - 1]) + 2pad + gap
end
x_in = [depth[i] == 0 ? 0.0 : side[i] * col_start[depth[i]] for i in 1:n]
x_out = [depth[i] == 0 ? 0.0 : x_in[i] + side[i] * (text_width[i] + 2pad) for i in 1:n]
half_w = max(plot_w / 2, maximum(abs.(x_out)) + 20)

fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)
Label(fig[1, 1], "mindmap-basic · julia · makie · anyplot.ai";
      fontsize = 20, color = INK, font = :bold, tellwidth = false)
ax = Axis(fig[2, 1]; width = plot_w, height = plot_h, backgroundcolor = PAGE_BG,
          limits = (-half_w, half_w, -plot_h / 2, plot_h / 2))
hidedecorations!(ax)
hidespines!(ax)

# Branches: a smooth curve from the parent's line end into the child's underline,
# tapering from the parent's width to the child's
for i in visit_order
    p = parent_of[i]
    color = IMPRINT_PALETTE[mod1(branch[i], length(IMPRINT_PALETTE))]
    start = p == root ? Point2f(side[i] * center_rx * 0.6, 0) : Point2f(x_out[p], ypos[p])
    curve = s_curve(start, Point2f(x_in[i], ypos[i]))
    w_from = p == root ? LINE_WIDTHS[1] * 1.4 : LINE_WIDTHS[level(p)]
    w_to = LINE_WIDTHS[level(i)]
    poly!(ax, taper(curve, w_from, w_to); color = color, strokewidth = 0)
    lines!(ax, [Point2f(x_in[i], ypos[i]), Point2f(x_out[i], ypos[i])];
           color = color, linewidth = w_to, linecap = :round)
    text!(ax, (x_in[i] + x_out[i]) / 2, ypos[i] + w_to / 2 + 3;
          text = labels[i], align = (:center, :bottom), color = depth[i] == 1 ? INK : INK_SOFT,
          font = depth[i] == 1 ? :bold : :regular, fontsize = LABEL_SIZES[level(i)])
end

# Central topic: a larger node in the neutral ink, drawn over the branch roots
ellipse = [Point2f(center_rx * cos(t), center_ry * sin(t)) for t in range(0, 2pi; length = 120)]
poly!(ax, ellipse; color = INK, strokewidth = 0)
text!(ax, 0, 0; text = labels[root], align = (:center, :center), color = PAGE_BG, font = :bold, fontsize = 26)

rowgap!(fig.layout, 1, 6)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
