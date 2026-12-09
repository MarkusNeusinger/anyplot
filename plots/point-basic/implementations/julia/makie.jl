# anyplot.ai
# point-basic: Point Estimate Plot
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 83/100 | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens (Imprint palette)
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const BRAND    = colorant"#009E73"  # Imprint palette position 1

# Columns: set these to your table's column names
const SUBGROUP = "Subgroup"                               # role: category
const SMD      = "Standardized Mean Difference (95% CI)"  # role: estimate
const LOWER    = "Lower 95% limit"                        # role: lower_bound
const UPPER    = "Upper 95% limit"                        # role: upper_bound

# Data: replace this block with your own table, for example df = CSV.read("subgroups.csv", DataFrame)
Random.seed!(42)
names = ["Age < 40", "Age 40-59", "Age 60+", "Male", "Female", "Prior therapy", "No prior therapy"]
baseline_estimate   = [0.42, 0.31, 0.18, 0.28, 0.35, 0.12, 0.46]
baseline_half_width = [0.22, 0.16, 0.22, 0.15, 0.18, 0.24, 0.19]
estimate   = baseline_estimate .+ (rand(length(names)) .- 0.5) .* 0.02
half_width = baseline_half_width .+ (rand(length(names)) .- 0.5) .* 0.02
df = DataFrame(
    SUBGROUP => names,
    SMD => estimate,
    LOWER => estimate .- half_width,
    UPPER => estimate .+ half_width,
)

# Plot: reads only df and the constants above
rows = sort(df, SMD)
positions = 1:nrow(rows)
lo = minimum(skipmissing(rows[!, LOWER]))
hi = maximum(skipmissing(rows[!, UPPER]))
pad = (hi - lo) * 0.06

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "point-basic · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = SMD,
    ylabel             = SUBGROUP,
    xlabelsize         = 15,
    ylabelsize         = 15,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    xticklabelsize     = 14,
    yticklabelsize     = 14,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    ygridvisible       = false,
    yticks             = (positions, string.(rows[!, SUBGROUP])),
)

vlines!(ax, [0.0]; color = INK_SOFT, linestyle = :dash, linewidth = 1.5)
rangebars!(ax, positions, rows[!, LOWER], rows[!, UPPER];
    direction = :x, color = BRAND, linewidth = 2.5, whiskerwidth = 14)
scatter!(ax, rows[!, SMD], positions;
    color = BRAND, markersize = 20, strokewidth = 2.5, strokecolor = PAGE_BG)

xlims!(ax, min(lo - pad, -pad), hi + pad)
ylims!(ax, 0.3, length(positions) + 0.7)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
