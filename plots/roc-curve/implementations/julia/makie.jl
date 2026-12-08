# anyplot.ai
# roc-curve: ROC Curve with AUC
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 85/100 | Updated: 2026-12-08

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens ------------------------------------------------------------
THEME    = get(ENV, "ANYPLOT_THEME", "light")
PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
# Imprint palette, canonical order; the first series is always brand green
IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const MODEL = "Model"                  # label: one curve per model
const FPR = "False Positive Rate"      # role: fpr
const TPR = "True Positive Rate"       # role: tpr
const AUC = "AUC"                      # role: auc

# Data: replace this block with your own table, for example df = CSV.read("roc.csv", DataFrame)
Random.seed!(42)
n_healthy = 300
n_disease = 300
# (model name, score spread, shift of the diseased group): two diagnostic biomarkers
biomarkers = [("Biomarker A", 1.0, 2.2), ("Biomarker B", 1.2, 1.2)]
model_col, fpr_col, tpr_col, auc_col = String[], Float64[], Float64[], Float64[]
for (name, spread, shift) in biomarkers
    scores_healthy = randn(n_healthy) .* spread
    scores_disease = randn(n_disease) .* spread .+ shift
    # Sweep the threshold from high to low, accumulating hits and misses
    labels = vcat(ones(Int, n_disease), zeros(Int, n_healthy))
    sorted_labels = labels[sortperm(vcat(scores_disease, scores_healthy); rev = true)]
    fpr = vcat(0.0, cumsum(1 .- sorted_labels) ./ n_healthy)
    tpr = vcat(0.0, cumsum(sorted_labels) ./ n_disease)
    auc = sum(diff(fpr) .* (tpr[2:end] .+ tpr[1:(end - 1)]) ./ 2)
    append!(model_col, fill(name, length(fpr)))
    append!(fpr_col, fpr)
    append!(tpr_col, tpr)
    append!(auc_col, fill(auc, length(fpr)))
end
df = DataFrame(MODEL => model_col, FPR => fpr_col, TPR => tpr_col, AUC => auc_col)

# Plot: reads only df and the constants above
rows = dropmissing(df, [MODEL, FPR, TPR])
models = unique(rows[!, MODEL])
color_of(i) = IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))]
fig = Figure(
    size = (1200, 1200),
    fontsize = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title = "roc-curve · julia · makie · anyplot.ai",
    titlesize = 20,
    titlecolor = INK,
    xlabel = FPR,
    ylabel = TPR,
    xlabelsize = 14,
    ylabelsize = 14,
    xlabelcolor = INK,
    ylabelcolor = INK,
    xticklabelsize = 12,
    yticklabelsize = 12,
    xticklabelcolor = INK_SOFT,
    yticklabelcolor = INK_SOFT,
    xtickcolor = INK_SOFT,
    ytickcolor = INK_SOFT,
    backgroundcolor = PAGE_BG,
    aspect = 1,
    limits = (0, 1, 0, 1),
    xticks = 0:0.25:1,
    yticks = 0:0.25:1,
    topspinevisible = false,
    rightspinevisible = false,
    leftspinecolor = INK_SOFT,
    bottomspinecolor = INK_SOFT,
    xgridcolor = RGBAf(INK.r, INK.g, INK.b, 0.15),
    ygridcolor = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xminorgridvisible = false,
    yminorgridvisible = false,
)

curves = [rows[rows[!, MODEL] .== m, :] for m in models]

# Shade the area between the first model's curve and the diagonal to
# visualize its AUC advantage over random guessing
band!(ax, curves[1][!, FPR], curves[1][!, FPR], curves[1][!, TPR]; color = (color_of(1), 0.09))

lines!(
    ax, [0.0, 1.0], [0.0, 1.0];
    color = INK_SOFT, linestyle = :dash, linewidth = 2.0,
    label = "Random classifier (AUC = 0.50)",
)
for (i, curve) in enumerate(curves)
    lines!(
        ax, curve[!, FPR], curve[!, TPR];
        color = color_of(i), linewidth = 3.5,
        label = "$(models[i]) (AUC = $(round(curve[1, AUC]; digits = 2)))",
    )
    # Mark each curve's optimal operating point (Youden's J statistic: max(TPR - FPR))
    j = curve[!, TPR] .- curve[!, FPR]
    best = argmax(j)
    scatter!(
        ax, [curve[best, FPR]], [curve[best, TPR]];
        color = color_of(i), markersize = 18, strokewidth = 2.0, strokecolor = PAGE_BG,
    )
    text!(
        ax, curve[best, FPR], curve[best, TPR];
        text = "Optimal J = $(round(j[best]; digits = 2))",
        color = INK, fontsize = 13, font = :bold, align = (:left, :top), offset = (14, -8),
    )
end

axislegend(ax; position = :rb, labelsize = 12, labelcolor = INK_SOFT, framevisible = false)

# --- Save --------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
