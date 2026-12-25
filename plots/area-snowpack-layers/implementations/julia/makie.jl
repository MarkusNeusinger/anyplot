# anyplot.ai
# area-snowpack-layers: Snowpack Layer Evolution over a Winter by Grain Type
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: 86/100 | Created: 2026-12-25

using CairoMakie
using Colors
using DataFrames
using Dates
using Random

# Theme tokens
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
# Grain types in the order of the classification, with their two-letter code and
# the Imprint colour closest to the international colour convention
const GRAIN_STYLE = [
    "New snow" => ("PP", IMPRINT_PALETTE[1]),
    "Rounded grains" => ("RG", IMPRINT_PALETTE[4]),
    "Faceted crystals" => ("FC", IMPRINT_PALETTE[6]),
    "Depth hoar" => ("DH", IMPRINT_PALETTE[3]),
    "Surface hoar" => ("SH", IMPRINT_PALETTE[2]),
    "Melt forms" => ("MF", IMPRINT_PALETTE[5]),
]
const SURFACE_HOAR = "Surface hoar"

# Columns: set these to your table's column names
const DATE = "Date"                      # role: date
const LAYER = "Layer"                    # role: layer
const LAYER_BOTTOM = "Layer bottom (cm)" # role: layer_bottom_cm
const LAYER_TOP = "Layer top (cm)"       # role: layer_top_cm
const GRAIN_TYPE = "Grain type"          # role: grain_type

# Data: replace this block with your own table, for example df = CSV.read("snowpack.csv", DataFrame)
# A small snowpack model: each layer keeps its mass per area (kg/m², = mm of water)
# while its density rises as it settles; its thickness in cm is 100 · mass / density.
Random.seed!(42)
snowfalls = Dict(  # date => (water equivalent in mm, new-snow density in kg/m³)
    Date(2024, 11, 22) => (14, 80), Date(2024, 11, 29) => (10, 90), Date(2024, 12, 7) => (20, 75),
    Date(2024, 12, 15) => (12, 95), Date(2024, 12, 23) => (26, 85), Date(2025, 1, 2) => (16, 70),
    Date(2025, 1, 12) => (24, 80), Date(2025, 1, 21) => (20, 90), Date(2025, 1, 30) => (14, 75),
    Date(2025, 2, 8) => (30, 85), Date(2025, 2, 17) => (12, 100), Date(2025, 2, 26) => (18, 80),
    Date(2025, 3, 7) => (22, 95), Date(2025, 3, 16) => (10, 110), Date(2025, 3, 29) => (16, 120),
    Date(2025, 4, 9) => (14, 130), Date(2025, 4, 20) => (8, 140),
)
hoar_night = Date(2025, 1, 8)            # a clear night grows 1.5 cm of surface hoar at 200 kg/m³
melt_start = Date(2025, 3, 25)
layers_formed = 0
pack = DataFrame(id = Int[], mass = Float64[], density = Float64[], age = Int[], grain = String[], cold_days = Int[])
profiles = DataFrame(DATE => Date[], LAYER => Int[], LAYER_BOTTOM => Float64[], LAYER_TOP => Float64[], GRAIN_TYPE => String[])
for day in Date(2024, 11, 1):Day(1):Date(2025, 5, 31)
    # settling: density closes in on its maximum, faster while young and under more load
    load = 0.0
    for i in reverse(1:nrow(pack))
        dense_max = pack.grain[i] == "Melt forms" ? 520.0 : 420.0
        rate = pack.grain[i] == SURFACE_HOAR ? 0.004 : min(0.5, 0.012 + 0.05 * exp(-pack.age[i] / 3) + 0.0006 * load)
        pack.density[i] += rate * (dense_max - pack.density[i])
        load += pack.mass[i]
        pack.age[i] += 1
    end
    # a new layer only starts on top of the stack
    if haskey(snowfalls, day) || day == hoar_night
        global layers_formed += 1
        water, fresh_density = get(snowfalls, day, (3.0, 200.0))
        push!(pack, (layers_formed, water, fresh_density, 0, day == hoar_night ? SURFACE_HOAR : "New snow", 0))
    end
    # spring melt takes mass off the top layer by layer
    if day >= melt_start
        melt = min(35.0, 1.0 + 0.35 * Dates.value(day - melt_start)) * (0.6 + 0.8 * rand())
        while melt > 0 && nrow(pack) > 0
            taken = min(pack.mass[end], melt)
            pack.mass[end] -= taken
            melt -= taken
            pack.mass[end] < 0.05 && deleteat!(pack, nrow(pack))
        end
    end
    tops = cumsum(100 .* pack.mass ./ pack.density)
    snow_height = isempty(tops) ? 0.0 : tops[end]
    wet_depth = day >= melt_start ? 4.0 * Dates.value(day - melt_start) : 0.0
    for i in 1:nrow(pack)
        bottom = i == 1 ? 0.0 : tops[i - 1]
        # metamorphism: rounding with age, faceting near the ground under a thin cold pack, wetting in spring
        pack.grain[i] == "New snow" && pack.age[i] >= 6 && (pack.grain[i] = "Rounded grains")
        if day < Date(2025, 1, 15) && snow_height < 60 && bottom < 20 && pack.grain[i] != SURFACE_HOAR
            pack.cold_days[i] += 1
            pack.cold_days[i] >= 8 && pack.grain[i] in ("New snow", "Rounded grains") && (pack.grain[i] = "Faceted crystals")
            pack.cold_days[i] >= 30 && (pack.grain[i] = "Depth hoar")
        end
        tops[i] > snow_height - wet_depth && pack.age[i] >= 2 && (pack.grain[i] = "Melt forms")
        push!(profiles, (day, pack.id[i], bottom, tops[i], pack.grain[i]))
    end
