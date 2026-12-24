# anyplot.ai
# line-zoomed-inset: Line Plot with a Zoomed Inset of a Marked Region
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: pending | Created: 2026-12-24

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const ANYPLOT_MUTED = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"

# Imprint palette: all eight positions, one per series in order
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants: the magnified window (x and y sides) and where the inset sits, in fractions of the main plot area
const WINDOW_X = (288.0, 313.0)
const WINDOW_Y = (49.76, 50.04)
const INSET_LEFT, INSET_BOTTOM, INSET_WIDTH, INSET_HEIGHT = 0.07, 0.48, 0.42, 0.42

# Columns: set these to your table's column names
const TIME = "Time since 06:00 (s)"      # role: x
const FREQUENCY = "Grid frequency (Hz)"  # role: y
const SITE = "Measurement site"          # role: series

# Data: replace this block with your own table, for example df = CSV.read("frequency.csv", DataFrame)
Random.seed!(42)
seconds = collect(0.0:0.2:359.8)                # one reading every 0.2 s for six minutes
trip_at = 300.0                                 # a generating unit disconnects
drift = zeros(length(seconds))
for i in 2:length(seconds)
    drift[i] = 0.99 * drift[i - 1] + 0.0012 * randn()
end
common = 50.0 .+ 0.008 .* sin.(2π .* seconds ./ 150) .+ drift
tau = max.(seconds .- trip_at, 0.0)
# every site follows one common dip to about 49.8 Hz and a slow recovery
common_dip = -0.25 .* (1 .- exp.(-tau ./ 5)) .* exp.(-tau ./ 120)
sites = ["Harbour substation", "Valley substation", "Ridge substation"]
swing = [0.045, -0.04, -0.015]                  # opposed first swings of about 3 s, dying out within 15 s
df = vcat([begin
    first_swing = swing[k] .* exp.(-tau ./ 4) .* sin.(2π .* tau ./ 3)
    DataFrame(
        TIME => seconds,
        FREQUENCY => common .+ common_dip .+ first_swing .+ 0.0008 .* randn(length(seconds)),
        SITE => sites[k],
    )
end for k in eachindex(sites)]...)

# Plot: reads only df and the constants above
series = unique(skipmissing(df[!, SITE]))
values = collect(skipmissing(df[!, FREQUENCY]))
x_lo, x_hi = extrema(skipmissing(df[!, TIME]))
y_lo = min(minimum(values), WINDOW_Y[1])
data_top = max(maximum(values), WINDOW_Y[2])
span = data_top - y_lo
# Extra room above the data holds the inset; the frame top must stay below the inset bottom
y_min = y_lo - 0.08 * span
y_max = y_min + (data_top + 0.08 * span - y_min) / INSET_BOTTOM
x_pad = 0.01 * (x_hi - x_lo)
y_ticks = Makie.get_tickvalues(WilkinsonTicks(6; k_min = 4),y_lo, data_top)

fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)

ax = Axis(
    fig[1, 1];
    title = "Frequency dip after a unit trip · line-zoomed-inset · julia · makie · anyplot.ai",
    titlesize = 17,
    titlecolor = INK,
    xlabel = TIME,
    ylabel = FREQUENCY,
    xlabelsize = 14,
    ylabelsize = 14,
    xlabelcolor = INK,
    ylabelcolor = INK,
    xticklabelsize = 12,
    yticklabelsize = 12,
    xticklabelcolor = INK_SOFT,
    yticklabelcolor = INK_SOFT,
    xtickcolor = INK_SOFT,
    ytickcolor = INK_SOFT,
    yticks = y_ticks,
    backgroundcolor = PAGE_BG,
    topspinevisible = false,
    rightspinevisible = false,
    leftspinecolor = INK_SOFT,
    bottomspinecolor = INK_SOFT,
    xgridcolor = RGBAf(INK.r, INK.g, INK.b, 0.12),
    ygridcolor = RGBAf(INK.r, INK.g, INK.b, 0.12),
)

inset = Axis(
    fig[1, 1];
    width = Relative(INSET_WIDTH),
    height = Relative(INSET_HEIGHT),
    halign = INSET_LEFT / (1 - INSET_WIDTH),
    valign = INSET_BOTTOM / (1 - INSET_HEIGHT),
    tellwidth = false,
    tellheight = false,
    xaxisposition = :top,
    backgroundcolor = ELEVATED_BG,
    xticklabelsize = 11,
    yticklabelsize = 11,
    xticklabelcolor = INK_SOFT,
    yticklabelcolor = INK_SOFT,
    xtickcolor = ANYPLOT_MUTED,
    ytickcolor = ANYPLOT_MUTED,
    xtickformat = "{:.0f}",
    ytickformat = "{:.2f}",
    leftspinecolor = ANYPLOT_MUTED,
    rightspinecolor = ANYPLOT_MUTED,
    topspinecolor = ANYPLOT_MUTED,
    bottomspinecolor = ANYPLOT_MUTED,
    spinewidth = 1.2,
    xgridcolor = RGBAf(INK.r, INK.g, INK.b, 0.08),
    ygridcolor = RGBAf(INK.r, INK.g, INK.b, 0.08),
)
translate!(inset.blockscene, 0, 0, 150)

for (i, name) in enumerate(series)
    rows = df[isequal.(df[!, SITE], name), :]
    y = coalesce.(rows[!, FREQUENCY], NaN)
    lines!(ax, rows[!, TIME], y; color = IMPRINT_PALETTE[i], linewidth = 2.2, label = name)
    lines!(inset, rows[!, TIME], y; color = IMPRINT_PALETTE[i], linewidth = 3)
end

limits!(ax, x_lo - x_pad, x_hi + x_pad, y_min, y_max)
limits!(inset, WINDOW_X..., WINDOW_Y...)

# Frame around the window and the two connectors, in the main plot's data coordinates
fx1, fx2 = WINDOW_X
fy1, fy2 = WINDOW_Y
to_x(f) = (x_lo - x_pad) + f * (x_hi + x_pad - (x_lo - x_pad))
to_y(f) = y_min + f * (y_max - y_min)
ix1, ix2 = to_x(INSET_LEFT), to_x(INSET_LEFT + INSET_WIDTH)
iy1, iy2 = to_y(INSET_BOTTOM), to_y(INSET_BOTTOM + INSET_HEIGHT)
lines!(ax, [fx1, fx2, fx2, fx1, fx1], [fy1, fy1, fy2, fy2, fy1]; color = ANYPLOT_MUTED, linewidth = 1.4)
# The inset lies up and to the left of the frame: joining the upper right and the lower left corners keeps
# both connectors outside the two rectangles and clear of the inset's tick labels
linesegments!(
    ax,
    [Point2f(fx2, fy2), Point2f(ix2, iy2), Point2f(fx1, fy1), Point2f(ix1, iy1)];
    color = ANYPLOT_MUTED,
    linewidth = 1.2,
)

axislegend(
    ax;
    position = :rt,
    framevisible = false,
    backgroundcolor = PAGE_BG,
    labelcolor = INK_SOFT,
    labelsize = 13,
    patchsize = (34, 14),
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
