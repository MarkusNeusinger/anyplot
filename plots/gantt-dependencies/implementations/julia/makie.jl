# anyplot.ai
# gantt-dependencies: Gantt Chart with Dependencies
# Library: makie 0.22.10 | Julia 1.11.9
# Quality: pending | Created: 2026-06-02

using CairoMakie
using Colors
using DataFrames

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED   = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"
const AMBER       = colorant"#DDCC77"  # critical-path highlight (style guide anchor)

# Imprint palette: all eight positions in canonical order
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
# Phases skip position 5 (matte red is the semantic anchor for bad / loss / error)
const PHASE_PALETTE = [c for (i, c) in enumerate(IMPRINT_PALETTE) if i != 5]

# Columns: set these to your table's column names
const TASK       = "Task"                # role: task
const START      = "Start (project day)" # role: start
const FINISH     = "End (project day)"   # role: end
const PHASE      = "Phase"               # role: group
const DEPENDS_ON = "Depends on"          # role: depends_on

# Data: replace this block with your own table, for example df = CSV.read("schedule.csv", DataFrame)
# Home construction: 14 tasks in 5 phases; finish-to-start links named by task, separated by ";"
df = DataFrame(
    TASK => ["Site Preparation", "Excavation", "Foundation Pour",
             "Framing", "Roofing", "Exterior Walls",
             "Plumbing", "Electrical", "HVAC",
             "Insulation", "Drywall", "Painting",
             "Flooring", "Final Inspection"],
    START => [0, 6, 12, 18, 26, 26, 34, 34, 44, 52, 57, 64, 71, 77],
    FINISH => [5, 11, 17, 25, 32, 33, 42, 43, 51, 56, 63, 70, 76, 80],
    PHASE => ["Foundation", "Foundation", "Foundation",
              "Structure", "Structure", "Structure",
              "Systems", "Systems", "Systems",
              "Finishing", "Finishing", "Finishing",
              "Completion", "Completion"],
    DEPENDS_ON => ["", "Site Preparation", "Excavation",
                   "Foundation Pour", "Framing", "Framing",
                   "Exterior Walls", "Roofing;Exterior Walls", "Plumbing;Electrical",
                   "HVAC", "Insulation", "Drywall",
                   "Painting", "Flooring"],
)

# Plot: reads only df and the constants above
phases = unique(df[!, PHASE])

# Row layout: a header row per phase, then its tasks (row 1 at the top)
row_label = String[]
row_start = Float64[]
row_end   = Float64[]
row_group = Bool[]
row_phase = Int[]
row_of    = Dict{String, Int}()
for (p, name) in enumerate(phases)
    members = findall(==(name), df[!, PHASE])
    push!(row_label, uppercase(name))
    push!(row_start, minimum(df[members, START]))
    push!(row_end, maximum(df[members, FINISH]))
    push!(row_group, true)
    push!(row_phase, p)
    for i in members
        push!(row_label, "  " * df[i, TASK])
        push!(row_start, df[i, START])
        push!(row_end, df[i, FINISH])
        push!(row_group, false)
        push!(row_phase, p)
        row_of[df[i, TASK]] = length(row_label)
    end
end
n_rows = length(row_label)

# Finish-to-start links (predecessor row, successor row)
deps = Tuple{Int, Int}[]
for i in 1:nrow(df)
    for pred in split(coalesce(df[i, DEPENDS_ON], ""), ";"; keepempty = false)
        haskey(row_of, strip(pred)) && push!(deps, (row_of[strip(pred)], row_of[df[i, TASK]]))
    end
end

# Critical path: walk back from the last-finishing task along the predecessor that finishes latest
critical = Set{Tuple{Int, Int}}()
cur = Ref(row_of[df[argmax(df[!, FINISH]), TASK]])
while true
    preds = [d[1] for d in deps if d[2] == cur[]]
    isempty(preds) && break
    driver = preds[argmax(row_end[preds])]
    push!(critical, (driver, cur[]))
    cur[] = driver
