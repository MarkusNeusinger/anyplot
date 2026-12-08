# anyplot.ai
# curve-oc: Operating Characteristic (OC) Curve
# Library: makie 0.22.10 | Julia 1.11.9
# Quality: pending | Created: 2026-06-20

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
const AQL  = 0.02   # Acceptable Quality Level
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
    limits            = (0.0, maximum(skipmissing(df[!, FRACTION])) * 1.025, 0.0, 1.05),
)
x_max = maximum(skipmissing(df[!, FRACTION]))

# Risk zone shading — drawn first so OC curves render on top
hspan!(ax, 0.95, 1.05; color = RGBAf(0.0, 0.62, 0.45, 0.07))   # producer risk (1−α region), brand green tint
hspan!(ax, 0.0,  0.05; color = RGBAf(0.68, 0.19, 0.19, 0.07))  # consumer risk (β region), matte red tint

# AQL and LTPD vertical reference lines
ref_color = RGBAf(INK.r, INK.g, INK.b, 0.45)
vlines!(ax, [AQL];  color = ref_color, linestyle = :dash, linewidth = 1.5)
vlines!(ax, [LTPD]; color = ref_color, linestyle = :dash, linewidth = 1.5)

# Producer risk (α) and consumer risk (β) horizontal reference lines
hlines!(ax, [0.95]; color = RGBAf(INK.r, INK.g, INK.b, 0.30), linestyle = :dot, linewidth = 1.2)
hlines!(ax, [0.05]; color = RGBAf(INK.r, INK.g, INK.b, 0.30), linestyle = :dot, linewidth = 1.2)

# OC curves
for (i, plan) in enumerate(unique(df[!, PLAN]))
    rows = df[isequal.(df[!, PLAN], plan), :]
    lines!(ax, rows[!, FRACTION], coalesce.(rows[!, ACCEPT], NaN);
           color     = IMPRINT_PALETTE[i],
           linewidth = 2.5,
           label     = plan)
end

# AQL / LTPD labels sit offset from their lines, in the high-probability zone
label_dx = 0.015 * x_max
text!(ax, AQL + label_dx, 0.87;  text = "AQL = $(round(Int, AQL * 100))%",   color = INK_SOFT, fontsize = 12, align = (:left, :center))
text!(ax, LTPD + label_dx, 0.87; text = "LTPD = $(round(Int, LTPD * 100))%", color = INK_SOFT, fontsize = 12, align = (:left, :center))

# Risk threshold labels: 1−α in the producer zone, β in the consumer zone
text!(ax, AQL + label_dx, 0.965; text = "1−α", color = INK_SOFT, fontsize = 12, align = (:left, :bottom))
text!(ax, 0.95 * x_max, 0.065;  text = "β",   color = INK_SOFT, fontsize = 12, align = (:right, :bottom))

axislegend(ax;
           position        = :rt,
           backgroundcolor = ELEVATED_BG,
           labelcolor      = INK_SOFT,
           framecolor      = RGBAf(INK_SOFT.r, INK_SOFT.g, INK_SOFT.b, 0.3),
           labelsize       = 12)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
