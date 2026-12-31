# anyplot.ai
# star-chart-constellation: Star Chart with Constellations
# Library: makie 0.24.16 | Julia 1.13.6
# Quality: pending | Updated: 2026-12-31

using CairoMakie
using Colors
using DataFrames
using Statistics

# --- Theme tokens -----------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
# Imprint palette position 1 — constellation accent
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
# Stereographic projection: (RA hours, Dec degrees) -> planar (x, y) around the
# centre (ra0, dec0). x is negated so the chart reads like a view of the sky
# (right ascension grows to the left, north at the top).
function project(ra0, dec0, ra_h, dec_d)
    ra = deg2rad(ra_h * 15);  dec = deg2rad(dec_d)
    r0 = deg2rad(ra0 * 15);   d0 = deg2rad(dec0)
    k = 2 / (1 + sin(d0) * sin(dec) + cos(d0) * cos(dec) * cos(ra - r0))
    (-k * cos(dec) * sin(ra - r0),
      k * (cos(d0) * sin(dec) - sin(d0) * cos(dec) * cos(ra - r0)))
end

# Angular distance (degrees) of a sky point from the centre (ra0, dec0).
angdist(ra0, dec0, ra_h, dec_d) = acosd(clamp(
    sind(dec0) * sind(dec_d) + cosd(dec0) * cosd(dec_d) * cosd(15 * (ra_h - ra0)),
    -1, 1))

# Apparent magnitude -> marker size: brighter stars (lower mag) render larger.
magsize(m) = clamp((6.4 - m) * 3.0, 2.5, 34.0)

# Columns: set these to your table's column names
const STAR  = "Star"                          # role: star_id
const RA    = "Right ascension (h)"            # role: ra
const DEC   = "Declination (°)"               # role: dec
const MAG   = "Apparent magnitude"             # role: magnitude
const CONST = "Constellation"                  # role: constellation
const LINKS = "Linked stars"                   # role: links

