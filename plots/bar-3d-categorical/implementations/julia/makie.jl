# anyplot.ai
# bar-3d-categorical: 3D Bar Chart for Categorical Comparison
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-08

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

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

# Value axis: ticks every 20 up to 100, wider steps once the data reaches past 100
tick_step = 20 * max(1, ceil(Int, value_range[2] / 100))
z_top = tick_step * ceil(value_range[2] / tick_step)

# View from the corner opposite the tall first row: the last category of both axes stands in front
view_azimuth = deg2rad(55)
view_elevation = deg2rad(35)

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
    zticks = 0:tick_step:z_top,
    limits = (0.4, length(product_names) + 0.6, 0.4, length(region_names) + 0.6, 0, z_top),
    azimuth = view_azimuth,
    elevation = view_elevation,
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

# Bars: each is a lid plus the two sides that face the viewer, drawn farthest to nearest.
# The lid takes exactly the colorbar colour of its value; the sides are that colour darkened in two steps.
bar_gap = 0.2
half = (1 - bar_gap) / 2
sx = cos(view_azimuth) > 0 ? 1 : -1   # side of the bar that faces the viewer along x
sy = sin(view_azimuth) > 0 ? 1 : -1   # ... and along y
depth = xpos .* cos(view_azimuth) .+ ypos .* sin(view_azimuth)

for k in sortperm(depth)
    cx, cy, h = xpos[k], ypos[k], values[k]
    lid = get(ANYPLOT_SEQ_MARKS, (h - value_range[1]) / (value_range[2] - value_range[1]))
    tone_x = weighted_color_mean(0.72, lid, RGBA(0, 0, 0, 1))
    tone_y = weighted_color_mean(0.52, lid, RGBA(0, 0, 0, 1))
    x0, x1 = cx - half, cx + half
    y0, y1 = cy - half, cy + half
    xs, ys = sx > 0 ? x1 : x0, sy > 0 ? y1 : y0
    faces = [
        (Point3f[(x0, y0, h), (x1, y0, h), (x1, y1, h), (x0, y1, h)], lid),
        (Point3f[(xs, y0, 0), (xs, y1, 0), (xs, y1, h), (xs, y0, h)], tone_x),
        (Point3f[(x0, ys, 0), (x1, ys, 0), (x1, ys, h), (x0, ys, h)], tone_y),
    ]
    for (corners, tone) in faces
        mesh!(ax, corners, [1 2 3; 1 3 4]; color = tone, shading = false)
        lines!(ax, vcat(corners, [corners[1]]); color = PAGE_BG, linewidth = 1.5)
    end
end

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

colsize!(fig.layout, 1, Aspect(1, 1.1))

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
