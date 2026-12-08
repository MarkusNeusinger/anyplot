# anyplot.ai
# area-elevation-profile: Terrain Elevation Profile Along Transect
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-08

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED   = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"
const FILL_ALPHA  = THEME == "light" ? 0.28f0 : 0.42f0

const IMPRINT_PALETTE = [
    colorant"#009E73",  # 1 — brand green (first series, always)
    colorant"#C475FD",  # 2 — lavender
    colorant"#4467A3",  # 3 — blue
    colorant"#BD8233",  # 4 — ochre
    colorant"#AE3030",  # 5 — matte red (semantic: bad/loss)
    colorant"#2ABCCD",  # 6 — cyan
    colorant"#954477",  # 7 — rose
    colorant"#99B314",  # 8 — lime
]

# Columns: set these to your table's column names
const DISTANCE  = "Distance (km)"  # role: distance
const ELEVATION = "Elevation (m)"  # role: elevation
const START_NAME = "Start"          # role: start_name
const END_NAME   = "End"            # role: end_name
const LANDMARK  = "Landmark"       # role: landmark_name

# Data: replace this block with your own table, for example df = CSV.read("transect.csv", DataFrame)
Random.seed!(42)

# Fictional alpine traverse: 80 km route across passes and summits
wp_dist = [  0.0,  10.0,  18.0,  26.0,  35.0,  45.0,  60.0,  70.0,  80.0]
wp_elev = [950.0, 1600.0, 2750.0, 2050.0, 3180.0, 2600.0, 2900.0, 2150.0, 1050.0]

n = 320
distance = collect(range(0.0, 80.0, length=n))

function lerp_elev(d)
    for i in 2:length(wp_dist)
        if d <= wp_dist[i]
            t = (d - wp_dist[i-1]) / (wp_dist[i] - wp_dist[i-1])
            return wp_elev[i-1] + t * (wp_elev[i] - wp_elev[i-1])
        end
    end
    return wp_elev[end]
end

function gauss_smooth(v, sigma)
    nv = length(v)
    ks = round(Int, 3 * sigma)
    result = similar(v, Float64)
    for i in 1:nv
        s = 0.0; w = 0.0
        for j in max(1, i - ks):min(nv, i + ks)
            wj = exp(-0.5 * ((j - i) / sigma)^2)
            s += wj * v[j]; w += wj
        end
        result[i] = s / w
    end
    return result
end

# Terrain micro-texture via superimposed sinusoids (no cumulative drift)
terrain_noise = zeros(n)
for freq in [4, 9, 17, 29]
    terrain_noise .+= randn() .* sin.(range(0.0, Float64(freq) * π, length=n) .+ rand() * 2π)
end
terrain_noise = gauss_smooth(terrain_noise, 3.0) .* 28.0

# Key landmarks sit on the nearest sample; every other row has none
landmark = Vector{Union{Missing, String}}(missing, n)
for (d, name) in zip([18.0, 35.0, 45.0, 60.0],
                     ["Col du Loup", "Pointe Aiguille", "Col de Neige", "Brèche Rouge"])
    landmark[argmin(abs.(distance .- d))] = name
end

df = DataFrame(
    DISTANCE  => distance,
    ELEVATION => lerp_elev.(distance) .+ terrain_noise,
    START_NAME => fill("Chalet Moraine", n),
    END_NAME   => fill("Pont des Aigles", n),
    LANDMARK  => landmark,
)

# Plot: reads only df and the constants above
dist  = coalesce.(df[!, DISTANCE], NaN)
elev  = coalesce.(df[!, ELEVATION], NaN)
lm    = unique([1; findall(!ismissing, df[!, LANDMARK]); nrow(df)])  # start, landmarks, end
e_min = minimum(filter(!isnan, elev))
e_max = maximum(filter(!isnan, elev))
span  = e_max - e_min
floor_elev = floor(e_min / 500) * 500          # fill baseline: round figure below the lowest point
x_hi  = maximum(filter(!isnan, dist)) * 1.025

# Label side and offset follow the profile: a landmark lower than both neighbouring landmarks
# (a col) and the two end points (the line leaves the start upward and reaches the end downward) are labelled below the line, the highest point gets a taller connector
lm_elev   = elev[lm]
peak      = argmax(lm_elev)
is_col    = [1 < k < length(lm) && lm_elev[k] < lm_elev[k-1] && lm_elev[k] < lm_elev[k+1] for k in eachindex(lm)]
lm_offset = [(is_col[k] || k == 1 || k == length(lm)) ? -0.10 * span : (k == peak ? 0.088 : 0.078) * span for k in eachindex(lm)]

const TITLE = "area-elevation-profile · julia · makie · anyplot.ai"
title_fontsize = 20  # 51 chars < 67 baseline — no scaling needed

# Figure
fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = TITLE,
    titlesize          = title_fontsize,
    titlecolor         = INK,
    xlabel             = DISTANCE,
    ylabel             = ELEVATION,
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
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.12),
    yminorgridvisible  = false,
    xminorgridvisible  = false,
    limits             = (0.0, x_hi, floor_elev, e_max + 0.2 * span),
)

# Filled terrain silhouette (Imprint brand green; alpha higher on dark for equal visual weight)
band!(ax, dist, fill(floor_elev, length(dist)), elev;
      color = RGBAf(IMPRINT_PALETTE[1].r, IMPRINT_PALETTE[1].g, IMPRINT_PALETTE[1].b, FILL_ALPHA))

# Profile line
lines!(ax, dist, elev;
       color = IMPRINT_PALETTE[1], linewidth = 2.5)

# Landmark annotations — the highest landmark gets extra emphasis as the focal point
for k in eachindex(lm)
    i    = lm[k]
    d    = dist[i]
    name = k == 1 ? df[i, START_NAME] : (k == length(lm) ? df[i, END_NAME] : df[i, LANDMARK])
    el   = elev[i]
    off  = lm_offset[k]
    focal = k == peak
    msize   = focal ? 13 : 9
    mstroke = focal ? 2.5f0 : 1.5f0
    halign  = k == 1 ? :left : (k == length(lm) ? :right : :center)

    # Connector line from terrain point to label position
    lines!(ax, [d, d], [el, el + off];
           color = RGBAf(INK_MUTED.r, INK_MUTED.g, INK_MUTED.b, 0.5),
           linewidth = 0.8)

    # Dot marker at elevation
    scatter!(ax, [d], [el];
             color = IMPRINT_PALETTE[1], markersize = msize,
             strokecolor = PAGE_BG, strokewidth = mstroke)

    # Label: name + elevation; 13 pt for mobile readability
    text!(ax, d + (k == 1 ? 0.01 : (k == length(lm) ? -0.01 : 0.0)) * x_hi, el + off;
          text     = "$(name)\n$(round(Int, el)) m",
          align    = (halign, off < 0 ? :top : :bottom),
          fontsize = 13,
          color    = INK_SOFT)
end

# Vertical exaggeration (bottom-right): metres per pixel horizontally over metres per pixel
# vertically, measured on the laid-out axis
Makie.update_state_before_display!(fig)
plot_px = widths(ax.scene.viewport[])
lim_w = ax.finallimits[].widths
ve = (lim_w[1] * 1000 / plot_px[1]) / (lim_w[2] / plot_px[2])
text!(ax, x_hi / 2, floor_elev + 0.015 * span;
      text     = "VE ≈ $(round(Int, ve))×",
      align    = (:center, :bottom),
      fontsize = 13,
      color    = INK_MUTED)

save("plot-$(THEME).png", fig; px_per_unit = 2)
