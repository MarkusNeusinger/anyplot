# anyplot.ai
# contour-3d: 3D Contour Plot
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames

# --- Theme tokens -----------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint sequential ramp for fields (a colored surface), theme-specific stops.
const ANYPLOT_SEQ_FIELDS = THEME == "light" ?
    cgrad([colorant"#66E2B2", colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.369, 0.803, 1.0]) :
    cgrad([colorant"#404C02", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.487, 1.0])

# Columns: set these to your table's column names
const EASTING   = "Easting (km)"    # role: x
const NORTHING  = "Northing (km)"   # role: y
const ELEVATION = "Elevation (m)"   # role: z

# Data: replace this block with your own grid table, for example df = CSV.read("terrain.csv", DataFrame)
# Synthetic mountain-range survey: three peaks plus a gentle ripple, no RNG.
grid = range(-5, 5, length = 45)
terrain(e, n) =
    100 +
    1200 * exp(-((e - 1.5)^2) / 4 - ((n - 1.0)^2) / 3) +
    900 * exp(-((e + 2.0)^2) / 3 - ((n + 1.5)^2) / 2.5) +
    600 * exp(-((e - 0.5)^2) / 2 - ((n - 2.5)^2) / 2) +
    35 * sin(e) * cos(n)
df = DataFrame(
    EASTING => repeat(grid; outer = length(grid)),
    NORTHING => repeat(grid; inner = length(grid)),
)
df[!, ELEVATION] = terrain.(df[!, EASTING], df[!, NORTHING])

# Plot: reads only df and the constants above
rows = dropmissing(df, [EASTING, NORTHING])
easting = Float64.(sort(unique(rows[!, EASTING])))
northing = Float64.(sort(unique(rows[!, NORTHING])))
z = fill(NaN, length(easting), length(northing))
for row in eachrow(rows)
    z[searchsortedfirst(easting, row[EASTING]), searchsortedfirst(northing, row[NORTHING])] =
        coalesce(row[ELEVATION], NaN)
end
levels = range(extrema(filter(!isnan, z))...; length = 8)[2:(end - 1)]

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis3(
    fig[1, 1];
    title              = "contour-3d · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = EASTING,
    ylabel             = NORTHING,
    zlabel             = ELEVATION,
    xlabelsize         = 14,
    ylabelsize         = 14,
    zlabelsize         = 14,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    zlabelcolor        = INK,
    xticklabelsize     = 12,
    yticklabelsize     = 12,
    zticklabelsize     = 12,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    zticklabelcolor    = INK_SOFT,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    ztickcolor         = INK_SOFT,
    xspinecolor_1      = INK_SOFT,
    yspinecolor_1      = INK_SOFT,
    zspinecolor_1      = INK_SOFT,
    xspinecolor_2      = INK_SOFT,
    yspinecolor_2      = INK_SOFT,
    zspinecolor_2      = INK_SOFT,
    xspinecolor_3      = INK_SOFT,
    yspinecolor_3      = INK_SOFT,
    zspinecolor_3      = INK_SOFT,
    xgridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    zgridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xypanelcolor       = PAGE_BG,
    xzpanelcolor       = PAGE_BG,
    yzpanelcolor       = PAGE_BG,
    backgroundcolor    = PAGE_BG,
    aspect             = (1, 1, 0.55),
    azimuth            = 1.28 * pi,
    elevation          = 0.16 * pi,
    protrusions        = (60, 60, 10, 60),
)

surf = surface!(ax, easting, northing, z; colormap = ANYPLOT_SEQ_FIELDS, shading = false)

# Level curves at their true heights, kept to the side of the mountains that
# faces the camera: CairoMakie draws lines over the surface without a depth
# test, so each curve is cut where the surface stands between it and the eye.
# Axis3 pads each autolimit by 5 % on both sides.
peak = maximum(filter(!isnan, z))
reach_of(v) = 1.1 * (maximum(v) - minimum(v))
span = Vec3(reach_of(easting), reach_of(northing), reach_of(filter(!isnan, z)))
look = Vec3(cos(ax.azimuth[]) * cos(ax.elevation[]), sin(ax.azimuth[]) * cos(ax.elevation[]), sin(ax.elevation[]))
toward_eye = look .* span ./ Vec3(ax.aspect[]...)   # direction to the eye in data units
ground_step = minimum(diff(easting)) / 2
tol = 0.012 * span[3]

function surface_height(e, n)
    i = clamp(searchsortedlast(easting, e), 1, length(easting) - 1)
    j = clamp(searchsortedlast(northing, n), 1, length(northing) - 1)
    u = clamp((e - easting[i]) / (easting[i + 1] - easting[i]), 0, 1)
    v = clamp((n - northing[j]) / (northing[j + 1] - northing[j]), 0, 1)
    return (1 - u) * (1 - v) * z[i, j] + u * (1 - v) * z[i + 1, j] + (1 - u) * v * z[i, j + 1] + u * v * z[i + 1, j + 1]
end

function faces_camera(p)
    reach = (peak - p[3]) / toward_eye[3]
    for t in 0:(ground_step / hypot(toward_eye[1], toward_eye[2])):reach
        q = p .+ t .* toward_eye
        (easting[1] <= q[1] <= easting[end] && northing[1] <= q[2] <= northing[end]) || break
        t > 0 && surface_height(q[1], q[2]) > q[3] + tol && return false
    end
    return true
end

visible_pieces = Vector{Vector{Point3f}}[]
for level in levels
    pieces = Vector{Point3f}[]
    for curve in Makie.Contours.lines(Makie.Contours.contour(easting, northing, z, level))
        pts = Makie.Contours.vertices(curve)
        dense = Point2f[]
        for k in 1:(length(pts) - 1), s in 0:3
            push!(dense, pts[k] .+ (s / 4) .* (pts[k + 1] .- pts[k]))
        end
        push!(dense, pts[end])
        run = Point3f[]
        for pt in dense
            if faces_camera(Vec3(pt[1], pt[2], level))
                push!(run, Point3f(pt[1], pt[2], level))
            else
                length(run) > 1 && push!(pieces, run)
                run = Point3f[]
            end
        end
        length(run) > 1 && push!(pieces, run)
    end
    push!(visible_pieces, pieces)
end

# A wider page-colored line under the ink line keeps the rings visible against both ends of the ramp.
for pieces in visible_pieces, piece in pieces
    lines!(ax, piece; color = PAGE_BG, linewidth = 4)
end
for pieces in visible_pieces, piece in pieces
    lines!(ax, piece; color = INK, linewidth = 1.6)
end

Colorbar(
    fig[1, 2], surf;
    label = ELEVATION, width = 22,
    labelcolor = INK, ticklabelcolor = INK_SOFT, tickcolor = INK_SOFT,
    leftspinecolor = INK_SOFT, rightspinecolor = INK_SOFT,
    topspinecolor = INK_SOFT, bottomspinecolor = INK_SOFT,
)

colsize!(fig.layout, 1, Relative(0.88))

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