# Data: replace this block with your own table, for example df = CSV.read("stars.csv", DataFrame)
# Bright stars (RA hours, Dec degrees, magnitude); each edge (i, j) is a stick-figure line
catalog = [
    (abbr = "Ori", names = ["Betelgeuse", "Rigel", "Bellatrix", "Saiph", "Alnitak", "Alnilam", "Mintaka", "Meissa"],
     stars = [(5.919, 7.407, 0.42), (5.242, -8.202, 0.18), (5.418, 6.350, 1.64),
              (5.796, -9.670, 2.07), (5.679, -1.943, 1.74), (5.604, -1.202, 1.69),
              (5.533, -0.299, 2.23), (5.585, 9.934, 3.39)],
     edges = [(1, 5), (3, 7), (5, 6), (6, 7), (5, 4), (7, 2), (1, 8), (3, 8)]),
    (abbr = "Tau", names = ["Aldebaran", "Elnath", "Zeta Tau", "Hyadum I", "Lambda Tau"],
     stars = [(4.599, 16.509, 0.85), (5.438, 28.608, 1.65), (5.627, 21.142, 3.00),
              (4.330, 15.628, 3.65), (4.011, 12.490, 3.40)],
     edges = [(5, 4), (4, 1), (1, 2), (1, 3)]),
    (abbr = "Gem", names = ["Pollux", "Castor", "Alhena", "Wasat", "Mebsuta", "Tejat"],
     stars = [(7.755, 28.026, 1.14), (7.577, 31.888, 1.58), (6.629, 16.399, 1.93),
              (7.335, 21.982, 3.53), (6.732, 25.131, 3.06), (6.383, 22.514, 2.87)],
     edges = [(2, 1), (1, 4), (4, 3), (2, 5), (5, 6)]),
    (abbr = "CMa", names = ["Sirius", "Mirzam", "Wezen", "Adhara", "Aludra"],
     stars = [(6.752, -16.716, -1.46), (6.378, -17.956, 1.98), (7.140, -26.393, 1.83),
              (6.977, -28.972, 1.50), (7.402, -29.303, 2.45)],
     edges = [(1, 2), (1, 3), (3, 4), (4, 5), (3, 5)]),
    (abbr = "CMi", names = ["Procyon", "Gomeisa"],
     stars = [(7.655, 5.225, 0.34), (7.452, 8.289, 2.89)],
     edges = [(1, 2)]),
    (abbr = "Aur", names = ["Capella", "Menkalinan", "Mahasim", "Hassaleh"],
     stars = [(5.278, 45.998, 0.08), (5.992, 44.947, 1.90),
              (5.995, 37.213, 2.62), (4.950, 33.166, 2.69)],
     edges = [(1, 2), (2, 3), (3, 4), (4, 1)]),
    (abbr = "Per", names = ["Mirfak", "Algol", "Zeta Per", "Epsilon Per", "Delta Per", "Gamma Per"],
     stars = [(3.405, 49.861, 1.79), (3.136, 40.956, 2.12), (3.902, 31.884, 2.85),
              (3.964, 40.010, 2.89), (3.715, 47.788, 3.01),
              (3.080, 53.510, 2.91)],
     edges = [(6, 1), (1, 5), (5, 4), (4, 3), (1, 2)]),
    (abbr = "Eri", names = ["Eta Eri", "Epsilon Eri", "Rana", "Zaurak"],
     stars = [(2.939, -8.898, 3.89), (3.549, -9.458, 3.73),
              (3.721, -9.764, 3.54), (3.967, -13.509, 2.95)],
     edges = [(1, 2), (2, 3), (3, 4)]),
    (abbr = "Lep", names = ["Arneb", "Nihal", "Epsilon Lep", "Mu Lep", "Gamma Lep", "Delta Lep"],
     stars = [(5.545, -17.822, 2.58), (5.470, -20.759, 2.81), (5.091, -22.371, 3.19),
              (5.220, -16.205, 3.31), (5.744, -22.448, 3.59), (5.855, -20.879, 3.81)],
     edges = [(3, 2), (2, 1), (1, 4), (2, 5), (5, 6)]),
    (abbr = "Col", names = ["Phact", "Wezn", "Eta Col", "Epsilon Col", "Delta Col"],
     stars = [(5.660, -34.074, 2.65), (5.849, -35.768, 3.12), (5.958, -35.283, 4.36),
              (5.521, -35.470, 3.87), (6.357, -33.437, 3.85)],
     edges = [(4, 1), (1, 2), (2, 5), (2, 3)]),
    (abbr = "Mon", names = ["Beta Mon", "Alpha Mon", "Gamma Mon", "Delta Mon", "Zeta Mon"],
     stars = [(6.480, -7.033, 3.74), (7.685, -9.551, 3.93), (6.247, -6.275, 3.98),
              (7.198, -0.493, 4.15), (8.143, -2.983, 4.34)],
     edges = [(3, 1), (1, 4), (4, 2), (2, 5)]),
    (abbr = "Cnc", names = ["Altarf", "Asellus Australis", "Iota Cnc", "Acubens", "Asellus Borealis"],
     stars = [(8.275, 9.186, 3.53), (8.745, 18.154, 3.94), (8.778, 28.760, 4.02),
              (8.975, 11.858, 4.26), (8.722, 21.469, 4.66)],
     edges = [(3, 5), (5, 2), (2, 4), (2, 1)]),
    (abbr = "Lyn", names = ["Alpha Lyn", "38 Lyn", "31 Lyn", "15 Lyn", "2 Lyn"],
     stars = [(9.351, 34.392, 3.14), (9.318, 36.803, 3.82), (8.382, 43.188, 4.25),
              (6.955, 58.421, 4.35), (6.323, 59.011, 4.44)],
     edges = [(1, 2), (2, 3), (3, 4), (4, 5)]),
    (abbr = "Hya", names = ["Zeta Hya", "Epsilon Hya", "Delta Hya", "Sigma Hya", "Eta Hya", "Rho Hya", "Theta Hya", "Iota Hya", "Alphard"],
     stars = [(8.925, 5.946, 3.11), (8.779, 6.419, 3.38), (8.622, 5.704, 4.14),
              (8.644, 3.341, 4.45), (8.720, 3.399, 4.30), (8.795, 5.835, 4.35),
              (9.239, 2.310, 3.89), (9.664, -1.140, 3.90), (9.460, -8.660, 1.99)],
     edges = [(1, 6), (6, 2), (2, 3), (3, 4), (4, 5), (5, 1), (1, 7), (7, 8), (8, 9)]),
    (abbr = "Pup", names = ["Naos", "Rho Pup", "Pi Pup", "Sigma Pup", "Nu Pup"],
     stars = [(8.060, -40.003, 2.25), (8.125, -24.304, 2.81), (7.286, -37.097, 2.70),
              (7.487, -43.301, 3.25), (6.629, -43.196, 3.17)],
     edges = [(2, 1), (1, 3), (3, 4), (4, 5), (5, 3)]),
    (abbr = "Cet", names = ["Menkar", "Kaffaljidhma", "Delta Cet", "Mira", "Xi2 Cet", "Mu Cet", "Lambda Cet"],
     stars = [(3.038, 4.090, 2.53), (2.721, 3.236, 3.47), (2.658, 0.329, 4.07),
              (2.322, -2.977, 3.04), (2.468, 8.460, 4.28), (2.749, 10.114, 4.27),
              (2.990, 8.910, 4.70)],
     edges = [(1, 7), (7, 6), (6, 5), (5, 2), (2, 1), (2, 3), (3, 4)]),
    (abbr = "Ari", names = ["Hamal", "Sheratan", "Mesarthim"],
     stars = [(2.120, 23.462, 2.00), (1.911, 20.808, 2.64), (1.892, 19.294, 3.88)],
     edges = [(1, 2), (2, 3)]),
    (abbr = "Pyx", names = ["Alpha Pyx", "Beta Pyx", "Gamma Pyx"],
     stars = [(8.726, -33.186, 3.68), (8.668, -35.308, 3.97), (8.839, -27.710, 4.01)],
     edges = [(3, 1), (1, 2)]),
    (abbr = "Cae", names = ["Alpha Cae", "Beta Cae", "Gamma Cae"],
     stars = [(4.676, -41.864, 4.45), (4.700, -37.144, 5.05), (5.073, -35.483, 4.55)],
     edges = [(1, 2), (1, 3)]),
    (abbr = "Cam", names = ["Alpha Cam", "Beta Cam"],
     stars = [(4.901, 66.343, 4.29), (5.057, 60.442, 4.03)],
     edges = [(1, 2)]),
    (abbr = "And", names = ["Almach"], stars = [(2.065, 42.330, 2.10)], edges = Tuple{Int,Int}[]),
    (abbr = "Car", names = ["Canopus"], stars = [(6.399, -52.700, -0.72)], edges = Tuple{Int,Int}[]),
]

