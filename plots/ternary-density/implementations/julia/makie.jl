# anyplot.ai
# ternary-density: Ternary Density Plot
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics

# Theme tokens
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const GRID_RGBA = RGBAf(INK.r, INK.g, INK.b, 0.55)
const HALO_RGBA = RGBAf(PAGE_BG.r, PAGE_BG.g, PAGE_BG.b, 0.4)

# Imprint sequential ramp for fields (colored cells that fill the plot)
const ANYPLOT_SEQ_FIELDS = THEME == "light" ?
    cgrad([colorant"#66E2B2", colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.369, 0.803, 1.0]) :
    cgrad([colorant"#404C02", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.487, 1.0])

# Columns: set these to your table's column names
const SAND = "Sand"  # role: component_a
const SILT = "Silt"  # role: component_b
const CLAY = "Clay"  # role: component_c

# Data: simulated sediment composition, two facies (sandy and clayey samples)
Random.seed!(42)
n_samples = 2400
n_sandy = round(Int, 0.55 * n_samples)
shapes = [i <= n_sandy ? (7, 3, 2) : (2, 3, 7) for i in 1:n_samples]
gammas = [[-sum(log.(rand(s))) for s in shape] for shape in shapes]
df = DataFrame(
    SAND => [g[1] / sum(g) for g in gammas],
    SILT => [g[2] / sum(g) for g in gammas],
    CLAY => [g[3] / sum(g) for g in gammas],
)

# Plot: reads only df and the constants above
rows = dropmissing(df, [SAND, SILT, CLAY])
totals = rows[!, SAND] .+ rows[!, SILT] .+ rows[!, CLAY]
tri_height = sqrt(3) / 2
# Barycentric -> Cartesian (sand at (0,0), silt at (1,0), clay at (0.5, sqrt(3)/2))
x_coords = (rows[!, SILT] .+ rows[!, CLAY] .* 0.5) ./ totals
y_coords = rows[!, CLAY] ./ totals .* tri_height
n_points = length(x_coords)

# Gaussian kernel density with a Scott-rule bandwidth
bandwidth = mean([std(x_coords), std(y_coords)]) * n_points^(-1 / 6)

# Bin edges at the triangle's bounding box, so the heatmap has no half-cell overhang
edge_xs = range(0, 1; length = 201)
edge_ys = range(0, tri_height; length = 175)
center_xs = (edge_xs[1:end-1] .+ edge_xs[2:end]) ./ 2
center_ys = (edge_ys[1:end-1] .+ edge_ys[2:end]) ./ 2

density_grid = Array{Float64}(undef, length(center_xs), length(center_ys))
for (i, gx) in enumerate(center_xs), (j, gy) in enumerate(center_ys)
    weights = exp.(-((gx .- x_coords) .^ 2 .+ (gy .- y_coords) .^ 2) ./ (2 * bandwidth^2))
    density_grid[i, j] = sum(weights) / (n_points * 2 * pi * bandwidth^2)
end

contour_levels = maximum(density_grid) .* [0.15, 0.35, 0.55, 0.75]

title_str = "Sediment Composition · ternary-density · julia · makie · anyplot.ai"

fig = Figure(
    size            = (1200, 1200),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title           = title_str,
    titlesize       = 24,
    titlecolor      = INK,
    backgroundcolor = PAGE_BG,
    aspect          = DataAspect(),
)
hidedecorations!(ax)
hidespines!(ax)

# Density heatmap over the grid's bounding box
hm = heatmap!(ax, edge_xs, edge_ys, density_grid; colormap = ANYPLOT_SEQ_FIELDS)

# Contour lines at key density levels
contour!(ax, center_xs, center_ys, density_grid; levels = contour_levels, color = INK, linewidth = 1.6, alpha = 0.6)

# Ternary grid every 20% of each component, translucent so it stays visible over the density
grid_segments = Tuple{Vector{Float64},Vector{Float64}}[]
for k in (0.2, 0.4, 0.6, 0.8)
    push!(grid_segments, ([1 - k, (1 - k) * 0.5], [0, (1 - k) * tri_height]))
    push!(grid_segments, ([k, k + (1 - k) * 0.5], [0, (1 - k) * tri_height]))
    push!(grid_segments, ([k * 0.5, 1 - k * 0.5], [k * tri_height, k * tri_height]))
end
# Two-tone lines: a wide page-coloured halo under a thin ink line keeps contrast on both ends of the ramp
for (gx, gy) in grid_segments
    lines!(ax, gx, gy; color = HALO_RGBA, linewidth = 3.2)
end
for (gx, gy) in grid_segments
    lines!(ax, gx, gy; color = GRID_RGBA, linewidth = 1.3)
end

# Mask the bounding-box corners outside the triangle with crisp vector edges, overshooting the box so no hairline of density colour remains
poly!(ax, Point2f[(-0.02, 0), (-0.02, tri_height + 0.02), (0.5, tri_height + 0.02), (0.5, tri_height), (0, 0)]; color = PAGE_BG, strokewidth = 0)
poly!(ax, Point2f[(1.02, 0), (1.02, tri_height + 0.02), (0.5, tri_height + 0.02), (0.5, tri_height), (1, 0)]; color = PAGE_BG, strokewidth = 0)

# Percentage labels: sand along the left edge, clay along the right edge, silt along the base
for k in (0.2, 0.4, 0.6, 0.8)
    label = string(round(Int, k * 100), "%")
    text!(ax, (1 - k) * 0.5 - 0.02, (1 - k) * tri_height + 0.01; text = label, align = (:right, :bottom), color = INK_SOFT, fontsize = 18)
    text!(ax, 1 - k * 0.5 + 0.02, k * tri_height + 0.01; text = label, align = (:left, :bottom), color = INK_SOFT, fontsize = 18)
    text!(ax, k, -0.02; text = label, align = (:center, :top), color = INK_SOFT, fontsize = 18)
end

# Triangle outline
lines!(ax, [0, 1, 0.5, 0], [0, 0, tri_height, 0]; color = INK_SOFT, linewidth = 3)

# Vertex labels
text!(ax, 0, -0.03; text = SAND, align = (:center, :top), color = INK, fontsize = 26)
text!(ax, 1, -0.03; text = SILT, align = (:center, :top), color = INK, fontsize = 26)
text!(ax, 0.5, tri_height + 0.03; text = CLAY, align = (:center, :bottom), color = INK, fontsize = 26)

# Explicit limits: automatic limits ignore text boxes and would clip the vertex labels
xlims!(ax, -0.06, 1.06)
ylims!(ax, -0.1, tri_height + 0.1)

Colorbar(
    fig[2, 1], hm;
    vertical = false, flipaxis = false,
    label = "Relative density (low to high)", labelcolor = INK, labelsize = 22,
    ticklabelcolor = INK_SOFT, ticklabelsize = 18,
    tickcolor = INK_SOFT,
    width = Relative(0.7), height = 22,
)
rowsize!(fig.layout, 2, Auto(0.12))

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
