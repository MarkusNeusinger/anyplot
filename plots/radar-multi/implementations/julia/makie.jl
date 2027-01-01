# anyplot.ai
# radar-multi: Multi-Series Radar Chart
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-08

using CairoMakie
using Colors
using DataFrames

# --- Theme tokens -------------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"

# Imprint palette — 8 hues, theme-independent
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const SKILL = "Skill"          # role: category
const ROLE = "Role"            # role: series
const SCORE = "Score (0-100)"  # role: value

# Data: replace this block with your own table, for example df = CSV.read("skills.csv", DataFrame)
skills = ["Communication", "Technical Skill", "Leadership",
          "Creativity", "Problem Solving", "Time Management"]
roles = ["Senior Engineer", "Team Lead", "New Hire"]
scores = [
    82.0 90.0 60.0   # Communication
    95.0 78.0 55.0   # Technical Skill
    65.0 92.0 30.0   # Leadership
    70.0 75.0 68.0   # Creativity
    88.0 80.0 62.0   # Problem Solving
    75.0 85.0 58.0   # Time Management
]
df = DataFrame(
    SKILL => repeat(skills; outer = length(roles)),
    ROLE => repeat(roles; inner = length(skills)),
    SCORE => vec(scores),
)

# Plot: reads only df and the constants above
categories = unique(df[!, SKILL])
series_names = unique(df[!, ROLE])
n_axes = length(categories)
angles = [pi / 2 - 2pi * (i - 1) / n_axes for i in 1:n_axes]
max_value = ceil(maximum(skipmissing(df[!, SCORE])) / 20) * 20
ring_values = range(max_value / 5, max_value; length = 5)
extent = max_value * 1.4

fig = Figure(size = (1200, 1200), fontsize = 14, backgroundcolor = PAGE_BG)

ax = Axis(
    fig[1, 1];
    title           = "radar-multi · julia · makie · anyplot.ai",
    titlesize       = 31,
    titlecolor      = INK,
    backgroundcolor = PAGE_BG,
    aspect          = DataAspect(),
)
hidedecorations!(ax)
hidespines!(ax)
limits!(ax, -extent, extent, -extent, extent)

# Concentric reference rings for value gridlines
for ring in ring_values
    ring_x = [ring * cos(a) for a in angles]
    ring_y = [ring * sin(a) for a in angles]
    push!(ring_x, ring_x[1])
    push!(ring_y, ring_y[1])
    lines!(ax, ring_x, ring_y; color = (INK, 0.15), linewidth = 1.2)
end

# Spokes from center to each category axis
for a in angles
    lines!(ax, [0.0, max_value * cos(a)], [0.0, max_value * sin(a)];
           color = (INK_SOFT, 0.5), linewidth = 1.0)
end

# Category labels at the outer edge
for (i, category) in enumerate(categories)
    a = angles[i]
    label_x, label_y = 1.18 * max_value * cos(a), 1.18 * max_value * sin(a)
    halign = cos(a) > 0.15 ? :left : (cos(a) < -0.15 ? :right : :center)
    valign = sin(a) > 0.15 ? :bottom : (sin(a) < -0.15 ? :top : :center)
    text!(ax, label_x, label_y; text = category, color = INK, fontsize = 17,
          align = (halign, valign))
end

# Series polygons — translucent fill, outline and vertex markers
vertices = map(series_names) do series
    rows = df[df[!, ROLE] .== series, :]
    values = [coalesce(only(rows[rows[!, SKILL] .== c, SCORE]), 0.0) for c in categories]
    ([values[i] * cos(angles[i]) for i in 1:n_axes],
     [values[i] * sin(angles[i]) for i in 1:n_axes])
end

# All fills first, so every outline stays in its own colour above them
for (s, (vertex_x, vertex_y)) in enumerate(vertices)
    poly!(ax, Point2f.(vertex_x, vertex_y); color = (IMPRINT_PALETTE[s], 0.22), strokewidth = 0)
end
for (s, (vertex_x, vertex_y)) in enumerate(vertices)
    scatterlines!(ax, vcat(vertex_x, vertex_x[1]), vcat(vertex_y, vertex_y[1]);
                  color = IMPRINT_PALETTE[s], linewidth = 3, markersize = 10,
                  strokewidth = 1.5, strokecolor = PAGE_BG, label = series_names[s])
end

# Ring values beside the corner of each ring on the fourth axis (Creativity),
# drawn after the series so the fills never tint them
label_axis = min(4, n_axes)
label_offset = 0.03 * max_value
for ring in ring_values
    text!(ax, ring * cos(angles[label_axis]) - label_offset, ring * sin(angles[label_axis]);
          text = string(round(Int, ring)), color = INK_SOFT, fontsize = 16,
          align = (:right, :center))
end

Legend(fig[2, 1], ax; orientation = :horizontal, framevisible = false,
       labelcolor = INK, labelsize = 17, tellwidth = false, tellheight = true)

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
