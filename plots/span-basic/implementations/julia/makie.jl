# anyplot.ai
# span-basic: Basic Span Plot (Highlighted Region)
# Library: makie 0.21.9 | Julia 1.11.9
# Quality: pending | Created: 2026-07-25

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens -----------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
const ANYPLOT_AMBER = colorant"#DDCC77"  # warning / caution — outside the categorical pool
const ANYPLOT_MUTED = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"
const ANYPLOT_ALERT = colorant"#AE3030"  # bad / breach — semantic-red anchor

# Semantic colour per span, in table order: incident, maintenance, SLA breach
const SPAN_COLORS = [ANYPLOT_AMBER, ANYPLOT_MUTED, ANYPLOT_ALERT]
const SPAN_ALPHAS = [0.25, 0.25, 0.2]
const HORIZONTAL = "horizontal"  # a span direction of the spec; any other value is vertical

# Columns: set these to your table's column names
const START     = "Start"        # role: start
const END       = "End"          # role: end
const DIRECTION = "Direction"    # role: direction
const EVENT     = "Event"        # role: extra
const DAY       = "Day of Monitoring Window"  # role: extra
const LATENCY   = "API Response Latency (ms)" # role: extra

# Data: replace this block with your own span table, for example df = CSV.read("spans.csv", DataFrame)
# Daily API latency over a 90-day window, with an incident spike, a planned
# maintenance bump and an SLA threshold, described as three span regions.
Random.seed!(42)
days = collect(1:90)
latency = fill(120.0, 90) .+ randn(90) .* 8.0
latency[35:41] .+= 55.0 .+ randn(7) .* 5.0
latency[65:70] .+= 18.0 .+ randn(6) .* 3.0
pad_rows = fill(missing, 87)  # span columns are filled for the three span rows only
df = DataFrame(
    DAY => days,
    LATENCY => latency,
    EVENT => [["Incident: Database Failover", "Scheduled Maintenance", "SLA Threshold (>160ms)"]; pad_rows],
    START => [[34.5, 64.5, 160.0]; pad_rows],
    END => [[41.5, 70.5, 200.0]; pad_rows],
    DIRECTION => [["vertical", "vertical", HORIZONTAL]; pad_rows],
)

# Plot: reads only df and the constants above
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "span-basic · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = DAY,
    ylabel             = LATENCY,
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
)

# Each span row is one region; a thin dashed edge in its hue marks the boundaries
spans = dropmissing(df, [EVENT, START, END, DIRECTION])
for (i, row) in enumerate(eachrow(spans))
    c = SPAN_COLORS[mod1(i, length(SPAN_COLORS))]
    fill_c = (c, SPAN_ALPHAS[mod1(i, length(SPAN_ALPHAS))])
    if row[DIRECTION] == HORIZONTAL
        hspan!(ax, row[START], row[END]; color = fill_c, label = row[EVENT])
        hlines!(ax, [row[START]]; color = c, linewidth = 1.5, linestyle = :dash)
    else
        vspan!(ax, row[START], row[END]; color = fill_c, label = row[EVENT])
        vlines!(ax, [row[START], row[END]]; color = c, linewidth = 1.5, linestyle = :dash)
    end
end

lines!(ax, df[!, DAY], coalesce.(df[!, LATENCY], NaN); color = IMPRINT_PALETTE[1], linewidth = 3, label = "Response Latency")

# Limits follow the series, so a span's far bound (the SLA zone) reaching past
# the data does not stretch the axis; the zone still runs to the top edge.
lo, hi = extrema(skipmissing(df[!, LATENCY]))
pad = hi - lo
ylims!(ax, lo - 0.1 * pad, hi + 0.2 * pad)

axislegend(
    ax;
    position        = :lt,
    framevisible    = false,
    backgroundcolor = :transparent,
    labelcolor      = INK_SOFT,
)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
