# anyplot.ai
# scatter-embedding: t-SNE and UMAP Embedding Visualization
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 88/100 | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics

Random.seed!(42)

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

const IMPRINT_PALETTE = [
    colorant"#009E73",  # 1 — brand green (first series)
    colorant"#C475FD",  # 2 — lavender
    colorant"#4467A3",  # 3 — blue
    colorant"#BD8233",  # 4 — ochre
    colorant"#AE3030",  # 5 — matte red
    colorant"#2ABCCD",  # 6 — cyan
    colorant"#954477",  # 7 — rose
    colorant"#99B314",  # 8 — lime
]

# Columns: set these to your table's column names
const X_COL = "UMAP 1"          # role: x
const Y_COL = "UMAP 2"          # role: y
const LABEL_COL = "Cell type"   # role: label

# Data: replace this block with your own table, for example df = CSV.read("embedding.csv", DataFrame)
# Synthetic UMAP projection of a single-cell RNA-seq immune atlas,
# 8 organic (anisotropic, unequal-density) clusters mimicking real embeddings
Random.seed!(42)
cell_types = ["T cells", "B cells", "NK cells", "Monocytes",
              "Dendritic cells", "Erythrocytes", "Platelets", "Neutrophils"]
centers = [(-6.5, 3.8), (-1.8, 5.6), (3.2, 6.0), (6.6, 1.8),
           (4.8, -3.4), (0.2, -5.6), (-4.2, -4.4), (-7.2, -0.6)]
spreads  = [1.3, 1.1, 0.9, 1.4, 1.0, 1.2, 0.75, 1.5]
rotation = [0.3, -0.4, 0.6, -0.2, 0.5, -0.6, 0.2, -0.3]
sizes    = [165, 140, 90, 130, 100, 110, 70, 120]  # 500-5000 pt range, high density

xs = Float64[]
ys = Float64[]
labels = String[]
for i in eachindex(cell_types)
    cx, cy = centers[i]
    s = spreads[i]
    θ = rotation[i]
    dx = s .* randn(sizes[i])
    dy = 0.6s .* randn(sizes[i])
    append!(xs, cx .+ dx .* cos(θ) .- dy .* sin(θ))
    append!(ys, cy .+ dx .* sin(θ) .+ dy .* cos(θ))
    append!(labels, fill(cell_types[i], sizes[i]))
end
df = DataFrame(X_COL => xs, Y_COL => ys, LABEL_COL => labels)

# Plot: reads only df and the constants above
rows = dropmissing(df, [X_COL, Y_COL, LABEL_COL])
groups = unique(rows[!, LABEL_COL])
group_idx = [findfirst(==(g), groups) for g in rows[!, LABEL_COL]]
counts = [count(==(i), group_idx) for i in eachindex(groups)]
largest = argmax(counts)

# --- Figure ------------------------------------------------------------------
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "Immune Cell Atlas · scatter-embedding · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    subtitle           = "UMAP (n_neighbors = 15, min_dist = 0.1)",
    subtitlesize       = 14,
    subtitlecolor      = INK_SOFT,
    xlabel             = X_COL,
    ylabel             = Y_COL,
    xlabelsize         = 14,
    ylabelsize         = 14,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticklabelsvisible = false,
    yticklabelsvisible = false,
    xticksvisible      = false,
    yticksvisible      = false,
    backgroundcolor    = PAGE_BG,
    xgridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15f0),
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15f0),
    xminorgridvisible  = false,
    yminorgridvisible  = false,
)

# Embedding coordinates carry no meaningful axis position, so drop the frame
# entirely (style guide's "minimal scatter" spine alternative) rather than
# keeping the default L-shape around hidden ticks.
hidespines!(ax)

# --- Points, one scatter! call per cluster for a clean discrete legend -------
# The largest population gets a modest bump in marker size/opacity so it takes
# visual priority over the other clusters.
for i in eachindex(groups)
    mask = group_idx .== i
    emphasized = i == largest
    scatter!(ax, rows[mask, X_COL], rows[mask, Y_COL];
        color       = (IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))], emphasized ? 0.8 : 0.65),
        markersize  = emphasized ? 11 : 9,
        strokewidth = 0,
        label       = groups[i],
    )
end

# --- Centroid labels — direct per-cluster labeling. 8 series exceeds safe
# --- color-only discrimination, so labels add a redundant, non-color cue. ---
for i in eachindex(groups)
    cx, cy = mean(rows[group_idx .== i, X_COL]), mean(rows[group_idx .== i, Y_COL])
    text!(ax, cx, cy;
        text     = groups[i],
        color    = INK,
        fontsize = i == largest ? 17 : 15,
        font     = :bold,
        align    = (:center, :center),
    )
end

# --- Legend ------------------------------------------------------------------
Legend(
    fig[1, 2],
    ax,
    framecolor      = INK_SOFT,
    backgroundcolor = ELEVATED_BG,
    labelcolor      = INK,
    labelsize       = 13,
    patchsize       = (16, 16),
    margin          = (8, 8, 8, 8),
)

# --- Footnote — layout-level polish + the storytelling cue behind the -------
# --- T-cell emphasis above (Makie's grid layout takes a footnote row as ----
# --- naturally as a plot column). --------------------------------------------
Label(
    fig[2, 1:2],
    "$(groups[largest]) form the largest population in this atlas — $(counts[largest]) of $(sum(counts)) profiled cells (~$(round(Int, 100 * counts[largest] / sum(counts)))%).",
    fontsize  = 12,
    color     = INK_SOFT,
    halign    = :left,
    padding   = (4, 0, 0, 0),
)

# --- Save --------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
