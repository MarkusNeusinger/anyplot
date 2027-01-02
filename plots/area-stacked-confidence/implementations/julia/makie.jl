# anyplot.ai
# area-stacked-confidence: Stacked Area Chart with Confidence Bands
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome") ---
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint categorical palette — first series is ALWAYS #009E73
const IMPRINT_PALETTE = [
    colorant"#009E73",  # 1 — brand green
    colorant"#C475FD",  # 2 — lavender
    colorant"#4467A3",  # 3 — blue
    colorant"#BD8233",  # 4 — ochre
    colorant"#AE3030",  # 5 — matte red
    colorant"#2ABCCD",  # 6 — cyan
    colorant"#954477",  # 7 — rose
    colorant"#99B314",  # 8 — lime
]

# Columns: set these to your table's column names
const QUARTER = "Fiscal Quarter"                                                  # role: x
const REVENUE = ["Core Platform", "Cloud Services", "Emerging Markets"]            # role: y
const REVENUE_LOWER = ["Core Platform low", "Cloud Services low", "Emerging Markets low"]     # role: y_lower
const REVENUE_UPPER = ["Core Platform high", "Cloud Services high", "Emerging Markets high"]  # role: y_upper

# Data: quarterly revenue forecast ($M) by product line, 90% prediction interval around each
# series' own value. Replace this block with your own table, for example df = CSV.read("revenue.csv", DataFrame)
Random.seed!(42)
n_quarters = 24
quarter_idx = collect(1:n_quarters)
base_revenue = [18.0, 9.0, 5.0]     # starting quarterly revenue ($M)
trend        = [0.55, 0.65, 0.35]   # quarterly growth ($M)
noise_scale  = [0.9, 0.8, 0.6]
pi_base      = [0.6, 0.7, 0.9]      # starting half-width of the 90% interval ($M)
pi_growth    = [0.22, 0.30, 0.42]   # interval widening rate with forecast horizon

value = [base_revenue[i] .+ trend[i] .* (quarter_idx .- 1) .+ noise_scale[i] .* randn(n_quarters) for i in 1:3]
half = [pi_base[i] .+ pi_growth[i] .* sqrt.(quarter_idx .- 1) for i in 1:3]
df = DataFrame(
    QUARTER => ["Q$(mod1(q, 4))'$(24 + div(q - 1, 4))" for q in quarter_idx],
    [REVENUE[i] => value[i] for i in 1:3]...,
    [REVENUE_LOWER[i] => value[i] .- half[i] for i in 1:3]...,
    [REVENUE_UPPER[i] => value[i] .+ half[i] for i in 1:3]...,
)

# Plot: reads only df and the constants above
n_lines = length(REVENUE)
n_rows = nrow(df)
quarters = collect(1:n_rows)
quarter_labels = string.(df[!, QUARTER])
tick_idx = 1:4:n_rows
col(names) = hcat([coalesce.(df[!, n], NaN) for n in names]...)
cum_top = cumsum(col(REVENUE), dims = 2)
half_width = (col(REVENUE_UPPER) .- col(REVENUE_LOWER)) ./ 2
cum_baseline = hcat(zeros(n_rows), cum_top[:, 1:end-1])
band_lower = cum_top .- half_width
band_upper = cum_top .+ half_width

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "area-stacked-confidence · julia · makie · anyplot.ai",
    titlesize         = 20,
    titlecolor        = INK,
    xlabel            = QUARTER,
    ylabel            = "Revenue (\$M)",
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
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridvisible       = false,
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xminorgridvisible  = false,
    yminorgridvisible  = false,
    xticks             = (quarters[tick_idx], quarter_labels[tick_idx]),
    xticklabelrotation = 0.35,
)

# Stacked areas drawn first (55 % opacity), then confidence bands overlaid in
# the same color (40 % opacity) so both the half below and the half above the
# edge line stay visible against the layer, then boundary lines on top.
const LAYER_ALPHA = 0.55
const BAND_ALPHA  = 0.40
for i in 1:n_lines
    band!(ax, quarters, cum_baseline[:, i], cum_top[:, i];
          color = (IMPRINT_PALETTE[i], LAYER_ALPHA))
end
for i in 1:n_lines
    band!(ax, quarters, band_lower[:, i], band_upper[:, i];
          color = (IMPRINT_PALETTE[i], BAND_ALPHA))
end
for i in 1:n_lines
    lines!(ax, quarters, cum_top[:, i]; color = IMPRINT_PALETTE[i], linewidth = 2.5)
end

legend_elements = vcat(
    [PolyElement(color = (IMPRINT_PALETTE[i], LAYER_ALPHA)) for i in 1:n_lines],
    [PolyElement(color = (INK_SOFT, BAND_ALPHA))],
)
legend_labels = vcat(REVENUE, ["90% prediction interval"])
Legend(
    fig[1, 2], legend_elements, legend_labels;
    framevisible    = false,
    labelcolor      = INK,
    backgroundcolor = PAGE_BG,
)
colsize!(fig.layout, 1, Relative(0.8))

# --- Save -----------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
