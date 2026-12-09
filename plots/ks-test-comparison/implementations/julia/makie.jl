# anyplot.ai
# ks-test-comparison: Kolmogorov-Smirnov Plot for Distribution Comparison
# Library: makie 0.22.10 | Julia 1.11.9
# Quality: pending | Created: 2026-05-29

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

const IMPRINT_PALETTE = [
    colorant"#009E73",
    colorant"#C475FD",
    colorant"#4467A3",
    colorant"#BD8233",
    colorant"#AE3030",
    colorant"#2ABCCD",
    colorant"#954477",
    colorant"#99B314",
]

# Columns: set these to your table's column names
const GOOD = "Good Customers"   # role: sample1
const BAD  = "Bad Customers"    # role: sample2
const SCORE_LABEL = "Credit Score"

# Data: credit scoring, Good vs Bad customer score distributions
Random.seed!(42)
n_sample = 400
df = DataFrame(
    GOOD => randn(n_sample) .* 60.0 .+ 620.0,
    BAD  => randn(n_sample) .* 70.0 .+ 490.0,
)

# Plot: reads only df and the constants above
sorted_a = sort(collect(skipmissing(df[!, GOOD])))
sorted_b = sort(collect(skipmissing(df[!, BAD])))
n_a, n_b = length(sorted_a), length(sorted_b)

# KS statistic (two-sample D and its x-location)
all_pts = sort(unique(vcat(sorted_a, sorted_b)))
cdf_a   = searchsortedlast.(Ref(sorted_a), all_pts) ./ n_a
cdf_b   = searchsortedlast.(Ref(sorted_b), all_pts) ./ n_b
ks_idx  = argmax(abs.(cdf_a .- cdf_b))
ks_d    = abs(cdf_a[ks_idx] - cdf_b[ks_idx])
ks_x    = all_pts[ks_idx]
y_lo    = min(cdf_a[ks_idx], cdf_b[ks_idx])
y_hi    = max(cdf_a[ks_idx], cdf_b[ks_idx])

# KS p-value (asymptotic Kolmogorov distribution)
n_eff = sqrt((n_a * n_b) / (n_a + n_b))
z     = ks_d * (n_eff + 0.12 + 0.11 / n_eff)
ks_p  = max(0.0, min(1.0, 2.0 * sum((-1)^(k - 1) * exp(-2.0 * k^2 * z^2) for k in 1:100)))

# Title
title_str  = "ks-test-comparison · julia · makie · anyplot.ai"
title_size = max(14, round(Int, 20 * min(1.0, 67.0 / length(title_str))))

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = title_str,
    titlesize         = title_size,
    titlecolor        = INK,
    xlabel            = SCORE_LABEL,
    ylabel            = "Cumulative Proportion",
    xlabelsize        = 14,
    ylabelsize        = 14,
    xticklabelsize    = 12,
    yticklabelsize    = 12,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    xgridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.12),
    ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.12),
    xminorgridvisible = false,
    yminorgridvisible = false,
    limits            = (nothing, nothing, -0.02, 1.05),
    yticks            = 0:0.25:1,
)

# Shaded fill between ECDF curves (narrates the divergence region)
ks_red = IMPRINT_PALETTE[5]
band!(ax, all_pts, min.(cdf_a, cdf_b), max.(cdf_a, cdf_b);
    color = RGBAf(ks_red.r, ks_red.g, ks_red.b, 0.12))

# ECDFs
ecdfplot!(ax, sorted_a; color = IMPRINT_PALETTE[1], linewidth = 2.5, label = GOOD)
ecdfplot!(ax, sorted_b; color = IMPRINT_PALETTE[2], linewidth = 2.5, label = BAD)

# KS statistic: dashed vertical marker + filled gap segment
vlines!(ax, [ks_x]; color = IMPRINT_PALETTE[5], linewidth = 1.2, linestyle = :dash)
lines!(ax, [ks_x, ks_x], [y_lo, y_hi];
    color = IMPRINT_PALETTE[5], linewidth = 4.0)

# Annotation: D value and p-value
ks_p_str = ks_p < 0.001 ? "p < 0.001" : "p = $(round(ks_p; digits = 3))"
text!(ax,
    "D = $(round(ks_d; digits = 3))\n$(ks_p_str)";
    position = Point2f(ks_x + 0.012 * (maximum(all_pts) - minimum(all_pts)), (y_lo + y_hi) / 2.0),
    align    = (:left, :center),
    color    = INK,
    fontsize = 16,
)

axislegend(ax;
    position        = :rb,
    labelsize       = 12,
    framevisible    = true,
    framecolor      = INK_SOFT,
    backgroundcolor = ELEVATED_BG,
    labelcolor      = INK,
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
