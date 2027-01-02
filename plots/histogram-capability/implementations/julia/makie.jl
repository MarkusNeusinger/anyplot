# anyplot.ai
# histogram-capability: Process Capability Plot with Specification Limits
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-08

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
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

# Constants
const N_BINS = 20  # histogram bins

# Columns: set these to your table's column names
const MEASUREMENT = "Shaft Diameter (mm)"  # role: measurement
const LSL_COL     = "LSL"                  # role: lsl
const USL_COL     = "USL"                  # role: usl
const TARGET_COL  = "Target"               # role: target

# Data: replace this block with your own table, for example df = CSV.read("shafts.csv", DataFrame)
Random.seed!(42)
n_obs = 200
df = DataFrame(
    MEASUREMENT => randn(n_obs) .* 0.015 .+ 10.012,
    LSL_COL     => fill(9.95, n_obs),
    USL_COL     => fill(10.05, n_obs),
    TARGET_COL  => fill(10.00, n_obs),
)

# Plot: reads only df and the constants above
rows         = dropmissing(df, [MEASUREMENT])
measurements = rows[!, MEASUREMENT]
lsl    = first(df[!, LSL_COL])
usl    = first(df[!, USL_COL])
target = first(df[!, TARGET_COL])
n      = length(measurements)

mu    = mean(measurements)
sigma = std(measurements)
cp    = (usl - lsl) / (6 * sigma)
cpk   = min((usl - mu) / (3 * sigma), (mu - lsl) / (3 * sigma))

# Normal distribution curve scaled to histogram counts
span             = usl - lsl
lo               = min(lsl, minimum(measurements))
hi               = max(usl, maximum(measurements))
pad              = 0.15 * (hi - lo)
approx_bin_width = (maximum(measurements) - minimum(measurements)) / N_BINS
x_curve          = range(lo - 0.12 * (hi - lo), hi + 0.12 * (hi - lo), length = 400)
pdf_vals         = @. exp(-0.5 * ((x_curve - mu) / sigma)^2) / (sigma * sqrt(2π))
pdf_scaled       = pdf_vals .* n .* approx_bin_width

# Tallest bar, counted over the same equal-width bins hist! uses, so the label row clears it on any table
bin_index  = clamp.(floor.(Int, (measurements .- minimum(measurements)) ./ approx_bin_width) .+ 1, 1, N_BINS)
bar_counts = [count(==(k), bin_index) for k in 1:N_BINS]
y_ceil     = max(maximum(pdf_scaled), maximum(bar_counts)) * 1.5

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "histogram-capability · julia · makie · anyplot.ai",
    titlesize         = 26,
    titlecolor        = INK,
    xlabel            = MEASUREMENT,
    ylabel            = "Count",
    xlabelsize        = 20,
    ylabelsize        = 20,
    xticklabelsize    = 18,
    yticklabelsize    = 18,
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
    xticks            = LinearTicks(14),
    yticks            = LinearTicks(8),
    xgridvisible      = false,
    ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.12f0),
    yminorgridvisible = false,
    xminorgridvisible = false,
)

# Shaded reject zones outside spec limits (vspan! — Makie-native region primitive)
vspan!(ax, [lo - pad, usl], [lsl, hi + pad]; color = (IMPRINT_PALETTE[5], 0.08f0))

# Histogram bars — first Imprint series (brand green)
hist!(ax, measurements;
    bins        = N_BINS,
    color       = IMPRINT_PALETTE[1],
    strokecolor = PAGE_BG,
    strokewidth = 1.0,
)

# Normal distribution curve — Imprint blue
lines!(ax, collect(x_curve), pdf_scaled;
    color     = IMPRINT_PALETTE[3],
    linewidth = 2.5,
)

# Specification limit lines — matte red dashed (semantic: spec boundary / error)
vlines!(ax, [lsl, usl];
    color     = IMPRINT_PALETTE[5],
    linewidth = 2.0,
    linestyle = :dash,
)

# Target (nominal) line — ochre dashed
vlines!(ax, [target];
    color     = IMPRINT_PALETTE[4],
    linewidth = 2.0,
    linestyle = :dash,
)

ylims!(ax, 0, y_ceil)
xlims!(ax, lo - pad, hi + pad)

# Limit and target labels
label_y = y_ceil * 0.97
text!(ax, lsl + 0.01 * span, label_y;
    text     = LSL_COL,
    align    = (:left, :top),
    fontsize = 20,
    color    = INK,
)
text!(ax, target + 0.01 * span, label_y;
    text     = TARGET_COL,
    align    = (:left, :top),
    fontsize = 20,
    color    = INK,
)
text!(ax, usl - 0.01 * span, label_y;
    text     = USL_COL,
    align    = (:right, :top),
    fontsize = 20,
    color    = INK,
)

# Capability annotation — upper right, below limit labels
cp_rounded  = round(cp,  digits = 2)
cpk_rounded = round(cpk, digits = 2)
text!(ax, usl - 0.03 * span, y_ceil * 0.78;
    text     = "Cp  = $(cp_rounded)\nCpk = $(cpk_rounded)",
    align    = (:right, :top),
    fontsize = 24,
    color    = INK,
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
