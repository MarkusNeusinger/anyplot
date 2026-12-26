# anyplot.ai
# heatmap-clustered: Clustered Heatmap
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: pending | Updated: 2026-12-19

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens -----------------------------------------------------------
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
# Imprint diverging ramp for fields, blue (low) to red (high) as expected for
# gene expression; the midpoint is the page color
const IMPRINT_DIV = cgrad([colorant"#4467A3", PAGE_BG, colorant"#AE3030"])
# Strip colors: the Imprint order without the blue and the red of the matrix ramp
const STRIP_PALETTE = [IMPRINT_PALETTE[i] for i in (1, 2, 4, 6, 7, 8)]
# A missing cell draws in gray, never in the color of a zero
const MISSING_GRAY = colorant"#8E8D86"

# --- Hierarchical clustering helpers (no clustering package in the runtime) --
# Ward's method with the Lance-Williams update, on squared Euclidean distances.

function pairwise_sqdist(X::AbstractMatrix{<:Real})
    n = size(X, 1)
    D = zeros(Float64, n, n)
    for i in 1:n, j in (i + 1):n
        d = sum((X[i, :] .- X[j, :]) .^ 2)
        D[i, j] = d
        D[j, i] = d
    end
    return D
end

function ward_linkage(D::Matrix{Float64})
    n = size(D, 1)
    dist = fill(Inf, 2n - 1, 2n - 1)
    dist[1:n, 1:n] .= D
    sizes = ones(Int, 2n - 1)
    active = collect(1:n)
    merge_a = zeros(Int, n - 1)
    merge_b = zeros(Int, n - 1)
    merge_h = zeros(Float64, n - 1)

    for step in 1:(n - 1)
        best = Inf
        bi, bj = active[1], active[2]
        for ai in 1:length(active), aj in (ai + 1):length(active)
            i, j = active[ai], active[aj]
            d = dist[min(i, j), max(i, j)]
            if d < best
                best = d
                bi, bj = i, j
            end
        end

        new_id = n + step
        merge_a[step] = bi
        merge_b[step] = bj
        merge_h[step] = best

        ni, nj = sizes[bi], sizes[bj]
        for a in active
            if a == bi || a == bj
                continue
            end
            nm = sizes[a]
            d_im = dist[min(bi, a), max(bi, a)]
            d_jm = dist[min(bj, a), max(bj, a)]
            dist[min(a, new_id), max(a, new_id)] = ((ni + nm) * d_im + (nj + nm) * d_jm - nm * best) / (ni + nj + nm)
        end

        sizes[new_id] = ni + nj
        filter!(x -> x != bi && x != bj, active)
        push!(active, new_id)
    end

    return merge_a, merge_b, merge_h
end

function collect_leaves!(order, xpos, merge_a, merge_b, n, node_id)
    if node_id <= n
        push!(order, node_id)
        xpos[node_id] = Float64(length(order))
    else
        step = node_id - n
        collect_leaves!(order, xpos, merge_a, merge_b, n, merge_a[step])
        collect_leaves!(order, xpos, merge_a, merge_b, n, merge_b[step])
        xpos[node_id] = (xpos[merge_a[step]] + xpos[merge_b[step]]) / 2
    end
    return nothing
end

function dendrogram_segments(merge_a, merge_b, merge_h, xpos, n)
    pos_pts = Float64[]
    height_pts = Float64[]
    for step in 1:length(merge_h)
        a, b, h = merge_a[step], merge_b[step], merge_h[step]
        ha = a <= n ? 0.0 : merge_h[a - n]
        hb = b <= n ? 0.0 : merge_h[b - n]
        pa, pb = xpos[a], xpos[b]
        append!(pos_pts, (pa, pa, NaN, pb, pb, NaN, pa, pb, NaN))
        append!(height_pts, (ha, h, NaN, hb, h, NaN, h, h, NaN))
    end
    return pos_pts, height_pts
end

# Clustering order and dendrogram segments of the rows of a matrix; a missing
# cell is imputed with its row's mean for the distances only.
function cluster_rows(M::Matrix{Float64})
    n = size(M, 1)
    filled = copy(M)
    for i in 1:n
        present = filter(!isnan, M[i, :])
        filled[i, isnan.(M[i, :])] .= isempty(present) ? 0.0 : sum(present) / length(present)
    end
    ma, mb, mh = ward_linkage(pairwise_sqdist(filled))
    # Lance-Williams heights are squared distances; drawing their square root
    # spreads the low merges so their heights can be told apart.
    mh = sqrt.(mh)
    order = Int[]
    xpos = Dict{Int,Float64}()
    collect_leaves!(order, xpos, ma, mb, n, 2n - 1)
    pos, height = dendrogram_segments(ma, mb, mh, xpos, n)
    return order, pos, height, maximum(mh)
