# anyplot.ai
# pie-basic: Basic Pie Chart
# Library: makie 0.22.10 | Julia 1.11.9
# Quality: pending | Created: 2026-05-28

using CairoMakie
using Colors
using DataFrames
using Printf

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const LABEL_FG    = colorant"#FFFFFF"

# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const LANGUAGE = "Language"      # role: category
const SHARE    = "Share (%)"     # role: value

# Data: replace this block with your own table, for example df = CSV.read("languages.csv", DataFrame)
df = DataFrame(
    LANGUAGE => ["Python", "JavaScript", "Java", "C / C++", "TypeScript"],
    SHARE    => [36.0, 29.5, 17.0, 11.5, 6.0],
)

# Plot: reads only df and the constants above
rows        = dropmissing(df, [LANGUAGE, SHARE])
categories  = rows[!, LANGUAGE]
values      = rows[!, SHARE]
fracs       = values ./ sum(values)
pct         = fracs .* 100
colors      = IMPRINT_PALETTE[mod1.(eachindex(categories), length(IMPRINT_PALETTE))]
explode_idx = argmax(values)
explode_r   = 0.08

# Cumulative fractions for angle calculations (matches pie! counterclockwise convention)
cum        = cumsum(vcat(0.0, fracs))
PIE_OFFSET = Float64(π / 2)

title_str = "Primary Programming Language · pie-basic · julia · makie · anyplot.ai"
title_fs  = round(Int, 20 * min(1.0, 66.0 / length(title_str)))

fig = Figure(
    size            = (1200, 1200),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
    figure_padding  = 40,
)

ax = Axis(
    fig[1, 1];
    title              = title_str,
    titlesize          = title_fs,
    titlefont          = :bold,
    titlegap           = 24,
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

# High-level Makie pie! recipe — idiomatic slice rendering
pie!(
    ax, fracs;
    color       = colors,
    strokecolor = PAGE_BG,
    strokewidth = 3,
    offset      = PIE_OFFSET,
    # Explode the dominant slice: offset_radius pulls one slice out along its own radius
    offset_radius = [i == explode_idx ? explode_r : 0.0 for i in eachindex(values)],
)

# Percentage labels at arc midpoints; dominant slice gets bolder, larger label
for i in eachindex(values)
    θ  = PIE_OFFSET + (cum[i] + fracs[i] / 2) * 2π
    ex = i == explode_idx ? explode_r * cos(θ) : 0.0
    ey = i == explode_idx ? explode_r * sin(θ) : 0.0
    text!(ax, ex + 0.74 * cos(θ), ey + 0.74 * sin(θ);
          text     = @sprintf("%.1f%%", pct[i]),
          align    = (:center, :center),
          fontsize = i == explode_idx ? 20 : 16,
          font     = i == explode_idx ? :bold : :regular,
          color    = LABEL_FG,
    )
end

# Explicit limits so the translated slice stays fully in view
limits!(ax, -1.2, 1.2, -1.2, 1.2)

# Legend in a row under the pie so the pie can use the full canvas width
legend_entries = [PolyElement(color = colors[i], strokecolor = :transparent) for i in eachindex(categories)]
legend_labels  = [@sprintf("%s  %.1f%%", categories[i], pct[i]) for i in eachindex(categories)]

Legend(
    fig[2, 1],
    legend_entries,
    legend_labels;
    orientation  = :horizontal,
    tellwidth    = false,
    framevisible = false,
    labelcolor   = INK,
    labelsize    = 16,
    colgap       = 22,
    halign       = :center,
    padding      = (8, 8, 8, 8),
)

rowgap!(fig.layout, 1, 8)

save("plot-$(THEME).png", fig; px_per_unit = 2)
