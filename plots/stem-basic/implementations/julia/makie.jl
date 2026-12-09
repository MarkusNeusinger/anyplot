# anyplot.ai
# stem-basic: Basic Stem Plot
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-07-25

using CairoMakie
using Colors
using DataFrames

# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const BRAND    = colorant"#009E73"  # Imprint palette position 1

# Columns: set these to your table's column names
const SAMPLE = "Sample Index (n)"  # role: x
const AMPLITUDE = "Amplitude"      # role: y

# Data: impulse response of a damped second-order system (classic DSP stem example)
n = 0:29
df = DataFrame(
    SAMPLE => collect(n),
    AMPLITUDE => exp.(-0.18 .* n) .* sin.(0.8 .* n),
)

# Plot
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "stem-basic · julia · makie · anyplot.ai",
    titlesize          = 22,
    titlefont          = :bold,
    titlecolor         = INK,
    xlabel             = SAMPLE,
    ylabel             = AMPLITUDE,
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
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.12),
    xgridvisible       = false,
)

stem!(ax, df[!, SAMPLE], df[!, AMPLITUDE];
    color       = BRAND,
    stemcolor   = BRAND,
    stemwidth   = 2.5,
    marker      = :circle,
    markersize  = 16,
    strokewidth = 1.5,
    strokecolor = PAGE_BG,
    trunkcolor  = INK_SOFT,
    trunkwidth  = 1.5,
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
