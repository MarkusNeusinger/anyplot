# anyplot.ai
# curve-oc: Operating Characteristic (OC) Curve
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-08

using CairoMakie
using Colors
using DataFrames
using Random

Random.seed!(42)

# Theme tokens (Imprint palette — theme-adaptive chrome)
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
const AQL  = 0.01   # Acceptable Quality Level
const LTPD = 0.08   # Lot Tolerance Percent Defective

# Columns: set these to your table's column names
const FRACTION = "Fraction Defective (p)"      # role: fraction_defective
const ACCEPT   = "Probability of Acceptance"   # role: probability_acceptance
const PLAN     = "Sampling plan"               # role: sample_plan

# Data: replace this block with your own table, for example df = CSV.read("oc.csv", DataFrame)
Random.seed!(42)
oc_prob(n, c, p) = sum(binomial(n, k) * p^k * (1.0 - p)^(n - k) for k in 0:c)
p_range = collect(range(0.0, 0.20; length = 200))
plans   = [(50, 1), (100, 2), (200, 4)]
df = DataFrame(
    FRACTION => repeat(p_range, length(plans)),
    ACCEPT   => [oc_prob(n, c, p) for (n, c) in plans for p in p_range],
    PLAN     => [string("n=", n, ", c=", c) for (n, c) in plans for _ in p_range],
)

# Plot
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "curve-oc · julia · makie · anyplot.ai",
    titlesize         = 20,
    titlecolor        = INK,
    xlabel            = FRACTION,
    ylabel            = ACCEPT,
    xlabelsize        = 14,
    ylabelsize        = 14,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    xticklabelsize    = 12,
    yticklabelsize    = 12,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    xgridvisible      = false,
    ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xminorgridvisible = false,
    yminorgridvisible = false,
    limits            = (0.0, maximum(skipmissing(df[!, FRACTION])) * 1.025, 0.0, maximum(skipmissing(df[!, ACCEPT])) * 1.05),
)
x_max = maximum(skipmissing(df[!, FRACTION]))
y_top = maximum(skipmissing(df[!, ACCEPT])) * 1.05

# AQL and LTPD vertical reference lines
ref_color = RGBAf(INK.r, INK.g, INK.b, 0.45)
vlines!(ax, [AQL];  color = ref_color, linestyle = :dash, linewidth = 1.5)
vlines!(ax, [LTPD]; color = ref_color, linestyle = :dash, linewidth = 1.5)

# OC curves
for (i, plan) in enumerate(unique(df[!, PLAN]))
    rows = df[isequal.(df[!, PLAN], plan), :]
    lines!(ax, rows[!, FRACTION], coalesce.(rows[!, ACCEPT], NaN);
           color     = IMPRINT_PALETTE[i],
           linewidth = 2.5,
           label     = plan)
end

# Acceptance probability of one plan at quality level q, read off its computed curve
function curve_at(rows, q)
    x = rows[!, FRACTION]
    y = coalesce.(rows[!, ACCEPT], NaN)
    j = clamp(searchsortedlast(x, q), 1, length(x) - 1)
    return y[j] + (y[j + 1] - y[j]) * (q - x[j]) / (x[j + 1] - x[j])
end

# Where each plan's curve meets the AQL and LTPD lines
plan_names = unique(df[!, PLAN])
for (i, plan) in enumerate(plan_names)
    rows = df[isequal.(df[!, PLAN], plan), :]
    scatter!(ax, [AQL, LTPD], [curve_at(rows, AQL), curve_at(rows, LTPD)];
             color = IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))], strokecolor = PAGE_BG, strokewidth = 1.5, markersize = 11)
end

# Producer's risk α: the gap below certain acceptance at AQL, read off the last plan
plan_a = plan_names[end]
pa_aql = curve_at(df[isequal.(df[!, PLAN], plan_a), :], AQL)
lines!(ax, [AQL, AQL], [pa_aql, 1.0]; color = IMPRINT_PALETTE[mod1(length(plan_names), length(IMPRINT_PALETTE))], linewidth = 5)
label_dx = 0.015 * x_max
text!(ax, AQL + label_dx, 1.0 + 0.4 * (y_top - 1.0); text = "α = $(round(100 * (1 - pa_aql); digits = 1))% ($(plan_a))",
      color = INK_SOFT, fontsize = 12, align = (:left, :center))

# Consumer's risk β: the curve's height at LTPD, read off the first plan
plan_b = plan_names[1]
pb_ltpd = curve_at(df[isequal.(df[!, PLAN], plan_b), :], LTPD)
text!(ax, LTPD + label_dx, pb_ltpd + 0.07; text = "β = $(round(100 * pb_ltpd; digits = 1))% ($(plan_b))",
      color = INK_SOFT, fontsize = 12, align = (:left, :center))

# AQL / LTPD labels sit offset from their lines, clear of the curves
text!(ax, AQL + label_dx, 0.5 * y_top;  text = "AQL = $(round(100 * AQL; digits = 1))%",   color = INK_SOFT, fontsize = 12, align = (:left, :center))
text!(ax, LTPD + label_dx, 0.5 * y_top; text = "LTPD = $(round(100 * LTPD; digits = 1))%", color = INK_SOFT, fontsize = 12, align = (:left, :center))

axislegend(ax;
           position        = :rt,
           backgroundcolor = ELEVATED_BG,
           labelcolor      = INK_SOFT,
           framecolor      = RGBAf(INK_SOFT.r, INK_SOFT.g, INK_SOFT.b, 0.3),
           labelsize       = 12)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
