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
const FEATURE = "Sequence variant"                          # role: label
const LOG2FC = "log2 fold change (drought vs. watered)"     # role: log2_fold_change
const NEGLOGP = "-log10 p-value"                            # role: neg_log10_pvalue

# Data: replace this block with your own table, for example df = CSV.read("variants.csv", DataFrame)
# Invented drought experiment: 1,800 soil bacterial sequence variants, raw p-values.
Random.seed!(155)
n_null, n_up, n_down = 1460, 118, 222
fc_null = 0.38 .* randn(n_null)
neglogp_null = -log10.(rand(n_null))
direction = vcat(fill(1.0, n_up), fill(-1.0, n_down))
fc_shift = direction .* (0.45 .+ 0.85 .* randexp(n_up + n_down))
neglogp_shift = abs.(fc_shift) .* (1.35 .+ 1.7 .* rand(n_up + n_down)) .+
                0.9 .* randexp(n_up + n_down) .* rand(n_up + n_down)
n_total = n_null + n_up + n_down
# Variant codes are drawn after the values, so the data itself is unchanged.
codes = ["ASV_" * lpad(id, 4, '0') for id in randperm(9999)[1:n_total]]
df = DataFrame(
    FEATURE => codes,
    LOG2FC => vcat(fc_null, fc_shift),
    NEGLOGP => vcat(neglogp_null, neglogp_shift),
)

# Plot: reads only df and the constants above
rows = dropmissing(df, [LOG2FC, NEGLOGP])
x = rows[!, LOG2FC]
y = rows[!, NEGLOGP]
x_max = maximum(abs, x) * 1.2
y_max = maximum(y)
is_up = (x .>= FC_THRESHOLD) .& (y .>= P_THRESHOLD)
is_down = (x .<= -FC_THRESHOLD) .& (y .>= P_THRESHOLD)
is_nonsig = .!(is_up .| is_down)

fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)

ax = Axis(
    fig[1, 1];
    title = "Soil Bacteria under Drought · volcano-basic · julia · makie · anyplot.ai",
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
    xtickcolor = INK_SOFT,
    ytickcolor = INK_SOFT,
    xtickwidth = 1.5,
    ytickwidth = 1.5,
    xticks = x_max <= 20 ? (-floor(Int, x_max):floor(Int, x_max)) : Makie.automatic,
    yticks = y_max <= 40 ? (0:2:ceil(Int, y_max)) : Makie.automatic,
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

xlims!(ax, -x_max, x_max)
ylims!(ax, 0, y_max * 1.2)

plt_nonsig = scatter!(ax, x[is_nonsig], y[is_nonsig];
    color = (COLOR_NONSIG, 0.45), markersize = 7, strokewidth = 0)
plt_down = scatter!(ax, x[is_down], y[is_down];
    color = (COLOR_DOWN, 0.75), markersize = 8, strokewidth = 0)
plt_up = scatter!(ax, x[is_up], y[is_up];
    color = (COLOR_UP, 0.75), markersize = 8, strokewidth = 0)

hlines!(ax, [P_THRESHOLD]; color = INK_SOFT, linestyle = :dash, linewidth = 1.5)
vlines!(ax, [-FC_THRESHOLD, FC_THRESHOLD]; color = INK_SOFT, linestyle = :dash,
    linewidth = 1.5)

# Name the three most significant variants on each side, each right beside its
# own point on the outer side, where the cloud is empty. Labels that would sit
# closer than one text height step down; the points stay at their values.
n_label = 3
label_gap = 0.04 * y_max
for (is_side, side) in ((is_up, 1), (is_down, -1))
    top = findall(is_side)[sortperm(y[is_side]; rev = true)[1:min(n_label, count(is_side))]]
    label_y = Inf
    for i in top
        label_y = min(y[i], label_y - label_gap)
        text!(ax, x[i], label_y;
            text = string(coalesce(rows[i, FEATURE], "")), color = INK, fontsize = 13,
            offset = (side * 9, 0), align = (side == 1 ? :left : :right, :center))
    end
end

axislegend(ax, [plt_up, plt_down, plt_nonsig], ["Increased", "Decreased", "Non-significant"];
    position = :ct, backgroundcolor = ELEVATED_BG, framecolor = INK_SOFT, labelcolor = INK)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
