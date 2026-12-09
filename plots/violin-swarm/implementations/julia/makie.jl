# anyplot.ai
# violin-swarm: Violin Plot with Overlaid Swarm Points
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-02

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics

# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette: all eight positions, one per group in order
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
const VIOLIN_WIDTH     = 0.8
const SWARM_HALF_WIDTH = 0.32
const N_BINS           = 40

# Gaussian KDE: approximates the density curve violin! draws, so the swarm's
# allowed spread follows the violin's local width.
function kde_density(values, x, bandwidth)
    z = (x .- values) ./ bandwidth
    return sum(exp.(-0.5 .* z .^ 2)) / (length(values) * bandwidth * sqrt(2π))
end

# Beeswarm layout: bin trials by value, stack points alternately left and right
# of center inside a bin. A bin's half-width is the local KDE density relative
# to the peak, scaled to max_half_width, so points stay inside the outline.
function beeswarm_offsets(values, max_half_width, n_bins)
    n      = length(values)
    lo, hi = minimum(values), maximum(values)
    sigma  = min(std(values), (quantile(values, 0.75) - quantile(values, 0.25)) / 1.34)
    bw     = 0.9 * sigma * n^(-0.2)

    bin_edges   = range(lo, hi, length = n_bins + 1)
    bin_centers = (bin_edges[1:(end - 1)] .+ bin_edges[2:end]) ./ 2
    bin_density = [kde_density(values, c, bw) for c in bin_centers]
    bin_width   = max_half_width .* bin_density ./ maximum(bin_density)

    offsets     = zeros(Float64, n)
    span        = hi - lo
    slot_of_bin = zeros(Int, n_bins)
    for idx in sortperm(values)
        b = span > 0 ? clamp(floor(Int, (values[idx] - lo) / span * n_bins), 0, n_bins - 1) + 1 : 1
        slot = slot_of_bin[b]
        slot_of_bin[b] += 1
        side      = isodd(slot) ? 1 : -1
        magnitude = ceil(slot / 2)
        offsets[idx] = clamp(side * magnitude * bin_width[b] / 6.0, -bin_width[b], bin_width[b])
    end
    return offsets
end

# Columns: set these to your table's column names
const DOSE     = "Caffeine Dose"        # role: category
const REACTION = "Reaction Time (ms)"   # role: value

# Data: replace this block with your own table, for example df = CSV.read("trials.csv", DataFrame)
# Reaction time (ms) across 4 caffeine dosage groups, 50 trials each. Right-skewed
# noise mimics the long slow-trial tail typical of RT data; the 300 mg group's
# uptick models overstimulation jitter past the optimum.
Random.seed!(42)
dose_labels = ["0 mg", "100 mg", "200 mg", "300 mg"]
baseline_ms = [430.0, 388.0, 356.0, 368.0]
spread_ms   = [46.0, 40.0, 34.0, 50.0]
n_per_group = 50
dose_col    = String[]
rt_col      = Float64[]
for (label, base, spread) in zip(dose_labels, baseline_ms, spread_ms)
    noise      = randn(n_per_group)
    right_tail = 0.35 .* spread .* max.(noise, 0.0)
    append!(rt_col, clamp.(base .+ spread .* noise .+ right_tail, 180.0, 650.0))
    append!(dose_col, fill(label, n_per_group))
end
df = DataFrame(DOSE => dose_col, REACTION => rt_col)

# Plot: reads only df and the constants above
rows   = dropmissing(df, [DOSE, REACTION])
doses  = unique(rows[!, DOSE])
group  = [findfirst(==(d), doses) for d in rows[!, DOSE]]
values = Float64.(rows[!, REACTION])

swarm_x = Float64.(group)
for i in eachindex(doses)
    mask = group .== i
    swarm_x[mask] .+= beeswarm_offsets(values[mask], SWARM_HALF_WIDTH, N_BINS)
end

title_str = "violin-swarm · julia · makie · anyplot.ai"

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = title_str,
    titlesize         = 28,
    titlecolor        = INK,
    xlabel            = DOSE,
    ylabel            = REACTION,
    xlabelsize        = 16,
    ylabelsize        = 16,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    xticklabelsize    = 14,
    yticklabelsize    = 14,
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
    xminorgridvisible = false,
    xticks            = (1:length(doses), doses),
)

# Translucent violins (alpha 0.4) keep the swarm legible; show_median draws
# Makie's native per-violin median line.
for i in eachindex(doses)
    mask = group .== i
    violin!(ax, group[mask], values[mask];
        color           = (IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))], 0.4),
        strokewidth     = 1.5,
        strokecolor     = IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))],
        width           = VIOLIN_WIDTH,
        show_median     = true,
        mediancolor     = INK,
        medianlinewidth = 2.0,
    )
end

# Dashed line through the group medians shows the dose-response trend
medians_ms = [median(values[group .== i]) for i in eachindex(doses)]
lines!(ax, 1:length(doses), medians_ms;
    color     = INK_SOFT,
    linewidth = 1.5,
    linestyle = :dash,
)

# Ink-colored swarm points contrast against every translucent violin hue
scatter!(ax, swarm_x, values;
    color       = INK,
    markersize  = 5,
    strokewidth = 0.5,
    strokecolor = PAGE_BG,
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
