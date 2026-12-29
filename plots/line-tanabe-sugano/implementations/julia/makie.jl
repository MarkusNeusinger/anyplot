# anyplot.ai
# line-tanabe-sugano: Tanabe-Sugano Diagram for Crystal Field Theory
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-10-01

using CairoMakie
using Colors
using LinearAlgebra

# Theme tokens — see prompts/default-style-guide.md "Theme-adaptive Chrome"
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette — positions 1-8 in canonical order; one position per orbital symmetry
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
const E_MAX = 100.0     # top of the plotted E/B range
const LABEL_GAP = 3.2   # smallest vertical gap between two stacked term labels, in E/B

# Data — d⁷ (Co²⁺) octahedral terms, all energies in units of the Racah B
c_over_b = 4.5
delta_over_b = range(0, 40, length = 320)
dq = delta_over_b ./ 10

# One entry per symmetry block of the d⁷ Tanabe-Sugano problem (energies measured
# from the free ⁴F term). E(Δ) = eigenvalues of b + (C/B)·c + Dq·field, where b and c
# hold the free-ion Racah B and C coefficients and field the octahedral coupling in Dq.
# The two ²D roots mix through the off-diagonal entries of b and c, so those blocks are
# written out in full. `tags` separate roots of one symbol: parent term or root index.
blocks = [
    (mult = 4, letter = "T", sub = "1g", tags = ["(F)", "(P)"], palette = 1,
     b = Diagonal([0.0, 15.0]), c = Diagonal([0.0, 0.0]),
     field = [-6.0 4.0; 4.0 0.0]),
    (mult = 4, letter = "T", sub = "2g", tags = [""], palette = 4,
     b = Diagonal([0.0]), c = Diagonal([0.0]), field = [2.0;;]),
    (mult = 4, letter = "A", sub = "2g", tags = [""], palette = 3,
     b = Diagonal([0.0]), c = Diagonal([0.0]), field = [12.0;;]),
    (mult = 2, letter = "E", sub = "g", tags = ["(1)", "(2)", "(3)", "(4)"], palette = 2,
     b = [4.0 0.0 0.0 0.0; 0.0 9.0 0.0 0.0; 0.0 0.0 8.016005 -7.027366; 0.0 0.0 -7.027366 31.983995],
     c = [3.0 0.0 0.0 0.0; 0.0 3.0 0.0 0.0; 0.0 0.0 3.750484 1.561637; 0.0 0.0 1.561637 6.249516],
     field = [0.285714 9.621405 9.446273 1.956823;
              9.621405 -2.0 -3.449757 -4.419021;
              9.446273 -3.449757 -0.913662 -4.27591;
              1.956823 -4.419021 -4.27591 0.627948]),
    (mult = 2, letter = "T", sub = "1g", tags = ["(1)", "(2)", "(3)", "(4)", "(5)"], palette = 1,
     b = Diagonal([4.0, 9.0, 9.0, 9.0, 24.0]), c = Diagonal([3.0, 3.0, 3.0, 3.0, 3.0]),
     field = [1.0 sqrt(6) sqrt(30) sqrt(30) sqrt(3);
              sqrt(6) -4.0 0.0 0.0 -3sqrt(2);
              sqrt(30) 0.0 2 - 2sqrt(5) 0.0 sqrt(10);
              sqrt(30) 0.0 0.0 2 + 2sqrt(5) sqrt(10);
              sqrt(3) -3sqrt(2) sqrt(10) sqrt(10) -1.0]),
    (mult = 2, letter = "T", sub = "2g", tags = ["(1)", "(2)", "(3)", "(4)", "(5)"], palette = 4,
     b = [4.0 0.0 0.0 0.0 0.0; 0.0 9.0 0.0 0.0 0.0; 0.0 0.0 8.016005 0.0 -7.027366;
          0.0 0.0 0.0 24.0 0.0; 0.0 0.0 -7.027366 0.0 31.983995],
     c = [3.0 0.0 0.0 0.0 0.0; 0.0 3.0 0.0 0.0 0.0; 0.0 0.0 3.750484 0.0 1.561637;
          0.0 0.0 0.0 3.0 0.0; 0.0 0.0 1.561637 0.0 6.249516],
     field = [-1.857143 1.603568 4.723136 2.535463 0.978411;
              1.603568 1.333333 -4.599677 -1.054093 -5.892028;
              4.723136 -4.599677 0.609109 0.229692 2.850607;
              2.535463 -1.054093 0.229692 0.333333 6.295219;
              0.978411 -5.892028 2.850607 6.295219 -0.418632]),
    (mult = 2, letter = "A", sub = "1g", tags = [""], palette = 5,
     b = Diagonal([4.0]), c = Diagonal([3.0]), field = [2.0;;]),
    (mult = 2, letter = "A", sub = "2g", tags = [""], palette = 3,
     b = Diagonal([24.0]), c = Diagonal([3.0]), field = [2.0;;]),
]

