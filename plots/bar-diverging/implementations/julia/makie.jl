# anyplot.ai
# bar-diverging: Diverging Bar Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames

# --- Theme tokens ------------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette — semantic exception: positive/negative sentiment maps to
# brand green (position 1) and matte red (position 5, the bad/loss anchor).
const POSITIVE = colorant"#009E73"
const NEGATIVE = colorant"#AE3030"

# Columns: set these to your table's column names
const CATEGORY = "Survey topic"                       # role: category
const VALUE = "Net Agreement (percentage points)"     # role: value

# Data
df = DataFrame(
    CATEGORY => [
        "Compensation", "Onboarding Process", "Recognition", "Workload Balance",
        "Remote Flexibility", "Team Collaboration", "Management Support",
        "Career Growth", "Learning Resources", "Company Culture",
    ],
    VALUE => [-42.0, -28.0, -15.0, -9.0, 6.0, 14.0, 21.0, 33.0, 38.0, 47.0],
)
sort!(df, VALUE)

# Plot
categories = df[!, CATEGORY]
values = coalesce.(df[!, VALUE], NaN)
bar_colors = [v >= 0 ? POSITIVE : NEGATIVE for v in values]

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "Employee Engagement Survey · bar-diverging · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = VALUE,
    xlabelsize         = 14,
    xlabelcolor        = INK,
    xticklabelsize     = 12,
    yticklabelsize     = 13,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinevisible   = false,
    bottomspinecolor   = INK_SOFT,
    xgridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    ygridvisible       = false,
    yticks             = (1:length(categories), categories),
    yticksvisible      = false,
)

barplot!(
    ax, 1:length(categories), values;
    direction = :x, color = bar_colors, width = 0.65,
)
vlines!(ax, [0.0]; color = INK, linewidth = 1.5)

tick_step = 20
span = ceil(maximum(abs.(skipmissing(df[!, VALUE]))) * 1.25 / tick_step) * tick_step
xlims!(ax, -span, span)
ax.xticks = -span:tick_step:span

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
