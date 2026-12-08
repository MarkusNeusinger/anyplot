# anyplot.ai
# heatmap-rainflow: Rainflow Counting Matrix for Fatigue Analysis
# Library: makie 0.22.10 | Julia 1.11.9
# Quality: pending | Created: 2026-06-02

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint sequential ramp for fields (colored cells that fill the plot), per theme
const ANYPLOT_SEQ_FIELDS = THEME == "light" ?
    cgrad([colorant"#66E2B2", colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.369, 0.803, 1.0]) :
    cgrad([colorant"#404C02", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.487, 1.0])

# Columns: set these to your table's column names
const AMPLITUDE = "Cycle Amplitude (MPa)"  # role: amplitude
const MEAN      = "Mean Stress (MPa)"      # role: mean
const COUNT     = "Cycle Count"            # role: count

# Data: variable-amplitude bridge loading, 200 000 cycles binned into a 20×20 rainflow matrix
# (replace this block with your own table, for example df = CSV.read("rainflow.csv", DataFrame))
Random.seed!(42)
n_amp, n_mean = 20, 20
amp_max = 200.0
mean_min, mean_max = -50.0, 250.0
n_cycles = 200_000

# Exponential amplitude (many small, few large cycles); cycles beyond the matrix range are dropped
amp_raw  = -35.0 .* log.(rand(n_cycles))
mean_raw = randn(n_cycles) .* 45.0 .+ 100.0
inside   = (amp_raw .< amp_max) .& (mean_raw .>= mean_min) .& (mean_raw .< mean_max)

amp_step  = amp_max / n_amp
mean_step = (mean_max - mean_min) / n_mean
amp_idx   = floor.(Int, amp_raw[inside] ./ amp_step) .+ 1
mean_idx  = floor.(Int, (mean_raw[inside] .- mean_min) ./ mean_step) .+ 1

counts = zeros(Int, n_amp, n_mean)
for (i, j) in zip(amp_idx, mean_idx)
    counts[i, j] += 1
end

df = DataFrame(
    AMPLITUDE => [(i - 0.5) * amp_step for j in 1:n_mean for i in 1:n_amp],
    MEAN      => [mean_min + (j - 0.5) * mean_step for j in 1:n_mean for i in 1:n_amp],
    COUNT     => vec(counts),
)

# Plot: reads only df and the constants above
amp_centers  = sort(unique(df[!, AMPLITUDE]))
mean_centers = sort(unique(df[!, MEAN]))
grid = fill(NaN, length(amp_centers), length(mean_centers))
for r in eachrow(df)
    c = coalesce(r[COUNT], 0)
    c > 0 || continue  # zero-count bins stay NaN and show as the page color
    grid[searchsortedfirst(amp_centers, r[AMPLITUDE]), searchsortedfirst(mean_centers, r[MEAN])] = log10(c)
end
max_log = maximum(filter(!isnan, grid))

# Colorbar ticks at the decades inside the data range, labelled as raw counts
cb_vals   = collect(0.0:floor(max_log))
cb_labels = string.(round.(Int, 10 .^ cb_vals))

# Square canvas: 1200×1200 → 2400×2400 at px_per_unit = 2
fig = Figure(
    size            = (1200, 1200),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "Fatigue Spectrum · heatmap-rainflow · julia · makie · anyplot.ai",
    titlesize          = 19,
    titlecolor         = INK,
    xlabel             = MEAN,
    ylabel             = AMPLITUDE,
    xlabelsize         = 16,
    ylabelsize         = 16,
    xticklabelsize     = 13,
    yticklabelsize     = 13,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xgridvisible       = false,
    ygridvisible       = false,
)

# heatmap!(ax, x, y, z): x → mean (columns), y → amplitude (rows); z is (n_mean × n_amp)
hm = heatmap!(
    ax,
    mean_centers,
    amp_centers,
    grid';
    colormap   = ANYPLOT_SEQ_FIELDS,
    nan_color  = PAGE_BG,
    colorrange = (0.0, max_log),
)

Colorbar(
    fig[1, 2],
    hm;
    label          = COUNT,
    labelsize      = 16,
    labelcolor     = INK,
    ticklabelsize  = 13,
    ticklabelcolor = INK_SOFT,
    tickcolor      = INK_SOFT,
    ticks          = (cb_vals, cb_labels),
)

colgap!(fig.layout, 12)

save("plot-$(THEME).png", fig; px_per_unit = 2)