star_id = String[]; star_ra = Float64[]; star_dec = Float64[]; star_mag = Float64[]
star_con = String[]; star_links = String[]
for c in catalog
    ids = c.names
    for (i, s) in enumerate(c.stars)
        push!(star_id, ids[i]); push!(star_ra, s[1]); push!(star_dec, s[2])
        push!(star_mag, s[3]); push!(star_con, c.abbr)
        push!(star_links, join([ids[e[2]] for e in c.edges if e[1] == i], ";"))
    end
end

df = DataFrame(STAR => star_id, RA => star_ra, DEC => star_dec, MAG => star_mag,
               CONST => star_con, LINKS => star_links)

# Plot: reads only df and the constants above
rows = dropmissing(df, [STAR, RA, DEC, MAG])
con = [ismissing(c) ? "" : String(c) for c in rows[!, CONST]]
lnk = [ismissing(l) ? "" : String(l) for l in rows[!, LINKS]]
ra_h = mod.(Float64.(rows[!, RA]), 24); mag = Float64.(rows[!, MAG])
dec_d = clamp.(Float64.(rows[!, DEC]), -90, 90)

# Sky window: circle around the midrange of the stars, just wide enough for all of them
RA0  = (minimum(ra_h) + maximum(ra_h)) / 2
DEC0 = (minimum(dec_d) + maximum(dec_d)) / 2
CMAX = min(ceil(maximum(angdist.(RA0, DEC0, ra_h, dec_d)) + 1), 170)
RBND = 2 * tand(CMAX / 2)
proj(ra, dec) = project(RA0, DEC0, ra, dec)
dist(ra, dec) = angdist(RA0, DEC0, ra, dec)

