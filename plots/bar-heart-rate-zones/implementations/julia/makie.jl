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

# Semantic zone colors (Imprint palette): conventional fitness zone scheme (semantic exception)
# Z1 grey/muted (theme-adaptive), Z2 blue, Z3 brand green, Z4 ochre, Z5 matte red
const ZONE_COLORS = [
    INK_MUTED,
    colorant"#4467A3",
    colorant"#009E73",
    colorant"#BD8233",
    colorant"#AE3030",
]

# Columns: set these to your table's column names
const ZONE     = "Heart Rate Zone"   # role: zone
const MINUTES  = "Time (minutes)"    # role: minutes
const HR_LOW   = "HR low (% HRmax)"  # role: hr_low
const HR_HIGH  = "HR high (% HRmax)" # role: hr_high

# Data: replace this block with your own table, for example df = CSV.read("zones.csv", DataFrame)
df = DataFrame(
    ZONE => ["Z1 Recovery", "Z2 Endurance", "Z3 Aerobic", "Z4 Threshold", "Z5 Maximum"],
    MINUTES => [10.0, 48.0, 20.0, 10.0, 2.0],
    HR_LOW => [0, 60, 70, 80, 90],
    HR_HIGH => [60, 70, 80, 90, 100],
)

# Plot: reads only df and the constants above
zone_pos  = collect(1:nrow(df))
minutes   = coalesce.(df[!, MINUTES], NaN)
total_min = sum(filter(!isnan, minutes))
peak_min  = maximum(filter(!isnan, minutes))
dominant  = argmax(replace(minutes, NaN => -Inf))
zone_ticks = [replace(z, " " => "\n"; count = 1) for z in df[!, ZONE]]

title_str = "90-Min Endurance Ride · bar-heart-rate-zones · julia · makie · anyplot.ai"
title_size = round(Int, 20 * min(1.0, 67 / length(title_str)))

fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)

ax = Axis(
    fig[1, 1];
    title              = title_str,
    titlesize          = title_size,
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
    xticks             = (zone_pos, zone_ticks),
)

barplot!(ax, zone_pos, minutes; color = ZONE_COLORS[mod1.(zone_pos, length(ZONE_COLORS))], width = 0.65, strokewidth = 0)

# Duration + percentage labels above each bar; the dominant zone in its zone color, bold
for (i, m) in enumerate(minutes)
    isnan(m) && continue
    pct = round(Int, 100 * m / total_min)
    label = "$(round(Int, m)) min\n$(pct)%"
    if i == dominant
        text!(ax, i, m + 1.2; text = label, align = (:center, :bottom), fontsize = 13,
            color = ZONE_COLORS[mod1(i, length(ZONE_COLORS))], font = :bold)
    else
        text!(ax, i, m + 1.2; text = label, align = (:center, :bottom), fontsize = 12, color = INK)
    end
end

# Dominant zone callout in the upper-right open space
dominant_pct = round(Int, 100 * minutes[dominant] / total_min)
text!(ax, length(zone_pos) + 0.38, peak_min * 1.25;
    text     = "Base endurance ride\n$(first(split(df[dominant, ZONE])))-heavy · $(dominant_pct)% of session",
    align    = (:right, :top),
    fontsize = 11,
    color    = INK_MUTED,
    font     = :italic,
)

ylims!(ax, 0, peak_min * 1.40)

# HR zone boundary legend
legend_patches = [PolyElement(color = ZONE_COLORS[mod1(i, length(ZONE_COLORS))], strokewidth = 0) for i in zone_pos]
hr_range(lo, hi) = lo <= 0 ? "< $(hi)% HRmax" : hi >= 100 ? "> $(lo)% HRmax" : "$(lo)–$(hi)% HRmax"
legend_labels = ["$(z)  $(hr_range(lo, hi))" for (z, lo, hi) in zip(df[!, ZONE], df[!, HR_LOW], df[!, HR_HIGH])]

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
