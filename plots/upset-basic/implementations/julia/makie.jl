# anyplot.ai
# upset-basic: UpSet Plot for Multi-Set Intersection Analysis
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 86/100 | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
const THEME      = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG    = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK        = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT   = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED  = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"
const GRID_RGBA  = RGBAf(INK.r, INK.g, INK.b, 0.15)

# Imprint palette: position 1 is the brand green, always the first series
const BRAND = colorant"#009E73"
# Imprint sequential ramp for marks (bars on the page), degree encoding
const IMPRINT_SEQ_MARKS = THEME == "light" ?
    cgrad([colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.687, 1.0]) :
    cgrad([colorant"#6F7E20", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.21, 1.0])

# Columns: set these to your table's column names
const GENE = "Gene"  # role: element
const SET_1 = "RNA-seq"  # role: set_1
const SET_2 = "ChIP-seq"  # role: set_2
const SET_3 = "ATAC-seq"  # role: set_3
const SET_4 = "Proteomics"  # role: set_4
const SET_5 = "Methylation"  # role: set_5

# Data: replace this block with your own table, for example df = CSV.read("sets.csv", DataFrame)
Random.seed!(42)
# Differential-expression gene sets across sequencing experiments. Most genes are
# assay-specific hits, while a "pan-omics" subset of broadly-active genes shows up
# across most assays, which yields genuine degree-4 and degree-5 intersections.
sets_raw = [SET_1, SET_2, SET_3, SET_4, SET_5]
membership_probs = [0.34, 0.27, 0.21, 0.16, 0.11]
n_genes = 3000
hub_frac = 0.10
hub_prob = 0.75
member = falses(n_genes, length(sets_raw))
for i in 1:n_genes
    is_hub = rand() < hub_frac
    for j in eachindex(sets_raw)
        member[i, j] = rand() < (is_hub ? hub_prob : membership_probs[j])
    end
end
member = member[vec(any(member, dims = 2)), :]
df = DataFrame(member, sets_raw)
insertcols!(df, 1, GENE => ["gene_$(i)" for i in 1:nrow(df)])

# Plot: reads only df and the constants above
set_cols = setdiff(names(df), [GENE])
n_sets = length(set_cols)
mem = Matrix{Bool}(coalesce.(Matrix(df[!, set_cols]), false))

# Sets sorted by total size, largest drawn at the top of the matrix
set_sizes = vec(sum(mem, dims = 1))
set_order = sortperm(set_sizes, rev = true)
set_names_sorted = set_cols[set_order]
set_sizes_sorted = set_sizes[set_order]
mem = mem[:, set_order]
set_y = [n_sets - k + 1 for k in 1:n_sets]

# Count each membership pattern, keep the largest intersections (ties by pattern)
combo_counts = Dict{Vector{Bool}, Int}()
for i in 1:size(mem, 1)
    key = mem[i, :]
    combo_counts[key] = get(combo_counts, key, 0) + 1
end
combos = collect(keys(combo_counts))
counts = [combo_counts[c] for c in combos]
combo_order = sortperm(collect(zip(-counts, [Int.(c) for c in combos])))
n_show = min(15, length(combos))
top_combos = combos[combo_order[1:n_show]]
top_counts = counts[combo_order[1:n_show]]
degrees = [sum(c) for c in top_combos]
deg_min, deg_max = extrema(degrees)
deg_span = max(deg_max - deg_min, 1)
bar_colors = [get(IMPRINT_SEQ_MARKS, (d - deg_min) / deg_span) for d in degrees]

fig = Figure(
    size = (1600, 900),
    fontsize = 14,
    backgroundcolor = PAGE_BG,
)

Label(
    fig[1, 1:3],
    "upset-basic · julia · makie · anyplot.ai",
    fontsize = 24,
    font = :bold,
    color = INK,
)

