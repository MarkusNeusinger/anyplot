# anyplot.ai
# line-filled: Filled Line Plot
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-09-05

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const DAY = "Day Since Launch"                      # role: x
const USERS = "Daily Active Users (thousands)"      # role: y

# Data: replace this block with your own table, for example df = CSV.read("users.csv", DataFrame)
Random.seed!(42)
days = 0:119
trend = 40.0 .+ 0.6 .* days
seasonal = 8.0 .* sin.(2π .* days ./ 30)
noise = 5.0 .* randn(length(days))
df = DataFrame(DAY => collect(days), USERS => max.(trend .+ seasonal .+ noise, 2.0))

# Plot: reads only df and the constants above
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "line-filled · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = DAY,
    ylabel             = USERS,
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
    yminorgridvisible  = false,
)

x = df[!, DAY]
y = coalesce.(df[!, USERS], NaN)
y_fill = Float64.(coalesce.(df[!, USERS], 0.0))

band!(ax, x, zeros(length(x)), y_fill; color = (IMPRINT_PALETTE[1], 0.35))
lines!(ax, x, y; color = IMPRINT_PALETTE[1], linewidth = 2.0)
ylims!(ax, 0, maximum(skipmissing(df[!, USERS])) * 1.18)

# Callout marking the peak day, drawn last so it sits on top of fill and line
peak_idx = argmax(y_fill)
scatter!(ax, [x[peak_idx]], [y_fill[peak_idx]]; color = IMPRINT_PALETTE[1], markersize = 18,
    strokewidth = 2.5, strokecolor = PAGE_BG)
text!(ax, x[peak_idx], y_fill[peak_idx];
    text = "Peak: $(round(Int, y_fill[peak_idx]))k DAU",
    align = (:right, :bottom), offset = (-14, 12),
    color = INK, fontsize = 15)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
