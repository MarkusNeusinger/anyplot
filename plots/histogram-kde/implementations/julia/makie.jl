# anyplot.ai
# histogram-kde: Histogram with KDE Overlay
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 86/100 | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens -----------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"

# Imprint categorical palette — 8 hues, theme-independent, hybrid-v3 sort
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const DURATION = "Session Duration (minutes)"  # role: values

# Data: replace this block with your own table, for example df = CSV.read("sessions.csv", DataFrame)
# Customer session duration on a marketing site — right-skewed: most visits
# are brief, a long tail of engaged sessions stretches the distribution.
Random.seed!(42)
n = 600
df = DataFrame(DURATION => exp.(1.1 .+ 0.55 .* randn(n)))

# Plot: reads only df and the constants above
rows = dropmissing(df, [DURATION])
session_minutes = rows[!, DURATION]
n_bins = 30

# Tallest histogram bar (density scale), used to place the callout
lo, hi = extrema(session_minutes)
bin_width = (hi - lo) / n_bins
bin_counts = [count(x -> lo + (k - 1) * bin_width <= x < lo + k * bin_width || (k == n_bins && x == hi), session_minutes) for k in 1:n_bins]
peak_bin = argmax(bin_counts)
peak_x = lo + (peak_bin - 0.5) * bin_width
peak_density = bin_counts[peak_bin] / (length(session_minutes) * bin_width)
span = hi - lo

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "histogram-kde · julia · makie · anyplot.ai",
    titlesize          = 25,
    titlecolor         = INK,
    xlabel             = DURATION,
    ylabel             = "Density",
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
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xgridvisible       = false,
)

hist!(
    ax, session_minutes;
    bins = n_bins,
    normalization = :pdf,
    color = (IMPRINT_PALETTE[1], 0.5),
    strokewidth = 0,
    label = "Observed sessions",
)

density!(
    ax, session_minutes;
    color = :transparent,
    strokecolor = IMPRINT_PALETTE[2],
    strokewidth = 3.5,
    label = "KDE",
)

axislegend(
    ax;
    position = :rt,
    labelcolor = INK,
    backgroundcolor = ELEVATED_BG,
    framevisible = false,
)

# Annotation: call out the peak session length
text!(
    ax, peak_x + 0.14 * span, peak_density;
    text = "Peak ~$(round(Int, peak_x)) min\nsessions",
    color = INK_SOFT,
    fontsize = 13,
    align = (:left, :center),
)
lines!(
    ax, [peak_x + 0.13 * span, peak_x + 0.02 * span], [peak_density, peak_density];
    color = INK_SOFT,
    linewidth = 1.2,
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