xy = proj.(ra_h, dec_d)
sx = first.(xy); sy = last.(xy)

# Stick-figure lines, one NaN-separated polyline per link
row_of = Dict(String(id) => i for (i, id) in enumerate(rows[!, STAR]))
edge_x = Float64[]; edge_y = Float64[]
for (i, l) in enumerate(lnk), t in split(l, ";"; keepempty = false)
    j = get(row_of, String(t), 0)
    j == 0 && continue
    append!(edge_x, (sx[i], sx[j], NaN)); append!(edge_y, (sy[i], sy[j], NaN))
end

# Tick labels: Dec along the central meridian, RA just outside the boundary where each meridian leaves the window
dec_ticks = [d for d in -60:30:30 if dist(RA0, d) <= 0.93 * CMAX]
dec_tx = [proj(RA0, d)[1] - 0.035 * RBND for d in dec_ticks]
dec_ty = [proj(RA0, d)[2] for d in dec_ticks]
dec_tt = [(d > 0 ? "+" : "") * string(d) * "°" for d in dec_ticks]
ra_tx = Float64[]; ra_ty = Float64[]; ra_tt = String[]
decs = range(-90, 90, length = 1800)
for r in 0:23
    dd = dist.(r, decs)
    for k in 1:length(decs)-1
        (dd[k] <= CMAX) == (dd[k+1] <= CMAX) && continue
        x, y = proj(r, decs[k + (dd[k] <= CMAX ? 0 : 1)])
        push!(ra_tx, 1.055 * x); push!(ra_ty, 1.055 * y); push!(ra_tt, string(r) * "h")
    end
end

# Obstacles a name must clear: every named star (with its marker radius) and points along every stick line
PXU = 466.0   # approximate canvas pixels per sky-radius unit (RBND)
obs_x = Float64[]; obs_y = Float64[]; obs_r = Float64[]
for i in eachindex(sx)
    push!(obs_x, sx[i]); push!(obs_y, sy[i]); push!(obs_r, magsize(mag[i]) / 2 / PXU * RBND)
end
for (x, y) in zip(ra_tx, ra_ty)
    push!(obs_x, x); push!(obs_y, y); push!(obs_r, 0.02 * RBND)
end
for (x, y) in zip(dec_tx, dec_ty)
    push!(obs_x, x - 0.03 * RBND); push!(obs_y, y); push!(obs_r, 0.04 * RBND)
end
for k in 1:3:length(edge_x)-2, t in range(0, 1, length = 12)
    push!(obs_x, edge_x[k] + t * (edge_x[k+1] - edge_x[k]))
    push!(obs_y, edge_y[k] + t * (edge_y[k+1] - edge_y[k]))
    push!(obs_r, 0.004 * RBND)
end

# Constellation names: as close to the centroid of their stars as a clear spot allows
label_x = Float64[]; label_y = Float64[]; label_t = String[]
lw = 0.045 * RBND; lh = 0.026 * RBND          # half width and half height of a name
clearance(near, px, py) = minimum(hypot(max(abs(obs_x[k] - px) - lw, 0), max(abs(obs_y[k] - py) - lh, 0)) - obs_r[k]
                                 for k in near)
offsets = sort([(dx, dy) for dx in -0.20:0.01:0.20, dy in -0.16:0.01:0.16][:], by = o -> hypot(o...))
for name in unique(con)
    idx = findall(con .== name)
    lx, ly = proj(mean(ra_h[idx]), mean(dec_d[idx]))
    best = (lx, ly); bestc = -Inf
    near = findall(hypot.(obs_x .- lx, obs_y .- ly) .< 0.3 * RBND)
    isempty(near) && (near = [1])
    for (dx, dy) in offsets
        px = lx + dx * RBND; py = ly + dy * RBND
        free = all(abs(label_x[k] - px) > 2 * lw * 1.1 || abs(label_y[k] - py) > 2 * lh * 1.1
                   for k in eachindex(label_x))
        free || continue
        hypot(abs(px) + lw, abs(py) + lh) <= 0.95 * RBND || continue   # whole name inside the sky circle
        c = clearance(near, px, py)
        if c >= 0.006 * RBND
            best = (px, py); break
        elseif c > bestc
            best = (px, py); bestc = c
        end
    end
    push!(label_x, best[1]); push!(label_y, best[2]); push!(label_t, name)
