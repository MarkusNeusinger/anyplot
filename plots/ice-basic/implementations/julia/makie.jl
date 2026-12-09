# anyplot.ai
# ice-basic: Individual Conditional Expectation (ICE) Plot
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random
using Statistics

# --- Theme tokens -----------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
const BRAND          = IMPRINT_PALETTE[1]  # ALWAYS first series
const ANYPLOT_NEUTRAL = INK                # baseline / reference line
const RESPONDER_COLOR     = BRAND                 # responders — primary story, brand green
const NONRESPONDER_COLOR  = IMPRINT_PALETTE[2]    # non-responders — Imprint position 2, lavender
const ICE_ALPHA           = THEME == "light" ? 0.28 : 0.38  # a little more opacity keeps the lines visible on the dark page

# Columns
const DOSAGE      = "Drug Dosage (mg)"             # role: feature_value
const RISK        = "Predicted Relapse Risk (%)"   # role: prediction
const PATIENT     = "Patient"                      # role: observation_id

# Data
# ICE curves from a gradient-boosted risk model: predicted relapse-risk score
# as a function of drug dosage, one curve per simulated patient. ~65% respond
# to dosage (risk falls with dose); the rest show little response.
Random.seed!(42)
n_patients  = 80
n_grid      = 60
dosage_grid = collect(range(0, 100; length = n_grid))
responder   = rand(n_patients) .< 0.65

risk_curves = Matrix{Float64}(undef, n_grid, n_patients)
for i in 1:n_patients
    baseline = 55 + randn() * 8
    # Smooth patient-specific wiggle instead of per-point noise
    wiggle = (1.2 + rand()) .* sin.(2π .* (1.5 .+ rand()) .* dosage_grid ./ 100 .+ 2π * rand())
    if responder[i]
        slope     = -0.34 + randn() * 0.07
        curvature = 0.0014 + randn() * 0.0004
        risk_curves[:, i] = baseline .+ slope .* dosage_grid .+
                            curvature .* dosage_grid .^ 2 .+ wiggle
    else
        slope = 0.04 + randn() * 0.05
        risk_curves[:, i] = baseline .+ slope .* dosage_grid .+ wiggle
    end
end

df = DataFrame(
    PATIENT   => repeat(1:n_patients; inner = n_grid),
    DOSAGE    => repeat(dosage_grid; outer = n_patients),
    RISK      => vec(risk_curves),
)

# Plot
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "ice-basic · julia · makie · anyplot.ai",
    titlesize          = 26,
    titlecolor         = INK,
    xlabel             = DOSAGE,
    ylabel             = RISK,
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
    xticks             = LinearTicks(7),
    yticks             = LinearTicks(8),
    xgridvisible       = false,
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xminorgridvisible  = false,
    yminorgridvisible  = false,
)

patients = unique(df[!, PATIENT])

# A patient responds when predicted risk falls across the dosage range.
for p in patients
    rows = sort(df[df[!, PATIENT] .== p, :], DOSAGE)
    risk = coalesce.(rows[!, RISK], NaN)
    drop = last(filter(!isnan, risk)) - first(filter(!isnan, risk))
    lines!(
        ax, rows[!, DOSAGE], risk;
        color     = (drop < -8 ? RESPONDER_COLOR : NONRESPONDER_COLOR, ICE_ALPHA),
        linewidth = 1.3,
    )
end

pdp = combine(groupby(df, DOSAGE), RISK => (v -> mean(skipmissing(v))) => RISK)
lines!(
    ax, pdp[!, DOSAGE], pdp[!, RISK];
    color     = ANYPLOT_NEUTRAL,
    linewidth = 5,
    label     = "Population average (PDP)",
)

axislegend(
    ax,
    [LineElement(color = RESPONDER_COLOR, linewidth = 3),
     LineElement(color = NONRESPONDER_COLOR, linewidth = 3),
     LineElement(color = ANYPLOT_NEUTRAL, linewidth = 5)],
    ["Responders (ICE)", "Non-responders (ICE)", "Population average (PDP)"];
    position        = :rt,
    backgroundcolor = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420",
    labelcolor      = INK_SOFT,
    framevisible    = true,
    framecolor      = INK_SOFT,
    framewidth      = 1,
)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
