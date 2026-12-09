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

# --- Columns ----------------------------------------------------------------
const START     = "Start"      # role: start
const END       = "End"        # role: end
const DIRECTION = "Direction"  # role: direction
const DAY       = "Day"        # series x
const LATENCY   = "API Response Latency (ms)"  # series y

# Constants
const VERTICAL = "vertical"
const EVENT_NAMES = ["Incident: Database Failover", "Scheduled Maintenance"]  # legend entry per span, in order
const SLA_THRESHOLD = 160.0  # ms — response times above this breach the SLA
const SLA_LABEL = "SLA Threshold (>160ms)"
# Span styles cycle through these (semantic anchors), with a fill alpha each
const SPAN_COLORS = [ANYPLOT_AMBER, ANYPLOT_MUTED, ANYPLOT_ALERT]
const SPAN_ALPHAS = [0.25, 0.2, 0.09]

# Data
Random.seed!(42)
# Daily API response latency (ms) over a 90-day monitoring window, with two
# operational events (incident spike, planned maintenance bump) and an SLA
# threshold whose breach zone is a horizontal span.
days = collect(1:90)
latency = fill(120.0, 90) .+ randn(90) .* 8.0
incident_days = 35:41
latency[incident_days] .+= 55.0 .+ randn(length(incident_days)) .* 5.0
maintenance_days = 65:70
latency[maintenance_days] .+= 18.0 .+ randn(length(maintenance_days)) .* 3.0

in_event = (days .∈ Ref(incident_days)) .| (days .∈ Ref(maintenance_days))

# One row per day; a day inside an event is marked vertical and carries its own
# half-day edges, and a span is the run of consecutive marked days.
df = DataFrame(
    DAY => days,
    LATENCY => latency,
    DIRECTION => ifelse.(in_event, VERTICAL, ""),
    START => days .- 0.5,
    END => days .+ 0.5,
)

# Plot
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
    xlabel             = "Day of Monitoring Window",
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

# One span per row; thin dashed edge strokes give each a crisper boundary
marked = findall(==(VERTICAL), coalesce.(df[!, DIRECTION], ""))
run_ends = [j for (k, j) in enumerate(marked) if k == length(marked) || marked[k + 1] != j + 1]
run_starts = [j for (k, j) in enumerate(marked) if k == 1 || marked[k - 1] != j - 1]
for (i, (first_row, last_row)) in enumerate(zip(run_starts, run_ends))
    c = SPAN_COLORS[mod1(i, length(SPAN_COLORS))]
    a = SPAN_ALPHAS[mod1(i, length(SPAN_ALPHAS))]
    lo, hi = df[first_row, START], df[last_row, END]
    vspan!(ax, lo, hi; color = (c, a), label = EVENT_NAMES[mod1(i, length(EVENT_NAMES))])
    vlines!(ax, [lo, hi]; color = c, linewidth = 1.5, linestyle = :dash)
end

# Horizontal span: from the SLA threshold to above the highest latency
lat_lo = minimum(skipmissing(df[!, LATENCY]))
lat_hi = maximum(skipmissing(df[!, LATENCY]))
hspan!(ax, SLA_THRESHOLD, lat_hi + 20; color = (SPAN_COLORS[end], SPAN_ALPHAS[end]), label = SLA_LABEL)
hlines!(ax, [SLA_THRESHOLD]; color = SPAN_COLORS[end], linewidth = 1.5, linestyle = :dash)

lines!(ax, df[!, DAY], coalesce.(df[!, LATENCY], NaN); color = IMPRINT_PALETTE[1], linewidth = 3, label = "Response Latency")

# Limits follow the data, so the SLA span's upper bound stays past the view
ylims!(ax, lat_lo - 8, lat_hi + 15)

axislegend(
    ax;
    position        = :lt,
    framevisible    = false,
    backgroundcolor = :transparent,
    labelcolor      = INK_SOFT,
)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
