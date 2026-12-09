# anyplot.ai
# confusion-matrix: Confusion Matrix Heatmap
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 87/100 | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames

# Theme tokens
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint sequential ramp for filled cells (style guide, "Continuous Data")
const IMPRINT_SEQ = THEME == "light" ?
    cgrad([colorant"#66E2B2", colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.369, 0.803, 1.0]) :
    cgrad([colorant"#404C02", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.487, 1.0])

# Columns: set these to your table's column names
const TRUE_LABEL = "True Label"          # role: true_labels
const PRED_LABEL = "Predicted Label"     # role: predicted_labels

# Data: one row per classified bird. Small songbirds (Sparrow, Finch, Robin)
# are confused with each other more often than the distinct raptors (Owl, Hawk).
# Replace with your own table, for example df = CSV.read("results.csv", DataFrame)
species = ["Sparrow", "Finch", "Robin", "Owl", "Hawk"]
sample_sizes = [180, 150, 165, 90, 95]
confusion_rates = [
    0.90 0.05 0.04 0.00 0.01
    0.06 0.87 0.06 0.00 0.01
    0.05 0.07 0.86 0.01 0.01
    0.00 0.01 0.01 0.93 0.05
    0.01 0.00 0.01 0.06 0.92
]
pair_counts = [round(Int, sample_sizes[i] * confusion_rates[i, j]) for i in eachindex(species), j in eachindex(species)]
df = DataFrame(
    TRUE_LABEL => reduce(vcat, [fill(species[i], pair_counts[i, j]) for i in eachindex(species) for j in eachindex(species)]),
    PRED_LABEL => reduce(vcat, [fill(species[j], pair_counts[i, j]) for i in eachindex(species) for j in eachindex(species)]),
)

# Plot: reads only df and the constants above
rows = dropmissing(df, [TRUE_LABEL, PRED_LABEL])
classes = unique(vcat(rows[!, TRUE_LABEL], rows[!, PRED_LABEL]))
n_classes = length(classes)
counts = zeros(Int, n_classes, n_classes)
for r in eachrow(rows)
    counts[findfirst(==(r[TRUE_LABEL]), classes), findfirst(==(r[PRED_LABEL]), classes)] += 1
end
max_count = maximum(counts)
row_totals = vec(sum(counts; dims = 2))
row_pct = [row_totals[i] == 0 ? 0 : round(Int, 100 * counts[i, j] / row_totals[i]) for i in 1:n_classes, j in 1:n_classes]
accuracy = round(100 * sum(counts[i, i] for i in 1:n_classes) / sum(counts); digits = 1)

fig = Figure(size = (1200, 1200), fontsize = 14, backgroundcolor = PAGE_BG)

ax = Axis(
    fig[1, 1];
    title              = "confusion-matrix · julia · makie · anyplot.ai",
    subtitle           = "Overall accuracy $(accuracy) % · cells show count and % of true class (row-normalized recall)",
    titlesize          = 24,
    subtitlesize       = 16,
    titlecolor         = INK,
    subtitlecolor      = INK_SOFT,
    xlabel             = PRED_LABEL,
    ylabel             = TRUE_LABEL,
    xlabelsize         = 20,
    ylabelsize         = 20,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticklabelsize     = 18,
    yticklabelsize     = 18,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xticks             = (1:n_classes, classes),
    yticks             = (1:n_classes, classes),
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    backgroundcolor    = PAGE_BG,
    aspect             = DataAspect(),
    yreversed          = true,
    leftspinecolor     = INK_SOFT,
    rightspinecolor    = INK_SOFT,
    topspinecolor      = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridvisible       = false,
    ygridvisible       = false,
)

hm = heatmap!(ax, 1:n_classes, 1:n_classes, permutedims(counts); colormap = IMPRINT_SEQ, colorrange = (0, max_count))

# Count (large) above the row percentage (smaller); text color follows cell luminance
for i in 1:n_classes, j in 1:n_classes
    cell = IMPRINT_SEQ[counts[i, j] / max_count]
    luminance = 0.2126 * red(cell) + 0.7152 * green(cell) + 0.0722 * blue(cell)
    ink = luminance > 0.4 ? colorant"#1A1A17" : colorant"#FFFFFF"
    text!(ax, j, i - 0.12; text = string(counts[i, j]), align = (:center, :center), color = ink, fontsize = 26)
    text!(ax, j, i + 0.2; text = "$(row_pct[i, j]) %", align = (:center, :center), color = ink, fontsize = 16)
end

# Highlight the diagonal (correct predictions)
for i in 1:n_classes
    lines!(ax, [i - 0.5, i + 0.5, i + 0.5, i - 0.5, i - 0.5], [i - 0.5, i - 0.5, i + 0.5, i + 0.5, i - 0.5]; color = INK, linewidth = 3)
end

Colorbar(
    fig[1, 2], hm;
    label = "Sample Count", labelsize = 20, labelcolor = INK,
    ticklabelsize = 16, ticklabelcolor = INK_SOFT, tickcolor = INK_SOFT, width = 28,
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
