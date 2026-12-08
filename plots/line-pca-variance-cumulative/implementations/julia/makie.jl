# anyplot.ai
# line-pca-variance-cumulative: Cumulative Explained Variance for PCA Component Selection
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-11-27

using CairoMakie
using Colors
using Random
using Statistics
using LinearAlgebra
using DataFrames

# Theme tokens — Imprint palette data colors are theme-independent; chrome flips
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED   = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"

const IMPRINT_PALETTE = [
    colorant"#009E73",  # 1 — brand green (always first series)
    colorant"#C475FD",  # 2 — lavender
    colorant"#4467A3",  # 3 — blue
    colorant"#BD8233",  # 4 — ochre
    colorant"#AE3030",  # 5 — matte red
    colorant"#2ABCCD",  # 6 — cyan
    colorant"#954477",  # 7 — rose
    colorant"#99B314",  # 8 — lime
]
const ANYPLOT_AMBER = colorant"#DDCC77"

# Constants
const THRESHOLDS = [90.0, 95.0]  # variance shares (%) that guide how many components to keep

# Columns: set these to your table's column names
const COMPONENT = "Number of Components"      # role: n_components
const VARIANCE  = "Explained variance ratio"  # role: explained_variance_ratio

# Data: replace this block with your own table, for example df = CSV.read("pca.csv", DataFrame)
# Synthetic metabolomics dataset: 18 spectral features, 5 true latent factors
Random.seed!(42)
n_samples  = 200
n_features = 18

latent   = randn(n_samples, 5)
loadings = randn(5, n_features)
X = latent * loadings .+ 0.4 .* randn(n_samples, n_features)

# PCA via eigendecomposition of the sample covariance matrix
X_c = X .- mean(X, dims=1)
C   = (X_c' * X_c) ./ (n_samples - 1)
eigenvalues = reverse(max.(eigen(Symmetric(C)).values, 0.0))

df = DataFrame(
    COMPONENT => collect(1:length(eigenvalues)),
    VARIANCE  => eigenvalues ./ sum(eigenvalues),
)

# Plot: reads only df and the constants above
components     = df[!, COMPONENT]
n_comp         = length(components)
individual_pct = coalesce.(df[!, VARIANCE], NaN) .* 100  # a missing value draws as a gap
cumulative_pct = cumsum(individual_pct)
cumulative_end = maximum(filter(!isnan, cumulative_pct))
y_top          = 1.08 * cumulative_end

# Elbow: component furthest from the diagonal connecting first and last point
x_n = (components .- components[1]) ./ (components[end] - components[1])
y_n = (cumulative_pct .- cumulative_pct[1]) ./ (cumulative_end - cumulative_pct[1])
elbow_idx = argmax(replace(abs.(y_n .- x_n), NaN => -Inf))

threshold_idx = [something(findfirst(>=(t), cumulative_pct), n_comp) for t in THRESHOLDS]

title_str = "line-pca-variance-cumulative · julia · makie · anyplot.ai"

# Figure — landscape 3200×1800 (resolution=(1600,900) × px_per_unit=2)
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ink_grid = RGBAf(INK.r, INK.g, INK.b, 0.12)

# Top panel — cumulative explained variance
ax1 = Axis(
    fig[1, 1];
    title              = title_str,
    titlesize          = 20,
    titlecolor         = INK,
    ylabel             = "Cumulative Variance (%)",
    ylabelsize         = 14,
    ylabelcolor        = INK,
    xticklabelsvisible = false,
    xticksvisible      = false,
    yticklabelsize     = 12,
    yticklabelcolor    = INK_SOFT,
    ytickcolor         = INK_SOFT,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridvisible       = false,
    ygridcolor         = ink_grid,
    yminorgridvisible  = false,
    xminorgridvisible  = false,
    yticks             = 0:20:100,
    limits             = (components[1] - 0.5, components[end] + 0.5, 0.0, y_top),
)

lines!(ax1, components, cumulative_pct;
    color = IMPRINT_PALETTE[1], linewidth = 2.5)
scatter!(ax1, components, cumulative_pct;
    color = IMPRINT_PALETTE[1], markersize = 9, strokewidth = 0)

hlines!(ax1, THRESHOLDS;
    color = ANYPLOT_AMBER, linewidth = 1.5, linestyle = :dash)
vlines!(ax1, Float64.(components[threshold_idx]);
    color = ANYPLOT_AMBER, linewidth = 1.0, linestyle = :dot)

hspan!(ax1, minimum(THRESHOLDS), maximum(THRESHOLDS); color = RGBAf(ANYPLOT_AMBER.r, ANYPLOT_AMBER.g, ANYPLOT_AMBER.b, 0.10))

for t in THRESHOLDS
    text!(ax1, Float64(components[end]) - 0.3, t + 1.5;
        text = "$(round(Int, t))%", color = INK_SOFT, fontsize = 15, align = (:right, :bottom))
end

scatter!(ax1, [Float64(components[elbow_idx])], [cumulative_pct[elbow_idx]];
    color = IMPRINT_PALETTE[3], markersize = 14, strokewidth = 0)
text!(ax1, Float64(components[elbow_idx]) + 0.3, cumulative_pct[elbow_idx] - 3.0;
    text = "PC$(components[elbow_idx]) (elbow)", color = INK, fontsize = 15,
    align = (:left, :top))

# Bottom panel — individual explained variance bars
ax2 = Axis(
    fig[2, 1];
    xlabel             = COMPONENT,
    ylabel             = "Individual (%)",
    xlabelsize         = 14,
    ylabelsize         = 14,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    xticklabelsize     = 12,
    yticklabelsize     = 12,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridvisible       = false,
    ygridcolor         = ink_grid,
    yminorgridvisible  = false,
    xminorgridvisible  = false,
    xticks             = components[1]:3:components[end],
    limits             = (components[1] - 0.5, components[end] + 0.5, 0.0, nothing),
)

barplot!(ax2, components, individual_pct;
    color = IMPRINT_PALETTE[1], strokewidth = 0)

vlines!(ax2, [Float64(components[elbow_idx])];
    color = IMPRINT_PALETTE[3], linewidth = 1.5, linestyle = :dash)

linkxaxes!(ax1, ax2)
rowsize!(fig.layout, 1, Relative(0.70))
rowsize!(fig.layout, 2, Relative(0.30))
rowgap!(fig.layout, 1, 6)

save("plot-$(THEME).png", fig; px_per_unit = 2)
