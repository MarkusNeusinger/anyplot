# anyplot.ai
# bubble-packed: Basic Packed Bubble Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette: all eight positions, one per group in order
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const COUNTRY    = "Country"               # role: label
const POPULATION = "Population 2023 (M)"   # role: value
const CONTINENT  = "Continent"             # role: group

# Data: replace this block with your own table, for example df = CSV.read("population.csv", DataFrame)
Random.seed!(42)
df = DataFrame(
    COUNTRY => [
        "India", "China", "USA", "Indonesia", "Pakistan",
        "Nigeria", "Brazil", "Bangladesh", "Russia", "Ethiopia",
        "Mexico", "Japan", "Philippines", "Egypt", "DR Congo",
        "Vietnam", "Iran", "Turkey", "Germany", "Thailand",
        "UK", "France", "Tanzania", "S. Africa", "Italy",
        "Kenya", "Myanmar", "Colombia", "S. Korea", "Sudan",
    ],
    POPULATION => Float64[
        1438, 1411, 337, 281, 248,
        228, 211, 171, 144, 129,
        130, 125, 117, 115, 106,
        100, 91, 85, 83, 72,
        69, 69, 67, 63, 59,
        55, 54, 52, 52, 50,
    ],
    CONTINENT => [
        "Asia", "Asia", "Americas", "Asia", "Asia",
        "Africa", "Americas", "Asia", "Europe", "Africa",
        "Americas", "Asia", "Asia", "Africa", "Africa",
        "Asia", "Asia", "Asia", "Europe", "Asia",
        "Europe", "Europe", "Africa", "Africa", "Europe",
        "Africa", "Asia", "Americas", "Asia", "Africa",
    ],
)

# Plot: reads only df and the constants above
rows   = dropmissing(df, [COUNTRY, POPULATION, CONTINENT])
labels = string.(rows[!, COUNTRY])
values = Float64.(rows[!, POPULATION])
groups = string.(rows[!, CONTINENT])
n      = length(labels)

group_names     = sort(unique(groups))
group_color_map = Dict(name => IMPRINT_PALETTE[i] for (i, name) in enumerate(group_names))
circle_colors   = [group_color_map[g] for g in groups]
FILL_ALPHA      = 0.88

# Radii: circle area proportional to the value
max_radius = 118.0
radii = max_radius .* sqrt.(values ./ maximum(values))

# Initial positions: random spread scaled to expected packed area
init_spread = sqrt(sum(radii .^ 2)) * 0.55
positions_x = randn(n) .* init_spread
positions_y = randn(n) .* init_spread

# Force-directed circle packing: repel overlapping pairs, attract toward center
pad = 3.0
for _ in 1:6000
    for i in 1:n
        for j in (i + 1):n
            dx   = positions_x[i] - positions_x[j]
            dy   = positions_y[i] - positions_y[j]
            dist = sqrt(dx^2 + dy^2)
            min_d = radii[i] + radii[j] + pad
            if dist < min_d
                if dist < 1.0e-8
                    θr   = 2π * rand()
                    dx, dy = cos(θr), sin(θr)
                    dist  = 1.0
                end
                push_amt = (min_d - dist) / dist * 0.5
                positions_x[i] += dx * push_amt
                positions_y[i] += dy * push_amt
                positions_x[j] -= dx * push_amt
                positions_y[j] -= dy * push_amt
            end
        end
        positions_x[i] *= 0.9988
        positions_y[i] *= 0.9988
    end
end

# Center the cluster on the canvas after simulation
positions_x .-= sum(positions_x) / n
positions_y .-= sum(positions_y) / n

# Square axis limits that contain all circles with margin
margin   = 28.0
x_min    = minimum(positions_x .- radii) - margin
x_max    = maximum(positions_x .+ radii) + margin
y_min    = minimum(positions_y .- radii) - margin
y_max    = maximum(positions_y .+ radii) + margin
plot_cx  = (x_min + x_max) / 2
plot_cy  = (y_min + y_max) / 2
half_ext = max(x_max - x_min, y_max - y_min) / 2