end
df = profiles

# Plot: reads only df and the constants above
rows = sort(dropmissing(df, [DATE, LAYER, LAYER_BOTTOM, LAYER_TOP, GRAIN_TYPE]), [LAYER, DATE])
dates = sort(unique(rows[!, DATE]))
step_days = length(dates) > 1 ? minimum(Dates.value.(diff(dates))) : 1
axis_start = firstdayofmonth(first(dates))
axis_end = lastdayofmonth(last(dates)) + Day(1)
day_x(d) = Dates.value(d - axis_start)

# grain types in classification order; a type outside the classification takes a spare Imprint colour
style = Dict(GRAIN_STYLE)
unknown = [g for g in unique(rows[!, GRAIN_TYPE]) if !haskey(style, g)]
spare = setdiff(IMPRINT_PALETTE, [last(s) for (_, s) in GRAIN_STYLE])
for (k, g) in enumerate(unknown)
    style[g] = ("", spare[mod1(k, length(spare))])
end
grains = filter(in(Set(rows[!, GRAIN_TYPE])), [first.(GRAIN_STYLE); unknown])

heights = sort(combine(groupby(rows, DATE), LAYER_TOP => maximum => :snow_height), DATE)
top_cm = maximum(heights.snow_height)
winter = "Winter $(year(first(dates)))/$(lpad(year(last(dates)) % 100, 2, '0'))"
title = "Arvenblick garden, 1,520 m · $(winter) · area-snowpack-layers · julia · makie · anyplot.ai"
months = axis_start:Month(1):(axis_end - Day(1))

fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)
ax = Axis(
    fig[1, 1];
    title = title,
    titlesize = round(Int, 20 * min(1.0, 67 / length(title))),
    titlecolor = INK,
    titlealign = :left,
    xlabel = DATE,
    ylabel = "Height above ground (cm)",
    xlabelsize = 14,
    ylabelsize = 14,
    xticklabelsize = 12,
    yticklabelsize = 12,
    xlabelcolor = INK,
    ylabelcolor = INK,
    xticklabelcolor = INK_SOFT,
    yticklabelcolor = INK_SOFT,
    xtickcolor = INK_SOFT,
    ytickcolor = INK_SOFT,
    leftspinecolor = INK_SOFT,
    bottomspinecolor = INK_SOFT,
    topspinevisible = false,
    rightspinevisible = false,
    xgridvisible = false,
    ygridcolor = RGBAf(INK.r, INK.g, INK.b, 0.12),
    backgroundcolor = PAGE_BG,
    xticks = (day_x.(months), Dates.format.(months, "u")),
    yticks = WilkinsonTicks(8),
)

