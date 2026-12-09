# anyplot.ai
# biplot-pca: PCA Biplot with Scores and Loading Vectors
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-01

using CairoMakie
using Colors
using DataFrames
using RDatasets
using Statistics
using LinearAlgebra

# --- Theme tokens ------------------------------------------------------------
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const FEATURES = ["Sepal Length", "Sepal Width", "Petal Length", "Petal Width"]  # role: feature_
const SPECIES = "Species"                                                          # role: labels

# Data: replace this block with your own table, for example df = CSV.read("measurements.csv", DataFrame)
iris = RDatasets.dataset("datasets", "iris")
df = DataFrame(
    FEATURES[1] => iris.SepalLength,
    FEATURES[2] => iris.SepalWidth,
    FEATURES[3] => iris.PetalLength,
    FEATURES[4] => iris.PetalWidth,
    SPECIES => String.(iris.Species),
)

# Plot: reads only df and the constants above
rows = dropmissing(df, [FEATURES; SPECIES])
features = Matrix{Float64}(rows[!, FEATURES])
species = rows[!, SPECIES]
groups = unique(species)

# Standardize so PCA decomposes the correlation matrix, not the covariance matrix
standardized = (features .- mean(features; dims = 1)) ./ std(features; dims = 1)

# Eigen-decompose the correlation matrix, sorted by descending eigenvalue
eigen_result = eigen(Symmetric(cor(standardized)))
order = sortperm(eigen_result.values; rev = true)
eigenvalues = eigen_result.values[order]
eigenvectors = eigen_result.vectors[:, order]

variance_explained = eigenvalues ./ sum(eigenvalues) .* 100
scores = standardized * eigenvectors[:, 1:2]
loadings = eigenvectors[:, 1:2] .* sqrt.(eigenvalues[1:2])'

# Scale correlation loadings so the arrows sit alongside the score cloud
score_radius = maximum(sqrt.(scores[:, 1] .^ 2 .+ scores[:, 2] .^ 2))
loading_radius = maximum(sqrt.(loadings[:, 1] .^ 2 .+ loadings[:, 2] .^ 2))
arrow_scale = 0.85 * score_radius / loading_radius
arrow_xy = loadings .* arrow_scale

fig = Figure(
    size            = (1200, 1200),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
    figure_padding  = (10, 10, 10, 10),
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
    xautolimitmargin   = (0.03, 0.03),
    yautolimitmargin   = (0.03, 0.03),
    aspect             = DataAspect(),
)

# Unit circle reference for the correlation-scaled loadings
circle_theta = range(0, 2π; length = 200)
lines!(ax, cos.(circle_theta) .* arrow_scale, sin.(circle_theta) .* arrow_scale;
    color = INK_SOFT, linestyle = :dash, linewidth = 1.5)

hlines!(ax, [0]; color = RGBAf(INK.r, INK.g, INK.b, 0.3), linewidth = 1)
vlines!(ax, [0]; color = RGBAf(INK.r, INK.g, INK.b, 0.3), linewidth = 1)

# Per-group 1.5σ ellipses, drawn under the points
ellipse_theta = range(0, 2π; length = 100)
for (i, group) in enumerate(groups)
    group_scores = scores[species .== group, :]
    center = vec(mean(group_scores; dims = 1))
    group_evals, group_evecs = eigen(Symmetric(cov(group_scores)))
    radii = 1.5 .* sqrt.(max.(group_evals, 0))
    circle_pts = radii .* permutedims(hcat(cos.(ellipse_theta), sin.(ellipse_theta)))
    ellipse_pts = group_evecs * circle_pts
    c = IMPRINT_PALETTE[i]
    poly!(ax, Point2f.(ellipse_pts[1, :] .+ center[1], ellipse_pts[2, :] .+ center[2]);
        color = RGBAf(c.r, c.g, c.b, 0.12), strokecolor = RGBAf(c.r, c.g, c.b, 0.55), strokewidth = 1.5)
end

for (i, group) in enumerate(groups)
    mask = species .== group
    scatter!(ax, scores[mask, 1], scores[mask, 2];
        color = IMPRINT_PALETTE[i], markersize = 12, strokewidth = 0, label = group)
end

# Heavier shaft for the dominant loadings
loading_magnitude = sqrt.(arrow_xy[:, 1] .^ 2 .+ arrow_xy[:, 2] .^ 2)
arrow_width = 2.0 .+ 2.0 .* (loading_magnitude ./ maximum(loading_magnitude))

for i in eachindex(FEATURES)
    arrows2d!(ax, [0.0], [0.0], [arrow_xy[i, 1]], [arrow_xy[i, 2]];
        color = INK, shaftwidth = arrow_width[i], tipwidth = 14, tiplength = 16)
end

# Nudge labels apart vertically when their arrow tips sit too close to read
label_offset = zeros(length(FEATURES), 2)
for i in 1:length(FEATURES), j in (i + 1):length(FEATURES)
    tip_distance = hypot(arrow_xy[i, 1] - arrow_xy[j, 1], arrow_xy[i, 2] - arrow_xy[j, 2])
    if tip_distance < 0.4
        label_offset[i, 2] += 0.35
        label_offset[j, 2] -= 0.35
    end
end

# Anchor each label on the horizontal side with more clearance from the score cloud
text_halfwidth = [0.025 * length(name) for name in FEATURES]
h_align = Vector{Symbol}(undef, length(FEATURES))
for i in 1:length(FEATURES)
    tip = arrow_xy[i, :] .+ label_offset[i, :]
    right_center = tip .+ [text_halfwidth[i], 0]
    left_center = tip .- [text_halfwidth[i], 0]
    dist_right = minimum(hypot.(scores[:, 1] .- right_center[1], scores[:, 2] .- right_center[2]))
    dist_left = minimum(hypot.(scores[:, 1] .- left_center[1], scores[:, 2] .- left_center[2]))
    h_align[i] = dist_right >= dist_left ? :left : :right
end

for (i, name) in enumerate(FEATURES)
    text!(ax, arrow_xy[i, 1] + label_offset[i, 1], arrow_xy[i, 2] + label_offset[i, 2]; text = name,
        color = INK, fontsize = 13, align = (h_align[i], :bottom))
end

Legend(fig[1, 2], ax, SPECIES;
    framevisible = false, labelcolor = INK, titlecolor = INK, backgroundcolor = PAGE_BG,
    tellheight = false, valign = :center)
colsize!(fig.layout, 2, Relative(0.15))
colgap!(fig.layout, 1, 8)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
