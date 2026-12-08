# anyplot.ai
# climograph-walter-lieth: Walter-Lieth Climate Diagram
# Library: makie 0.22.10 | Julia 1.11.9
# Quality: pending | Created: 2026-06-15

using CairoMakie
using Colors
using DataFrames
using Statistics

const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette. Temperature -> red, precipitation -> blue: the universal
# climate diagram convention (semantic exception to the Imprint ordering).
const TEMP_COL   = colorant"#AE3030"  # Imprint matte red
const PRECIP_COL = colorant"#4467A3"  # Imprint blue

# Columns: set these to your table's column names
const MONTH   = "Month"                  # role: month
const TEMP    = "Mean temperature (°C)"  # role: temperature
const PREC    = "Precipitation (mm)"     # role: precipitation
const STATION = "Station"                # role: station_name
const ELEV    = "Elevation (m)"          # role: elevation

# Data: replace this block with your own table, for example df = CSV.read("station.csv", DataFrame)
# Fictional Anatolian-style semi-arid continental station, 1991-2020 normals
df = DataFrame(
    STATION => fill("Anatolian Station", 12),
    ELEV  => fill(894, 12),
    MONTH => ["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"],
    TEMP  => [-0.5, 1.2, 6.5, 12.0, 17.0, 21.0, 25.0, 25.0, 20.5, 14.0, 7.5, 2.0],
    PREC  => [38.0, 34.0, 40.0, 46.0, 52.0, 30.0, 14.0, 10.0, 18.0, 26.0, 34.0, 40.0],
)

# Plot: reads only df and the constants above
temp = coalesce.(df[!, TEMP], NaN)
prec = coalesce.(df[!, PREC], NaN)
xs = collect(1.0:nrow(df))
prec_sc = prec ./ 2.0  # Walter-Lieth 1:2 scaling (10 °C = 20 mm)

ann_t = round(mean(skipmissing(df[!, TEMP])); digits = 1)
ann_p = Int(round(sum(skipmissing(df[!, PREC]))))

# Fill polygons need a vertex at every crossing of the two curves
xf = Float64[]
tf = Float64[]
pf = Float64[]
for i in eachindex(xs)
    push!(xf, xs[i]); push!(tf, temp[i]); push!(pf, prec_sc[i])
    if i < length(xs)
        d0 = temp[i] - prec_sc[i]
        d1 = temp[i + 1] - prec_sc[i + 1]
        if d0 * d1 < 0
            f = d0 / (d0 - d1)
            push!(xf, xs[i] + f)
            push!(tf, temp[i] + f * (temp[i + 1] - temp[i]))
            push!(pf, prec_sc[i] + f * (prec_sc[i + 1] - prec_sc[i]))
        end
    end
end

# Limits from the data: room above for the header, a frost band below the zero line
y_top   = ceil(max(maximum(filter(!isnan, temp)), maximum(filter(!isnan, prec_sc))) + 8)
fro_top = min(0.0, minimum(filter(!isnan, temp))) - 1.0
fro_bot = fro_top - 2.0
y_bot   = fro_bot

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

# Left axis: temperature (°C)
ax = Axis(
    fig[1, 1];
    title             = "climograph-walter-lieth · julia · makie · anyplot.ai",
    titlesize         = 20,
    titlecolor        = INK,
    backgroundcolor   = PAGE_BG,
    ylabel            = TEMP,
    ylabelsize        = 16,
    ylabelcolor       = INK,
    xlabelcolor       = INK,
    xticklabelsize    = 14,
    yticklabelsize    = 14,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    topspinevisible   = false,
    rightspinevisible = false,
    xgridvisible      = false,
    ygridvisible      = false,
    xticks            = (1:nrow(df), df[!, MONTH]),
    yticks            = collect(0:10:floor(Int, y_top)),
)
ylims!(ax, y_bot, y_top)
xlims!(ax, 0.5, nrow(df) + 0.5)

# Right axis: precipitation (mm), 2:1 against the temperature axis
ax_r = Axis(
    fig[1, 1];
    yaxisposition      = :right,
    backgroundcolor    = :transparent,
    rightspinecolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    ytickcolor         = INK_SOFT,
    topspinevisible    = false,
    leftspinevisible   = false,
    bottomspinevisible = false,
    xticksvisible      = false,
    xticklabelsvisible = false,
    xlabelvisible      = false,
    xgridvisible       = false,
    ygridvisible       = false,
    ylabel             = PREC,
    ylabelsize         = 16,
    ylabelcolor        = INK,
    yticklabelsize     = 14,
    yticks             = collect(0:20:floor(Int, y_top * 2)),
)
ylims!(ax_r, y_bot * 2, y_top * 2)
linkxaxes!(ax, ax_r)

# Humid fill: precipitation curve above the temperature curve
band!(ax, xf, tf, max.(tf, pf); color = (PRECIP_COL, 0.45))

# Arid fill: temperature curve above the precipitation curve
band!(ax, xf, min.(tf, pf), tf; color = (TEMP_COL, 0.35))

lines!(ax, xs, temp; color = TEMP_COL, linewidth = 3)
lines!(ax_r, xs, prec; color = PRECIP_COL, linewidth = 3)

# Dashed 0 °C reference line
hlines!(ax, [0.0]; color = (INK_SOFT, 0.5), linewidth = 1.0, linestyle = :dash)

# Frost indicator blocks for months with mean T < 0 °C
for (i, t) in enumerate(temp)
    if t < 0.0
        poly!(ax,
            [Point2f(i - 0.5, fro_bot), Point2f(i + 0.5, fro_bot),
             Point2f(i + 0.5, fro_top), Point2f(i - 0.5, fro_top)];
            color = PRECIP_COL, strokewidth = 0)
    end
end

# Station header
text!(ax, xs[1] - 0.2, y_top - 1;
    text     = "$(first(df[!, STATION]))  ($(first(df[!, ELEV])) m a.s.l.)",
    fontsize = 18,
    color    = INK,
    align    = (:left, :top),
)
text!(ax, xs[1] - 0.2, y_top - 5.5;
    text     = "Mean T = $(ann_t) °C  ·  Annual P = $(ann_p) mm  (1991–2020)",
    fontsize = 14,
    color    = INK_SOFT,
    align    = (:left, :top),
)

# Legend
Legend(fig[1, 2],
    [
        LineElement(color = TEMP_COL, linewidth = 3),
        LineElement(color = PRECIP_COL, linewidth = 3),
        PolyElement(color = (TEMP_COL, 0.35), strokecolor = :transparent),
        PolyElement(color = (PRECIP_COL, 0.45), strokecolor = :transparent),
        PolyElement(color = PRECIP_COL, strokecolor = :transparent),
    ],
    [
        "Mean temperature",
        "Precipitation",
        "Arid period (T > P/2)",
        "Humid period (P/2 > T)",
        "Frost month (mean T < 0 °C)",
    ];
    framecolor      = (INK_SOFT, 0.3),
    backgroundcolor = ELEVATED_BG,
    labelcolor      = INK,
    labelsize       = 14,
    framevisible    = true,
    framewidth      = 1,
    patchsize       = (22, 12),
    rowgap          = 6,
    padding         = (10, 10, 10, 10),
)

colsize!(fig.layout, 1, Relative(0.82))

save("plot-$(THEME).png", fig; px_per_unit = 2)
