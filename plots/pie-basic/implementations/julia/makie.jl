# anyplot.ai
# pie-basic: Basic Pie Chart
# Library: makie 0.22.10 | Julia 1.11.9
# Quality: pending | Created: 2026-05-28

using CairoMakie
using Colors
using DataFrames
using Printf

# Theme tokens (Imprint palette)
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const LABEL_FG = colorant"#FFFFFF"

const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const LANGUAGE_COL = "Language"         # role: category
const SHARE_COL    = "Share of use (%)" # role: value

# Data: replace this block with your own table, for example df = CSV.read("languages.csv", DataFrame)
df = DataFrame(
    LANGUAGE_COL => ["Python", "JavaScript", "Java", "C / C++", "TypeScript"],
    SHARE_COL    => [36.0, 29.5, 17.0, 11.5, 6.0],
)

# Plot: reads only df and the constants above
rows       = dropmissing(df, [LANGUAGE_COL, SHARE_COL])
categories = string.(rows[!, LANGUAGE_COL])
values     = Float64.(rows[!, SHARE_COL])
colors     = IMPRINT_PALETTE[mod1.(eachindex(categories), length(IMPRINT_PALETTE))]
fracs      = values ./ sum(values)
pct        = fracs .* 100
cum        = cumsum(vcat(0.0, fracs))

explode_idx = argmax(values)
explode_r   = 0.08
start_angle = Float64(π / 2)
mid_angles  = start_angle .+ (cum[1:end-1] .+ fracs ./ 2) .* 2π
lim         = 1 + explode_r + 0.04

title_str = "Primary Programming Language · pie-basic · julia · makie · anyplot.ai"
title_fs  = round(Int, 22 * min(1.0, 66.0 / length(title_str)))

fig = Figure(
    size            = (1200, 1200),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
    figure_padding  = 30,
)

ax = Axis(
    fig[1, 1];
    title              = title_str,
    titlesize          = title_fs,
    titlefont          = :bold,
    titlegap           = 14,
    titlecolor         = INK,
    aspect             = DataAspect(),
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinevisible   = false,
    bottomspinevisible = false,
    xgridvisible       = false,
    ygridvisible       = false,
    xticksvisible      = false,
    yticksvisible      = false,
    xticklabelsvisible = false,
    yticklabelsvisible = false,
)

# One polygon per slice (counterclockwise from 12 o'clock); the largest slice is shifted outward
slices = map(eachindex(values)) do i
    shift = i == explode_idx ? Point2f(explode_r * cos(mid_angles[i]), explode_r * sin(mid_angles[i])) : Point2f(0, 0)
    arc = range(start_angle + cum[i] * 2π, start_angle + cum[i + 1] * 2π; length = 120)
    vcat([shift], [shift + Point2f(cos(t), sin(t)) for t in arc])
end
poly!(ax, slices; color = colors, strokecolor = PAGE_BG, strokewidth = 3)

# Percentage labels at arc midpoints; the exploded slice's label follows it
for i in eachindex(values)
    shift = i == explode_idx ? explode_r : 0.0
    r     = 0.62 + shift
    text!(ax, r * cos(mid_angles[i]), r * sin(mid_angles[i]);
          text     = @sprintf("%.1f%%", pct[i]),
          align    = (:center, :center),
          fontsize = i == explode_idx ? 26 : 22,
          font     = :bold,
          color    = LABEL_FG,
    )
end

limits!(ax, -lim, lim, -lim, lim)

Legend(
    fig[2, 1],
    [PolyElement(color = colors[i], strokecolor = :transparent) for i in eachindex(categories)],
    [@sprintf("%s  %.1f%%", categories[i], pct[i]) for i in eachindex(categories)];
    orientation = :horizontal,
    framevisible = false,
    labelcolor   = INK,
    labelsize    = 20,
    patchsize    = (26, 26),
    colgap       = 28,
    tellwidth    = false,
    halign       = :center,
)

rowgap!(fig.layout, 1, 8)

save("plot-$(THEME).png", fig; px_per_unit = 2)