# one band per layer, in daily steps; its colour changes on the date its grain type changes
for part in groupby(rows, LAYER; sort = false)
    xs = day_x.(part[!, DATE])
    breaks = [0; findall(diff(xs) .!= step_days); length(xs)]  # a missing date splits the band
    for k in 1:(length(breaks) - 1)
        run = (breaks[k] + 1):breaks[k + 1]
        band!(
            ax,
            repeat(xs[run]; inner = 2) .+ repeat([0, step_days], length(run)),
            repeat(part[run, LAYER_BOTTOM]; inner = 2),
            repeat(part[run, LAYER_TOP]; inner = 2);
            color = repeat([last(style[g]) for g in part[run, GRAIN_TYPE]]; inner = 2),
        )
    end
end

# snow height: the top edge of the stack, rising vertically where a snowfall adds a layer
outline_x, outline_y = Float64[], Float64[]
for (i, (d, h)) in enumerate(zip(heights[!, DATE], heights.snow_height))
    x = day_x(d)
    starts = i == 1 || day_x(heights[i - 1, DATE]) != x - step_days
    ends = i == nrow(heights) || day_x(heights[i + 1, DATE]) != x + step_days
    append!(outline_x, starts ? [NaN, x, x, x + step_days] : [x, x + step_days])
    append!(outline_y, starts ? [NaN, 0, h, h] : [h, h])
    if ends
        push!(outline_x, x + step_days)
        push!(outline_y, 0)
    end
end
lines!(ax, outline_x, outline_y; color = INK, linewidth = 2.5)

# label the first surface hoar layer, from the date the next snowfall buried it
hoar = rows[rows[!, GRAIN_TYPE] .== SURFACE_HOAR, :]
if nrow(hoar) > 0
    band_rows = hoar[hoar[!, LAYER] .== first(hoar[!, LAYER]), :]
    height_on = Dict(zip(heights[!, DATE], heights.snow_height))
    buried = findfirst(i -> height_on[band_rows[i, DATE]] > band_rows[i, LAYER_TOP] + 1e-6, 1:nrow(band_rows))
    if buried !== nothing
        target = band_rows[(buried + nrow(band_rows)) ÷ 2, :]
        target_x = day_x(target[DATE]) + step_days / 2
        annotation!(
            ax,
            target_x + 0.04 * day_x(axis_end),
            top_cm * 1.06,
            target_x,
            (target[LAYER_BOTTOM] + target[LAYER_TOP]) / 2;
            text = "$(SURFACE_HOAR), buried $(Dates.format(band_rows[buried, DATE], "d u"))",
            labelspace = :data,
            style = Ann.Styles.Line(),
            shrink = (4.0, 0.0),
            color = INK,
            textcolor = INK,
            fontsize = 14,
            linewidth = 1.5,
            align = (:left, :bottom),
        )
    end
end

xlims!(ax, 0, day_x(axis_end))
ylims!(ax, 0, top_cm * 1.15)

Legend(
    fig[1, 2],
    [[PolyElement(color = last(style[g])) for g in grains]; [LineElement(color = INK, linewidth = 2.5)]],
    [[isempty(first(style[g])) ? g : "$(g) ($(first(style[g])))" for g in grains]; ["Snow height"]],
    GRAIN_TYPE;
    framevisible = false,
    backgroundcolor = PAGE_BG,
    labelcolor = INK_SOFT,
    titlecolor = INK,
    labelsize = 13,
    titlesize = 14,
    patchsize = (24, 16),
    rowgap = 8,
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
