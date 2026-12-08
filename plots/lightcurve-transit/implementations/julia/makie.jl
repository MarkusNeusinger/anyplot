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

# Constants
const BASELINE = 1.0  # normalised out-of-transit flux

# Columns: set these to your table's column names
const TIME = "Orbital phase"        # role: time
const PERIOD = "Orbital period (d)" # role: period
const FLUX = "Relative flux"        # role: flux
const FLUX_ERR = "Flux uncertainty" # role: flux_err
const MODEL_FLUX = "Model flux"     # role: model_flux

# Data: replace this block with your own table, for example df = CSV.read("lightcurve.csv", DataFrame)
Random.seed!(42)
# Smooth trapezoid with quadratic ingress/egress: depth 1.2 %, t14 = 0.072, t23 = 0.044
function transit_model(phase)
    r = abs(phase)
    r >= 0.036 && return 1.0
    r <= 0.022 && return 0.988
    frac = (r - 0.022) / 0.014
    return 1.0 - 0.012 * (1.0 - frac)^2
end
n_obs = 1000
phase = (rand(n_obs) .- 0.5) .* 0.5
noise_sigma = 0.0018
model = transit_model.(phase)
df = DataFrame(
    TIME => phase,
    PERIOD => fill(3.5, n_obs),
    FLUX => model .+ randn(n_obs) .* noise_sigma,
    FLUX_ERR => fill(noise_sigma, n_obs) .* (0.75 .+ 0.5 .* rand(n_obs)),
    MODEL_FLUX => model,
)

# Plot: reads only df and the constants above
rows = sort(dropmissing(df, [TIME, MODEL_FLUX]), TIME)
phases_obs = coalesce.(rows[!, TIME], NaN)
flux_obs = coalesce.(rows[!, FLUX], NaN)
flux_err = coalesce.(rows[!, FLUX_ERR], NaN)

# Contact points read off the model: in-transit samples are those below the baseline,
# the flat bottom those at the model minimum
model_vals = rows[!, MODEL_FLUX]
depth = maximum(model_vals) - minimum(model_vals)
in_transit = rows[!, TIME][model_vals .< maximum(model_vals) - 0.001 * depth]
at_bottom = rows[!, TIME][model_vals .<= minimum(model_vals) + 0.001 * depth]
contacts_14 = isempty(in_transit) ? Float64[] : collect(extrema(in_transit))
contacts_23 = isempty(at_bottom) ? Float64[] : collect(extrema(at_bottom))

# Semi-transparent colors for observations
c1 = IMPRINT_PALETTE[1]
obs_color     = RGBA(c1.r, c1.g, c1.b, 0.80)
obs_err_color = RGBA(c1.r, c1.g, c1.b, 0.35)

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
    xlabel             = TIME,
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
vlines!(ax, contacts_14;
    color     = RGBAf(INK.r, INK.g, INK.b, 0.25),
    linewidth = 1.0,
    linestyle = :dash,
)
vlines!(ax, contacts_23;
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
    markersize  = 7,
    strokewidth = 0,
    label       = "Photometry",
)

# Best-fit transit model overlay — Imprint position 2 (lavender)
lines!(ax, rows[!, TIME], model_vals;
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
