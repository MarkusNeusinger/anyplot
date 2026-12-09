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

# Imprint palette — 8 hues, theme-independent
const IMPRINT_PALETTE = [
    colorant"#009E73",  # 1 — brand green
    colorant"#C475FD",  # 2 — lavender
    colorant"#4467A3",  # 3 — blue
    colorant"#BD8233",  # 4 — ochre
    colorant"#AE3030",  # 5 — red
    colorant"#2ABCCD",  # 6 — cyan
    colorant"#954477",  # 7 — plum
    colorant"#99B314",  # 8 — lime
]

# Gaussian KDE — approximates the density curve Makie's violin! draws, so the
# swarm's allowed spread follows the violin's local width.
function kde_density(values, x, bandwidth)
    z = (x .- values) ./ bandwidth
    return sum(exp.(-0.5 .* z .^ 2)) / (length(values) * bandwidth * sqrt(2π))
end

# Beeswarm layout — bin each category's trials by value, then stack points
# alternating left/right of center within a bin. Each bin's half-width is the
# local KDE density (relative to the peak) scaled to max_half_width, so the
# spread narrows where the violin narrows and points stay inside the outline.
function beeswarm_offsets(values, max_half_width, n_bins)
    n      = length(values)
    lo, hi = minimum(values), maximum(values)
    sigma  = min(std(values), (quantile(values, 0.75) - quantile(values, 0.25)) / 1.34)
    bw     = 0.9 * sigma * n^(-0.2)

    bin_edges   = range(lo, hi, length = n_bins + 1)
    bin_centers = (bin_edges[1:(end - 1)] .+ bin_edges[2:end]) ./ 2
    bin_density = [kde_density(values, c, bw) for c in bin_centers]
    peak        = maximum(bin_density)
    bin_width   = max_half_width .* bin_density ./ peak

    offsets     = zeros(Float64, n)
    span        = hi - lo
    slot_of_bin = zeros(Int, n_bins)
    for idx in sortperm(values)
        b = span > 0 ? clamp(floor(Int, (values[idx] - lo) / span * n_bins), 0, n_bins - 1) + 1 : 1
        slot = slot_of_bin[b]
        slot_of_bin[b] += 1
        side      = isodd(slot) ? 1 : -1
        magnitude = slot == 0 ? 0.0 : ceil(slot / 2)
        step      = bin_width[b] / 6.0
        offsets[idx] = clamp(side * magnitude * step, -bin_width[b], bin_width[b])
    end
    return offsets
end

# Constants
const VIOLIN_WIDTH     = 0.8
const SWARM_HALF_WIDTH = 0.32
const N_BINS           = 40

# Columns: set these to your table's column names
const DOSE = "Caffeine Dose"            # role: category
const REACTION = "Reaction Time (ms)"   # role: value

# Data: replace this block with your own table, for example df = CSV.read("trials.csv", DataFrame)
# Reaction time (ms) across 4 caffeine dosage groups, 50 trials each. Right-skewed
# noise mimics the slow-trial tail typical of RT data; the 300 mg uptick models
# overstimulation jitter past the optimum.
Random.seed!(42)
doses = ["0 mg", "100 mg", "200 mg", "300 mg"]
baseline = [430.0, 388.0, 356.0, 368.0]
spread = [46.0, 40.0, 34.0, 50.0]
dose_col = String[]
time_col = Float64[]
for (dose, base, sd) in zip(doses, baseline, spread)
    noise = randn(50)
    trials = clamp.(base .+ sd .* noise .+ 0.35 .* sd .* max.(noise, 0.0), 180.0, 650.0)
    append!(time_col, trials)
    append!(dose_col, fill(dose, 50))
end
df = DataFrame(DOSE => dose_col, REACTION => time_col)

# Plot — see default-style-guide.md "Visual Sizing Defaults" for canvas + sizing values
rows = dropmissing(df, [DOSE, REACTION])
groups = unique(rows[!, DOSE])
group_idx = [findfirst(==(g), groups) for g in rows[!, DOSE]]
values = Float64.(rows[!, REACTION])

swarm_x = Float64.(group_idx)
for i in eachindex(groups)
    mask = group_idx .== i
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
    titlesize         = 20,
    titlecolor        = INK,
    xlabel            = DOSE,
    ylabel            = REACTION,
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
    xminorgridvisible = false,
    xticks            = (1:length(groups), groups),
)

# Translucent violins (alpha 0.4) keep the swarm legible; datalimits ends each
# violin at its own data range instead of trailing past the outermost trials.
for i in eachindex(groups)
    mask = group_idx .== i
    violin!(ax, group_idx[mask], values[mask];
        color           = (IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))], 0.4),
        strokewidth     = 1.5,
        strokecolor     = IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))],
        width           = VIOLIN_WIDTH,
        datalimits      = extrema(values[mask]),
        show_median     = true,
        mediancolor     = INK,
        medianlinewidth = 2.0,
    )
end

# Dashed trend line through each group's median shows the dose-response arc.
medians_ms = [median(values[group_idx .== i]) for i in eachindex(groups)]
lines!(ax, 1:length(groups), medians_ms;
    color     = INK_SOFT,
    linewidth = 1.5,
    linestyle = :dash,
)

# Ink-colored swarm points contrast against every translucent violin hue
scatter!(ax, swarm_x, values;
    color       = INK,
    markersize  = 8.5,
    strokewidth = 0.5,
    strokecolor = PAGE_BG,
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