end

# Coordinate grid (RA hours, Dec every 15°) clipped to the sky window, plus the boundary
θ = range(0, 2π, length = 400)
boundary_x = RBND .* cos.(θ); boundary_y = RBND .* sin.(θ)
grid_x = Float64[]; grid_y = Float64[]
function gridline!(pts)
    for (ra, dec) in pts
        if dist(ra, dec) <= CMAX
            x, y = proj(ra, dec); push!(grid_x, x); push!(grid_y, y)
        else
            push!(grid_x, NaN); push!(grid_y, NaN)
        end
    end
    push!(grid_x, NaN); push!(grid_y, NaN)
end
for d in -75:15:75
    gridline!([(ra, d) for ra in range(RA0 - 12, RA0 + 12, length = 400)])
end
for r in 0:23
    gridline!([(r, dec) for dec in range(-90, 90, length = 400)])
end

# Magnitude legend, parked in the empty corner outside the circular window
leg_x    = -1.02 * RBND
leg_ys   = collect((1.00, 0.86, 0.72) .* RBND)
leg_mags = (0.0, 2.0, 4.0)

fig = Figure(size = (1200, 1200), fontsize = 16, backgroundcolor = PAGE_BG)
ax = Axis(fig[1, 1];
    title = "star-chart-constellation · julia · makie · anyplot.ai",
    titlesize = 25, titlecolor = INK, titlegap = 16,
    backgroundcolor = PAGE_BG, aspect = DataAspect())
hidedecorations!(ax)
hidespines!(ax)
limits!(ax, -1.18 * RBND, 1.18 * RBND, -1.18 * RBND, 1.18 * RBND)

# coordinate grid + sky boundary
lines!(ax, grid_x, grid_y; color = RGBAf(INK.r, INK.g, INK.b, 0.13), linewidth = 1.0)
lines!(ax, boundary_x, boundary_y; color = RGBAf(INK.r, INK.g, INK.b, 0.45), linewidth = 2.5)

# constellation stick figures
lines!(ax, edge_x, edge_y; color = RGBAf(IMPRINT_PALETTE[1].r, IMPRINT_PALETTE[1].g,
    IMPRINT_PALETTE[1].b, THEME == "light" ? 0.55 : 0.8), linewidth = 2.0)

# constellation bright stars
scatter!(ax, sx, sy; markersize = magsize.(mag),
    color = INK, strokecolor = PAGE_BG, strokewidth = 1.0)

# constellation name labels
text!(ax, label_x, label_y; text = label_t, align = (:center, :center),
    color = INK, fontsize = 22, font = :bold)

# coordinate tick labels
isempty(dec_tx) || text!(ax, dec_tx, dec_ty; text = dec_tt, align = (:right, :center),
    color = INK_SOFT, fontsize = 18)
isempty(ra_tx) || text!(ax, ra_tx, ra_ty; text = ra_tt, align = (:center, :center),
    color = INK_SOFT, fontsize = 18)

# magnitude legend
scatter!(ax, fill(leg_x, 3), leg_ys; markersize = collect(magsize.(leg_mags)),
    color = INK, strokecolor = PAGE_BG, strokewidth = 1.0)
text!(ax, fill(leg_x + 0.07 * RBND, 3), leg_ys;
    text = ["mag $(Int(m))" for m in leg_mags], align = (:left, :center),
    color = INK_SOFT, fontsize = 18)
text!(ax, leg_x, 1.12 * RBND; text = "Star magnitude", align = (:left, :center),
    color = INK, fontsize = 18)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
