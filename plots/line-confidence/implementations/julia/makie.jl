# anyplot.ai
# line-confidence: Line Plot with Confidence Interval
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-05

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens -----------------------------------------------------------
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const BRAND       = colorant"#009E73"  # Imprint palette position 1 — ALWAYS first series

# Columns: set these to your table's column names
const DAY       = "Days Since Launch"   # role: x
const PREDICTED = "Predicted DAU"       # role: y
const LOWER     = "Lower bound"         # role: y_lower
const UPPER     = "Upper bound"         # role: y_upper
const Y_LABEL   = "Daily Active Users"

# Data
# Daily-active-users forecast after a product launch: a saturating growth
# curve (point estimate) with a prediction interval that widens further out
# on the forecast horizon, as is typical for time-series forecasts.
Random.seed!(42)
days = collect(1:60)
noise = randn(length(days)) .* 15
predicted = @. 5000 + 4200 * (1 - exp(-days / 18)) + 40 * sin(days / 6) + noise
margin = @. 60 + 5.5 * days
df = DataFrame(
    DAY => days,
    PREDICTED => predicted,
    LOWER => predicted .- margin,
    UPPER => predicted .+ margin,
)

# Plot
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "line-confidence · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = DAY,
    ylabel             = Y_LABEL,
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
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xminorgridvisible  = false,
    yminorgridvisible  = false,
)

band_plot = band!(
    ax, Float64.(df[!, DAY]), Float64.(coalesce.(df[!, LOWER], NaN)), Float64.(coalesce.(df[!, UPPER], NaN));
    color = RGBAf(BRAND.r, BRAND.g, BRAND.b, 0.25),
)
line_plot = lines!(
    ax, df[!, DAY], coalesce.(df[!, PREDICTED], NaN);
    color     = BRAND,
    linewidth = 3,
)

axislegend(
    ax,
    [line_plot, band_plot],
    [PREDICTED, "95% prediction interval"];
    position        = :lt,
    backgroundcolor = ELEVATED_BG,
    framecolor      = INK_SOFT,
    labelcolor      = INK,
)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