end

# --- Columns -----------------------------------------------------------------
const GENE = "Gene"                                          # role: y
const SAMPLE = "Sample"                                      # role: x
const EXPRESSION = "Expression (z-score per gene over all samples)" # role: value
const PATHWAY = "Pathway"                                    # role: row_group

# Data
# Invented expression of 18 heart genes in control + two treatment conditions,
# four replicates each. Genes fall into four pathways whose members follow the
# pathway's pattern with graded strength and noise, so clustering recovers a
# block structure once rows and columns are reordered. Every gene is then
# standardized to mean 0 and standard deviation 1 over all samples.
Random.seed!(42)
n_samples = 12
conditions = repeat(["Ctrl", "TreatA", "TreatB"], inner = 4)
sample_names = [conditions[i] * "-" * string(repeat(1:4, outer = 3)[i]) for i in 1:n_samples]
pathways = [
    "Stress response" => ["NPPA", "NPPB", "HSPB1", "HMOX1"],
    "Fatty acid oxidation" => ["CPT1B", "ACADM", "HADHA", "PPARA", "ACADVL"],
    "Calcium signaling" => ["RYR2", "ATP2A2", "PLN", "CACNA1C", "SLC8A1"],
    "Muscle contraction" => ["MYH7", "TNNT2", "ACTC1", "MYL2"],
]
pathway_names = first.(pathways)
gene_names = reduce(vcat, last.(pathways))
gene_module = reduce(vcat, [fill(i, length(last(p))) for (i, p) in enumerate(pathways)])
n_genes = length(gene_names)
module_pattern = [
    Dict("Ctrl" => -1.0, "TreatA" => 2.0, "TreatB" => 0.5),
    Dict("Ctrl" => 1.8, "TreatA" => -1.5, "TreatB" => -0.3),
    Dict("Ctrl" => 0.5, "TreatA" => -1.0, "TreatB" => 1.8),
    Dict("Ctrl" => -0.8, "TreatA" => 1.2, "TreatB" => -0.4),
]
expression = zeros(Float64, n_genes, n_samples)
for g in 1:n_genes, s in 1:n_samples
    strength = 1.0 - 0.12 * (count(==(gene_module[g]), gene_module[1:g]) - 1)
    expression[g, s] = strength * module_pattern[gene_module[g]][conditions[s]] + randn() * 0.8
end
for g in 1:n_genes
    row = expression[g, :]
    expression[g, :] = (row .- sum(row) / n_samples) ./ sqrt(sum((row .- sum(row) / n_samples) .^ 2) / n_samples)
end
df = DataFrame(
    GENE => repeat(gene_names, inner = n_samples),
    SAMPLE => repeat(sample_names, outer = n_genes),
    EXPRESSION => vec(permutedims(expression)),
    PATHWAY => repeat(pathway_names[gene_module], inner = n_samples),
)

# Plot
# Pivot the long table to a matrix (a missing pair stays NaN, drawn uncolored)
rows = unique(df[!, GENE])
cols = unique(df[!, SAMPLE])
row_idx = Dict(r => i for (i, r) in enumerate(rows))
col_idx = Dict(c => j for (j, c) in enumerate(cols))
M = fill(NaN, length(rows), length(cols))
for r in eachrow(df)
    M[row_idx[r[GENE]], col_idx[r[SAMPLE]]] = coalesce(r[EXPRESSION], NaN)
end

