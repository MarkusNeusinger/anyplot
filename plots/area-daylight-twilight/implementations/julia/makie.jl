# anyplot.ai
# area-daylight-twilight: Daylight and Twilight Chart over the Year
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: 88/100 | Created: 2026-12-23

using CairoMakie
using Colors
using DataFrames
using Dates

# Theme tokens
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint sequential ramp, fields stops: the bands fill the whole plot
const IMPRINT_SEQ_FIELDS = THEME == "light" ?
    cgrad([colorant"#66E2B2", colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.369, 0.803, 1.0]) :
    cgrad([colorant"#404C02", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.487, 1.0])

# Constants
const BAND_NAMES = [
    "Night (sun below −18°)",
    "Astronomical twilight (−18° to −12°)",
    "Nautical twilight (−12° to −6°)",
    "Civil twilight (−6° to −0.833°)",
    "Daylight (sun up)",
]
# Ramp position per band: night at the dark end and daylight at the light end in both themes
const BAND_STEPS = THEME == "light" ? range(1.0, 0.0; length = 5) : range(0.0, 1.0; length = 5)
const DAY_HOURS = 24                               # the y-axis spans one clock day, 00:00 to 24:00
const PLACE ="Cairngorms, Scotland · Europe/London"

# Columns: set these to your table's column names
const DATE = "Date"                                # role: date
const ASTRONOMICAL_DAWN = "Astronomical dawn"      # role: astronomical_dawn
const NAUTICAL_DAWN = "Nautical dawn"              # role: nautical_dawn
const CIVIL_DAWN = "Civil dawn"                    # role: civil_dawn
const SUNRISE = "Sunrise"                          # role: sunrise
const SUNSET = "Sunset"                            # role: sunset
const CIVIL_DUSK = "Civil dusk"                    # role: civil_dusk
const NAUTICAL_DUSK = "Nautical dusk"              # role: nautical_dusk
const ASTRONOMICAL_DUSK = "Astronomical dusk"      # role: astronomical_dusk

# Data: replace this block with your own table, for example df = CSV.read("sun_times.csv", DataFrame)
# One row per day; each event is the local clock time, on the next date when it falls after midnight
latitude, longitude = 57.08, -3.67                 # Cairngorms National Park, 2025
days = Date(2025, 1, 1):Day(1):Date(2025, 12, 31)
bst_start, bst_end = DateTime(2025, 3, 30, 1), DateTime(2025, 10, 26, 1)  # British Summer Time, UTC
function sun_event(day, altitude, side)            # side −1 morning, +1 evening (NOAA solar equations)
    utc_min, reached = 720.0, true
    for _ in 1:4
        γ = 2π / 365 * (dayofyear(day) - 1 + (utc_min / 60 - 12) / 24)
        eqtime = 229.18 * (0.000075 + 0.001868cos(γ) - 0.032077sin(γ) - 0.014615cos(2γ) - 0.040849sin(2γ))
        decl = 0.006918 - 0.399912cos(γ) + 0.070257sin(γ) - 0.006758cos(2γ) + 0.000907sin(2γ) -
               0.002697cos(3γ) + 0.00148sin(3γ)
        cos_ha = (sind(altitude) - sind(latitude) * sin(decl)) / (cosd(latitude) * cos(decl))
        reached = abs(cos_ha) <= 1                 # decided at the refined time, not the first guess
        utc_min = 720 - 4longitude - eqtime + side * 4acosd(clamp(cos_ha, -1, 1))
    end
    reached || return missing
    utc =DateTime(day) + Second(round(Int, utc_min * 60))
    return utc + Hour(bst_start <= utc < bst_end ? 1 : 0)
end
df = DataFrame(
    DATE => collect(days),
    ASTRONOMICAL_DAWN => [sun_event(d, -18, -1) for d in days],
    NAUTICAL_DAWN => [sun_event(d, -12, -1) for d in days],
    CIVIL_DAWN => [sun_event(d, -6, -1) for d in days],
    SUNRISE => [sun_event(d, -0.833, -1) for d in days],
    SUNSET => [sun_event(d, -0.833, 1) for d in days],
    CIVIL_DUSK => [sun_event(d, -6, 1) for d in days],
    NAUTICAL_DUSK => [sun_event(d, -12, 1) for d in days],
    ASTRONOMICAL_DUSK => [sun_event(d, -18, 1) for d in days],
)

