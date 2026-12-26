# anyplot.ai
# swimmer-clinical-timeline: Swimmer Plot for Clinical Trial Timelines
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-08

using CairoMakie
using Colors
using DataFrames

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette, canonical order (event marks take positions 2, 4, 6 and 7 plus the amber anchor)
const IMPRINT_PALETTE = [
    colorant"#009E73",  # 1: brand green
    colorant"#C475FD",  # 2: lavender
    colorant"#4467A3",  # 3: blue
    colorant"#BD8233",  # 4: ochre
    colorant"#AE3030",  # 5: matte red
    colorant"#2ABCCD",  # 6: cyan
    colorant"#954477",  # 7: rose
    colorant"#99B314",  # 8: lime
]
const ANYPLOT_AMBER = colorant"#DDCC77"  # warning anchor outside the categorical pool

# Imprint sequential ramp for marks (bars sit on the page), low -> high, per theme
const ANYPLOT_SEQ_MARKS = THEME == "light" ?
    cgrad([colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.687, 1.0]) :
    cgrad([colorant"#6F7E20", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.21, 1.0])

# Constants
# event type => (legend label, color, marker, markersize); every mark is outlined in the page color
const EVENT_STYLES = [
    "ventilation_start" => ("Ventilation start", ANYPLOT_AMBER,      :diamond,   20),
    "ventilation_end"   => ("Ventilation end",   IMPRINT_PALETTE[2], :rect,      18),
    "ward_transfer"     => ("Transfer to ward",  IMPRINT_PALETTE[6], :hexagon,   22),
    "discharge"         => ("Discharge",         IMPRINT_PALETTE[8], :star5,     26),
    "death"             => ("Death",             IMPRINT_PALETTE[5], :xcross,    26),
    "ongoing"           => ("Still in hospital", INK,                :rtriangle, 24),
]
const MARK_OUTLINE = 2.5
const FONT_SCALE   = 1.5  # all text at one and a half times the base sizes

# Columns: set these to your table's column names
const PATIENT  = "patient_id"   # role: patient_id
const DURATION = "duration"     # role: duration
const EVT_TIME = "event_time"   # role: event_time
const EVT_TYPE = "event_type"   # role: event_type
const GROUP    = "group"        # role: group

# Data: 24 invented hospital stays with severe pneumonia; one row per event, one row for a patient without events
# (patient, age group, days in hospital, outcome, ventilation start, ventilation end, transfer to ward); marks are at least 2 days apart
stays = [
    ("PT-17", "50–69 years", 47, "ongoing",   3, 15, 24),
    ("PT-04", "70+ years",   42, "ongoing",   2, 20, 31),
    ("PT-09", "70+ years",   38, "ongoing",   1, 17, missing),
    ("PT-12", "50–69 years", 35, "discharge", 2, 11, 19),
    ("PT-02", "70+ years",   31, "death",     2, 14, missing),
    ("PT-20", "18–49 years", 29, "discharge", 3, 12, 20),
    ("PT-15", "50–69 years", 27, "ongoing",   4, 13, 21),
    ("PT-06", "70+ years",   23, "death",     3, 12, 17),
    ("PT-23", "50–69 years", 21, "discharge", 1,  7, 14),
    ("PT-11", "70+ years",   19, "ongoing",   2,  9, missing),
    ("PT-01", "18–49 years", 17, "discharge", 2,  6, 11),
    ("PT-19", "50–69 years", 15, "death",     1,  8, missing),
    ("PT-08", "70+ years",   14, "ongoing",   3, missing, missing),
    ("PT-24", "50–69 years", 12, "discharge", 2,  6,  9),
    ("PT-14", "18–49 years", 11, "ongoing",   4,  8, missing),
    ("PT-03", "70+ years",    9, "death",     2, missing, missing),
    ("PT-18", "50–69 years",  8, "ongoing",   1,  4,  6),
    ("PT-10", "18–49 years",  8, "discharge", 2,  5, missing),
    ("PT-22", "50–69 years",  7, "discharge", missing, missing, 3),
    ("PT-07", "18–49 years",  6, "discharge", missing, missing, 2),
    ("PT-13", "70+ years",    6, "discharge", 1,  3, missing),
    ("PT-16", "18–49 years",  5, "discharge", missing, missing, 2),
    ("PT-05", "18–49 years",  5, "discharge", 1,  3, missing),
    ("PT-21", "70+ years",    4, "death",     1, missing, missing),
]
rows_pid, rows_dur, rows_t, rows_ev, rows_grp = String[], Float64[], Union{Missing, Float64}[], Union{Missing, String}[], String[]
for (pid, grp, dur, outcome, vent_start, vent_end, ward) in stays
    events = [
        ("ventilation_start", vent_start), ("ventilation_end", vent_end),
        ("ward_transfer", ward), (outcome, dur),
    ]
    for (ev, t) in events
        ismissing(t) && continue
        push!(rows_pid, pid)
        push!(rows_dur, dur)
        push!(rows_t, t)
        push!(rows_ev, ev)
        push!(rows_grp, grp)
    end