row_order, row_pos, row_height, row_max = cluster_rows(M)
col_order, col_pos, col_height, col_max = cluster_rows(Matrix(M'))
n_rows, n_cols = length(rows), length(cols)
zmax = maximum(abs.(filter(!isnan, M)))

# Optional row group (pathway): one color per group, strip beside the rows
row_group_of = Dict(r[GENE] => r[PATHWAY] for r in eachrow(df))
groups = unique(row_group_of[r] for r in rows)
strip_values = reshape([findfirst(==(row_group_of[rows[i]]), groups) for i in row_order], 1, n_rows)

fig = Figure(size = (1200, 1200), fontsize = 14, backgroundcolor = PAGE_BG)

Label(
    fig[1, 1:4], "heatmap-clustered · julia · makie · anyplot.ai";
    fontsize = 22, color = INK, font = :bold,
)

col_dendro_ax = Axis(
    fig[2, 3]; backgroundcolor = PAGE_BG,
    limits = (0.5, n_cols + 0.5, 0.0, col_max * 1.05),
)
lines!(col_dendro_ax, col_pos, col_height; color = INK_SOFT, linewidth = 1.1)
hidedecorations!(col_dendro_ax)
hidespines!(col_dendro_ax)

row_dendro_ax = Axis(
    fig[3, 1]; backgroundcolor = PAGE_BG,
    limits = (0.0, row_max * 1.05, 0.5, n_rows + 0.5), xreversed = true, yreversed = true,
)
lines!(row_dendro_ax, row_height, row_pos; color = INK_SOFT, linewidth = 1.1)
hidedecorations!(row_dendro_ax)
hidespines!(row_dendro_ax)

strip_ax = Axis(
    fig[3, 2]; backgroundcolor = PAGE_BG,
    limits = (0.5, 1.5, 0.5, n_rows + 0.5), yreversed = true,
)
heatmap!(
    strip_ax, [1], 1:n_rows, strip_values;
    colormap = cgrad(STRIP_PALETTE[1:length(groups)], length(groups); categorical = true), colorrange = (1, length(groups)),
)
hidedecorations!(strip_ax)
hidespines!(strip_ax)

heat_ax = Axis(
    fig[3, 3];
    backgroundcolor = PAGE_BG,
    limits = (0.5, n_cols + 0.5, 0.5, n_rows + 0.5),
    yreversed = true,
    xticks = (1:n_cols, cols[col_order]),
    yticks = (1:n_rows, rows[row_order]),
    xticklabelrotation = pi / 4,
    xticklabelcolor = INK_SOFT,
    yticklabelcolor = INK_SOFT,
    xticklabelsize = 15,
    yticklabelsize = 15,
    xtickcolor = INK_SOFT,
    ytickcolor = INK_SOFT,
    yaxisposition = :right,
    xgridvisible = false,
    ygridvisible = false,
    topspinevisible = false,
    rightspinevisible = false,
    leftspinevisible = false,
    bottomspinevisible = false,
)
hm = heatmap!(
    heat_ax, 1:n_cols, 1:n_rows, permutedims(M[row_order, col_order]);
    colormap = IMPRINT_DIV, colorrange = (-zmax, zmax), nan_color = MISSING_GRAY,
)

# Thin cell grid keeps near-zero cells (the page color) apart in both themes
grid_color = RGBAf(INK.r, INK.g, INK.b, 0.15)
v_segs = Point2f[]
for gx in 0.5:1.0:(n_cols + 0.5)
    push!(v_segs, Point2f(gx, 0.5), Point2f(gx, n_rows + 0.5))
end
h_segs = Point2f[]
for gy in 0.5:1.0:(n_rows + 0.5)
    push!(h_segs, Point2f(0.5, gy), Point2f(n_cols + 0.5, gy))
end
linesegments!(heat_ax, v_segs; color = grid_color, linewidth = 0.75)
linesegments!(heat_ax, h_segs; color = grid_color, linewidth = 0.75)

tick_max = min(2, floor(Int, zmax))
Colorbar(
    fig[3, 4], hm;
    label = EXPRESSION, labelcolor = INK, labelsize = 15,
    ticks = -tick_max:tick_max,
    ticklabelcolor = INK_SOFT, ticklabelsize = 14, tickcolor = INK_SOFT, width = 20,
)
# The legend sits above the row tree, in the top-left corner
Legend(
    fig[2, 1],
    [PolyElement(color = STRIP_PALETTE[i]) for i in eachindex(groups)], groups, PATHWAY;
    labelcolor = INK_SOFT, titlecolor = INK, framevisible = false, backgroundcolor = PAGE_BG,
    labelsize = 14, titlesize = 15, patchsize = (16, 16), halign = :left, valign = :bottom,
    tellwidth = false,
)

# Trees touch the strip and the matrix; the matrix takes the remaining width
colsize!(fig.layout, 1, Relative(0.17))
colsize!(fig.layout, 2, Relative(0.03))
colgap!(fig.layout, 1, 0)
colgap!(fig.layout, 2, 0)
colgap!(fig.layout, 3, 14)
rowsize!(fig.layout, 2, Relative(0.14))
rowgap!(fig.layout, 2, 0)

# --- Save -----------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
