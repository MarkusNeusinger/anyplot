# anyplot.ai
# lightcurve-transit: Astronomical Light Curve
# Library: makie 0.22.10 | Julia 1.11.9
# Quality: pending | Created: 2026-06-20

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens — Imprint palette (see prompts/default-style-guide.md)
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

const IMPRINT_PALETTE = [
    colorant"#009E73",  # 1 — brand green (always first series)
    colorant"#C475FD",  # 2 — lavender
    colorant"#4467A3",  # 3 — blue
    colorant"#BD8233",  # 4 — ochre
    colorant"#AE3030",  # 5 — matte red
    colorant"#2ABCCD",  # 6 — cyan
    colorant"#954477",  # 7 — rose
    colorant"#99B314",  # 8 — lime
]

# Transit model: smooth trapezoid with quadratic ingress/egress ramps
# (depth 1.2 %, total duration 0.072 phase, flat bottom 0.044 phase)
const BASELINE    = 1.0
const DEPTH       = 0.012
const HALF_T14    = 0.036   # 1st/4th contact (ingress/egress boundaries)
const HALF_T23    = 0.022   # 2nd/3rd contact (flat-bottom edges)
const NOISE_SIGMA = 0.0018

function transit_model(phase)
    r = abs(phase)
    r >= HALF_T14 && return BASELINE
    r <= HALF_T23 && return BASELINE - DEPTH
    frac = (r - HALF_T23) / (HALF_T14 - HALF_T23)   # 0 at 2nd contact, 1 at 1st contact
    return BASELINE - DEPTH * (1.0 - frac)^2
end

# Columns: set these to your table's column names
const TIME = "Time (days)"           # role: time
const PERIOD = "Period (days)"       # role: period
const FLUX = "Relative Flux"         # role: flux
const FLUX_ERR = "Flux Error"        # role: flux_err
const MODEL_FLUX = "Model Flux"      # role: model_flux

# Data: replace this block with your own table, for example df = CSV.read("transit.csv", DataFrame)
Random.seed!(42)
n_obs        = 400
phases_raw   = (rand(n_obs) .- 0.5) .* 0.5
flux_raw     = transit_model.(phases_raw) .+ randn(n_obs) .* NOISE_SIGMA
flux_err_raw = fill(NOISE_SIGMA, n_obs) .* (0.75 .+ 0.5 .* rand(n_obs))
orbital_period = 3.5
df = sort(
    DataFrame(
        TIME => phases_raw .* orbital_period,
        PERIOD => fill(orbital_period, n_obs),
        FLUX => flux_raw,
        FLUX_ERR => flux_err_raw,
        MODEL_FLUX => transit_model.(phases_raw),
    ),
    TIME,
)

# Plot: reads only df and the constants above
# Phase folding: time modulo the period, centred on the transit at phase 0
phases_obs = mod.(df[!, TIME] ./ df[!, PERIOD] .+ 0.5, 1.0) .- 0.5
flux_obs   = df[!, FLUX]
flux_err   = df[!, FLUX_ERR]

# Dense model curve for a smooth overlay (the model column holds its values at the observed phases)
phases_curve = collect(range(minimum(skipmissing(phases_obs)), maximum(skipmissing(phases_obs)), length=500))
model_curve  = transit_model.(phases_curve)

# Semi-transparent colors for observations
c1 = IMPRINT_PALETTE[1]
obs_color     = RGBA(c1.r, c1.g, c1.b, 0.60)
obs_err_color = RGBA(c1.r, c1.g, c1.b, 0.28)

# Figure — landscape 3200×1800 px (size × px_per_unit = 1600×2 = 3200)
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "Exoplanet Transit · lightcurve-transit · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = "Orbital Phase",
    ylabel             = FLUX,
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
    xgridvisible       = false,
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.12),
    xminorgridvisible  = false,
    yminorgridvisible  = false,
)

# Baseline flux=1.0 reference — marks the out-of-transit level
hlines!(ax, [BASELINE];
    color     = RGBAf(INK.r, INK.g, INK.b, 0.35),
    linewidth = 1.0,
    linestyle = :dash,
)

# Transit contact-point markers: 1st/4th contact (ingress/egress boundaries)
# and 2nd/3rd contact (flat-bottom edges)
vlines!(ax, [-HALF_T14, HALF_T14];
    color     = RGBAf(INK.r, INK.g, INK.b, 0.25),
    linewidth = 1.0,
    linestyle = :dash,
)
vlines!(ax, [-HALF_T23, HALF_T23];
    color     = RGBAf(INK.r, INK.g, INK.b, 0.18),
    linewidth = 1.0,
    linestyle = :dot,
)

# Error bars rendered first so scatter points sit on top
errorbars!(ax, phases_obs, flux_obs, flux_err;
    color        = obs_err_color,
    whiskerwidth = 5,
)

# Scattered photometric measurements — Imprint position 1 (brand green)
scatter!(ax, phases_obs, flux_obs;
    color       = obs_color,
    markersize  = 9,
    strokewidth = 0,
    label       = "Photometry",
)

# Best-fit transit model overlay — Imprint position 2 (lavender)
lines!(ax, phases_curve, model_curve;
    color     = IMPRINT_PALETTE[2],
    linewidth = 4.0,
    label     = "Transit Model",
)

axislegend(ax;
    position        = :rb,
    backgroundcolor = ELEVATED_BG,
    framecolor      = INK_SOFT,
    labelcolor      = INK,
    labelsize       = 12,
)

save("plot-$(THEME).png", fig; px_per_unit = 2)
