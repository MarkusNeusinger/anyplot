# anyplot.ai
# elbow-curve: Elbow Curve for K-Means Clustering
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 86/100 | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const K = "Number of Clusters (k)"                         # role: k_values
const INERTIA = "Inertia (Within-Cluster Sum of Squares)"  # role: inertia

# Data: simulated K-means inertia for customer segmentation on behavioral features.
# Inertia falls sharply until the natural cluster count, then flattens.
Random.seed!(42)
decay = [1.0, 0.42, 0.24, 0.15, 0.115, 0.095, 0.081, 0.070, 0.062, 0.056]
df = DataFrame(
    K => collect(1:length(decay)),
    INERTIA => round.(5200.0 .* decay .+ randn(length(decay)) .* 25.0, digits = 1),
)

# Plot: reads only df and the constants above
ks = df[!, K]
inertia = coalesce.(df[!, INERTIA], NaN)  # a missing value draws as a gap

# Elbow: the point farthest from the straight chord joining the first and last points
known = findall(isfinite, inertia)
x_norm = (ks .- ks[first(known)]) ./ (ks[last(known)] - ks[first(known)])
y_norm = (inertia .- inertia[last(known)]) ./ (inertia[first(known)] - inertia[last(known)])
gap = abs.(x_norm .+ y_norm .- 1)
gap[.!isfinite.(gap)] .= -Inf
elbow_idx = argmax(gap)
elbow_k = ks[elbow_idx]
elbow_y = inertia[elbow_idx]

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "elbow-curve · julia · makie · anyplot.ai",
    titlesize         = 24,
    titlecolor        = INK,
    xlabel            = K,
    ylabel            = INERTIA,
    xlabelsize        = 20,
    ylabelsize        = 20,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    xticklabelsize    = 16,
    yticklabelsize    = 16,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    xgridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.15),
    ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xminorgridvisible = false,
    yminorgridvisible = false,
    xticks            = ks,
)

accent = IMPRINT_PALETTE[3]
vlines!(ax, [elbow_k]; color = RGBAf(accent.r, accent.g, accent.b, 0.9), linewidth = 2, linestyle = :dash)
lines!(ax, ks, inertia; color = IMPRINT_PALETTE[1], linewidth = 4)
scatter!(ax, ks, inertia; color = IMPRINT_PALETTE[1], markersize = 18, strokewidth = 2, strokecolor = PAGE_BG)

# Highlight the elbow point with a hollow marker in the same brand color
scatter!(
    ax, [elbow_k], [elbow_y];
    color = PAGE_BG, markersize = 26, strokewidth = 4, strokecolor = IMPRINT_PALETTE[1],
)

# Label the elbow where the curve has room to the right
text!(
    ax, Point2f(elbow_k, elbow_y);
    text     = "k = $(elbow_k) (elbow)",
    align    = (:left, :bottom),
    offset   = (16, 16),
    fontsize = 20,
    color    = INK,
    font     = :bold,
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