# Plot
# Each block's roots never cross inside it, so sorted eigenvalues are the curves
levels = [
    reduce(hcat, [eigvals(Symmetric(blk.b + c_over_b * blk.c + q * blk.field)) for q in dq])
    for blk in blocks
]

# The ground term is the lowest root over all blocks; its identity changes at the crossover
lowest = reduce(vcat, [l[1:1, :] for l in levels])
ground = vec(minimum(lowest; dims = 1))
ground_block = vec(map(argmin, eachcol(lowest)))
switch = findfirst(!=(ground_block[1]), ground_block)
crossover = if isnothing(switch)
    nothing
else
    gap(i) = lowest[ground_block[switch-1], i] - lowest[ground_block[switch], i]
    t = gap(switch - 1) / (gap(switch - 1) - gap(switch))
    delta_over_b[switch-1] + t * (delta_over_b[switch] - delta_over_b[switch-1])
end

# One curve per root: spin-allowed = same multiplicity as the high-spin ground term
curves = [
    (energy = levels[k][r, :] .- ground, block = blocks[k], tag = blocks[k].tags[r])
    for k in eachindex(blocks) for r in axes(levels[k], 1)
]
last_visible = [findlast(<=(E_MAX), cv.energy) for cv in curves]
reaches_edge = last_visible .== length(delta_over_b)

# Stack the labels of the curves that reach the right edge so that none overlaps another
edge_order = sortperm([cv.energy[end] for cv in curves[reaches_edge]])
edge_y = [curves[reaches_edge][i].energy[end] for i in edge_order]
for i in 2:length(edge_y)
    edge_y[i] = max(edge_y[i], edge_y[i-1] + LABEL_GAP)
end
for i in length(edge_y)-1:-1:1
    edge_y[i] = min(edge_y[i], edge_y[i+1] - LABEL_GAP)
end
label_y = Dict(findall(reaches_edge)[i] => y for (i, y) in zip(edge_order, edge_y))

fig = Figure(size = (1200, 1200), fontsize = 24, backgroundcolor = PAGE_BG)

ax = Axis(
    fig[1, 1];
    title = "line-tanabe-sugano · julia · makie · anyplot.ai",
    titlesize = 28,
    titlecolor = INK,
    subtitle = "d⁷ (Co²⁺), octahedral field, C/B = $(c_over_b) · solid = spin-allowed, dashed = spin-forbidden",
    subtitlesize = 22,
    subtitlecolor = INK_SOFT,
    subtitlegap = 10,
    xlabel = rich("Δ", subscript("o"), "/B — reduced ligand-field strength"),
    ylabel = "E/B — reduced term energy",
    xlabelsize = 24,
    ylabelsize = 24,
    xlabelcolor = INK,
    ylabelcolor = INK,
    xticklabelsize = 24,
    yticklabelsize = 24,
    xticklabelcolor = INK_SOFT,
    yticklabelcolor = INK_SOFT,
    xtickcolor = INK_SOFT,
    ytickcolor = INK_SOFT,
    xticks = 0:10:maximum(delta_over_b),
    yticks = 0:10:E_MAX,
    backgroundcolor = PAGE_BG,
    topspinevisible = false,
    rightspinevisible = false,
    leftspinecolor = INK_SOFT,
    bottomspinecolor = INK_SOFT,
    xgridcolor = RGBAf(INK.r, INK.g, INK.b, 0.15),
    ygridcolor = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xminorgridvisible = false,
    yminorgridvisible = false,
    limits = (0, 1.2 * maximum(delta_over_b), -0.03 * E_MAX, 1.03 * E_MAX),
)

if !isnothing(crossover)
    vlines!(ax, crossover; color = INK_SOFT, linewidth = 2.5, linestyle = :dash)
    text!(
        ax, crossover - 0.6, 0.97 * E_MAX;
        text = rich("crossover Δ", subscript("o"), "/B = $(round(crossover; digits = 1))"),
        color = INK, fontsize = 22, align = (:right, :top),
    )
end

for (i, cv) in enumerate(curves)
    blk = cv.block
    spin_allowed = blk.mult == 4
    color = IMPRINT_PALETTE[blk.palette]
    lines!(
        ax, delta_over_b, cv.energy;
        color = color,
        linewidth = spin_allowed ? 6 : 3,
        linestyle = spin_allowed ? :solid : :dash,
    )
    symbol = rich(superscript(string(blk.mult)), blk.letter, subscript(blk.sub), cv.tag)
    if reaches_edge[i]
        x_label, y_label, anchor = last(delta_over_b) + 0.6, label_y[i], (:left, :center)
    else
        # A curve that leaves the plotted range is named where it exits
        x_label, y_label, anchor = delta_over_b[last_visible[i]] - 1.6, E_MAX - 1.0, (:right, :top)
    end
    text!(ax, x_label, y_label; text = symbol, color = color, fontsize = 22, align = anchor)
end

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