ax_bars = Axis(
    fig[2, 2];
    ylabel = "Intersection size",
    ylabelcolor = INK,
    ylabelsize = 18,
    yticklabelcolor = INK_SOFT,
    yticklabelsize = 15,
    xticksvisible = false,
    xticklabelsvisible = false,
    backgroundcolor = PAGE_BG,
    topspinevisible = false,
    rightspinevisible = false,
    bottomspinevisible = false,
    leftspinecolor = INK_SOFT,
    ytickcolor = INK_SOFT,
    ygridcolor = GRID_RGBA,
    ygridvisible = true,
    xgridvisible = false,
)

ax_setbars = Axis(
    fig[3, 1];
    xlabel = "Set size",
    xlabelcolor = INK,
    xlabelsize = 18,
    xticklabelcolor = INK_SOFT,
    xticklabelsize = 15,
    xtickcolor = INK_SOFT,
    yticksvisible = false,
    yticklabelsvisible = false,
    xreversed = true,
    backgroundcolor = PAGE_BG,
    topspinevisible = false,
    rightspinevisible = false,
    leftspinevisible = false,
    bottomspinecolor = INK_SOFT,
    xgridcolor = GRID_RGBA,
    xgridvisible = true,
    ygridvisible = false,
)

ax_matrix = Axis(
    fig[3, 2];
    yticks = (1:n_sets, reverse(set_names_sorted)),
    yticklabelcolor = INK,
    yticklabelsize = 17,
    xticksvisible = false,
    yticksvisible = false,
    xticklabelsvisible = false,
    backgroundcolor = PAGE_BG,
    topspinevisible = false,
    rightspinevisible = false,
    leftspinevisible = false,
    bottomspinevisible = false,
    ygridvisible = false,
    xgridvisible = false,
)

linkxaxes!(ax_bars, ax_matrix)
linkyaxes!(ax_setbars, ax_matrix)
xlims!(ax_matrix, 0.3, n_show + 0.7)
ylims!(ax_matrix, 0.3, n_sets + 0.7)

# Intersection size bars, colored by degree (number of sets in the intersection)
barplot!(ax_bars, 1:n_show, top_counts; color = bar_colors, width = 0.65)
ylims!(ax_bars, 0, maximum(top_counts) * 1.08)

# Set size bars, single series in the brand color
barplot!(ax_setbars, set_y, set_sizes_sorted; direction = :x, color = BRAND, width = 0.65)

# Alternating row bands for readability
for k in 1:n_sets
    if isodd(k)
        hspan!(ax_matrix, set_y[k] - 0.5, set_y[k] + 0.5; color = (INK, 0.05))
    end
end

# Dot matrix: connecting lines first, then non-member and member dots
for j in 1:n_show
    member_rows = [set_y[k] for k in 1:n_sets if top_combos[j][k]]
    if length(member_rows) >= 2
        lines!(ax_matrix, fill(j, 2), [minimum(member_rows), maximum(member_rows)];
               color = INK_SOFT, linewidth = 4)
    end
end

member_x = Float64[]; member_y = Float64[]
absent_x = Float64[]; absent_y = Float64[]
for j in 1:n_show, k in 1:n_sets
    if top_combos[j][k]
        push!(member_x, j); push!(member_y, set_y[k])
    else
        push!(absent_x, j); push!(absent_y, set_y[k])
    end
end

scatter!(ax_matrix, absent_x, absent_y; color = (INK_MUTED, 0.3), markersize = 18)
scatter!(ax_matrix, member_x, member_y; color = INK, markersize = 26)

Colorbar(
    fig[2:3, 3];
    limits = (deg_min, deg_max),
    colormap = IMPRINT_SEQ_MARKS,
    label = "Sets in intersection",
    labelcolor = INK,
    labelsize = 18,
    ticklabelcolor = INK_SOFT,
    ticklabelsize = 15,
    tickcolor = INK_SOFT,
    ticks = deg_min:deg_max,
    width = 20,
)

colsize!(fig.layout, 1, Relative(0.14))
colsize!(fig.layout, 2, Relative(0.78))
colsize!(fig.layout, 3, Relative(0.06))
rowsize!(fig.layout, 1, Relative(0.07))
rowsize!(fig.layout, 2, Relative(0.40))
rowsize!(fig.layout, 3, Relative(0.53))

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
