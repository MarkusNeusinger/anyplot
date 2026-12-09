# anyplot.ai
# precision-recall: Precision-Recall Curve
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens -----------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
const F1_LEVELS = (0.2, 0.4, 0.6, 0.8)  # iso-F1 reference contours

# Columns: set these to your table's column names
const Y_TRUE   = "Fraudulent transaction"       # role: y_true
const Y_SCORES = ["Predicted fraud risk"]       # role: y_scores

# Data: replace this block with your own table, for example df = CSV.read("scores.csv", DataFrame)
Random.seed!(42)
# Fraud-detection scenario: rare positive class scored by a classifier's probability.
n_transactions = 2000
is_fraud = Int.(rand(n_transactions) .< 0.06)
# Fraud cases carry a stronger latent signal, on top of noise that overlaps legitimate cases.
latent_signal = 2.6 .* is_fraud .+ 1.2 .* randn(n_transactions)
df = DataFrame(
    Y_TRUE => is_fraud,
    Y_SCORES[1] => 1 ./ (1 .+ exp.(-latent_signal)),
)

# Plot: reads only df and the constants above
# Precision / recall at every threshold (descending score order)
labels = df[!, Y_TRUE]
order = sortperm(df[!, Y_SCORES[1]]; rev = true)
sorted_labels = labels[order]

n_positives = sum(labels)
true_positives = cumsum(sorted_labels)
precision = true_positives ./ (1:length(labels))
recall = true_positives ./ n_positives

# Prepend the (recall=0, precision=1) anchor point (standard PR-curve convention)
recall_curve = vcat(0.0, recall)
precision_curve = vcat(1.0, precision)

average_precision = sum(
    (recall_curve[i] - recall_curve[i - 1]) * precision_curve[i]
    for i in 2:length(recall_curve)
)
baseline = n_positives / length(labels)

# Operating point that maximizes F1 = 2PR/(P+R), highlighted as the focal point.
f1_scores = [p + r > 0 ? 2 * p * r / (p + r) : 0.0 for (p, r) in zip(precision, recall)]
best_idx = argmax(f1_scores)
best_f1 = f1_scores[best_idx]
best_recall = recall[best_idx]
best_precision = precision[best_idx]

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "precision-recall · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = "Recall",
    ylabel             = "Precision",
    xlabelsize         = 14,
    ylabelsize         = 14,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticklabelsize     = 12,
    yticklabelsize     = 12,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xminorgridvisible  = false,
    yminorgridvisible  = false,
    xticks             = 0:0.2:1,
    yticks             = 0:0.2:1,
)
xlims!(ax, -0.02, 1.02)
ylims!(ax, 0.0, 1.05)

# Iso-F1 reference contours (spec Notes), drawn first as faint context,
# each labeled with its F1 value near the right end.
for (i, f1) in enumerate(F1_LEVELS)
    r_min = f1 / (2 - f1)
    r_grid = collect(range(r_min, 1.0; length = 100))
    p_grid = f1 .* r_grid ./ (2 .* r_grid .- f1)
    lines!(
        ax, r_grid, p_grid;
        color = (INK_SOFT, 0.35),
        linestyle = :dot,
        linewidth = 1.0,
        label = i == 1 ? "Iso-F1 contours" : nothing,
    )
    r_label = 0.8
    text!(
        ax, r_label, f1 * r_label / (2 * r_label - f1);
        text = "F1 = $(f1)",
        color = INK_SOFT,
        fontsize = 12,
        align = (:center, :bottom),
        offset = (0, 4),
    )
end

# Light fill under the curve reinforces the Average Precision area visually.
band!(
    ax, recall_curve, zeros(length(recall_curve)), precision_curve;
    color = (IMPRINT_PALETTE[1], 0.10),
)

stairs!(
    ax, recall_curve, precision_curve;
    step = :post,
    color = IMPRINT_PALETTE[1],
    linewidth = 3.0,
    label = "Precision-recall (AP = $(round(average_precision, digits = 2)))",
)
hlines!(
    ax, [baseline];
    color = INK_SOFT,
    linestyle = :dash,
    linewidth = 2.0,
    label = "Baseline (fraud rate = $(round(100 * baseline, digits = 1))%)",
)

# Best-F1 operating point: a halo marker anchors the most actionable threshold.
scatter!(
    ax, [best_recall], [best_precision];
    color = PAGE_BG,
    strokecolor = IMPRINT_PALETTE[1],
    strokewidth = 2.5,
    markersize = 16,
    marker = :circle,
    label = "Best F1 = $(round(best_f1, digits = 2))",
)

Legend(
    fig[1, 2], ax;
    backgroundcolor = PAGE_BG,
    labelcolor = INK,
    framevisible = false,
)

# --- Save -----------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
