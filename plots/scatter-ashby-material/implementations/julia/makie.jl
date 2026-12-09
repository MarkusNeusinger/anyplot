# anyplot.ai
# scatter-ashby-material: Ashby Material Selection Chart
# Library: makie 0.22.10 | Julia 1.11.9
# Quality: pending | Created: 2026-06-03

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics

# --- Theme tokens -----------------------------------------------------------
const THEME     = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG   = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK       = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT  = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"

# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73",  # 1 — brand green
    colorant"#C475FD",  # 2 — lavender
    colorant"#4467A3",  # 3 — blue
    colorant"#BD8233",  # 4 — ochre
    colorant"#AE3030",  # 5 — matte red
    colorant"#2ABCCD",  # 6 — cyan
    colorant"#954477",  # 7 — rose
    colorant"#99B314",  # 8 — lime
]

# Columns: set these to your table's column names
const MATERIAL = "Material"              # role: material
const FAMILY   = "Material family"       # role: family
const DENSITY  = "Density (kg/m³)"       # role: property_x
const MODULUS  = "Young's Modulus (GPa)" # role: property_y

# Data: replace this block with your own table, for example df = CSV.read("materials.csv", DataFrame)
Random.seed!(42)
families = ["Metals", "Polymers", "Ceramics", "Composites", "Elastomers", "Foams", "Natural Mat."]
# log10 centre and spread of density / modulus, and the number of materials per family
cx = [3.65, 3.08, 3.42, 3.20, 3.05, 1.80, 2.55]
cy = [2.10, 0.30, 2.40, 1.85, -1.80, -1.50, 0.90]
sx = [0.26, 0.10, 0.14, 0.09, 0.07, 0.25, 0.19]
sy = [0.23, 0.30, 0.25, 0.43, 0.36, 0.44, 0.28]
counts = [25, 20, 20, 15, 15, 15, 15]
fam_col = reduce(vcat, [fill(families[i], counts[i]) for i in eachindex(families)])
mat_col = reduce(vcat, [["$(families[i]) $j" for j in 1:counts[i]] for i in eachindex(families)])
dens = reduce(vcat, [10.0 .^ (cx[i] .+ sx[i] .* clamp.(randn(counts[i]), -2, 2)) for i in eachindex(families)])
modl = reduce(vcat, [10.0 .^ (cy[i] .+ sy[i] .* clamp.(randn(counts[i]), -2, 2)) for i in eachindex(families)])
df = DataFrame(MATERIAL => mat_col, FAMILY => fam_col, DENSITY => dens, MODULUS => modl)

# Plot: reads only df and the constants above
rows = dropmissing(df, [FAMILY, DENSITY, MODULUS])
fams = unique(rows[!, FAMILY])
θ_pts = LinRange(0.0, 2π, 81)

# One axis-aligned ellipse per family in log-log space, scaled to enclose all its points
ellipses = map(fams) do f
    sub = rows[rows[!, FAMILY] .== f, :]
    lx, ly = log10.(sub[!, DENSITY]), log10.(sub[!, MODULUS])
    mx, my = mean(lx), mean(ly)
    sdx = length(lx) > 1 ? max(std(lx), 0.04) : 0.04
    sdy = length(ly) > 1 ? max(std(ly), 0.04) : 0.04
    k = max(maximum(sqrt.(((lx .- mx) ./ sdx) .^ 2 .+ ((ly .- my) ./ sdy) .^ 2)), 1.0) * 1.1
    (mx = mx, my = my, rx = k * sdx, ry = k * sdy)
end

xlo = minimum(e.mx - e.rx for e in ellipses) - 0.15
xhi = maximum(e.mx + e.rx for e in ellipses) + 0.15
ylo = minimum(e.my - e.ry for e in ellipses) - 0.2
yhi = maximum(e.my + e.ry for e in ellipses) + 0.35

# Performance index guide lines: straight lines on log-log axes through the mean index of the data
lρ = log10.(rows[!, DENSITY])
lE = log10.(rows[!, MODULUS])
c1 = mean(lE .- lρ)                # E/ρ = c, slope 1
c2 = mean(0.5 .* lE .- lρ)         # E^½/ρ = c, slope 2
ρ_line = 10.0 .^ LinRange(xlo, xhi, 200)
E_line1 = 10.0 .^ (c1 .+ log10.(ρ_line))
E_line2 = 10.0 .^ (2 .* c2 .+ 2 .* log10.(ρ_line))

title_str  = "Stiffness vs Weight · scatter-ashby-material · julia · makie · anyplot.ai"
title_size = max(13, round(Int, 20 * 67 / length(title_str)))

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = title_str,
    titlesize          = title_size,
    titlecolor         = INK,
    xlabel             = DENSITY,
    ylabel             = MODULUS,
    xlabelsize         = 16,
    ylabelsize         = 16,
    xticklabelsize     = 13,
    yticklabelsize     = 13,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.12),
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.12),
    xminorgridvisible  = false,
    yminorgridvisible  = false,
    xscale             = log10,
    yscale             = log10,
)

xlims!(ax, 10.0^xlo, 10.0^xhi)
ylims!(ax, 10.0^ylo, 10.0^yhi)

# Guide lines sit behind the regions and are lighter than them
lines!(ax, ρ_line, E_line1; color = INK_MUTED, linewidth = 1.2, linestyle = :dash)
lines!(ax, ρ_line, E_line2; color = INK_MUTED, linewidth = 1.2, linestyle = :dash)
# Labels on the lines, near the right and upper ends of the visible chart
x1 = xhi - 0.1
text!(ax, 10.0^x1, 10.0^(c1 + x1); text = "E/ρ = c", fontsize = 12, color = INK_MUTED, align = (:right, :bottom))
y2 = yhi - 0.35
x2 = (y2 / 2 - c2) / 1.0
text!(ax, 10.0^x2, 10.0^y2; text = "E^½/ρ = c", fontsize = 12, color = INK_MUTED, align = (:right, :bottom))

for (i, f) in enumerate(fams)
    clr = IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))]
    e = ellipses[i]
    sub = rows[rows[!, FAMILY] .== f, :]

    ell = [Point2f(10.0^(e.mx + e.rx * cos(a)), 10.0^(e.my + e.ry * sin(a))) for a in θ_pts]
    poly!(ax, ell;
        color       = RGBAf(clr.r, clr.g, clr.b, 0.45),
        strokecolor = RGBAf(clr.r, clr.g, clr.b, 0.90),
        strokewidth = 1.8,
    )

    scatter!(ax, sub[!, DENSITY], sub[!, MODULUS];
        color       = clr,
        markersize  = 12,
        strokecolor = PAGE_BG,
        strokewidth = 0.8,
    )

    # Label on the upper-right edge of its ellipse, clear of the points and of neighbouring labels
    text!(ax, 10.0^(e.mx + 0.5 * e.rx), 10.0^(e.my + 0.87 * e.ry);
        text     = f,
        fontsize = 14,
        color    = INK,
        align    = (:center, :bottom),
        offset   = (0, 4),
    )
end

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
