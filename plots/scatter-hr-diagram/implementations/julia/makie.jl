# anyplot.ai
# scatter-hr-diagram: Hertzsprung-Russell Diagram
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-04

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

# Imprint palette — 8 hues, hybrid-v3 sort, theme-independent
const IMPRINT_PALETTE = [
    colorant"#009E73",  # 1 — brand green (first series)
    colorant"#C475FD",  # 2 — lavender
    colorant"#4467A3",  # 3 — blue
    colorant"#BD8233",  # 4 — ochre
    colorant"#AE3030",  # 5 — matte red
    colorant"#2ABCCD",  # 6 — cyan
    colorant"#954477",  # 7 — rose
    colorant"#99B314",  # 8 — lime
]

# Spectral types run hot -> cool (O..M), colored blue -> cyan -> neutral (white) -> lime -> amber -> ochre -> red
# (the Notes' conventional order; amber and the muted neutral are the style guide's semantic anchors).
const SPECTRAL_ORDER = ["O", "B", "A", "F", "G", "K", "M"]
const SPECTRAL_COLORS = Dict{String, typeof(IMPRINT_PALETTE[1])}(
    "O" => IMPRINT_PALETTE[3],                                       # #4467A3 blue
    "B" => IMPRINT_PALETTE[6],                                       # #2ABCCD cyan (blue-white)
    "A" => THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F", # muted neutral (white)
    "F" => IMPRINT_PALETTE[8],                                       # #99B314 lime (yellow-white)
    "G" => colorant"#DDCC77",                                        # amber (yellow)
    "K" => IMPRINT_PALETTE[4],                                       # #BD8233 ochre (orange)
    "M" => IMPRINT_PALETTE[5],                                       # #AE3030 matte red
)

# Assign spectral type by surface temperature (standard Harvard classification)
function spectral_type(T::Float64)
    T < 3700  && return "M"
    T < 5200  && return "K"
    T < 6000  && return "G"
    T < 7500  && return "F"
    T < 10000 && return "A"
    T < 30000 && return "B"
    return "O"
end

# Constants
const SUN_TEMP = 5778.0  # K, the Sun (G2V) reference point
const SUN_LUM  = 1.0     # L☉, by definition
const MS_SLOPE = 7.5  # log-log slope of the main sequence: ~4e-3 L☉ at 2,800 K to ~4e5 L☉ at 32,000 K

# Columns: set these to your table's column names
const TEMPERATURE   = "Surface Temperature (K)"  # role: temperature
const LUMINOSITY    = "Luminosity (L☉)"          # role: luminosity
const SPECTRAL_TYPE = "Spectral type"            # role: spectral_type
const STAR_NAME     = "Star name"                # role: star_name
const REGION        = "Region"                   # role: region

# Data: synthetic stellar populations for the HR diagram; replace this block with your own table
Random.seed!(42)
n_ms = 200
ms_temp = exp.(range(log(2800.0), log(32000.0), length=n_ms) .+ randn(n_ms) .* 0.05)
ms_lum  = (ms_temp ./ SUN_TEMP) .^ MS_SLOPE .* exp.(randn(n_ms) .* 0.35)

n_rg = 45
rg_temp = exp.(log(3900.0) .+ randn(n_rg) .* 0.16)
rg_lum  = exp.(range(log(10.0), log(600.0), length=n_rg) .+ randn(n_rg) .* 0.35)

n_sg = 18
sg_temp = exp.(range(log(3500.0), log(22000.0), length=n_sg) .+ randn(n_sg) .* 0.18)
sg_lum  = exp.(range(log(30000.0), log(800000.0), length=n_sg) .+ randn(n_sg) .* 0.25)

n_wd = 28
wd_temp = exp.(range(log(9000.0), log(55000.0), length=n_wd) .+ randn(n_wd) .* 0.12)
wd_lum  = exp.(range(log(0.0001), log(0.008), length=n_wd) .+ randn(n_wd) .* 0.30)

# Merge all populations; spectral types come from temperature
all_temp = vcat(ms_temp, rg_temp, sg_temp, wd_temp)
df = DataFrame(
    TEMPERATURE => all_temp,
    LUMINOSITY => vcat(ms_lum, rg_lum, sg_lum, wd_lum),
    SPECTRAL_TYPE => spectral_type.(all_temp),
    STAR_NAME => fill("", length(all_temp)),
    REGION => vcat(
        fill("Main Sequence", n_ms), fill("Red Giants", n_rg),
        fill("Supergiants", n_sg), fill("White Dwarfs", n_wd),
    ),
)

# Plot: reads only df and the constants above

# Figure
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "scatter-hr-diagram · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = TEMPERATURE,
    ylabel             = LUMINOSITY,
    xlabelsize         = 14,
    ylabelsize         = 14,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticklabelsize     = 12,
    yticklabelsize     = 12,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridvisible       = false,                  # y-only grid reduces clutter on scatter
    ygridcolor         = RGBAf(Float32(INK.r), Float32(INK.g), Float32(INK.b), 0.12f0),
    xscale             = log10,
    yscale             = log10,
    xreversed          = true,
    xticks             = ([3000, 5000, 10000, 20000, 40000],
                          ["3k", "5k", "10k", "20k", "40k"]),
    yticks             = LogTicks(-4:2:6),
)

# Faint main-sequence reference spine highlights the diagonal trend
ms_T_spine = collect(range(minimum(skipmissing(df[!, TEMPERATURE])), 32000.0, length=120))
ms_L_spine = (ms_T_spine ./ SUN_TEMP) .^ MS_SLOPE
lines!(ax, ms_T_spine, ms_L_spine;
    color = (INK_SOFT, 0.30), linewidth = 1.5, linestyle = :dash)

# Scatter by spectral type, hot to cool
for stype in SPECTRAL_ORDER
    rows = dropmissing(df[df[!, SPECTRAL_TYPE] .== stype, :], [TEMPERATURE, LUMINOSITY])
    isempty(rows) && continue
    scatter!(ax, rows[!, TEMPERATURE], rows[!, LUMINOSITY];
        color       = (SPECTRAL_COLORS[stype], 0.85),
        markersize  = 8,
        strokewidth = 0,
        label       = stype * "-type")
end

# Sun reference — G2V, brand-green star5 marker (amber is the G-type color)
scatter!(ax, [SUN_TEMP], [SUN_LUM];
    color       = IMPRINT_PALETTE[1],
    markersize  = 22,
    marker      = :star5,
    strokewidth = 1.5,
    strokecolor = INK,
    label       = "Sun (G2V)")

# Region labels — placed in whitespace away from dense populations
text!(ax, 7000.0, 25.0;
    text = "Main Sequence", fontsize = 12, color = INK_SOFT, align = (:center, :center))
text!(ax, 3750.0, 200.0;
    text = "Red Giants",    fontsize = 12, color = INK_SOFT, align = (:center, :center))
text!(ax, 7500.0, 25000.0;
    text = "Supergiants",   fontsize = 12, color = INK_SOFT, align = (:center, :center))
text!(ax, 30000.0, 0.00003;
    text = "White Dwarfs",  fontsize = 12, color = INK_SOFT, align = (:center, :center))

# Room right of the cool end keeps the legend clear of the M-type stars
xlims!(ax, maximum(skipmissing(df[!, TEMPERATURE])) * 1.15, minimum(skipmissing(df[!, TEMPERATURE])) / 1.7)
ylims!(ax, 3e-6, 3e6)

# Legend
axislegend(ax;
    position        = :rb,
    backgroundcolor = ELEVATED_BG,
    framecolor      = INK_SOFT,
    labelcolor      = INK,
    labelsize       = 12,
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
