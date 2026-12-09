# anyplot.ai
# histogram-cumulative: Cumulative Histogram
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 87/100 | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics

# --- Theme tokens ------------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
# Imprint palette position 1 — ALWAYS the first series
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
const N_BINS     = 28    # bins of the cumulative histogram
const TAIL_CLIP  = 0.99  # the axis ends at this quantile; the tail is counted in the last bin
const MEDIAN_P   = 0.5   # the percentile the reference guide marks

# Columns: set these to your table's column names
const DELIVERY = "Delivery Time (hours)"  # role: numeric

# Data: replace this block with your own table, for example df = CSV.read("deliveries.csv", DataFrame)
# Parcel delivery times (hours) for an e-commerce carrier — a right-skewed
# lead-time distribution typical of logistics data.
Random.seed!(42)
df = DataFrame(DELIVERY => exp.(0.45 .* randn(1400) .+ log(28.0)))

# Plot
# Bin the values and accumulate them. Rows with a missing value are dropped.
delivery_hours = collect(skipmissing(df[!, DELIVERY]))
n_orders = length(delivery_hours)
edges = range(0.0, quantile(delivery_hours, TAIL_CLIP), length = N_BINS + 1)
counts = zeros(Int, N_BINS)
for t in delivery_hours
    # Values past the clipped edge fall into the last bin, so the tail is
    # still counted while the axis stays focused on the bulk of it.
    idx = clamp(searchsortedlast(edges, t), 1, N_BINS)
    counts[idx] += 1
end
cum_proportion = cumsum(counts) ./ n_orders

# Ogive polyline: flat within each bin at its cumulative level, with a
# vertical rise at every bin edge — the standard cumulative-histogram step.
step_x = Float64[edges[1]]
step_y = Float64[0.0]
for i in 1:N_BINS
    push!(step_x, edges[i]); push!(step_y, cum_proportion[i])
    push!(step_x, edges[i + 1]); push!(step_y, cum_proportion[i])
end

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "histogram-cumulative · julia · makie · anyplot.ai",
    titlesize         = 20,
    titlecolor        = INK,
    xlabel            = DELIVERY,
    ylabel            = "Cumulative Proportion of Orders",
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
    yminorgridvisible = false,
    yticks            = 0:0.25:1.0,
)

band!(ax, step_x, zeros(length(step_x)), step_y; color = (IMPRINT_PALETTE[1], 0.12))

# The step LINE itself uses Makie's native `stairs!` recipe (step = :pre)
# rather than a hand-drawn polyline — `:pre` jumps to each bin's cumulative
# level right at its left edge, reproducing the same ogive shape as step_x/
# step_y above while showcasing a Makie-distinctive step-plot primitive.
stairs!(ax, edges, vcat(0.0, cum_proportion); step = :pre, color = IMPRINT_PALETTE[1], linewidth = 3.5)

xlims!(ax, edges[1], edges[end])
ylims!(ax, 0.0, maximum(cum_proportion) * 1.02)

# --- Median reference guide ------------------------------------------------
# The spec calls out percentile-reading as a primary application; a dashed
# median guide with an inline label lets the viewer read a concrete value
# off the curve instead of eyeballing the shape alone.
median_hours = quantile(delivery_hours, MEDIAN_P)
lines!(ax, [median_hours, median_hours], [0.0, MEDIAN_P]; color = INK_SOFT, linestyle = :dash, linewidth = 1.5)
lines!(ax, [edges[1], median_hours], [MEDIAN_P, MEDIAN_P]; color = INK_SOFT, linestyle = :dash, linewidth = 1.5)
text!(
    ax, median_hours, MEDIAN_P;
    text = "Median: $(round(median_hours, digits = 1))h",
    align = (:left, :bottom),
    offset = (8, 6),
    color = INK,
    fontsize = 13,
)

# --- Save ----------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
