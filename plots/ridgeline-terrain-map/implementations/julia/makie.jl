# anyplot.ai
# ridgeline-terrain-map: Ridge Map of Terrain from Stacked Elevation Profiles
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: pending | Created: 2026-12-24

using CairoMakie
using Colors
using DataFrames
using Printf
using Random
using Statistics

# Theme tokens
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const BRAND    = colorant"#009E73"  # Imprint palette position 1 — the one line color of the ridges

# Constants
const PEAK_RISE = 16 # the highest summit rises this many profile spacings above its baseline

# Columns: set these to your table's column names
const EAST = "Distance east (km)"     # role: x_km
const NORTH = "Distance north (km)"   # role: y_km
const ELEVATION = "Elevation (m)"     # role: elevation_m

# Data: replace this block with your own table, for example df = CSV.read("terrain.csv", DataFrame)
Random.seed!(42)
xs = range(0, 80; length = 320)
ys = range(0, 36; length = 64)
peaks = [  # (east km, north km, height m, spread east km, spread north km)
    (25.0, 21.0, 2350.0, 6.0, 4.0),   # western massif
    (51.0, 20.0, 2150.0, 6.5, 4.5),   # eastern massif, the freight pass runs through the saddle between
    (14.0, 13.0, 850.0, 4.5, 3.5),
    (61.0, 25.0, 1150.0, 5.0, 4.0),
    (38.0, 26.0, 900.0, 7.0, 3.0),
]
waves = [(randn() * 0.3, randn() * 0.3, 2π * rand(), 15 + 25 * rand()) for _ in 1:6]
terrain(x, y) =
    700 * exp(-((x - 40) / 27)^2 - ((y - 18) / 11)^2) - 260 +
    sum(h * exp(-((x - cx) / sx)^2 - ((y - cy) / sy)^2) for (cx, cy, h, sx, sy) in peaks) +
    sum(a * sin(kx * x + ky * y + p) for (kx, ky, p, a) in waves) -
    320 * exp(-((x - 38) / 4.5)^2 - ((y - 13) / 2.6)^2)   # basin of the reservoir
elev = [terrain(x, y) for x in xs, y in ys]
rim = [hypot((x - 38) / 5.5, (y - 13) / 3.4) for x in xs, y in ys]
lake_level = median(elev[rim .< 1])   # flood the lower half of the basin
# a smooth bowl floor that climbs from the water level outwards, so the land never falls below the lake near its shore
bowl = [(lake_level + 330 * max(r - 1, 0)) * exp(-(max(r - 1, 0) / 1.8)^4) - 800 * (1 - exp(-(max(r - 1, 0) / 1.8)^4)) for r in rim]
shore_land = [0.5 * (e + b + sqrt((e - b)^2 + 25^2)) for (e, b) in zip(elev, bowl)]   # smooth maximum of terrain and bowl
elev = ifelse.((rim .< 1) .& (shore_land .< lake_level + 20), lake_level, shore_land)   # flood the basin floor, keep the land smooth
df = DataFrame(
    EAST => repeat(collect(xs), length(ys)),
    NORTH => repeat(collect(ys); inner = length(xs)),
    ELEVATION => [e > 0 ? round(e) : missing for e in vec(elev)],
)

# Plot: reads only df and the constants above
placed = dropmissing(df, [EAST, NORTH])                       # a point needs its position; a missing elevation is sea
profiles = sort(unique(placed[!, NORTH]); rev = true)           # north first, so southern ridges are drawn on top
spacing = length(profiles) > 1 ? minimum(-diff(profiles)) : 1.0
top_km = maximum(skipmissing(placed[!, ELEVATION]); init = 1.0) / 1000
exaggeration = round(PEAK_RISE * spacing / top_km; digits = 1)   # page km per km of height, page aspect is 1:1

title = "Kestrel Pass · ridgeline-terrain-map · julia · makie · anyplot.ai"
fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)
ax = Axis(
    fig[1, 1];
    title = title,
    titlesize = round(Int, 20 * min(1, 67 / length(title))),
    titlecolor = INK,
    titlegap = 14,
    backgroundcolor = PAGE_BG,
    aspect = DataAspect(),
)
hidedecorations!(ax)
hidespines!(ax)

# Split a profile at missing values, so the line stops at the coast and nothing is drawn over the sea
split_runs(v) = begin
    runs = UnitRange{Int}[]
    start = 0
    for (i, e) in enumerate(v)
        if !ismissing(e) && start == 0
            start = i
        elseif ismissing(e) && start > 0
            push!(runs, start:(i - 1))
            start = 0
        end
    end
    start > 0 && push!(runs, start:length(v))
    runs
end

for yv in profiles
    rows = sort(placed[placed[!, NORTH] .== yv, :], EAST)
    x = rows[!, EAST]
    z = rows[!, ELEVATION]
    for r in split_runs(z)
        ridge = yv .+ exaggeration .* Float64.(z[r]) ./ 1000
        band!(ax, x[r], fill(yv, length(r)), ridge; color = PAGE_BG)
        lines!(ax, x[r], ridge; color = BRAND, linewidth = 1.6)
    end
end

note = @sprintf(
    "Invented landscape: two massifs, the Kestrel Pass between them and a lake to the south, computed from Gaussian peaks and smooth noise.\nVertical exaggeration %.1f× — 1 km of height is drawn %.1f times as long as 1 km from west to east.",
    exaggeration, exaggeration,
)
Label(fig[2, 1], note; fontsize = 14, color = INK_SOFT, halign = :left, justification = :left, tellwidth = false)
rowgap!(fig.layout, 1, 6)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
