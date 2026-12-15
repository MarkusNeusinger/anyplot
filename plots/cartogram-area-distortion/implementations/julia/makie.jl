# anyplot.ai
# cartogram-area-distortion: Cartogram with Area Distortion by Data Value
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: pending | Updated: 2026-12-15

using CairoMakie
using Colors
using DataFrames

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED   = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"

# Imprint palette — positions 1–4 for four US census regions
const REGION_COLORS = [
    colorant"#009E73",  # Northeast — brand green
    colorant"#C475FD",  # South     — lavender
    colorant"#4467A3",  # Midwest   — blue
    colorant"#BD8233",  # West      — ochre
]

# Columns: set these to your table's column names
const STATE = "State"                       # role: label
const LON = "Longitude"                     # role: x
const LAT = "Latitude"                      # role: y
const POPULATION = "Population (millions)"  # role: value
const REGION = "Census region"              # role: group

# Data: replace this block with your own table, for example df = CSV.read("states.csv", DataFrame)
# US states: (abbreviation, longitude, latitude, population_millions, region_index)
# Alaska and Hawaii repositioned to lower-left corner for display
const STATE_DATA = [
    ("AL", -86.7,  32.7, 5.03,  2),
    ("AK", -127.0, 26.5, 0.73,  4),
    ("AZ", -111.7, 34.3, 7.15,  4),
    ("AR", -92.4,  34.9, 3.01,  2),
    ("CA", -119.7, 37.2, 39.54, 4),
    ("CO", -105.5, 39.0, 5.77,  4),
    ("CT", -72.7,  41.6, 3.60,  1),
    ("DE", -75.5,  39.0, 0.99,  2),
    ("FL", -81.5,  28.1, 21.54, 2),
    ("GA", -83.4,  32.7, 10.71, 2),
    ("HI", -120.5, 24.0, 1.44,  4),
    ("ID", -114.5, 44.4, 1.83,  4),
    ("IL", -89.2,  40.1, 12.81, 3),
    ("IN", -86.3,  40.3, 6.79,  3),
    ("IA", -93.1,  42.1, 3.19,  3),
    ("KS", -98.4,  38.5, 2.94,  3),
    ("KY", -84.3,  37.5, 4.51,  2),
    ("LA", -91.8,  31.2, 4.65,  2),
    ("ME", -69.2,  45.4, 1.36,  1),
    ("MD", -76.6,  39.0, 6.18,  2),
    ("MA", -71.5,  42.2, 7.03,  1),
    ("MI", -85.6,  44.3, 10.08, 3),
    ("MN", -94.3,  46.4, 5.71,  3),
    ("MS", -89.7,  32.7, 2.96,  2),
    ("MO", -92.3,  38.5, 6.15,  3),
    ("MT", -110.5, 46.9, 1.08,  4),
    ("NE", -99.9,  41.5, 1.96,  3),
    ("NV", -116.9, 39.5, 3.10,  4),
    ("NH", -71.6,  43.7, 1.38,  1),
    ("NJ", -74.4,  40.0, 9.29,  1),
    ("NM", -106.1, 34.4, 2.12,  4),
    ("NY", -75.4,  42.9, 20.20, 1),
    ("NC", -79.4,  35.6, 10.44, 2),
    ("ND", -100.5, 47.5, 0.78,  3),
    ("OH", -82.8,  40.4, 11.80, 3),
    ("OK", -97.5,  35.5, 3.96,  2),
    ("OR", -120.5, 43.9, 4.24,  4),
    ("PA", -77.2,  40.9, 13.00, 1),
    ("RI", -71.4,  41.7, 1.10,  1),
    ("SC", -80.9,  33.8, 5.12,  2),
    ("SD", -100.2, 44.4, 0.89,  3),
    ("TN", -86.7,  35.9, 6.91,  2),
    ("TX", -99.3,  31.5, 29.15, 2),
    ("UT", -111.1, 39.5, 3.27,  4),
    ("VT", -72.7,  44.0, 0.64,  1),
    ("VA", -78.5,  37.5, 8.63,  2),
    ("WA", -120.7, 47.4, 7.71,  4),
    ("WV", -80.7,  38.9, 1.79,  2),
    ("WI", -89.8,  44.5, 5.89,  3),
    ("WY", -107.6, 43.0, 0.58,  4),
]

const REGION_NAMES = ["Northeast", "South", "Midwest", "West"]
df = DataFrame(
    STATE => [s[1] for s in STATE_DATA],
    LON => Float64[s[2] for s in STATE_DATA],
    LAT => Float64[s[3] for s in STATE_DATA],
    POPULATION => Float64[s[4] for s in STATE_DATA],
    REGION => [REGION_NAMES[s[5]] for s in STATE_DATA],
)

# Plot: reads only df and the constants above
abbrevs = df[!, STATE]
pops    = df[!, POPULATION]
regions = [r for r in REGION_NAMES if r in df[!, REGION]]  # keeps the Imprint order
colors  = [REGION_COLORS[findfirst(==(r), regions)] for r in df[!, REGION]]

# Projection: scale longitude by cos(mid-latitude) so a circle in data units is round on screen
lat_mid = (minimum(df[!, LAT]) + maximum(df[!, LAT])) / 2
x_scale = cosd(lat_mid)
xs = df[!, LON] .* x_scale
ys = copy(df[!, LAT])

# Dorling cartogram: circle area is proportional to population, radius in data units
radius_scale = 0.58
radii        = radius_scale .* sqrt.(pops)

