# anyplot.ai
# sparkline-basic: Basic Sparkline
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens -----------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
const BRAND = IMPRINT_PALETTE[1]

# Columns: set these to your table's column names
const USERS = "Daily active users"        # role: values

# Data: replace this block with your own table, for example df = CSV.read("dau.csv", DataFrame)
Random.seed!(42)
n = 60
daily_steps = randn(n - 1) .* 140 .+ 6
df = DataFrame(USERS => 11_800.0 .+ cumsum(vcat(0.0, daily_steps)))

# Plot: reads only df and the constants above
day = 1:nrow(df)
values = coalesce.(df[!, USERS], NaN)
y_min, y_max = extrema(skipmissing(df[!, USERS]))
y_pad = (y_max - y_min) * 0.14
idx_min = argmin(values)
idx_max = argmax(values)

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

Label(
    fig[1, 1], "sparkline-basic · julia · makie · anyplot.ai";
    fontsize = 30, font = :bold, color = INK, halign = :center, tellwidth = false,
)

# A wide, short band (5:1) centered in the page below the title
ax = Axis(
    fig[2, 1];
    aspect          = 5,
    backgroundcolor = PAGE_BG,
)
hidedecorations!(ax)
hidespines!(ax)
ylims!(ax, y_min - y_pad, y_max + y_pad)
xlims!(ax, minimum(day) - 1.5, maximum(day) + 1.5)

# Fill down to the series' own minimum, then the thin line on top
band!(ax, day, fill(y_min - y_pad, length(day)), values; color = (BRAND, 0.2))
lines!(ax, day, values; color = BRAND, linewidth = 4)

# Min, max, first and last points, drawn above the line (PAGE_BG ring for a cut-out look)
scatter!(
    ax, [day[idx_min]], [values[idx_min]];
    color = IMPRINT_PALETTE[3], markersize = 30, strokewidth = 4, strokecolor = PAGE_BG,
    overdraw = true,
)
scatter!(
    ax, [day[idx_max]], [values[idx_max]];
    color = IMPRINT_PALETTE[4], markersize = 30, strokewidth = 4, strokecolor = PAGE_BG,
    overdraw = true,
)
scatter!(
    ax, [day[1]], [values[1]];
    color = PAGE_BG, markersize = 26, strokewidth = 5, strokecolor = INK_SOFT,
    overdraw = true,
)
scatter!(
    ax, [day[end]], [values[end]];
    color = BRAND, markersize = 30, strokewidth = 4, strokecolor = PAGE_BG,
    overdraw = true,
)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
