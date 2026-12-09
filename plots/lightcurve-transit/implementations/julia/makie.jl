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

# Columns: set these to your table's column names
const TIME = "Time (days)"           # role: time
const PERIOD = "Orbital period (days)"  # role: period
const FLUX = "Relative Flux"         # role: flux
const FLUX_ERR = "Flux uncertainty"  # role: flux_err
const MODEL = "Transit model flux"   # role: model_flux
const PHASE_LABEL = "Orbital Phase"  # axis title of the folded time

# Data: replace this block with your own table, for example df = CSV.read("lightcurve.csv", DataFrame)
Random.seed!(42)
# Transit model: smooth trapezoid with quadratic ingress/egress ramps
# (center 0.0, depth 1.2 %, total duration 0.072, flat bottom 0.044)
function transit_model(phase)
    r = abs(phase)
    r >= 0.036 && return 1.0
    r <= 0.022 && return 0.988
    frac = (r - 0.022) / 0.014   # 0 at 2nd contact, 1 at 1st contact
    return 1.0 - 0.012 * (1.0 - frac)^2
end
n_obs = 400
period = 3.5
noise_sigma = 0.0018
phase_raw = (rand(n_obs) .- 0.5) .* 0.5
model_raw = transit_model.(phase_raw)
flux_raw = model_raw .+ randn(n_obs) .* noise_sigma
err_raw = fill(noise_sigma, n_obs) .* (0.75 .+ 0.5 .* rand(n_obs))
cycle = rand(0:9, n_obs)   # which transit event each measurement belongs to
# Dense model grid: rows without a measurement, so the model curve stays smooth
grid = collect(range(-0.25, 0.25, length = 500))
df = DataFrame(
    TIME => vcat((cycle .+ phase_raw) .* period, grid .* period),
    PERIOD => fill(period, n_obs + length(grid)),
    FLUX => vcat(flux_raw, fill(missing, length(grid))),
    FLUX_ERR => vcat(err_raw, fill(missing, length(grid))),
    MODEL => vcat(model_raw, transit_model.(grid)),
)

# Plot: reads only df and the constants above
# Phase folding: time modulo period, centered on the transit at phase 0
phase_all = coalesce.(mod.(df[!, TIME] ./ df[!, PERIOD] .+ 0.5, 1.0) .- 0.5, NaN)
order = sortperm(phase_all)
phases = phase_all[order]
flux = coalesce.(df[!, FLUX], NaN)[order]
flux_err = coalesce.(df[!, FLUX_ERR], NaN)[order]
model_flux = coalesce.(df[!, MODEL], NaN)[order]
measured = isfinite.(flux)   # rows with a measurement; the others only carry the model

# Reference levels derived from the model column: baseline, and the contact points
# (first/last phase below the baseline = 1st/4th contact; first/last phase at the
# minimum = 2nd/3rd contact)
baseline = maximum(filter(isfinite, model_flux))
floor_flux = minimum(filter(isfinite, model_flux))
in_transit = phases[model_flux .< baseline]
in_bottom = phases[model_flux .<= floor_flux]
contact_outer = isempty(in_transit) ? Float64[] : collect(extrema(in_transit))
contact_inner = isempty(in_bottom) ? Float64[] : collect(extrema(in_bottom))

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
    xlabel             = PHASE_LABEL,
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
hlines!(ax, [baseline];
    color     = RGBAf(INK.r, INK.g, INK.b, 0.35),
    linewidth = 1.0,
    linestyle = :dash,
)

# Transit contact-point markers: 1st/4th contact (ingress/egress boundaries)
# and 2nd/3rd contact (flat-bottom edges)
vlines!(ax, contact_outer;
    color     = RGBAf(INK.r, INK.g, INK.b, 0.25),
    linewidth = 1.0,
    linestyle = :dash,
)
vlines!(ax, contact_inner;
    color     = RGBAf(INK.r, INK.g, INK.b, 0.18),
    linewidth = 1.0,
    linestyle = :dot,
)

# Error bars rendered first so scatter points sit on top
errorbars!(ax, phases[measured], flux[measured], flux_err[measured];
    color        = obs_err_color,
    whiskerwidth = 5,
)

# Scattered photometric measurements — Imprint position 1 (brand green)
scatter!(ax, phases[measured], flux[measured];
    color       = obs_color,
    markersize  = 9,
    strokewidth = 0,
    label       = "Photometry",
)

# Best-fit transit model overlay — Imprint position 2 (lavender)
lines!(ax, phases, model_flux;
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
