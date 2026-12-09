# anyplot.ai
# polar-scatter: Polar Scatter Plot
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-05

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens (see prompts/default-style-guide.md "Background" + "Theme-adaptive Chrome")
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const GRID = THEME == "light" ? RGBAf(0.102, 0.102, 0.090, 0.15) : RGBAf(0.941, 0.937, 0.910, 0.15)

# Imprint palette (see prompts/default-style-guide.md "Categorical Palette")
const IMPRINT_PALETTE = [
    colorant"#009E73",  # 1 — brand green — ALWAYS first series
    colorant"#C475FD",  # 2 — lavender
    colorant"#4467A3",  # 3 — blue
    colorant"#BD8233",  # 4 — ochre
    colorant"#AE3030",  # 5 — matte red
    colorant"#2ABCCD",  # 6 — cyan
    colorant"#954477",  # 7 — rose
    colorant"#99B314",  # 8 — lime
]

# Columns: set these to your table's column names
const BEARING = "Wind direction (°)"   # role: theta
const SPEED = "Wind speed (m/s)"       # role: radius
const PERIOD = "Time of day"           # role: category

# Data: replace this block with your own table, for example df = CSV.read("wind.csv", DataFrame)
Random.seed!(42)
# Wind observations clustered around a south-southwesterly prevailing direction,
# with wider spread and higher speeds later in the day.
periods = ["Morning", "Afternoon", "Evening", "Night"]
n_per_period = 30
bearings = Float64[]
speeds = Float64[]
labels = String[]
for (i, period) in enumerate(periods)
    spread = 35.0 + 10.0 * i
    append!(bearings, mod.(205.0 .+ spread .* randn(n_per_period), 360.0))
    append!(speeds, abs.(4.0 .+ 1.6 .* randn(n_per_period)) .+ 1.0 * i)
    append!(labels, fill(period, n_per_period))
end
df = DataFrame(BEARING => bearings, SPEED => speeds, PERIOD => labels)

# Plot: reads only df and the constants above
rows = dropmissing(df, [BEARING, SPEED, PERIOD])
groups = unique(rows[!, PERIOD])
group = [findfirst(==(g), groups) for g in rows[!, PERIOD]]
theta = deg2rad.(rows[!, BEARING])
radius = rows[!, SPEED]
rtick_step = 2
rmax = rtick_step * ceil(maximum(radius) / rtick_step + 0.05)

fig = Figure(size = (1200, 1200), fontsize = 14, backgroundcolor = PAGE_BG)

ax = PolarAxis(
    fig[1, 1];
    title = "polar-scatter · julia · makie · anyplot.ai",
    titlesize = 24,
    titlecolor = INK,
    theta_0 = -pi / 2,
    direction = -1,
    thetaticks = ((0:45:315) .* pi / 180, ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]),
    thetaticklabelsize = 18,
    thetaticklabelcolor = INK,
    rticks = 0:(2 * rtick_step):rmax,
    rlimits = (0.0, rmax),
    rticklabelsize = 16,
    rticklabelcolor = INK_SOFT,
    rtickformat = values -> ["$(round(Int, v)) m/s" for v in values],
    spinecolor = INK_SOFT,
    rgridcolor = GRID,
    thetagridcolor = GRID,
    backgroundcolor = PAGE_BG,
)

series_plots = []
for (i, g) in enumerate(groups)
    mask = group .== i
    p = scatter!(
        ax, theta[mask], radius[mask];
        color = IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))], markersize = 15, alpha = 0.8,
        strokewidth = 1, strokecolor = PAGE_BG,
    )
    push!(series_plots, p)
end

Legend(
    fig[2, 1], series_plots, groups, PERIOD;
    orientation = :horizontal, titleposition = :left, tellwidth = false,
    labelcolor = INK_SOFT, labelsize = 18, titlecolor = INK, titlesize = 18,
    backgroundcolor = ELEVATED_BG, framevisible = false,
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