# Plot: reads only df and the constants above
# Each event column moves the sky from one band (1 night … 5 daylight) into the next
event_bands = [
    ASTRONOMICAL_DAWN => (1, 2), NAUTICAL_DAWN => (2, 3), CIVIL_DAWN => (3, 4), SUNRISE => (4, 5),
    SUNSET => (5, 4), CIVIL_DUSK => (4, 3), NAUTICAL_DUSK => (3, 2), ASTRONOMICAL_DUSK => (2, 1),
]
first_day = minimum(df[!, DATE])
day_number = Dates.value.(df[!, DATE] .- first_day) .+ 1
n_days = maximum(day_number)
year_end = float(DAY_HOURS * n_days)
hours_since_start(t) = clamp(Dates.value(t - DateTime(first_day)) / 3_600_000, 0.0, year_end)
events = sort([
    (hours_since_start(t), from, to) for (column, (from, to)) in event_bands for t in skipmissing(df[!, column])
])

# Walk the events in time order and cut each constant stretch into one rectangle per day
bar_day, bar_low, bar_high, bar_band = Int[], Float64[], Float64[], Int[]
band = isempty(events) ? 1 : events[1][2]
stretch_start = 0.0
for (t, _, to) in [events; [(year_end, 1, 1)]]
    for k in floor(Int, stretch_start / DAY_HOURS):(ceil(Int, t / DAY_HOURS) - 1)
        day_start = DAY_HOURS * k
        low, high = max(stretch_start, day_start) - day_start, min(t, day_start + DAY_HOURS) - day_start
        high > low || continue
        push!(bar_day, k + 1); push!(bar_low, low); push!(bar_high, high); push!(bar_band, band)
    end
    global stretch_start, band = t, to
end

band_colors = [IMPRINT_SEQ_FIELDS[s] for s in BAND_STEPS]
month_starts = findall(d -> day(d) == 1, first_day .+ Day.(0:(n_days - 1)))
title = "$(PLACE) · area-daylight-twilight · julia · makie · anyplot.ai"

fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)
ax = Axis(
    fig[1, 1];
    title = title,
    titlesize = round(Int, 20 * min(1.0, 67 / length(title))),
    titlecolor = INK,
    titlealign = :left,
    xlabel = "Day of the year ($(year(first_day)))",
    ylabel = "Local clock time (GMT / BST)",
    xlabelsize = 14,
    ylabelsize = 14,
    xlabelcolor = INK,
    ylabelcolor = INK,
    xticks = (month_starts, monthabbr.(first_day .+ Day.(month_starts .- 1))),
    yticks = (0:2:DAY_HOURS, [lpad(h, 2, '0') * ":00" for h in 0:2:DAY_HOURS]),
    yminorticks = 0:1:DAY_HOURS,
    yminorticksvisible = true,
    xticklabelsize = 12,
    yticklabelsize = 12,
    xticklabelcolor = INK_SOFT,
    yticklabelcolor = INK_SOFT,
    xtickcolor = INK_SOFT,
    ytickcolor = INK_SOFT,
    yminortickcolor = INK_SOFT,
    backgroundcolor = PAGE_BG,
    topspinevisible = false,
    rightspinevisible = false,
    leftspinecolor = INK_SOFT,
    bottomspinecolor = INK_SOFT,
    xgridvisible = false,
    ygridvisible = false,
)

barplot!(
    ax, bar_day, bar_high;
    fillto = bar_low, width = 1, gap = 0, color = band_colors[bar_band],
    strokewidth = 0.6, strokecolor = band_colors[bar_band],  # same-colour outline closes the seams between days
)
# Two-hour guides drawn over the bands so clock times read across the whole year
hlines!(ax, 2:2:(DAY_HOURS - 2); color = RGBAf(PAGE_BG.r, PAGE_BG.g, PAGE_BG.b, 0.35), linewidth = 0.8)
xlims!(ax, 0.5, n_days + 0.5)
ylims!(ax, 0, DAY_HOURS)

Legend(
    fig[1, 2],
    [PolyElement(color = band_colors[i], strokewidth = 0) for i in length(BAND_NAMES):-1:1],
    BAND_NAMES[end:-1:1],
    "Sky at the place";
    labelsize = 12,
    titlesize = 13,
    labelcolor = INK,
    titlecolor = INK,
    backgroundcolor = ELEVATED_BG,
    framecolor = INK_SOFT,
    patchsize = (22, 16),
    rowgap = 8,
    padding = (12, 12, 10, 10),
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
