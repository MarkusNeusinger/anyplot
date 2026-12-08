# anyplot.ai
# raincloud-basic: Basic Raincloud Plot
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-11-26

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const VARIANT = "Variant"                 # role: category
const LOAD_TIME = "Page Load Time (ms)"   # role: value

# Data: replace this block with your own table, for example df = CSV.read("load_times.csv", DataFrame)
Random.seed!(42)
n_per_cat = 110
n_half = n_per_cat ÷ 2
# Baseline: right-skewed control; Variant A: bimodal (cache hit vs miss);
# Variant B: fastest, tight; Variant C: heavier right tail
raw_names = ["Baseline", "Variant A", "Variant B", "Variant C"]
raw_values = [
    720.0 .+ 110.0 .* randn(n_per_cat) .+ 60.0 .* abs.(randn(n_per_cat)),
    vcat(380.0 .+ 60.0 .* randn(n_half), 620.0 .+ 70.0 .* randn(n_per_cat - n_half)),
    460.0 .+ 75.0 .* randn(n_per_cat) .+ 25.0 .* abs.(randn(n_per_cat)),
    590.0 .+ 95.0 .* randn(n_per_cat) .+ 90.0 .* abs.(randn(n_per_cat)),
]
df = DataFrame(
    VARIANT => repeat(raw_names; inner = n_per_cat),
    LOAD_TIME => reduce(vcat, raw_values),
)

# Plot: reads only df and the constants above
rows = dropmissing(df, [VARIANT, LOAD_TIME])
raw_order = unique(rows[!, VARIANT])
color_of = Dict(name => IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))] for (i, name) in enumerate(raw_order))
# Fastest at the bottom, slowest at the top
medians = [median(rows[rows[!, VARIANT] .== name, LOAD_TIME]) for name in raw_order]
categories = raw_order[sortperm(medians)]

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "raincloud-basic · julia · makie · anyplot.ai",
    titlesize         = 20,
    titlecolor        = INK,
    xlabel            = LOAD_TIME,
    ylabel            = "",
    xlabelcolor       = INK,
    xlabelsize        = 14,
    xticklabelsize    = 12,
    yticklabelsize    = 12,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinevisible  = false,
    bottomspinecolor  = INK_SOFT,
    yticks            = (1:length(categories), categories),
    xgridvisible      = true,
    ygridvisible      = false,
    xgridcolor        = RGBAf(red(INK), green(INK), blue(INK), 0.12),
    yminorgridvisible = false,
    xminorgridvisible = false,
)

# Layout knobs in y-units (category spacing = 1)
cloud_gap    = 0.05   # baseline to the flat edge of the cloud
cloud_height = 0.45   # height of the cloud above its flat edge
box_height   = 0.12   # full vertical extent of the box, centered on the baseline
rain_gap     = 0.14   # baseline to the top of the rain
rain_spread  = 0.18   # vertical spread of the rain

for (i, name) in enumerate(categories)
    vals = rows[rows[!, VARIANT] .== name, LOAD_TIME]
    color = color_of[name]
    q1, med, q3 = quantile(vals, [0.25, 0.5, 0.75])
    iqr = q3 - q1

    # Cloud: half violin rising above the baseline
    violin!(ax, fill(i + cloud_gap, length(vals)), vals;
        orientation = :horizontal, side = :right, scale = :width,
        width = 2 * cloud_height, npoints = 256, datalimits = extrema(vals),
        color = (color, 0.55), strokecolor = color, strokewidth = 1.6)

    # Box: whiskers, quartile box and median on the baseline
    lo_w = max(minimum(vals), q1 - 1.5 * iqr)
    hi_w = min(maximum(vals), q3 + 1.5 * iqr)
    cap_h = box_height * 0.35
    lines!(ax, [lo_w, hi_w], [i, i]; color = INK_SOFT, linewidth = 1.2)
    lines!(ax, [lo_w, lo_w], [i - cap_h, i + cap_h]; color = INK_SOFT, linewidth = 1.2)
    lines!(ax, [hi_w, hi_w], [i - cap_h, i + cap_h]; color = INK_SOFT, linewidth = 1.2)
    poly!(ax, Rect2f(q1, i - box_height / 2, q3 - q1, box_height);
        color = ELEVATED_BG, strokecolor = INK_SOFT, strokewidth = 1.3)
    lines!(ax, [med, med], [i - box_height / 2, i + box_height / 2];
        color = INK, linewidth = 2.4)

    # Rain: jittered points below the baseline, x at the data value
    scatter!(ax, vals, i .- rain_gap .- rand(length(vals)) .* rain_spread;
        color = (color, 0.6), markersize = 8, strokewidth = 0)
end

all_vals = rows[!, LOAD_TIME]
span = maximum(all_vals) - minimum(all_vals)
xlims!(ax, minimum(all_vals) - 0.07 * span, maximum(all_vals) + 0.07 * span)
ylims!(ax, 0.45, length(categories) + 0.65)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
