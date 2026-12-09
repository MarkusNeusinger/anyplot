# anyplot.ai
# line-growth-percentile: Pediatric Growth Chart with Percentile Curves
# Library: makie 0.22.10 | Julia 1.11.9
# Quality: pending | Created: 2026-06-20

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
const AGE = "Age (months)"                  # role: age_months
const PERCENTILES = [                       # role: percentile_
    "3rd percentile (kg)", "10th percentile (kg)", "25th percentile (kg)",
    "50th percentile (kg)", "75th percentile (kg)", "90th percentile (kg)",
    "97th percentile (kg)",
]
const PATIENT_AGE = "Visit age (months)"    # role: patient_age
const PATIENT_WEIGHT = "Weight (kg)"        # role: patient_value

# Data: replace this block with your own table, for example df = CSV.read("growth.csv", DataFrame)
# Approximate WHO weight-for-age reference for boys (0–36 months); the patient
# columns are missing at ages without a well-child visit.
ages = collect(Float64, 0:36)
p50 = [
     3.3,  4.5,  5.6,  6.4,  7.0,  7.5,  7.9,  8.3,  8.6,  8.9,
     9.2,  9.4,  9.6,  9.9, 10.1, 10.4, 10.6, 10.8, 11.1, 11.3,
    11.5, 11.7, 11.9, 12.1, 12.3, 12.4, 12.6, 12.8, 13.0, 13.1,
    13.3, 13.5, 13.6, 13.8, 13.9, 14.1, 14.3,
]
sd = [
    0.40, 0.52, 0.63, 0.70, 0.75, 0.79, 0.82, 0.86, 0.89, 0.92,
    0.94, 0.96, 0.98, 1.01, 1.03, 1.05, 1.07, 1.09, 1.11, 1.13,
    1.15, 1.17, 1.19, 1.21, 1.23, 1.25, 1.27, 1.29, 1.31, 1.33,
    1.35, 1.37, 1.39, 1.41, 1.43, 1.45, 1.47,
]
# Individual patient: boy tracking near the 65th percentile across well-child visits
visit_weight = Dict(0 => 3.5, 2 => 5.9, 4 => 7.3, 6 => 8.3, 9 => 9.6, 12 => 10.2,
                    15 => 11.0, 18 => 11.8, 21 => 12.2, 24 => 12.9, 30 => 13.9, 36 => 15.0)
patient = Union{Missing, Float64}[get(visit_weight, Int(a), missing) for a in ages]
df = DataFrame(
    AGE => ages,
    PERCENTILES[1] => p50 .- 1.88 .* sd,
    PERCENTILES[2] => p50 .- 1.28 .* sd,
    PERCENTILES[3] => p50 .- 0.67 .* sd,
    PERCENTILES[4] => p50,
    PERCENTILES[5] => p50 .+ 0.67 .* sd,
    PERCENTILES[6] => p50 .+ 1.28 .* sd,
    PERCENTILES[7] => p50 .+ 1.88 .* sd,
    PATIENT_AGE => ifelse.(ismissing.(patient), missing, ages),
    PATIENT_WEIGHT => patient,
)

# Plot: reads only df and the constants above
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
    subtitle           = "Boys weight-for-age — WHO reference (0–36 months)",
    subtitlecolor      = INK_SOFT,
    subtitlesize       = 15,
    xlabel             = AGE,
    ylabel             = PATIENT_WEIGHT,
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
    ygridvisible       = true,
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.12),
    xticks             = minimum(skipmissing(df[!, AGE])):6:maximum(skipmissing(df[!, AGE])),
    yticks             = 0:2:20,
)

# Limits from the data; the x-axis extends right to leave room for percentile labels
age_lo, age_hi = extrema(skipmissing(df[!, AGE]))
age_span = age_hi - age_lo
xlims!(ax, age_lo - 0.014 * age_span, age_hi + 0.167 * age_span)
ylims!(ax, minimum(skipmissing(df[!, PERCENTILES[1]])) * 0.6, maximum(skipmissing(df[!, PERCENTILES[end]])) * 1.17)

# Percentile curves, lowest to highest, with each band's opacity: outer darker, inner lighter
x = coalesce.(df[!, AGE], NaN)
curves = [coalesce.(df[!, c], NaN) for c in PERCENTILES]
band_alpha = [0.38, 0.23, 0.16, 0.16, 0.23, 0.38]
for i in 1:6
    band!(ax, x, curves[i], curves[i + 1]; color = (BAND_COLOR, band_alpha[i]))
end

# Non-median percentile curves (thin)
line_alpha = [0.50, 0.40, 0.35, 0.35, 0.40, 0.50]
for (crv, alpha) in zip(curves[[1, 2, 3, 5, 6, 7]], line_alpha)
    lines!(ax, x, crv; color = (BAND_COLOR, alpha), linewidth = 1.2)
end

# Median (P50) — emphasized and labeled in legend
lines!(ax, x, curves[4]; color = BAND_COLOR, linewidth = 2.5, label = "WHO P50 median")

# Patient data — connected scatter over the visit rows
visits = dropmissing(df, [PATIENT_AGE, PATIENT_WEIGHT])
scatterlines!(
    ax, visits[!, PATIENT_AGE], visits[!, PATIENT_WEIGHT];
    color      = PATIENT_COLOR,
    linewidth  = 2.5,
    markersize = 12,
    label      = "Patient (boy, age 0–36 mo)",
)

# Percentile labels on right margin, beside each curve's last value
label_x = age_hi + 1.5
for (i, (name, crv)) in enumerate(zip(PERCENTILES, curves))
    num = match(r"^\d+", name)
    lbl = num === nothing ? name : "P" * num.match
    yv = crv[findlast(!isnan, crv)]
    is_median = i == length(curves) ÷ 2 + 1
    lbl_color = is_median ? INK : INK_SOFT
    lbl_size  = is_median ? 14  : 13
    text!(ax, label_x, yv;
          text     = lbl,
          color    = lbl_color,
          fontsize = lbl_size,
          align    = (:left, :center),
    )
end

# Legend
axislegend(ax;
    position        = :lt,
    backgroundcolor = ELEVATED_BG,
    labelcolor      = INK,
    labelsize       = 13,
    framevisible    = false,
)

# --- Save ---
save("plot-$(THEME).png", fig; px_per_unit = 2)
