# anyplot.ai
# step-basic: Basic Step Plot
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-07-25

using CairoMakie
using Colors
using DataFrames

# Theme tokens
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette: all eight positions in canonical order
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const HOUR = "Time of Day (hour)"          # role: x
const LANES = "Open Checkout Lanes"        # role: y

# Data: replace this block with your own table, for example df = CSV.read("lanes.csv", DataFrame)
# Open checkout lanes at a retail store: staffing changes at discrete times
# and holds until the next adjustment, so each value applies 'post' its point.
df = DataFrame(
    HOUR => [6, 8, 10, 12, 14, 16, 18, 20, 22, 24],
    LANES => [2, 4, 7, 9, 8, 10, 12, 8, 4, 0],
)

# Plot: reads only df and the constants above
hours = df[!, HOUR]
lanes = df[!, LANES]
hour_pad = 0.05 * (maximum(skipmissing(hours)) - minimum(skipmissing(hours)))
lane_pad = 0.05 * (maximum(skipmissing(lanes)) - minimum(skipmissing(lanes)))

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "Checkout Lanes Open · step-basic · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = HOUR,
    ylabel             = LANES,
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
    xgridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.15),
    xticks             = (hours, [lpad(h, 2, '0') * ":00" for h in hours]),
)
xlims!(ax, minimum(skipmissing(hours)) - hour_pad, maximum(skipmissing(hours)) + hour_pad)
ylims!(ax, minimum(skipmissing(lanes)) - lane_pad, maximum(skipmissing(lanes)) + lane_pad)

stairs!(ax, hours, coalesce.(lanes, NaN); color = IMPRINT_PALETTE[1], linewidth = 3, step = :post)
scatter!(ax, hours, coalesce.(lanes, NaN);
    color = IMPRINT_PALETTE[1], markersize = 12,
    strokewidth = 1.5, strokecolor = PAGE_BG)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
