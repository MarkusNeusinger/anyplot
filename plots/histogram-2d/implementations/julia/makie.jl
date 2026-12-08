# anyplot.ai
# histogram-2d: 2D Histogram Heatmap
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-08

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Imprint sequential ramp for filled cells (fields stops)
const ANYPLOT_SEQ_FIELDS = THEME == "light" ?
    cgrad([colorant"#66E2B2", colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.369, 0.803, 1.0]) :
    cgrad([colorant"#404C02", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.487, 1.0])

# Constants
const N_BINS = 32  # bins per axis

# Columns: set these to your table's column names
const EQUITY = "Equity Daily Return (%)"  # role: x
const BOND = "Bond Daily Return (%)"      # role: y

# Data: replace this block with your own table, for example df = CSV.read("returns.csv", DataFrame)
Random.seed!(42)
n_points = 20_000
correlation = 0.65
z1 = randn(n_points)
z2 = randn(n_points)
df = DataFrame(
    EQUITY => z1 .* 1.4,
    BOND => (correlation .* z1 .+ sqrt(1 - correlation^2) .* z2) .* 0.6 .+ 0.05,
)

# Plot: reads only df and the constants above
rows = dropmissing(df, [EQUITY, BOND])
x = rows[!, EQUITY]
y = rows[!, BOND]

# Rectangular bins on a regular grid
x_edges = range(minimum(x), maximum(x), length = N_BINS + 1)
y_edges = range(minimum(y), maximum(y), length = N_BINS + 1)
counts = zeros(Int, N_BINS, N_BINS)
for i in eachindex(x)
    xi = clamp(searchsortedlast(x_edges, x[i]), 1, N_BINS)
    yi = clamp(searchsortedlast(y_edges, y[i]), 1, N_BINS)
    counts[xi, yi] += 1
end
x_centers = (x_edges[1:end-1] .+ x_edges[2:end]) ./ 2
y_centers = (y_edges[1:end-1] .+ y_edges[2:end]) ./ 2

# Empty bins render as page background instead of the colormap's low end
counts_display = Float64.(counts)
counts_display[counts_display .== 0] .= NaN

title_str = "histogram-2d · julia · makie · anyplot.ai"

fig = Figure(size = (1200, 1200), fontsize = 14, backgroundcolor = PAGE_BG)

Label(fig[1, 1:3], title_str; fontsize = 20, color = INK, font = :bold)

ax_top = Axis(fig[2, 1]; backgroundcolor = PAGE_BG)

ax_main = Axis(
    fig[3, 1];
    xlabel = EQUITY,
    ylabel = BOND,
    xlabelcolor = INK,
    ylabelcolor = INK,
    xticklabelcolor = INK_SOFT,
    yticklabelcolor = INK_SOFT,
    xtickcolor = INK_SOFT,
    ytickcolor = INK_SOFT,
    backgroundcolor = PAGE_BG,
    topspinevisible = false,
    rightspinevisible = false,
    leftspinecolor = INK_SOFT,
    bottomspinecolor = INK_SOFT,
    xgridvisible = false,
    ygridvisible = false,
    xlabelsize = 14,
    ylabelsize = 14,
    xticklabelsize = 14,
    yticklabelsize = 14,
)

ax_right = Axis(fig[3, 2]; backgroundcolor = PAGE_BG)

linkxaxes!(ax_top, ax_main)
linkyaxes!(ax_right, ax_main)

hist!(ax_top, x; bins = x_edges, color = IMPRINT_PALETTE[1])
# Log color scale reveals structure in the sparse outer lobes
hm = heatmap!(
    ax_main,
    x_centers,
    y_centers,
    counts_display;
    colormap = ANYPLOT_SEQ_FIELDS,
    nan_color = PAGE_BG,
    colorscale = log10,
)
hist!(ax_right, y; bins = y_edges, direction = :x, color = IMPRINT_PALETTE[1])

hidedecorations!(ax_top)
hidespines!(ax_top)
hidedecorations!(ax_right)
hidespines!(ax_right)

Colorbar(
    fig[3, 3],
    hm;
    label = "Count (log scale)",
    ticks = ([1, 3, 10, 30, 100], ["1", "3", "10", "30", "100"]),
    labelcolor = INK,
    ticklabelcolor = INK_SOFT,
    tickcolor = INK_SOFT,
    labelsize = 14,
    ticklabelsize = 14,
)

rowsize!(fig.layout, 2, Relative(0.16))
colsize!(fig.layout, 2, Relative(0.16))
colsize!(fig.layout, 3, Relative(0.05))
rowgap!(fig.layout, 8)
colgap!(fig.layout, 8)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