end
df = DataFrame(PATIENT => rows_pid, DURATION => rows_dur, EVT_TIME => rows_t, EVT_TYPE => rows_ev, GROUP => rows_grp)

# Plot
patients = sort(unique(dropmissing(df, [PATIENT, DURATION, GROUP]), PATIENT), DURATION)   # ascending: longest bar at the top
labels = patients[!, PATIENT]
n_patients = length(labels)
ypos = Dict(p => i for (i, p) in enumerate(labels))
groups = sort(unique(patients[!, GROUP]))
group_colors = [get(ANYPLOT_SEQ_MARKS, (i - 1) / max(length(groups) - 1, 1)) for i in eachindex(groups)]   # even steps of the marks ramp
bar_color = Dict(g => c for (g, c) in zip(groups, group_colors))
max_dur = maximum(patients[!, DURATION])
tick_step = max_dur <= 60 ? 5 : max_dur <= 120 ? 10 : 20   # a labeled tick every 5 days, wider on longer axes
tick_max = ceil(Int, max_dur / tick_step) * tick_step

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14 * FONT_SCALE,
    backgroundcolor = PAGE_BG,
)

title_str = "Severe Pneumonia · swimmer-clinical-timeline · julia · makie · anyplot.ai"
title_sz  = round(Int, 20 * FONT_SCALE * min(1.0, 67 / length(title_str)))

ax = Axis(
    fig[1, 1];
    title             = title_str,
    titlesize         = title_sz,
    titlecolor        = INK,
    xlabel            = "Time in hospital (days)",
    xlabelsize        = 14 * FONT_SCALE,
    xlabelcolor       = INK,
    xticklabelsize    = 12 * FONT_SCALE,
    yticklabelsize    = 12 * FONT_SCALE,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    xgridvisible      = true,
    ygridvisible      = false,
    xgridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.12),
    xticks            = 0:tick_step:tick_max,
    yticks            = (1:n_patients, labels),
)

# One opaque bar per patient, colored by age group
bar_h = 0.62
poly!(ax, [Rect2f(0.0, i - bar_h / 2, d, bar_h) for (i, d) in enumerate(patients[!, DURATION])];
    color = [bar_color[g] for g in patients[!, GROUP]],
)

# Event marks, one scatter call per event type, outlined in the page color
present = Set(skipmissing(df[!, EVT_TYPE]))
legend_marks = MarkerElement[]
legend_labels = String[]
for (ev, (label, c, mk, sz)) in EVENT_STYLES
    ev in present || continue
    sub = dropmissing(df[df[!, EVT_TYPE] .=== ev, :], [PATIENT, EVT_TIME])
    sub = sub[[haskey(ypos, p) for p in sub[!, PATIENT]], :]
    scatter!(ax, Float64.(sub[!, EVT_TIME]), [Float64(ypos[p]) for p in sub[!, PATIENT]];
        color       = c,
        marker      = mk,
        markersize  = sz,
        strokewidth = MARK_OUTLINE,
        strokecolor = PAGE_BG,
    )
    push!(legend_marks, MarkerElement(color = c, marker = mk, markersize = sz, strokecolor = PAGE_BG, strokewidth = MARK_OUTLINE))
    push!(legend_labels, label)
end

xlims!(ax, -0.02 * max_dur, tick_max + 0.02 * max_dur)
ylims!(ax, 0.4, n_patients + 0.6)

# Legend: age groups, then events
age_elems = [PolyElement(color = c) for c in group_colors]
Legend(fig[1, 2],
    [age_elems, legend_marks],
    [groups, legend_labels],
    ["Age group", "Event"];
    framevisible    = true,
    framecolor      = INK_SOFT,
    backgroundcolor = ELEVATED_BG,
    labelcolor      = INK,
    titlecolor      = INK,
    labelsize       = 11 * FONT_SCALE,
    titlesize       = 12 * FONT_SCALE,
    patchsize       = (34, 22),
    rowgap          = 5,
    groupgap        = 14,
    tellheight      = false,
    valign          = :center,
)

colsize!(fig.layout, 1, Relative(0.74))

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
