# anyplot.ai
# area-mountain-panorama: Mountain Panorama Profile with Labeled Peaks
# Library: makie 0.24.16 | Julia 1.13.3
# Quality: pending | Updated: 2026-11-08

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
# Dark theme: near-black silhouette against a lifted dusk-blue sky (about 3.5:1)
const SKY_BG   = THEME == "light" ? colorant"#B8D8EF" : colorant"#4A6A96"
const MTN_FILL = THEME == "light" ? colorant"#262623" : colorant"#0B0F14"
const BRAND    = colorant"#009E73"  # Imprint palette position 1

# Constants
const ANCHOR = "Matterhorn"  # summit the panorama emphasizes
# Label heights above the highest summit; peaks cycle through three staggered levels
const LABEL_OFFSETS = [156.0, 376.0, 596.0]
const LABEL_LEVEL_PATTERN = [2, 3, 1, 2, 1, 3, 2, 1, 3, 1, 2, 3, 1, 2, 3, 1]

# Columns: set these to your table's column names
const ANGLE = "Viewing angle (schematic, clockwise from SE)"  # role: angle_deg
const ELEVATION = "Elevation (m)"                              # role: elevation_m
const PEAK = "Summit"                                          # role: peak

# Data: replace this block with your own table, for example df = CSV.read("skyline.csv", DataFrame)
Random.seed!(42)
# Summits: (position, elevation_m, name, left_flank, right_flank), in the real clockwise
# sweep seen from Gornergrat (SE → S → W → N → E); horizontal spacing is schematic
summits = [
    (  4.0, 4634.0, "Monte Rosa",      9.0, 10.0),
    ( 16.0, 4527.0, "Liskamm",         8.0,  8.0),
    ( 26.0, 4223.0, "Castor",          6.0,  5.0),
    ( 34.0, 4092.0, "Pollux",          5.0,  7.0),
    ( 46.0, 4164.0, "Breithorn",       8.0,  7.0),
    ( 72.0, 4478.0, "Matterhorn",      4.0,  5.5),
    ( 98.0, 4358.0, "Dent Blanche",   10.0,  7.0),
    (108.0, 4063.0, "Ober Gabelhorn",  6.0,  6.0),
    (120.0, 4221.0, "Zinalrothorn",    7.0,  6.0),
    (132.0, 4506.0, "Weisshorn",       9.0,  8.0),
    (150.0, 4545.0, "Dom",             7.0,  4.0),
    (155.0, 4491.0, "Täschhorn",       4.0,  6.0),
    (164.0, 4206.0, "Alphubel",        6.0,  6.0),
    (172.0, 4027.0, "Allalinhorn",     5.0,  5.0),
    (181.0, 4199.0, "Rimpfischhorn",   6.0,  5.0),
    (190.0, 4190.0, "Strahlhorn",      5.0,  8.0),
]
# Unnamed sub-peaks and cols; the anchor horn is the steepest, narrowest summit,
# isolated by deep notches on both sides, with a Hörnli shoulder on its right flank
subpeaks = [
    ( 53.0, 3880.0, 4.0, 5.0),
    ( 60.0, 3350.0, 4.0, 5.0),
    ( 75.0, 3800.0, 1.0, 3.0),
    ( 84.0, 3560.0, 5.0, 5.0),
    ( 90.0, 3720.0, 5.0, 6.0),
    (141.0, 3700.0, 5.0, 5.0),
]
valley_floor = 2780.0
n_samples = 1600
angle = collect(LinRange(-6.0, 197.0, n_samples))

# Ridgeline = max over asymmetric tent functions (sharp apex, linear flanks)
tents = vcat([(pa, pe, lw, rw) for (pa, pe, _, lw, rw) in summits], subpeaks)
elevation = [maximum(
                 a - pa <= -lw || a - pa >= rw ? valley_floor :
                 a < pa ? valley_floor + (pe - valley_floor) * (a - pa + lw) / lw :
                          pe - (pe - valley_floor) * (a - pa) / rw
                 for (pa, pe, lw, rw) in tents)
             for a in angle]

# Irregular rocky jaggedness, damped near summits to preserve sharp apexes
jitter = 30.0 .* (rand(n_samples) .- 0.5)
for (pa, _, _, _, _) in summits
    for i in eachindex(angle)
        d = abs(angle[i] - pa)
        d < 3.0 && (jitter[i] *= d / 3.0)
    end
end
elevation .+= jitter

# Restore exact summit elevations after jitter, and name the apex sample
peak = fill("", n_samples)
for (pa, pe, name, _, _) in summits
    apex = argmin(abs.(angle .- pa))
    elevation[apex] = pe
    peak[apex] = name
end
elevation = max.(elevation, valley_floor)

df = DataFrame(ANGLE => angle, ELEVATION => elevation, PEAK => peak)

