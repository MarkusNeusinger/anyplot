# anyplot.ai
# contour-decision-boundary: Decision Boundary Classifier Visualization
# Library: makie 0.24.16 | Julia 1.13.6
# Quality: pending | Updated: 2027-01-02

using CairoMakie
using Colors
using Random
using RDatasets
using DataFrames

# --- Theme tokens ------------------------------------------------------------
THEME    = get(ENV, "ANYPLOT_THEME", "light")
PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const PETAL_LENGTH = "Petal Length (cm)"  # role: X1
const PETAL_WIDTH = "Petal Width (cm)"    # role: X2
const SPECIES = "Species"                 # role: y

# Data: replace this block with your own table, for example df = CSV.read("iris.csv", DataFrame)
Random.seed!(42)
iris = RDatasets.dataset("datasets", "iris")
df = DataFrame(
    PETAL_LENGTH => iris.PetalLength,
    PETAL_WIDTH => iris.PetalWidth,
    SPECIES => String.(iris.Species),
)

# Plot: reads only df and the constants above
# --- Classifier: k-nearest-neighbours vote over a dense 700 x 700 mesh grid ------------
rows = dropmissing(df, [PETAL_LENGTH, PETAL_WIDTH, SPECIES])
petal_length = rows[!, PETAL_LENGTH]
petal_width = rows[!, PETAL_WIDTH]
class_names = unique(rows[!, SPECIES])
species_idx = [findfirst(==(s), class_names) for s in rows[!, SPECIES]]
n_classes = length(class_names)
k = 9
pad_x = 0.06 * (maximum(petal_length) - minimum(petal_length))
pad_y = 0.06 * (maximum(petal_width) - minimum(petal_width))
xs = range(minimum(petal_length) - pad_x, maximum(petal_length) + pad_x; length = 700)
ys = range(minimum(petal_width) - pad_y, maximum(petal_width) + pad_y; length = 700)

share = zeros(Float32, length(xs), length(ys), n_classes)
for (i, gx) in enumerate(xs), (j, gy) in enumerate(ys)
    dist_sq = (petal_length .- gx) .^ 2 .+ (petal_width .- gy) .^ 2
    nearest = partialsortperm(dist_sq, 1:min(k, length(dist_sq)))
    for c in 1:n_classes
        share[i, j, c] = count(==(c), species_idx[nearest]) / length(nearest)
    end
end

# Vote shares are smoothed over a few mesh cells (separable box filter), so the
# class margin is a continuous field whose zero contour has no grid stair-steps.
half = 4
smooth = similar(share)
tmp = similar(share[:, :, 1])
for c in 1:n_classes
    for i in axes(tmp, 1), j in axes(tmp, 2)
        rng = max(1, i - half):min(size(tmp, 1), i + half)
        tmp[i, j] = sum(view(share, rng, j, c)) / length(rng)
    end
    for i in axes(tmp, 1), j in axes(tmp, 2)
        rng = max(1, j - half):min(size(tmp, 2), j + half)
        smooth[i, j, c] = sum(view(tmp, i, rng)) / length(rng)
    end
end
# Margin of each class over its strongest rival: positive exactly where it wins.
margin = similar(smooth)
for i in axes(smooth, 1), j in axes(smooth, 2), c in 1:n_classes
    rival = 0.0f0
    for o in 1:n_classes
        o != c && (rival = max(rival, smooth[i, j, o]))
    end
    margin[i, j, c] = smooth[i, j, c] - rival
end

# Leave-one-out re-classification of the training points themselves, to flag
# which ones the classifier gets wrong (used for the marker-shape encoding).
correctly_classified = falses(length(species_idx))
for p in eachindex(species_idx)
    dist_sq = (petal_length .- petal_length[p]) .^ 2 .+ (petal_width .- petal_width[p]) .^ 2
    dist_sq[p] = Inf
    nearest = partialsortperm(dist_sq, 1:k)
    votes = [count(==(c), species_idx[nearest]) for c in 1:n_classes]
    correctly_classified[p] = argmax(votes) == species_idx[p]
end

# --- Plot ---------------------------------------------------------------------
fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)

ax = Axis(
    fig[1, 1];
    title = "contour-decision-boundary · julia · makie · anyplot.ai",
    titlesize = 20,
    titlecolor = INK,
    xlabel = PETAL_LENGTH,
    ylabel = PETAL_WIDTH,
    xlabelsize = 14,
    ylabelsize = 14,
    xlabelcolor = INK,
    ylabelcolor = INK,
    xticklabelsize = 14,
    yticklabelsize = 14,
    xticklabelcolor = INK_SOFT,
    yticklabelcolor = INK_SOFT,
    xtickcolor = INK_SOFT,
    ytickcolor = INK_SOFT,
    backgroundcolor = PAGE_BG,
    topspinevisible = false,
    rightspinevisible = false,
    leftspinecolor = INK_SOFT,
    bottomspinecolor = INK_SOFT,
    xgridvisible = false,
    ygridvisible = false,
)

# One filled region per class where its margin is positive, plus a thin boundary
# line at margin zero; both follow the smooth margin field.
class_colors = IMPRINT_PALETTE[mod1.(1:n_classes, length(IMPRINT_PALETTE))]
for c in 1:n_classes
    contourf!(
        ax, xs, ys, margin[:, :, c];
        levels = [0.0, 2.0],
        colormap = [RGBAf(class_colors[c].r, class_colors[c].g, class_colors[c].b, 0.35)],
    )
    contour!(
        ax, xs, ys, margin[:, :, c];
        levels = [0.0],
        color = (INK_SOFT, 0.5),
        linewidth = 1.2,
    )
end

# Circles first, at their measured values; a slightly translucent fill lets equal
# measurements stack into a stronger mark. Crosses go on top of every circle.
for c in 1:n_classes
    hit = (species_idx .== c) .& correctly_classified
    scatter!(
        ax, petal_length[hit], petal_width[hit];
        color = (class_colors[c], 0.8), markersize = 16, marker = :circle,
        strokewidth = 1.5, strokecolor = PAGE_BG, label = class_names[c],
    )
end
for c in 1:n_classes
    miss = (species_idx .== c) .& .!correctly_classified
    scatter!(
        ax, petal_length[miss], petal_width[miss];
        color = class_colors[c], markersize = 20, marker = :xcross,
        strokewidth = 2, strokecolor = INK,
    )
end

xlims!(ax, first(xs), last(xs))
ylims!(ax, first(ys), last(ys))

legend_elems = [
    MarkerElement(
        color = (class_colors[c], 0.8), marker = :circle, markersize = 16,
        strokewidth = 1.5, strokecolor = PAGE_BG,
    ) for c in 1:n_classes
]
legend_labels = copy(class_names)
push!(legend_elems, MarkerElement(color = INK_SOFT, marker = :xcross, markersize = 18, strokewidth = 2, strokecolor = INK_SOFT))
push!(legend_labels, "Misclassified (leave-one-out)")

Legend(
    fig[1, 2], legend_elems, legend_labels;
    framevisible = false, labelcolor = INK, labelsize = 12,
    backgroundcolor = PAGE_BG,
)

# --- Save ----------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
