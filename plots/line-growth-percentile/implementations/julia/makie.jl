# anyplot.ai
# line-growth-percentile: Pediatric Growth Chart with Percentile Curves
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette — first series always #009E73
const IMPRINT_PALETTE = [
    colorant"#009E73",  # 1 brand green
    colorant"#C475FD",  # 2 lavender
    colorant"#4467A3",  # 3 blue
    colorant"#BD8233",  # 4 ochre
    colorant"#AE3030",  # 5 matte red
    colorant"#2ABCCD",  # 6 cyan
    colorant"#954477",  # 7 rose
    colorant"#99B314",  # 8 lime
]

# Boys chart: Imprint blue for bands (semantic sky/water → blue)
const BAND_COLOR    = colorant"#4467A3"  # Imprint position 3
const PATIENT_COLOR = colorant"#009E73"  # Imprint position 1 — brand green, contrasting

# Columns: set these to your table's column names
const AGE         = "Age (months)"                  # role: age_months
const PERCENTILES = ["P3", "P10", "P25", "P50", "P75", "P90", "P97"]  # role: percentile_
const PATIENT_AGE = "Patient age (months)"          # role: patient_age
const PATIENT_KG  = "Patient weight (kg)"           # role: patient_value
const WEIGHT      = "Weight (kg)"                   # role: measurement

# Data
# Synthetic WHO-style weight-for-age curves for boys (0–36 months), one point every half month:
# a smooth median plus a log-scale spread, percentile = median * exp(z * spread)
ages = collect(Float64, 0:0.5:36)
median_kg = 3.297 .+ 3.317 .* (1 .- exp.(-ages ./ 2.5)) .+ 0.27098 .* ages .- 0.0015965 .* ages .^ 2
spread = 0.108 .+ 0.04 .* exp.(-ages ./ 2.5) .+ 0.0004 .* ages

# Individual patient: boy tracking between the 50th and 75th percentile across well-child visits
patient_ages   = Float64[0, 2, 4, 6, 9, 12, 15, 18, 21, 24, 30, 36]
patient_weight = [3.5, 5.9, 7.3, 8.3, 9.5, 10.2, 11.0, 11.8, 12.2, 12.9, 13.9, 15.0]
pad = length(ages) - length(patient_ages)

z_scores = [-1.88, -1.28, -0.67, 0.0, 0.67, 1.28, 1.88]  # P3 … P97

df = DataFrame(
    AGE         => ages,
    [PERCENTILES[i] => median_kg .* exp.(z .* spread) for (i, z) in enumerate(z_scores)]...,
    PATIENT_AGE => vcat(patient_ages, fill(missing, pad)),
    PATIENT_KG  => vcat(patient_weight, fill(missing, pad)),
)

# Plot
# Connected marks draw missing cells as gaps; limits skip them
col(c) = coalesce.(df[!, c], NaN)
x = col(AGE)
p3, p10, p25, p50, p75, p90, p97 = (col(c) for c in PERCENTILES)
median_col = PERCENTILES[cld(end, 2)]
age_max = maximum(skipmissing(df[!, AGE]))
patient = dropmissing(df, [PATIENT_AGE, PATIENT_KG])
title_str = "line-growth-percentile · julia · makie · anyplot.ai"

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = title_str,
    titlesize          = 20,
    titlecolor         = INK,
    subtitle           = "Boys weight-for-age — WHO-style synthetic reference (0–36 months)",
    subtitlecolor      = INK_SOFT,
    subtitlesize       = 13,
    xlabel             = AGE,
    ylabel             = WEIGHT,
    xlabelsize         = 16,
    ylabelsize         = 16,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticklabelsize     = 13,
    yticklabelsize     = 13,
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
    ygridvisible       = false,
    xticks             = 0:6:36,
    yticks             = 2:2:20,
)

# Extend x-axis right to leave room for percentile labels
x_lo = minimum(skipmissing(df[!, AGE])) - 0.5
xlims!(ax, x_lo, age_max + 6.0)
ylims!(ax, minimum(skipmissing(df[!, first(PERCENTILES)])) - 1.5, max(20.0, maximum(skipmissing(df[!, last(PERCENTILES)])) + 2.0))

# Horizontal grid drawn only under the curves, so none runs through a percentile label
for yg in 2:2:20
    lines!(ax, [x_lo, age_max], [yg, yg]; color = RGBAf(INK.r, INK.g, INK.b, 0.12), linewidth = 1)
end

# Percentile bands — graduated: outer bands darker, inner bands lighter
# Wider alpha spread so the steps stay distinct on the dark page too
band_alpha = THEME == "light" ? (0.42, 0.24, 0.10) : (0.55, 0.30, 0.12)
band!(ax, x, p3,  p10; color = (BAND_COLOR, band_alpha[1]))
band!(ax, x, p10, p25; color = (BAND_COLOR, band_alpha[2]))
band!(ax, x, p25, p50; color = (BAND_COLOR, band_alpha[3]))
band!(ax, x, p50, p75; color = (BAND_COLOR, band_alpha[3]))
band!(ax, x, p75, p90; color = (BAND_COLOR, band_alpha[2]))
band!(ax, x, p90, p97; color = (BAND_COLOR, band_alpha[1]))

# Non-median percentile curves (thin)
for (crv, alpha) in [
    (p3, 0.50), (p10, 0.40), (p25, 0.35),
    (p75, 0.35), (p90, 0.40), (p97, 0.50),
]
    lines!(ax, x, crv; color = (BAND_COLOR, alpha), linewidth = 1.2)
end

# Median (P50) — emphasized and labeled in legend
lines!(ax, x, p50; color = BAND_COLOR, linewidth = 2.5, label = "P50 median (WHO-style)")

# Patient data — connected scatter
scatterlines!(
    ax, patient[!, PATIENT_AGE], patient[!, PATIENT_KG];
    color      = PATIENT_COLOR,
    linewidth  = 2.5,
    markersize = 12,
    label      = "Patient (boy, age 0–36 mo)",
)

# Percentile labels on right margin
label_x = age_max + 1.5
for c in PERCENTILES
    lbl_color = c == median_col ? INK : INK_SOFT
    lbl_size  = c == median_col ? 14  : 13
    yv = collect(skipmissing(df[!, c]))[end]
    text!(ax, label_x, yv;
          text     = c,
          color    = lbl_color,
          fontsize = lbl_size,
          align    = (:left, :center),
    )
end

# Legend
axislegend(ax;
    position        = :lt,
    backgroundcolor = ELEVATED_BG,
    framecolor      = INK_SOFT,
    labelcolor      = INK,
    labelsize       = 13,
    framevisible    = false,
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
