# anyplot.ai
# phase-diagram-pt: Thermodynamic Phase Diagram (Pressure-Temperature)
# Library: makie 0.22.10 | Julia 1.11.9
# Quality: pending | Created: 2026-06-08

using CairoMakie
using DataFrames
using Colors
using Random

# Theme tokens (Imprint palette — see prompts/default-style-guide.md)
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED   = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
const R_GAS      = 8.314             # universal gas constant (J·mol⁻¹·K⁻¹)

# Columns: set these to your table's column names
const TEMPERATURE    = "Temperature (K)"   # role: temperature
const PRESSURE       = "Pressure (Pa)"     # role: pressure
const PHASE_BOUNDARY = "Phase boundary"    # role: phase_boundary

# Data: replace this block with your own table, for example df = CSV.read("water.csv", DataFrame)
Random.seed!(42)
# Water: triple point 273.16 K / 611.73 Pa, critical point 647.1 K / 22.064 MPa
t_tp, p_tp = 273.16, 611.73
t_c, p_c = 647.1, 22.064e6
l_lg = R_GAS * log(p_c / p_tp) / (1 / t_tp - 1 / t_c)   # J/mol — effective vaporization heat, curve passes through both points
l_sg = 51300.0   # J/mol — effective sublimation heat
melt_slope = -13.5e6   # Pa/K — water's anomalous negative melting slope
p_melt_top = 5.0e7     # Pa

t_lg = collect(range(t_tp, t_c; length = 200))
t_sg = collect(range(220.0, t_tp; length = 100))
t_sl = collect(range(t_tp + (p_melt_top - p_tp) / melt_slope, t_tp; length = 80))
df = DataFrame(
    TEMPERATURE => vcat(t_lg, t_sl, t_sg),
    PRESSURE => vcat(
        p_tp .* exp.(-l_lg / R_GAS .* (1.0 ./ t_lg .- 1.0 / t_tp)),
        p_tp .+ melt_slope .* (t_sl .- t_tp),
        p_tp .* exp.(-l_sg / R_GAS .* (1.0 ./ t_sg .- 1.0 / t_tp)),
    ),
    PHASE_BOUNDARY => vcat(
        fill("Liquid–Gas", length(t_lg)),
        fill("Solid–Liquid", length(t_sl)),
        fill("Solid–Gas", length(t_sg)),
    ),
)

# Plot: reads only df and the constants above
# Rows with both values; a missing cell is skipped instead of failing the limits
pts = dropmissing(df, [TEMPERATURE, PRESSURE])
boundaries = unique(pts[!, PHASE_BOUNDARY])
temp = pts[!, TEMPERATURE]
pres = pts[!, PRESSURE]

# The liquid-gas curve is the boundary that reaches the highest temperature (it ends at the
# critical point); the triple point is where that curve starts
reach = [maximum(pts[pts[!, PHASE_BOUNDARY] .== name, TEMPERATURE]) for name in boundaries]
lg = pts[pts[!, PHASE_BOUNDARY] .== boundaries[argmax(reach)], :]
tp_row = lg[argmin(lg[!, TEMPERATURE]), :]
cp_row = lg[argmax(lg[!, TEMPERATURE]), :]
t_triple, p_triple = tp_row[TEMPERATURE], tp_row[PRESSURE]
t_crit, p_crit = cp_row[TEMPERATURE], cp_row[PRESSURE]

x_lo, x_hi = minimum(temp), maximum(temp) * 1.05
y_lo, y_hi = minimum(pres) / 2, maximum(pres) * 4
decades = ceil(Int, log10(y_lo)):floor(Int, log10(y_hi))   # whole powers of ten for the log axis
t_mid = t_triple + 0.45 * (t_crit - t_triple)

GRID_COLOR = RGBAf(Float32(INK.r), Float32(INK.g), Float32(INK.b), 0.12f0)
SC_FILL = RGBAf(Float32(INK_MUTED.r), Float32(INK_MUTED.g), Float32(INK_MUTED.b), 0.08f0)

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "Water Phase Diagram · phase-diagram-pt · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = TEMPERATURE,
    ylabel             = PRESSURE,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xlabelsize         = 14,
    ylabelsize         = 14,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    xticklabelsize     = 12,
    yticklabelsize     = 12,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    yscale             = log10,
    yticks             = (10.0 .^ decades, [rich("10", rich(string(d); offset = (0.1, 0.4), fontsize = 9)) for d in decades]),
    limits             = (x_lo, x_hi, y_lo, y_hi),
    xgridcolor         = GRID_COLOR,
    ygridcolor         = GRID_COLOR,
    xminorgridvisible  = false,
    yminorgridvisible  = false,
)

# Supercritical fluid region: subtle shaded polygon behind the curves
poly!(ax, Point2f[(t_crit, p_crit), (x_hi, p_crit), (x_hi, y_hi), (t_crit, y_hi)];
    color = SC_FILL, strokewidth = 0)

# Phase boundary curves, one colour per boundary
for (i, name) in enumerate(boundaries)
    rows = pts[pts[!, PHASE_BOUNDARY] .== name, :]
    lines!(ax, rows[!, TEMPERATURE], rows[!, PRESSURE];
        color = IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))], linewidth = 3.0, label = name)
end

# Triple point and critical point
scatter!(ax, [t_triple], [p_triple]; color = INK, markersize = 16, marker = :circle, strokewidth = 0)
scatter!(ax, [t_crit], [p_crit]; color = INK, markersize = 18, marker = :star5, strokewidth = 0)

text!(ax, t_triple + 5.0, p_triple * 0.4;
    text     = "Triple Point\n($(round(t_triple; digits = 2)) K, $(round(p_triple; digits = 1)) Pa)",
    color    = INK,
    fontsize = 15,
    align    = (:left, :top),
)
text!(ax, t_crit - 5.0, p_crit * 0.38;
    text     = "Critical Point\n($(round(t_crit; digits = 1)) K, $(round(p_crit / 1e6; digits = 1)) MPa)",
    color    = INK,
    fontsize = 15,
    align    = (:right, :top),
)

# Phase region labels, placed inside their own areas
text!(ax, x_lo + 0.06 * (x_hi - x_lo), sqrt(p_triple * y_hi) / 5;
    text = "SOLID", color = INK_MUTED, fontsize = 16, font = :bold, align = (:center, :center))
text!(ax, t_mid, p_crit * 0.4;
    text = "LIQUID", color = INK_MUTED, fontsize = 16, font = :bold, align = (:center, :center))
text!(ax, t_mid, p_triple * 2.5;
    text = "GAS", color = INK_MUTED, fontsize = 16, font = :bold, align = (:center, :center))
text!(ax, (t_crit + x_hi) / 2, sqrt(p_crit * y_hi);
    text = "SUPER-\nCRITICAL\nFLUID", color = INK_MUTED, fontsize = 13, align = (:center, :center))

axislegend(ax;
    position        = :rb,
    framevisible    = true,
    framecolor      = INK_SOFT,
    backgroundcolor = ELEVATED_BG,
    labelcolor      = INK,
    labelsize       = 12,
    patchsize       = (30, 12),
)

save("plot-$(THEME).png", fig; px_per_unit = 2)