# Relaxation: push overlapping circles apart, with a weak pull back to each state's true position
home_x, home_y = copy(xs), copy(ys)
gap = 0.08
for it in 1:600
    for i in eachindex(xs), j in (i + 1):length(xs)
        dx, dy = xs[j] - xs[i], ys[j] - ys[i]
        d = max(hypot(dx, dy), 1e-6)
        overlap = radii[i] + radii[j] + gap - d
        if overlap > 0
            wi = radii[j]^2 / (radii[i]^2 + radii[j]^2)  # the smaller circle moves more
            xs[i] -= dx / d * overlap * wi
            ys[i] -= dy / d * overlap * wi
            xs[j] += dx / d * overlap * (1 - wi)
            ys[j] += dy / d * overlap * (1 - wi)
        end
    end
    if it <= 300
        xs .+= 0.02 .* (home_x .- xs)
        ys .+= 0.02 .* (home_y .- ys)
    end
end

# Label color follows the fill: the darker or lighter ink, whichever contrasts more
lum(c) = 0.2126 * c.r^2.2 + 0.7152 * c.g^2.2 + 0.0722 * c.b^2.2
const LABEL_DARK  = colorant"#1A1A17"
const LABEL_LIGHT = colorant"#FFFDF6"
label_colors = [(lum(c) + 0.05) / (lum(LABEL_DARK) + 0.05) > (lum(LABEL_LIGHT) + 0.05) / (lum(c) + 0.05) ? LABEL_DARK : LABEL_LIGHT for c in colors]

# Figure
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "cartogram-area-distortion · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = "Longitude (approximate position)",
    ylabel             = LAT,
    xlabelsize         = 14,
    ylabelsize         = 14,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xticklabelsize     = 12,
    yticklabelsize     = 12,
    xticks             = ((-120:10:-70) .* x_scale, ["$(-l)°W" for l in -120:10:-70]),
    yticks             = (25:5:50, ["$(l)°N" for l in 25:5:50]),
    aspect             = DataAspect(),
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    xgridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
)

poly!(ax, [Circle(Point2f(x, y), r) for (x, y, r) in zip(xs, ys, radii)];
    color       = colors,
    strokecolor = PAGE_BG,
    strokewidth = 1.5,
)
text!(ax, xs, ys;
    text     = abbrevs,
    align    = (:center, :center),
    fontsize = 12,
    font     = :bold,
    color    = label_colors,
)

# Size key: nested reference circles drawn with the same area rule as the states
key_pops = [1.0, 10.0, 30.0]
key_r    = radius_scale .* sqrt.(key_pops)
key_x    = minimum(xs) + 14.0
key_base = minimum(ys .- radii) - 0.2
for (r, p) in zip(key_r, key_pops)
    poly!(ax, Circle(Point2f(key_x, key_base + r), r); color = :transparent, strokecolor = INK_SOFT, strokewidth = 1.5)
    lines!(ax, [key_x, key_x + key_r[end] + 0.8], [key_base + 2r, key_base + 2r]; color = INK_MUTED, linewidth = 0.8)
    text!(ax, key_x + key_r[end] + 1.0, key_base + 2r; text = "$(Int(p))M", align = (:left, :center), fontsize = 12, color = INK_SOFT)
end
text!(ax, key_x, key_base - 0.5; text = "Circle area = population",
    align = (:center, :top), fontsize = 12, color = INK)

xlims!(ax, minimum(xs .- radii) - 0.8, maximum(xs .+ radii) + 0.8)
ylims!(ax, key_base - 2.2, maximum(ys .+ radii) + 0.8)

# Right panel: reference map and census region legend
right_grid = fig[1, 2] = GridLayout()

ref_ax = Axis(
    right_grid[1, 1];
    title              = "Reference map: true positions",
    titlesize          = 13,
    titlecolor         = INK,
    aspect             = DataAspect(),
    backgroundcolor    = PAGE_BG,
    topspinecolor      = INK_MUTED,
    rightspinecolor    = INK_MUTED,
    leftspinecolor     = INK_MUTED,
    bottomspinecolor   = INK_MUTED,
    xticksvisible      = false,
    yticksvisible      = false,
    xticklabelsvisible = false,
    yticklabelsvisible = false,
    xgridvisible       = false,
    ygridvisible       = false,
)
scatter!(ref_ax, home_x, home_y;
    color       = colors,
    markersize  = 10.0,
    strokecolor = PAGE_BG,
    strokewidth = 0.8,
)

Legend(
    right_grid[2, 1],
    [MarkerElement(color = REGION_COLORS[i], marker = :circle, markersize = 18) for i in eachindex(regions)],
    regions,
    REGION;
    titlesize       = 14,
    titlecolor      = INK,
    labelsize       = 13,
    labelcolor      = INK_SOFT,
    framevisible    = true,
    framecolor      = INK_SOFT,
    backgroundcolor = ELEVATED_BG,
    padding         = (12, 12, 12, 12),
    rowgap          = 8,
)

Label(
    fig[2, 1:2];
    text     = "Dorling cartogram of the 2020 US Census: circles sit near each state's center and are nudged apart only where they overlap. Alaska and Hawaii are repositioned.",
    fontsize = 12,
    color    = INK_MUTED,
    halign   = :left,
)

colsize!(fig.layout, 2, Fixed(360))
rowsize!(right_grid, 1, Auto())

save("plot-$(THEME).png", fig; px_per_unit = 2)