end

x_lo = minimum(df[!, START]) - 2.0
x_hi = maximum(df[!, FINISH]) + 3.0

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    backgroundcolor    = PAGE_BG,
    title              = "Home Construction · gantt-dependencies · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = "Project Day",
    xlabelsize         = 14,
    xlabelcolor        = INK,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xticklabelsize     = 12,
    yticklabelsize     = 12,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    topspinevisible    = false,
    rightspinevisible  = false,
    xgridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.12),
    ygridvisible       = false,
    xminorgridvisible  = false,
    yminorgridvisible  = false,
    yticks             = (collect(1:n_rows), row_label),
    xticks             = LinearTicks(9),
)

xlims!(ax, x_lo, x_hi)
ylims!(ax, n_rows + 0.7, 0.3)  # inverted: row 1 at the top

# Phase background bands: a very light tint binds each phase's rows
for p in eachindex(phases)
    rows_p = findall(==(p), row_phase)
    col = PHASE_PALETTE[p]
    poly!(ax, Rect2f(x_lo, minimum(rows_p) - 0.5, x_hi - x_lo, length(rows_p));
          color = RGBAf(col.r, col.g, col.b, 0.06f0), strokewidth = 0)
end

# Task bars and phase summary bars
bar_h   = 0.50
group_h = 0.26
for i in 1:n_rows
    col = PHASE_PALETTE[row_phase[i]]
    w   = row_end[i] - row_start[i]
    if row_group[i]
        # Summary bar: translucent fill, outline, diamond end-caps
        poly!(ax, Rect2f(row_start[i], i - group_h / 2, w, group_h);
              color       = RGBAf(col.r, col.g, col.b, 0.35f0),
              strokecolor = col,
              strokewidth = 2.0)
        scatter!(ax, [row_start[i], row_end[i]], [i, i];
                 marker = :diamond, markersize = 11,
                 color = col, strokewidth = 0)
    else
        poly!(ax, Rect2f(row_start[i], i - bar_h / 2, w, bar_h);
              color       = RGBAf(col.r, col.g, col.b, 0.85f0),
              strokewidth = 0)
    end
end

# Dependency connectors: off-path links first, so the critical path is drawn on top.
# The vertical leg bends just past the right end of every bar it descends across.
for crit in (false, true)
    for dep in deps
        (dep in critical) == crit || continue
        r1, r2 = dep
        x1 = row_end[r1]
        x2 = row_start[r2]
        crossed = [row_end[r] for r in (min(r1, r2) + 1):(max(r1, r2) - 1)
                   if row_end[r] > x1 && row_start[r] < x2]
        x_bend = isempty(crossed) ? x1 + 0.5 : min(maximum(crossed) + 0.3, x2 - 0.2)
        line_col = crit ? AMBER : INK_MUTED
        lines!(ax, [x1, x_bend, x_bend, x2], [r1, r1, r2, r2];
               color = line_col, linewidth = crit ? 1.8f0 : 1.2f0)
        scatter!(ax, [x2], [r2];
                 marker = :rtriangle, markersize = 11,
                 color = line_col, strokewidth = 0)
    end
end

# Legend: phases plus the two link styles
phase_elements = [PolyElement(color = PHASE_PALETTE[p], strokewidth = 0) for p in eachindex(phases)]
link_elements  = [LineElement(color = AMBER, linewidth = 2.0), LineElement(color = INK_MUTED, linewidth = 2.0)]
Legend(
    fig[2, 1],
    vcat(phase_elements, link_elements),
    vcat(phases, ["Critical path", "Other link"]);
    orientation  = :horizontal,
    framevisible = false,
    labelcolor   = INK_SOFT,
    padding      = (10f0, 10f0, 4f0, 4f0),
)
rowsize!(fig.layout, 2, Fixed(28))

save("plot-$(THEME).png", fig; px_per_unit = 2)
