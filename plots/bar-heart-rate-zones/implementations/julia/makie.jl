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
const CALLOUT_PAD = 0.38  # callout anchor past the last bar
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
const ZONE    = "Heart Rate Zone"  # role: zone
const MINUTES = "Time (minutes)"   # role: minutes
const HR_LOW  = "Lower bound (% HRmax)"  # role: hr_low
const HR_HIGH = "Upper bound (% HRmax)"  # role: hr_high

# Data: 90-minute endurance ride, replace this block with your own table
df = DataFrame(
    ZONE => ["Z1\nRecovery", "Z2\nEndurance", "Z3\nAerobic", "Z4\nThreshold", "Z5\nMaximum"],
    MINUTES => [10.0, 48.0, 20.0, 10.0, 2.0],
    HR_LOW => [50, 60, 70, 80, 90],
    HR_HIGH => [60, 70, 80, 90, 100],
)

# Plot: reads only df and the constants above
zone_pos = collect(1:nrow(df))
minutes = df[!, MINUTES]
total_min = sum(skipmissing(minutes))
dominant = argmax(coalesce.(minutes, 0.0))

TITLE_STR = "90-Min Endurance Ride · bar-heart-rate-zones · julia · makie · anyplot.ai"
TITLESIZE = round(Int, 20 * min(1.0, 67 / length(TITLE_STR)))

fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)

ax = Axis(
    fig[1, 1];
    title              = TITLE_STR,
    titlesize          = TITLESIZE,
    titlefont          = :bold,
    titlecolor         = INK,
    xlabel             = ZONE,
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
    xticks             = (zone_pos, df[!, ZONE]),
)

barplot!(ax, zone_pos, coalesce.(minutes, NaN); color = ZONE_COLORS[mod1.(zone_pos, length(ZONE_COLORS))], width = 0.65, strokewidth = 0)

# Duration + percentage breakdown labels above each bar
# Dominant zone (Z2) rendered in zone color and bold for storytelling emphasis
for (i, m) in enumerate(minutes)
    ismissing(m) && continue
    pct = round(Int, 100 * m / total_min)
    if i == dominant  # dominant zone
        text!(ax, i, m + 1.2;
            text     = "$(isinteger(m) ? Int(m) : round(m; digits = 1)) min\n$(pct)%",
            align    = (:center, :bottom),
            fontsize = 13,
            color    = ZONE_COLORS[mod1(i, length(ZONE_COLORS))],
            font     = :bold,
        )
    else
        text!(ax, i, m + 1.2;
            text     = "$(isinteger(m) ? Int(m) : round(m; digits = 1)) min\n$(pct)%",
            align    = (:center, :bottom),
            fontsize = 12,
            color    = INK,
        )
    end
end

# Dominant zone callout — session context in the upper-right open space
dom_pct = round(Int, 100 * minutes[dominant] / total_min)
dom_name = first(split(df[dominant, ZONE], "\n"))
text!(ax, length(zone_pos) + CALLOUT_PAD, maximum(skipmissing(minutes)) * 1.25;
    text  = "Base endurance ride\n$(dom_name)-heavy · $(dom_pct)% of session",
    align = (:right, :top),
    fontsize = 11,
    color    = INK_MUTED,
    font     = :italic,
)

ylims!(ax, 0, maximum(skipmissing(minutes)) * 1.40)

# HR zone boundary legend — Makie composable layout with PolyElement patches
legend_patches = [PolyElement(color = ZONE_COLORS[mod1(i, length(ZONE_COLORS))], strokewidth = 0) for i in zone_pos]
function hr_text(i, lo, hi, n)
    i == 1 && return "< $(hi)%"
    i == n && return "> $(lo)%"
    return "$(lo)–$(hi)%"
end
legend_labels = [
    replace(z, "\n" => " ") * "  " * hr_text(i, lo, hi, nrow(df)) * " HRmax" for
    (i, (z, lo, hi)) in enumerate(zip(df[!, ZONE], df[!, HR_LOW], df[!, HR_HIGH]))
]

Legend(fig[2, 1], legend_patches, legend_labels, "HR Zone Boundaries";
    orientation  = :horizontal,
    framevisible = false,
    labelcolor   = INK_SOFT,
    titlecolor   = INK_SOFT,
    labelsize    = 10,
    titlesize    = 11,
    patchsize    = (20, 12),
)

rowsize!(fig.layout, 2, Relative(0.08))
rowgap!(fig.layout, 6)

save("plot-$(THEME).png", fig; px_per_unit = 2)
