# anyplot.ai
# lollipop-grouped: Grouped Lollipop Chart
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-02

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens (Imprint palette) -------------------------------------
THEME = get(ENV, "ANYPLOT_THEME", "light")
PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
GRID_COLOR = RGBAf(INK.r, INK.g, INK.b, 0.15)

IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const REGION = "Region"                    # role: category
const PRODUCT_LINE = "Product line"        # role: series
const REVENUE = "Quarterly revenue (\$M)"  # role: value

# Data: replace this block with your own table, for example df = CSV.read("revenue.csv", DataFrame)
Random.seed!(42)
df = DataFrame(
    REGION => repeat(["North America", "Asia Pacific", "Europe", "Latin America"]; inner = 3),
    PRODUCT_LINE => repeat(["Software", "Hardware", "Services"], 4),
    REVENUE => [82.0, 61.0, 34.0, 91.0, 58.0, 22.0, 68.0, 69.0, 29.0, 37.0, 26.0, 15.0],
)

# Plot: reads only df and the constants above
product_lines = unique(df[!, PRODUCT_LINE])
n_series = length(product_lines)

# Regions sorted by total revenue, largest first, so the chart reveals the ranking
totals = combine(groupby(df, REGION), REVENUE => (v -> sum(skipmissing(v))) => :total)
regions = totals[sortperm(totals.total; rev = true), REGION]
n_regions = length(regions)

# Discrete Makie colormap from the Imprint palette: a series is colored by
# mapping its integer index through it (colorrange = (1, n_series))
series_colors = IMPRINT_PALETTE[mod1.(1:n_series, length(IMPRINT_PALETTE))]
series_cmap = cgrad(series_colors; categorical = true)

# Category band centers (top-to-bottom = first-to-last region) with a
# small side-by-side offset per series inside each band
category_y = collect(n_regions:-1:1)
offsets = [0.25 - 0.5 * (j - 1) / max(n_series - 1, 1) for j in 1:n_series]

fig = Figure(
    size = (1600, 900),
    fontsize = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title = "Quarterly Revenue by Region and Product Line · lollipop-grouped · julia · makie · anyplot.ai",
    titlesize = 20,
    titlecolor = INK,
    xlabel = REVENUE,
    xlabelsize = 16,
    xlabelcolor = INK,
    xticklabelsize = 14,
    xticklabelcolor = INK_SOFT,
    yticklabelsize = 16,
    yticklabelcolor = INK_SOFT,
    backgroundcolor = PAGE_BG,
    topspinevisible = false,
    rightspinevisible = false,
    leftspinecolor = INK_SOFT,
    bottomspinecolor = INK_SOFT,
    xtickcolor = INK_SOFT,
    ytickcolor = INK_SOFT,
    yticksvisible = false,
    xgridcolor = GRID_COLOR,
    ygridvisible = false,
    xminorgridvisible = false,
)
ax.yticks = (category_y, regions)
xlims!(ax, 0, maximum(skipmissing(df[!, REVENUE])) * 1.15)
ylims!(ax, 0.3, n_regions + 0.7)

for j in 1:n_series
    for i in 1:n_regions
        row = df[(df[!, REGION] .== regions[i]) .& (df[!, PRODUCT_LINE] .== product_lines[j]), :]
        isempty(row) && continue
        value = row[1, REVENUE]
        ismissing(value) && continue
        y = category_y[i] + offsets[j]
        lines!(
            ax, [0.0, value], [y, y];
            color = j, colormap = series_cmap, colorrange = (1, n_series),
            linewidth = 3,
        )
        scatter!(
            ax, [value], [y];
            color = [j], colormap = series_cmap, colorrange = (1, n_series),
            markersize = 26, strokewidth = 1.5, strokecolor = PAGE_BG,
        )
    end
end

# Manual legend: colormap-mapped marks expose no per-series solid color for
# axislegend to sample, so the swatches use the same Imprint palette slots
legend_elements = [
    MarkerElement(; color = series_colors[j], marker = :circle, markersize = 20)
    for j in 1:n_series
]
axislegend(
    ax, legend_elements, product_lines;
    position = :rb, framevisible = false, labelcolor = INK_SOFT, labelsize = 16,
)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
