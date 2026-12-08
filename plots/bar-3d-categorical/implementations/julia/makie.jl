# anyplot.ai
# bar-3d-categorical: 3D Bar Chart for Categorical Comparison
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 83/100 | Updated: 2026-12-08

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Imprint continuous ramp for marks (bars on the page), per theme
const ANYPLOT_SEQ_MARKS = THEME == "light" ?
    cgrad([colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.687, 1.0]) :
    cgrad([colorant"#6F7E20", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.21, 1.0])

# Columns: set these to your table's column names
const PRODUCT = "Product Category"   # role: x_category
const REGION = "Region"              # role: y_category
const REVENUE = "Revenue (\$k)"      # role: value

# Data: replace this block with your own table, for example df = CSV.read("revenue.csv", DataFrame)
Random.seed!(42)
products = ["Electronics", "Apparel", "Home & Garden", "Sports", "Books"]
regions = ["North", "South", "East", "West"]
base_revenue = [82.0, 61.0, 48.0, 55.0, 39.0]
region_factor = [1.15, 0.85, 1.00, 0.95]
cells = [(i, j) for i in eachindex(products) for j in eachindex(regions)]
df = DataFrame(
    PRODUCT => [products[i] for (i, j) in cells],
    REGION => [regions[j] for (i, j) in cells],
    REVENUE => [base_revenue[i] * region_factor[j] + randn() * 4 for (i, j) in cells],
)

# Plot: reads only df and the constants above
rows = dropmissing(df, [PRODUCT, REGION, REVENUE])
product_names = unique(rows[!, PRODUCT])
region_names = unique(rows[!, REGION])
xpos = [findfirst(==(p), product_names) for p in rows[!, PRODUCT]]
ypos = [findfirst(==(r), region_names) for r in rows[!, REGION]]
values = Float64.(rows[!, REVENUE])
value_range = extrema(values)

fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)

ax = Axis3(
    fig[1, 1];
    title = "bar-3d-categorical · julia · makie · anyplot.ai",
    titlesize = 20,
    titlecolor = INK,
    xlabel = PRODUCT,
    ylabel = REGION,
    zlabel = REVENUE,
    xlabelsize = 16,
    ylabelsize = 16,
    zlabelsize = 16,
    xlabelcolor = INK,
    ylabelcolor = INK,
    zlabelcolor = INK,
    xticklabelsize = 14,
    yticklabelsize = 14,
    zticklabelsize = 14,
    xticklabelcolor = INK_SOFT,
    yticklabelcolor = INK_SOFT,
    zticklabelcolor = INK_SOFT,
    xticks = (eachindex(product_names), product_names),
    yticks = (eachindex(region_names), region_names),
    azimuth = deg2rad(235),
    elevation = deg2rad(42),
    backgroundcolor = PAGE_BG,
    xypanelcolor = PAGE_BG,
    xzpanelcolor = PAGE_BG,
    yzpanelcolor = PAGE_BG,
    xgridcolor = RGBAf(INK.r, INK.g, INK.b, 0.15),
    ygridcolor = RGBAf(INK.r, INK.g, INK.b, 0.15),
    zgridcolor = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xspinecolor_1 = INK_SOFT, xspinecolor_2 = INK_SOFT, xspinecolor_3 = INK_SOFT,
    yspinecolor_1 = INK_SOFT, yspinecolor_2 = INK_SOFT, yspinecolor_3 = INK_SOFT,
    zspinecolor_1 = INK_SOFT, zspinecolor_2 = INK_SOFT, zspinecolor_3 = INK_SOFT,
    xlabeloffset = 70,
    ylabeloffset = 70,
    aspect = (1.3, 1, 0.7),
    protrusions = 70,
)

# Bar bases sit on a unit grid; a footprint below 1 leaves a gap between neighbours for depth cues
bar_gap = 0.2
meshscatter!(
    ax,
    Point3f.(xpos .- (1 - bar_gap) / 2, ypos .- (1 - bar_gap) / 2, 0);
    marker = Rect3(Point3f(0, 0, 0), Vec3f(1, 1, 1)),
    markersize = Vec3f.(1 - bar_gap, 1 - bar_gap, values),
    color = values,
    colormap = ANYPLOT_SEQ_MARKS,
    colorrange = value_range,
    # Flat per-value colour: directional lighting on adjacent instanced faces creases tall bars
    shading = NoShading,
)

Colorbar(
    fig[1, 2];
    limits = value_range,
    colormap = ANYPLOT_SEQ_MARKS,
    label = REVENUE,
    labelsize = 16,
    ticklabelsize = 14,
    labelcolor = INK,
    ticklabelcolor = INK_SOFT,
    tickcolor = INK_SOFT,
)
colsize!(fig.layout, 1, Relative(0.85))

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