# Title: 66 chars, within the 67-char baseline
title_str  = "World Population 2023 · bubble-packed · julia · makie · anyplot.ai"
title_size = max(14, round(Int, 22 * min(1.0, 67.0 / length(title_str))))

# Figure: square 1200×1200 × px_per_unit=2 → 2400×2400 PNG
fig = Figure(
    size            = (1200, 1200),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = title_str,
    subtitle           = "The 30 most populous countries · Source: World Bank",
    subtitlesize       = 18.0f0,
    subtitlecolor      = INK_SOFT,
    titlesize          = Float32(title_size),
    titlecolor         = INK,
    backgroundcolor    = PAGE_BG,
    aspect             = DataAspect(),
    topspinevisible    = false,
    bottomspinevisible = false,
    leftspinevisible   = false,
    rightspinevisible  = false,
    xgridvisible       = false,
    ygridvisible       = false,
    xticksvisible      = false,
    yticksvisible      = false,
    xticklabelsvisible = false,
    yticklabelsvisible = false,
)

xlims!(ax, plot_cx - half_ext, plot_cx + half_ext)
ylims!(ax, plot_cy - half_ext, plot_cy + half_ext)

# Packed circles
for i in 1:n
    poly!(ax, Circle(Point2f(positions_x[i], positions_y[i]), Float32(radii[i]));
        color = (circle_colors[i], FILL_ALPHA), strokewidth = 1.5, strokecolor = INK_SOFT)
end

# Labels inside circles (contrast-matched text, scaled to circle size)
for i in 1:n
    r = radii[i]
    # Name size follows the circle, capped so the name's width fits inside it
    fit = 1.7 * r / (0.55 * length(labels[i]))
    name_fs = min(clamp(r / 4.0, 10.0, 30.0), fit)
    # Dark text on light fills (lavender, ochre), white on dark fills (green, blue)
    fill = circle_colors[i]
    on_light = 0.299 * red(fill) + 0.587 * green(fill) + 0.114 * blue(fill) > 0.5
    label_rgb = on_light ? colorant"#1A1A17" : colorant"#FFFFFF"
    if r >= 55
        fs = round(Int, name_fs)
        # Name shifted up to make room for the value below it
        text!(ax, positions_x[i], positions_y[i] + r * 0.18;
            text     = labels[i],
            align    = (:center, :center),
            fontsize = Float32(fs),
            color    = label_rgb,
        )
        pop_str = values[i] >= 1000 ?
            string(round(values[i] / 1000; digits=2)) * "B" :
            string(round(Int, values[i])) * "M"
        text!(ax, positions_x[i], positions_y[i] - r * 0.18;
            text     = pop_str,
            align    = (:center, :center),
            fontsize = Float32(clamp(round(Int, fs * 0.8), 12, 22)),
            color    = RGBAf(red(label_rgb), green(label_rgb), blue(label_rgb), 0.9f0),
        )
    else
        text!(ax, positions_x[i], positions_y[i];
            text     = labels[i],
            align    = (:center, :center),
            fontsize = Float32(name_fs),
            color    = label_rgb,
        )
    end
end

# Continent legend: horizontal, below the chart; swatches use the circles' fill alpha
legend_entries = [PolyElement(color = (group_color_map[g], FILL_ALPHA), strokecolor = INK_SOFT, strokewidth = 1.0)
                  for g in group_names]
Legend(
    fig[2, 1],
    legend_entries,
    group_names;
    orientation     = :horizontal,
    tellwidth       = false,
    tellheight      = true,
    framevisible    = false,
    labelcolor      = INK,
    backgroundcolor = ELEVATED_BG,
    labelsize       = 14.0f0,
    padding         = (14, 14, 8, 8),
)

rowgap!(fig.layout, 6)

save("plot-$(THEME).png", fig; px_per_unit = 2)
