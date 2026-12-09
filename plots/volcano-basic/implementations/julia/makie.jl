# anyplot.ai
# volcano-basic: Volcano Plot for Statistical Significance
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens -------------------------------------------------------
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const MUTED       = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"

# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Volcano plots follow a domain-standard convention (Imprint semantic
# exception): non-significant -> muted, up-regulated -> matte red,
# down-regulated -> blue.
const COLOR_NONSIG = MUTED
const COLOR_UP     = IMPRINT_PALETTE[5]
const COLOR_DOWN   = IMPRINT_PALETTE[3]

# Thresholds from the spec: 2-fold change and p = 0.05
const FC_THRESHOLD = 1.0
const P_THRESHOLD  = -log10(0.05)

# Columns: set these to your table's column names
const GENE = "Gene"                          # role: label
const LOG2FC = "log2(Fold Change)"           # role: log2_fold_change
const NEGLOGP = "-log10(p-value)"            # role: neg_log10_pvalue

# Data: replace this block with your own table, for example df = CSV.read("genes.csv", DataFrame)
Random.seed!(42)
n_genes = 2200
fold_change = randn(n_genes) .* 1.3
# Independent additive noise dominates over the fold-change-linked term so the
# cloud scatters realistically around the thresholds instead of forming a
# clean deterministic "V".
neglogp = abs.(fold_change .* (1.1 .+ 0.55 .* randn(n_genes))) .+
          abs.(randn(n_genes) .* 1.3)
# Gene-symbol style names (three capitals plus a family number), drawn after
# the values so the data itself is unchanged.
gene_names = [String(rand('A':'Z', 3)) * string(1 + (i - 1) % 12) for i in 1:n_genes]
df = DataFrame(
    GENE => gene_names,
    LOG2FC => fold_change,
    NEGLOGP => neglogp,
)

# Plot: reads only df and the constants above
x = df[!, LOG2FC]
y = df[!, NEGLOGP]
is_up = (x .>= FC_THRESHOLD) .& (y .>= P_THRESHOLD)
is_down = (x .<= -FC_THRESHOLD) .& (y .>= P_THRESHOLD)
is_nonsig = .!(is_up .| is_down)

fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)

ax = Axis(
    fig[1, 1];
    title = "volcano-basic · julia · makie · anyplot.ai",
    titlesize = 20,
    titlecolor = INK,
    xlabel = LOG2FC,
    ylabel = NEGLOGP,
    xlabelsize = 14,
    ylabelsize = 14,
    xlabelcolor = INK,
    ylabelcolor = INK,
    xticklabelsize = 12,
    yticklabelsize = 12,
    xticklabelcolor = INK_SOFT,
    yticklabelcolor = INK_SOFT,
    backgroundcolor = PAGE_BG,
    topspinevisible = false,
    rightspinevisible = false,
    leftspinecolor = INK_SOFT,
    bottomspinecolor = INK_SOFT,
    xgridcolor = RGBAf(INK.r, INK.g, INK.b, 0.12),
    ygridcolor = RGBAf(INK.r, INK.g, INK.b, 0.12),
    xminorgridvisible = false,
    yminorgridvisible = false,
)

scatter!(ax, x[is_nonsig], y[is_nonsig];
    color = (COLOR_NONSIG, 0.45), markersize = 7, strokewidth = 0,
    label = "Non-significant")
scatter!(ax, x[is_down], y[is_down];
    color = (COLOR_DOWN, 0.75), markersize = 8, strokewidth = 0,
    label = "Down-regulated")
scatter!(ax, x[is_up], y[is_up];
    color = (COLOR_UP, 0.75), markersize = 8, strokewidth = 0,
    label = "Up-regulated")

hlines!(ax, [P_THRESHOLD]; color = INK_SOFT, linestyle = :dash, linewidth = 1.5)
vlines!(ax, [-FC_THRESHOLD, FC_THRESHOLD]; color = INK_SOFT, linestyle = :dash,
    linewidth = 1.5)

# Label the top few most-significant up/down genes by name.
n_label = 3
top_up = findall(is_up)[sortperm(y[is_up]; rev = true)[1:min(n_label, count(is_up))]]
top_down = findall(is_down)[sortperm(y[is_down]; rev = true)[1:min(n_label, count(is_down))]]

for i in top_up
    text!(ax, x[i] + 0.08, y[i];
        text = df[i, GENE], color = INK, fontsize = 13, align = (:left, :center))
end
for i in top_down
    text!(ax, x[i] - 0.08, y[i];
        text = df[i, GENE], color = INK, fontsize = 13, align = (:right, :center))
end

axislegend(ax; position = :rt, backgroundcolor = ELEVATED_BG,
    framecolor = INK_SOFT, labelcolor = INK)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