# Plot: reads only df and the constants above
rows = dropmissing(df, [ANGLE, ELEVATION])
x_lo, x_hi = extrema(rows[!, ANGLE])
y_min, y_max = extrema(rows[!, ELEVATION])
span = y_max - y_min
y_lo = y_min - 0.18 * span   # lower bound leaves the ridgeline in the upper portion
y_hi = y_max + 0.44 * span   # headroom for the staggered label rows

# Silhouette polygon: ridgeline + closed base
sil_pts = [Point2f(a, e) for (a, e) in zip(rows[!, ANGLE], rows[!, ELEVATION])]
push!(sil_pts, Point2f(x_hi, y_lo))
push!(sil_pts, Point2f(x_lo, y_lo))

summit_rows = filter(row -> !ismissing(row[PEAK]) && row[PEAK] != "", rows)
label_levels = [y_max + LABEL_OFFSETS[LABEL_LEVEL_PATTERN[mod1(i, length(LABEL_LEVEL_PATTERN))]]
                for i in 1:nrow(summit_rows)]

# Composite Makie theme — consolidates all chrome into one reusable Theme object
const ANYPLOT_MAKIE_THEME = Theme(
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
    Axis = (
        backgroundcolor   = SKY_BG,
        titlecolor        = INK,
        xlabelcolor       = INK,
        ylabelcolor       = INK,
        xticklabelcolor   = INK_SOFT,
        yticklabelcolor   = INK_SOFT,
        xtickcolor        = INK_SOFT,
        ytickcolor        = INK_SOFT,
        leftspinecolor    = INK_SOFT,
        bottomspinecolor  = INK_SOFT,
        topspinevisible   = false,
        rightspinevisible = false,
        xgridvisible      = false,
        ygridvisible      = false,
    ),
)

with_theme(ANYPLOT_MAKIE_THEME) do
    title_str = "Wallis Peaks Panorama · area-mountain-panorama · julia · makie · anyplot.ai"
    title_sz  = round(Int, 20 * min(1.0, 67 / length(title_str)))

    fig = Figure(size = (1600, 900), backgroundcolor = PAGE_BG)

    ax = Axis(
        fig[2, 1];
        title          = title_str,
        titlesize      = title_sz,
        xlabel         = "Clockwise sweep from Gornergrat:  SE  →  S  →  W  →  N  →  E",
        ylabel         = ELEVATION,
        xlabelsize     = 14,
        ylabelsize     = 14,
        yticklabelsize = 14,
        xticksvisible      = false,
        xticklabelsvisible = false,
        yticks         = 2500:500:5000,
    )

    # Makie layout: subtitle Label sits above the axis panel in row 1
    Label(fig[1, 1], "Swiss Alps · Wallis · 360° view from Gornergrat (3100 m) · schematic horizontal spacing";
          fontsize = 13, color = INK_SOFT, tellwidth = false)
    rowgap!(fig.layout, 1, 2)

    xlims!(ax, x_lo, x_hi)
    ylims!(ax, y_lo, y_hi)

    # Mountain silhouette fill
    poly!(ax, sil_pts; color = MTN_FILL, strokewidth = 0)

    # Summit markers and staggered labels with leader lines; the anchor summit gets
    # a larger marker, a brand-green leader and a bold, larger label
    pa = summit_rows[!, ANGLE]
    pe = summit_rows[!, ELEVATION]
    is_anchor = summit_rows[!, PEAK] .== ANCHOR
    # one NaN-separated segment per summit: a single draw call however many summits
    leader_x = vec(permutedims(hcat(pa, pa, fill(NaN, length(pa)))))
    leader_y = vec(permutedims(hcat(pe .+ 40.0, label_levels .- 40.0, fill(NaN, length(pa)))))
    lines!(ax, leader_x[.!repeat(is_anchor, inner = 3)], leader_y[.!repeat(is_anchor, inner = 3)];
           color = INK_SOFT, linewidth = 1.0)
    lines!(ax, leader_x[repeat(is_anchor, inner = 3)], leader_y[repeat(is_anchor, inner = 3)];
           color = BRAND, linewidth = 2.0)
    scatter!(ax, pa[.!is_anchor], pe[.!is_anchor]; color = BRAND, markersize = 9)
    scatter!(ax, pa[is_anchor], pe[is_anchor]; color = BRAND, markersize = 18,
             strokewidth = 2.0, strokecolor = PAGE_BG)
    labels = ["$(n)\n$(round(Int, e)) m" for (n, e) in zip(summit_rows[!, PEAK], pe)]
    text!(ax, pa[.!is_anchor], label_levels[.!is_anchor]; text = labels[.!is_anchor], color = INK,
          fontsize = 15, align = (:center, :bottom))
    text!(ax, pa[is_anchor], label_levels[is_anchor]; text = labels[is_anchor], color = INK,
          fontsize = 18, font = :bold, align = (:center, :bottom))

    save("plot-$(THEME).png", fig; px_per_unit = 2)
end
