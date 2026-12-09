# anyplot.ai
# biplot-pca: PCA Biplot with Scores and Loading Vectors
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using RDatasets
using Statistics
using LinearAlgebra

# --- Theme tokens ------------------------------------------------------------
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const FEATURES = ["Sepal Length", "Sepal Width", "Petal Length", "Petal Width"]  # role: feature_
const SPECIES = "Species"  # role: labels

# Data
iris = RDatasets.dataset("datasets", "iris")
df = DataFrame(FEATURES .=> [iris.SepalLength, iris.SepalWidth, iris.PetalLength, iris.PetalWidth])
df[!, SPECIES] = String.(iris.Species)

# Plot
rows = dropmissing(df, [FEATURES; SPECIES])
features = Matrix{Float64}(rows[!, FEATURES])
species = rows[!, SPECIES]
groups = unique(species)

# Standardize so PCA decomposes the correlation matrix, not the covariance matrix
standardized = (features .- mean(features; dims = 1)) ./ std(features; dims = 1)
eigen_result = eigen(Symmetric(cor(standardized)))
order = sortperm(eigen_result.values; rev = true)
eigenvalues = eigen_result.values[order]
eigenvectors = eigen_result.vectors[:, order]

variance_explained = eigenvalues ./ sum(eigenvalues) .* 100
scores = standardized * eigenvectors[:, 1:2]
loadings = eigenvectors[:, 1:2] .* sqrt.(eigenvalues[1:2])'

# One common factor scales every loading arrow and the unit circle alongside the scores
score_radius = maximum(hypot.(scores[:, 1], scores[:, 2]))
loading_radius = maximum(hypot.(loadings[:, 1], loadings[:, 2]))
arrow_scale = 0.85 * score_radius / loading_radius
arrow_xy = loadings .* arrow_scale

fig = Figure(
    size            = (1200, 1200),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
    figure_padding  = (16, 16, 16, 16),
)

pc1_label = "PC1 ($(round(variance_explained[1]; digits = 1))%)"
pc2_label = "PC2 ($(round(variance_explained[2]; digits = 1))%)"

ax = Axis(
    fig[1, 1];
    title              = "biplot-pca · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = pc1_label,
    ylabel             = pc2_label,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xlabelsize         = 14,
    ylabelsize         = 14,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xticklabelsize     = 12,
    yticklabelsize     = 12,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xautolimitmargin   = (0.12, 0.03),
    yautolimitmargin   = (0.03, 0.03),
    aspect             = DataAspect(),
)

# Unit circle reference for the correlation-scaled loadings
circle_theta = range(0, 2π; length = 200)
lines!(ax, cos.(circle_theta) .* arrow_scale, sin.(circle_theta) .* arrow_scale;
    color = INK_SOFT, linestyle = :dash, linewidth = 1.5)

hlines!(ax, [0]; color = RGBAf(INK.r, INK.g, INK.b, 0.3), linewidth = 1)
vlines!(ax, [0]; color = RGBAf(INK.r, INK.g, INK.b, 0.3), linewidth = 1)

for (i, group) in enumerate(groups)
    mask = species .== group
    scatter!(ax, scores[mask, 1], scores[mask, 2];
        color = IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))], markersize = 12, strokewidth = 0, label = group)
end

# Heavier shafts for the dominant loadings make the strongest drivers read first
loading_magnitude = hypot.(arrow_xy[:, 1], arrow_xy[:, 2])
shaft_width = 1.8 .+ 1.8 .* (loading_magnitude ./ maximum(loading_magnitude))

for i in eachindex(FEATURES)
    arrows2d!(ax, [0.0], [0.0], [arrow_xy[i, 1]], [arrow_xy[i, 2]];
        color = INK, shaftwidth = shaft_width[i], tipwidth = 14, tiplength = 16)
end

# Each label sits beyond its arrowhead, on the side its arrow points to
for (i, name) in enumerate(FEATURES)
    right = arrow_xy[i, 1] >= 0
    up = arrow_xy[i, 2] >= 0
    # Of two close tips, the lower one takes its label below the arrowhead
    close_above = [
        j != i && hypot(arrow_xy[i, 1] - arrow_xy[j, 1], arrow_xy[i, 2] - arrow_xy[j, 2]) < 0.25 * score_radius &&
        arrow_xy[j, 2] > arrow_xy[i, 2] for j in eachindex(FEATURES)
    ]
    close_below = [
        j != i && hypot(arrow_xy[i, 1] - arrow_xy[j, 1], arrow_xy[i, 2] - arrow_xy[j, 2]) < 0.25 * score_radius &&
        arrow_xy[j, 2] < arrow_xy[i, 2] for j in eachindex(FEATURES)
    ]
    any(close_above) && (up = false)
    any(close_below) && (up = true)
    # The upper of two close tips lifts its label higher, clear of the score points at the cloud's edge
    lift = any(close_below) ? 24 : 8
    text!(ax, arrow_xy[i, 1], arrow_xy[i, 2]; text = name,
        color = INK, fontsize = 15,
        align = (right ? :left : :right, up ? :bottom : :top),
        offset = ((right ? 1 : -1) * 10, (up ? lift : -8)))
end

# Legend below the axis, so the square axis can use the full canvas width
Legend(fig[2, 1], ax, SPECIES;
    orientation = :horizontal, framevisible = false, labelcolor = INK, titlecolor = INK,
    tellwidth = false, tellheight = true)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
