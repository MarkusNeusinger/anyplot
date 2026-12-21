# anyplot.ai
# dendrogram-radial: Radial Dendrogram
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: pending | Updated: 2026-12-21

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics

# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
THEME = get(ENV, "ANYPLOT_THEME", "light")
PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const LABEL = "Sample"  # role: labels
const FEATURES = ["Feature 1", "Feature 2", "Feature 3", "Feature 4", "Feature 5", "Feature 6"]  # role: feature_
const CLUSTER = "Module"  # role: clusters

# Data: replace this block with your own table, for example df = CSV.read("samples.csv", DataFrame)
# One row per leaf: its name, its measurements and its cluster. Synthetic
# gene-expression profiles for four functional modules.
Random.seed!(42)
module_names = ["Immune", "Metabolic", "Neural", "Cardiac"]
module_genes = [
    ["CD4", "CD8A", "CD19", "CD3E", "IL6", "IL2", "IL10", "TNF", "IFNG", "CXCL8",
     "CCL2", "CD68", "PTPRC", "FOXP3", "CTLA4", "PDCD1", "GZMB", "LCK", "HLA-DRA", "CD14"],
    ["PPARG", "INS", "GCK", "LDHA", "PKM", "HK2", "FASN", "ACACA", "SREBF1", "G6PC",
     "PCK1", "CPT1A", "ADIPOQ", "LEP", "SLC2A4", "PFKFB3", "IDH1", "CS", "ACLY", "HMGCR"],
    ["SNAP25", "SYP", "GFAP", "MAP2", "NEFL", "GRIN1", "GABRA1", "SLC17A7", "BDNF", "NRGN",
     "STMN2", "TUBB3", "OLIG2", "MBP", "SOX2", "DLG4", "CAMK2A", "SYT1", "ELAVL4", "NEUROD1"],
    ["MYH7", "TNNT2", "ACTC1", "MYL2", "NPPA", "NPPB", "RYR2", "ATP2A2", "GJA1", "SCN5A",
     "KCNH2", "TTN", "MYBPC3", "PLN", "TNNI3", "MYH6", "CACNA1C", "HCN4", "DES", "CKM"],
]
module_means = [
    [3.0, 0.5, 0.2, 2.8, 0.4, 3.2],
    [0.3, 3.1, 2.9, 0.5, 3.0, 0.2],
    [2.9, 2.8, 0.3, 0.4, 0.3, 0.5],
    [0.4, 0.3, 3.0, 3.1, 2.9, 2.8],
]
n_per_module = 20
sample_module = repeat(1:length(module_names); inner = n_per_module)
sample_features = reduce(vcat, [module_means[g]' .+ 0.7 .* randn(1, length(FEATURES)) for g in sample_module])
df = DataFrame(sample_features, FEATURES)
insertcols!(df, 1, LABEL => reduce(vcat, module_genes))
df[!, CLUSTER] = module_names[sample_module]

# Plot: reads only df and the constants above
# A leaf with a missing measurement is left out before the linkage.
rows = dropmissing(df, FEATURES)
labels = string.(rows[!, LABEL])
group_names = unique(rows[!, CLUSTER])
leaf_group = [findfirst(isequal(c), group_names) for c in rows[!, CLUSTER]]
n = length(labels)

# Features may be in different units: standardise each column to z-scores.
raw = Matrix{Float64}(rows[:, FEATURES])
spread = vec(std(raw; dims = 1))
spread[spread .== 0] .= 1.0
features = (raw .- mean(raw; dims = 1)) ./ spread'

# Agglomerative clustering (UPGMA / average linkage) via the Lance-Williams
# update — produces a scipy-style merge sequence (id1, id2, distance, new_id)
# without needing an external clustering package.
dist = fill(Inf, 2n - 1, 2n - 1)
for i in 1:n, j in (i + 1):n
    dist[i, j] = dist[j, i] = sqrt(sum((features[i, :] .- features[j, :]) .^ 2))
end

sizes = ones(Int, 2n - 1)
active = collect(1:n)
next_id = n + 1
merges = Tuple{Int,Int,Float64,Int}[]

while length(active) > 1
    best_d = Inf
    best_i = 0
    best_j = 0
    for a in 1:(length(active) - 1), b in (a + 1):length(active)
        p, q = active[a], active[b]
        d = dist[p, q]
        if d < best_d
            best_d = d
            best_i = p
            best_j = q
        end
    end
    ni, nj = sizes[best_i], sizes[best_j]
    nid = next_id
    for k in active
        if k == best_i || k == best_j
            continue
        end
        dist[nid, k] = dist[k, nid] = (ni * dist[best_i, k] + nj * dist[best_j, k]) / (ni + nj)
    end
    sizes[nid] = ni + nj
    push!(merges, (best_i, best_j, best_d, nid))
    filter!(x -> x != best_i && x != best_j, active)
    push!(active, nid)
    global next_id += 1
end

root_id = merges[end][4]
max_height = merges[end][3]

children = Dict{Int,Tuple{Int,Int}}()
for (i, j, d, nid) in merges
    children[nid] = (i, j)
end

# Leaf order (iterative DFS, left child first) keeps sibling subtrees
# angularly contiguous so branches never cross.
order = Int[]
stack = [root_id]
while !isempty(stack)
    node = pop!(stack)
    if node <= n
        push!(order, node)
    else
        i, j = children[node]
        push!(stack, j)
        push!(stack, i)
    end
end

# Angle (leaves equally spaced, small gap at the top) and radius
# (proportional to merge distance, root at the center) per node.
R_max = 1.0
gap = deg2rad(6)
angle_span = 2 * pi - gap
start_angle = pi / 2 + gap / 2
angle_step = angle_span / (n - 1)

node_angle = Dict{Int,Float64}()
node_radius = Dict{Int,Float64}()
for (p, leaf) in enumerate(order)
    node_angle[leaf] = start_angle + angle_step * (p - 1)
    node_radius[leaf] = R_max
end
for (i, j, d, nid) in merges
    node_angle[nid] = (node_angle[i] + node_angle[j]) / 2
    node_radius[nid] = R_max * (1 - d / max_height)
end

# Pure-cluster color propagation: a node keeps its module color while every
# leaf beneath it shares the same module, else it falls back to neutral ink
# (mirrors the standard dendrogram color_threshold convention).
node_group = Dict{Int,Int}()
for leaf in 1:n
    node_group[leaf] = leaf_group[leaf]
end
for (i, j, d, nid) in merges
    gi, gj = node_group[i], node_group[j]
    node_group[nid] = gi == gj ? gi : 0
end

# Data storytelling: the distance at which each module's own leaves last
# coalesce into one pure branch tells us how internally tight that module is.
group_top_d = Dict{Int,Float64}()
for (i, j, d, nid) in merges
    g = node_group[nid]
    if g != 0
        group_top_d[g] = max(get(group_top_d, g, -Inf), d)
    end
end
tightest_group = isempty(group_top_d) ? 0 : first(sort(collect(keys(group_top_d)); by = g -> (group_top_d[g], g)))
tightest_name = tightest_group == 0 ? "" : group_names[tightest_group]

# Plot — see default-style-guide.md "Visual Sizing Defaults" for the canvas + sizing values
title_text = "dendrogram-radial · julia · makie · anyplot.ai"

fig = Figure(
    size = (1200, 1200),
    fontsize = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title = title_text,
    titlesize = 26,
    titlecolor = INK,
    aspect = DataAspect(),
    backgroundcolor = PAGE_BG,
)
hidedecorations!(ax)
hidespines!(ax)

L = 1.32
limits!(ax, -L, L, -L, L)

for (i, j, d, nid) in merges
    rp = node_radius[nid]
    ai, aj = node_angle[i], node_angle[j]

    color_i = node_group[i] == 0 ? INK_SOFT : IMPRINT_PALETTE[node_group[i]]
    xi1, yi1 = node_radius[i] * cos(ai), node_radius[i] * sin(ai)
    xi2, yi2 = rp * cos(ai), rp * sin(ai)
    lines!(ax, [xi1, xi2], [yi1, yi2]; color = color_i, linewidth = 2.0)

    color_j = node_group[j] == 0 ? INK_SOFT : IMPRINT_PALETTE[node_group[j]]
    xj1, yj1 = node_radius[j] * cos(aj), node_radius[j] * sin(aj)
    xj2, yj2 = rp * cos(aj), rp * sin(aj)
    lines!(ax, [xj1, xj2], [yj1, yj2]; color = color_j, linewidth = 2.0)

    color_nid = node_group[nid] == 0 ? INK_SOFT : IMPRINT_PALETTE[node_group[nid]]
    a_lo, a_hi = ai < aj ? (ai, aj) : (aj, ai)
    arc!(ax, Point2f(0, 0), rp, a_lo, a_hi; color = color_nid, linewidth = 2.0)
end

# Color-coded outer ring: contiguous leaf runs sharing a module, one arc per run.
ring_r = R_max * 1.05
half_step = angle_step / 2
seg_start = 1
for p in 2:(n + 1)
    if p == n + 1 || leaf_group[order[p]] != leaf_group[order[seg_start]]
        g = leaf_group[order[seg_start]]
        a0 = node_angle[order[seg_start]] - half_step
        a1 = node_angle[order[p - 1]] + half_step
        arc!(ax, Point2f(0, 0), ring_r, a0, a1; color = IMPRINT_PALETTE[g], linewidth = 5)
        global seg_start = p
    end
end

leaf_x = [R_max * cos(node_angle[l]) for l in 1:n]
leaf_y = [R_max * sin(node_angle[l]) for l in 1:n]
leaf_colors = [IMPRINT_PALETTE[leaf_group[l]] for l in 1:n]
scatter!(ax, leaf_x, leaf_y; color = leaf_colors, markersize = 8, strokewidth = 0)

label_r = R_max * 1.16
for l in 1:n
    a = node_angle[l]
    flip = cos(a) < 0
    rot = flip ? a + pi : a
    halign = flip ? :right : :left
    text!(
        ax, label_r * cos(a), label_r * sin(a);
        text = labels[l], rotation = rot, align = (halign, :center),
        fontsize = 12, color = INK_SOFT,
    )
end

# Data-storytelling callout in the empty lower-left corner, clear of the root merges.
text!(
    ax, -L + 0.04, -L + 0.04;
    text = isempty(tightest_name) ? "" : "Tightest cluster:\n$(tightest_name)", align = (:left, :bottom),
    fontsize = 14, color = INK, justification = :left,
)

legend_elements = [LineElement(color = IMPRINT_PALETTE[g], linewidth = 4) for g in eachindex(group_names)]
Legend(
    fig[2, 1], legend_elements, group_names, CLUSTER;
    orientation = :horizontal, framevisible = false, labelcolor = INK, titlecolor = INK,
    labelsize = 14, titlesize = 16,
)
rowsize!(fig.layout, 1, Relative(0.92))
rowsize!(fig.layout, 2, Relative(0.08))

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
