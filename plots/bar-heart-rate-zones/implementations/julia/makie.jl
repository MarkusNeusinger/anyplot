# anyplot.ai
# bar-heart-rate-zones: Time in Heart Rate Zones Bar Chart
# Library: makie 0.22.10 | Julia 1.11.9
# Quality: pending | Created: 2026-06-14

using CairoMakie
using Colors
using DataFrames

const THEME     = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG   = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK       = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT  = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"

# Semantic zone colors: conventional fitness zone color scheme (semantic exception)
# Z1→grey/muted, Z2→Imprint blue, Z3→Imprint green, Z4→Imprint ochre, Z5→Imprint red
const ZONE_COLORS = [
    INK_MUTED,           # Z1 Recovery  — grey (theme-adaptive muted)
    colorant"#4467A3",   # Z2 Endurance — Imprint blue
    colorant"#009E73",   # Z3 Aerobic   — Imprint brand green
    colorant"#BD8233",   # Z4 Threshold — Imprint ochre
    colorant"#AE3030",   # Z5 Maximum   — Imprint matte red
]

# Columns: set these to your table's column names
const ZONE     = "Zone"                  # role: zone
const MINUTES  = "Time (minutes)"        # role: minutes
const HR_LOW   = "HR lower bound (% HRmax)"   # role: hr_low
const HR_HIGH  = "HR upper bound (% HRmax)"   # role: hr_high

# Data: 90-minute endurance ride, replace this block with your own table
df = DataFrame(
    ZONE => ["Z1 Recovery", "Z2 Endurance", "Z3 Aerobic", "Z4 Threshold", "Z5 Maximum"],
    MINUTES => [10.0, 48.0, 20.0, 10.0, 2.0],
    HR_LOW => [50, 60, 70, 80, 90],
    HR_HIGH => [60, 70, 80, 90, 100],
)

# Plot: reads only df and the constants above
zone_pos = collect(1:nrow(df))
zone_ticks = replace.(df[!, ZONE], " " => "\n"; count = 1)
zone_colors = ZONE_COLORS[mod1.(zone_pos, length(ZONE_COLORS))]
total_min = sum(skipmissing(df[!, MINUTES]))
peak_min = maximum(skipmissing(df[!, MINUTES]))
peak_pos = argmax(coalesce.(df[!, MINUTES], -Inf))
peak_pct = round(Int, 100 * df[peak_pos, MINUTES] / total_min)
peak_code = first(split(df[peak_pos, ZONE]))

const TITLE_STR = "90-Min Endurance Ride · bar-heart-rate-zones · julia · makie · anyplot.ai"
const TITLESIZE = round(Int, 20 * min(1.0, 67 / length(TITLE_STR)))

fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)

ax = Axis(
    fig[1, 1];
    title              = TITLE_STR,
    titlesize          = TITLESIZE,
    titlefont          = :bold,
    titlecolor         = INK,
    xlabel             = "Heart Rate Zone",
    ylabel             = MINUTES,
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
    yminorgridvisible  = false,
    xminorgridvisible  = false,
    xticks             = (zone_pos, zone_ticks),
)

barplot!(ax, zone_pos, df[!, MINUTES]; color = zone_colors, width = 0.65, strokewidth = 0)

# Duration + percentage labels above each bar; the longest zone is bold in its zone color
for (i, m) in enumerate(df[!, MINUTES])
    ismissing(m) && continue
    pct = round(Int, 100 * m / total_min)
    text!(ax, i, m + peak_min * 0.025;
        text     = "$(round(Int, m)) min\n$(pct)%",
        align    = (:center, :bottom),
        fontsize = 14,
        color    = i == peak_pos ? zone_colors[i] : INK,
        font     = i == peak_pos ? :bold : :regular,
    )
end

# Callout for the longest zone, in the upper-right open space
text!(ax, nrow(df) + 0.38, peak_min * 1.25;
    text     = "Base endurance ride\n$(peak_code)-heavy · $(peak_pct)% of session",
    align    = (:right, :top),
    fontsize = 12,
    color    = INK_SOFT,
    font     = :italic,
)

ylims!(ax, 0, peak_min * 1.40)

# HR zone boundary legend: PolyElement patches in a second layout row
legend_patches = [PolyElement(color = c, strokewidth = 0) for c in zone_colors]
legend_labels = ["$(z)  $(lo)–$(hi)% HRmax" for (z, lo, hi) in zip(df[!, ZONE], df[!, HR_LOW], df[!, HR_HIGH])]

Legend(fig[2, 1], legend_patches, legend_labels, "HR Zone Boundaries";
    orientation  = :horizontal,
    framevisible = false,
    labelcolor   = INK_SOFT,
    titlecolor   = INK_SOFT,
    labelsize    = 12,
    titlesize    = 13,
    patchsize    = (20, 14),
)

rowsize!(fig.layout, 2, Relative(0.12))
rowgap!(fig.layout, 6)

save("plot-$(THEME).png", fig; px_per_unit = 2)
