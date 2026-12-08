# anyplot.ai
# stereonet-equal-area: Structural Geology Stereonet (Equal-Area Projection)
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-08

using CairoMakie
using Colors
using ColorSchemes
using DataFrames
using Random
using Statistics

# --- Theme tokens -----------------------------------------------------------
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette: all eight positions, one per feature type in order
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Kamb density contours render as a single neutral ink-derived layer (varying
# alpha by level) so the density encoding reads as distinct from the colored
# feature poles rather than competing with the categorical hues.
const DENSITY_CMAP = cgrad([
    RGBAf(INK_SOFT.r, INK_SOFT.g, INK_SOFT.b, 0.28f0),
    RGBAf(INK_SOFT.r, INK_SOFT.g, INK_SOFT.b, 0.92f0),
])

# Constants
const DENSITY_LEVELS = [0.15, 0.30, 0.50, 0.70, 0.90]   # contour levels of the normalised density
const KAMB_CONCENTRATION = 45.0                         # counting-cone concentration

# Equal-area projection (Schmidt net, lower hemisphere): a downward unit vector
# (E, N, D) with D >= 0 maps onto the unit disk via the Lambert azimuthal
# equal-area projection: plot_x = E / sqrt(1+D), etc.
proj_x(E, N, D) = E / sqrt(1 + D)
proj_y(E, N, D) = N / sqrt(1 + D)

# Down-positive unit vector for a line given trend (azimuth, CW from N) + plunge
line_vec(trend, plunge) =
    (sind(trend) * cosd(plunge), cosd(trend) * cosd(plunge), sind(plunge))

# Great-circle trace for a plane given dip direction + dip (lower hemisphere)
function great_circle(dip_dir, dip)
    strike = dip_dir - 90.0
    u1 = (sind(strike), cosd(strike), 0.0)                       # horizontal strike line
    u2 = line_vec(dip_dir, dip)                                  # down-dip vector
    φ  = LinRange(0.0, π, 240)
    xs = [proj_x(cos(t) * u1[1] + sin(t) * u2[1],
                 cos(t) * u1[2] + sin(t) * u2[2],
                 cos(t) * u1[3] + sin(t) * u2[3]) for t in φ]
    ys = [proj_y(cos(t) * u1[1] + sin(t) * u2[1],
                 cos(t) * u1[2] + sin(t) * u2[2],
                 cos(t) * u1[3] + sin(t) * u2[3]) for t in φ]
    return xs, ys
end

# Columns: set these to your table's column names
const STRIKE        = "Strike (°)"             # role: strike
const DIP           = "Dip (°)"                # role: dip
const DIP_DIRECTION = "Dip direction (°)"      # role: dip_direction
const FEATURE_TYPE  = "Feature type"           # role: feature_type

# Data: replace this block with your own table, for example df = CSV.read("measurements.csv", DataFrame)
# Field measurements from a geological mapping campaign: three structural
# fabric elements, each clustered around a mean orientation.
Random.seed!(42)
feature_names = ["Bedding", "Joint set 1", "Joint set 2"]
mean_dd       = [110.0, 262.0, 18.0]    # mean dip direction (deg)
mean_dip      = [34.0, 80.0, 61.0]      # mean dip (deg)
n_obs         = [18, 15, 16]
dd_spread     = [10.0, 9.0, 8.0]
dip_spread    = [5.0, 4.0, 5.0]

feature = String[]
dip_dir = Float64[]
dip_val = Float64[]
for s in eachindex(feature_names)
    for _ in 1:n_obs[s]
        push!(feature, feature_names[s])
        push!(dip_dir, mod(mean_dd[s] + dd_spread[s] * randn(), 360.0))
        push!(dip_val, clamp(mean_dip[s] + dip_spread[s] * randn(), 2.0, 88.0))
    end
end
df = DataFrame(
    STRIKE => mod.(dip_dir .- 90.0, 360.0),
    DIP => dip_val,
    DIP_DIRECTION => dip_dir,
    FEATURE_TYPE => feature,
)

# Plot: reads only df and the constants above
rows      = dropmissing(df, [DIP, DIP_DIRECTION, FEATURE_TYPE])   # a row without an orientation has no plane to draw
set_names = unique(rows[!, FEATURE_TYPE])
set_rows  = [findall(==(name), rows[!, FEATURE_TYPE]) for name in set_names]
set_color = [IMPRINT_PALETTE[mod1(s, length(IMPRINT_PALETTE))] for s in eachindex(set_names)]

# Poles to planes (normals): plunge = 90 - dip, trend = dip_dir + 180
pole_vec = [line_vec(rows[k, DIP_DIRECTION] + 180.0, 90.0 - rows[k, DIP]) for k in 1:nrow(rows)]
pole_xy  = [(proj_x(v...), proj_y(v...)) for v in pole_vec]

# Kamb-style density field over the projection disk: each grid node is
# back-projected to a downward unit vector; density is the sum of a smoothing
# kernel over all poles (counts preferred orientations).
ng   = 200
grid = LinRange(-1.0, 1.0, ng)
density = fill(NaN, ng, ng)
for i in 1:ng, j in 1:ng
    gx, gy = grid[i], grid[j]
    ρ2 = gx^2 + gy^2
    ρ2 > 1.0 && continue
    D = 1.0 - ρ2                      # inverse equal-area projection
    f = sqrt(2.0 - ρ2)
    gE, gN, gD = gx * f, gy * f, D
    acc = 0.0
    for (pE, pN, pD) in pole_vec
        acc += exp(KAMB_CONCENTRATION * (gE * pE + gN * pN + gD * pD - 1.0))
    end
    density[i, j] = acc
end
density ./= maximum(filter(!isnan, density))

# Figure (square — the stereonet has no preferred horizontal axis)
fig = Figure(size = (1200, 1200), fontsize = 14, backgroundcolor = PAGE_BG)

ax = Axis(
    fig[1, 1];
    title                = "stereonet-equal-area · julia · makie · anyplot.ai",
    titlesize            = 26,
    titlecolor           = INK,
    titlegap             = 16,
    aspect               = DataAspect(),
    backgroundcolor      = PAGE_BG,
    xgridvisible         = false,
    ygridvisible         = false,
    xticksvisible        = false,
    yticksvisible        = false,
    xticklabelsvisible   = false,
    yticklabelsvisible   = false,
    leftspinevisible     = false,
    rightspinevisible    = false,
    topspinevisible      = false,
    bottomspinevisible   = false,
)
limits!(ax, -1.20, 1.20, -1.22, 1.20)

# Elevated disk so the net sits on a subtly distinct surface
disk_θ = LinRange(0, 2π, 256)
poly!(ax, Point2f.(cos.(disk_θ), sin.(disk_θ)); color = ELEVATED_BG, strokewidth = 0)

# Net graticule: meridians + small circles every 10° (subtle reference grid)
net_col = RGBAf(INK.r, INK.g, INK.b, 0.10f0)
for λ in -80.0:10.0:80.0                 # meridians (great circles about N–S axis)
    φ = LinRange(-90.0, 90.0, 180)
    xs = [proj_x(cosd(p) * sind(λ), sind(p), cosd(p) * cosd(λ)) for p in φ]
    ys = [proj_y(cosd(p) * sind(λ), sind(p), cosd(p) * cosd(λ)) for p in φ]
    lines!(ax, xs, ys; color = net_col, linewidth = 0.8)
end
for φ0 in -80.0:10.0:80.0                # parallels (small circles)
    λ = LinRange(-90.0, 90.0, 180)
    xs = [proj_x(cosd(φ0) * sind(l), sind(φ0), cosd(φ0) * cosd(l)) for l in λ]
    ys = [proj_y(cosd(φ0) * sind(l), sind(φ0), cosd(φ0) * cosd(l)) for l in λ]
    lines!(ax, xs, ys; color = net_col, linewidth = 0.8)
end

# Kamb density contours — highlight preferred pole orientations
contour!(ax, grid, grid, density;
    levels = DENSITY_LEVELS, colormap = DENSITY_CMAP, linewidth = 2.2)

# One great circle per measured plane, coloured by feature type
for (s, idx) in enumerate(set_rows)
    for k in idx
        xs, ys = great_circle(rows[k, DIP_DIRECTION], rows[k, DIP])
        lines!(ax, xs, ys; color = (set_color[s], 0.55), linewidth = 1.6)
    end
end

# Poles to planes, colored by feature type (one labeled scatter per type)
for (s, idx) in enumerate(set_rows)
    scatter!(ax, [pole_xy[k][1] for k in idx], [pole_xy[k][2] for k in idx];
        color = set_color[s], markersize = 15, strokecolor = PAGE_BG,
        strokewidth = 1.4, label = set_names[s])
end

# Primitive circle (horizontal plane / perimeter)
lines!(ax, cos.(disk_θ), sin.(disk_θ); color = INK_SOFT, linewidth = 2.4)

# Perimeter degree ticks every 10°; cardinal + azimuth labels
for az in 0.0:10.0:350.0
    major = az % 30 == 0
    r2 = major ? 1.038 : 1.020
    lines!(ax, [sind(az), sind(az) * r2], [cosd(az), cosd(az) * r2];
        color = INK_SOFT, linewidth = major ? 1.6 : 0.9)
end
for az in 0.0:30.0:330.0
    cardinal = az == 0 ? "N" : az == 90 ? "E" : az == 180 ? "S" : az == 270 ? "W" : nothing
    if cardinal === nothing
        text!(ax, sind(az) * 1.105, cosd(az) * 1.105;
            text = string(Int(az)), fontsize = 13, color = INK_SOFT,
            align = (:center, :center))
    else
        text!(ax, sind(az) * 1.10, cosd(az) * 1.10;
            text = cardinal, fontsize = 22, color = INK, font = :bold,
            align = (:center, :center))
    end
end

# North arrow above the primitive circle
poly!(ax, Point2f[(-0.035, 1.155), (0.035, 1.155), (0.0, 1.235)];
    color = INK, strokewidth = 0)

legend_items = Any[MarkerElement(color = set_color[s], marker = :circle, markersize = 15,
                    strokecolor = PAGE_BG, strokewidth = 1.4) for s in eachindex(set_names)]
push!(legend_items, LineElement(color = INK_SOFT, linewidth = 2.2))
legend_labels = vcat(["$(set_names[s]) (pole + planes)" for s in eachindex(set_names)],
                     ["Pole density contours (15–90 % of peak)"])
axislegend(ax, legend_items, legend_labels, "Lower-hemisphere equal area";
    position        = :rb,
    backgroundcolor = ELEVATED_BG,
    labelcolor      = INK,
    titlecolor      = INK,
    framecolor      = INK_SOFT,
    framewidth      = 0.8,
    labelsize       = 13,
    titlesize       = 13,
    patchsize       = (18, 18),
    padding         = (8, 8, 6, 6),
    margin          = (6, 6, 6, 6),
    rowgap          = 2,
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
