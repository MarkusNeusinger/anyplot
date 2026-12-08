# anyplot.ai
# scatter-connected-temporal: Connected Scatter Plot with Temporal Path
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: 86/100 | Updated: 2026-12-08

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint sequential ramp for marks (points and lines on the page): early → late in time
const ANYPLOT_SEQ_MARKS = THEME == "light" ?
    cgrad([colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.687, 1.0]) :
    cgrad([colorant"#6F7E20", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.21, 1.0])

# Columns: set these to your table's column names
const DAY    = "Trading day"                    # role: time
const VOLUME = "Trading volume (million shares)" # role: x
const PRICE  = "Closing price (USD)"            # role: y

# Data: replace this block with your own table, for example df = CSV.read("trades.csv", DataFrame)
Random.seed!(42)
n   = 40
ret = 0.004 .+ randn(n) .* 0.012
df = DataFrame(
    DAY    => collect(1:n),
    VOLUME => 11.0 .+ 90.0 .* abs.(ret) .+ randn(n) .* 0.8,
    PRICE  => 82.0 .* cumprod(1 .+ ret),
)

# Plot: reads only df and the constants above
day    = df[!, DAY]
volume = df[!, VOLUME]
price  = df[!, PRICE]
n_obs  = length(day)

# Key sessions: first, every tenth, last
key_idx = filter(i -> i == 1 || i == n_obs || day[i] % 10 == 0, 1:n_obs)

# Axis span in data units, used to scale the arrow and to place labels in normalized space
vol_span   = maximum(skipmissing(volume)) - minimum(skipmissing(volume))
price_span = maximum(skipmissing(price)) - minimum(skipmissing(price))

# Distance from point (px, py) to the segment (ax, ay)-(bx, by)
function seg_dist(px, py, ax, ay, bx, by)
    dx, dy = bx - ax, by - ay
    t = clamp(((px - ax) * dx + (py - ay) * dy) / (dx^2 + dy^2 + eps()), 0.0, 1.0)
    return hypot(px - (ax + t * dx), py - (ay + t * dy))
end

# Label position: the direction around each key point where the label centre is farthest from the path
nx = coalesce.((volume .- minimum(skipmissing(volume))) ./ vol_span, NaN)
ny = coalesce.((price .- minimum(skipmissing(price))) ./ price_span, NaN)
reach = 0.05
label_dirs = Dict{Int, NTuple{2, Float64}}()
for ki in key_idx
    best_score, best_dir = -Inf, (0.0, 1.0)
    for ang in range(0, 2pi; length = 17)[1:16]
        cx, cy = nx[ki] + reach * 1.6 * cos(ang), ny[ki] + reach * sin(ang)
        score = minimum(seg_dist(cx, cy, nx[j], ny[j], nx[j + 1], ny[j + 1]) for j in 1:(n_obs - 1))
        for kj in key_idx
            kj == ki || (score = min(score, hypot(cx - nx[kj], cy - ny[kj]) - 0.03))
        end
        if score > best_score
            best_score, best_dir = score, (cos(ang), sin(ang))
        end
    end
    label_dirs[ki] = best_dir
end

title_str = "Price vs Volume · scatter-connected-temporal · julia · makie · anyplot.ai"
title_sz  = max(14, round(Int, 20 * 67 / length(title_str)))

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = title_str,
    titlesize          = title_sz,
    titlecolor         = INK,
    xlabel             = VOLUME,
    ylabel             = PRICE,
    xlabelsize         = 16,
    ylabelsize         = 16,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticklabelsize     = 13,
    yticklabelsize     = 13,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.12),
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.12),
    xminorgridvisible  = false,
    yminorgridvisible  = false,
)

# Temporal path: one line, colored per vertex by trading day
lines!(ax, coalesce.(volume, NaN), coalesce.(price, NaN);
    color      = day,
    colormap   = ANYPLOT_SEQ_MARKS,
    colorrange = (minimum(day), maximum(day)),
    linewidth  = 2.5,
)

# One marker per observation
scatter!(ax, volume, price;
    color       = day,
    colormap    = ANYPLOT_SEQ_MARKS,
    colorrange  = (minimum(day), maximum(day)),
    markersize  = 14,
    strokewidth = 1.0,
    strokecolor = PAGE_BG,
)

# Arrow at the start of the path, along the first segment
let
    ux, uy = nx[2] - nx[1], ny[2] - ny[1]
    len = hypot(ux, uy)
    arrows2d!(ax, [volume[1]], [price[1]],
        [ux / len * 0.06 * vol_span], [uy / len * 0.06 * price_span];
        shaftwidth = 2.5,
        tipwidth   = 16,
        tiplength  = 16,
        color      = ANYPLOT_SEQ_MARKS[0.0],
    )
end

# Key session labels, each on the side of its point with the most room
for ki in key_idx
    dx, dy = label_dirs[ki]
    text!(ax, volume[ki], price[ki];
        text     = "Day " * string(day[ki]),
        fontsize = 15,
        color    = INK,
        align    = (dx > 0.35 ? :left : dx < -0.35 ? :right : :center,
                    dy > 0.35 ? :bottom : dy < -0.35 ? :top : :center),
        offset   = (dx * 12, dy * 12),
    )
end

Colorbar(fig[1, 2];
    colormap       = ANYPLOT_SEQ_MARKS,
    limits         = (Float64(minimum(day)), Float64(maximum(day))),
    label          = DAY,
    labelcolor     = INK,
    ticklabelcolor = INK_SOFT,
    tickcolor      = INK_SOFT,
    ticklabelsize  = 13,
    labelsize      = 15,
    width          = 18,
)

colgap!(fig.layout, 1, 20)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
