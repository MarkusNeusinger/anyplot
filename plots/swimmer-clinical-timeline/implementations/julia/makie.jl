# anyplot.ai
# swimmer-clinical-timeline: Swimmer Plot for Clinical Trial Timelines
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

# Imprint palette, canonical order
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

# Constants
const REF_WEEK = 24.0  # Phase II landmark assessment
# event type => (color, marker, markersize); semantic colors: response blue/ochre, progression red, adverse event amber
const EVENT_STYLES = [
    "partial_response"    => (IMPRINT_PALETTE[3], :utriangle, 14),
    "complete_response"   => (IMPRINT_PALETTE[4], :star5,     16),
    "progressive_disease" => (IMPRINT_PALETTE[5], :dtriangle, 14),
    "adverse_event"       => (ANYPLOT_AMBER,      :xcross,    14),
]
const ONGOING = "ongoing"

# Columns: set these to your table's column names
const PATIENT  = "patient_id"   # role: patient_id
const DURATION = "duration"     # role: duration
const EVT_TIME = "event_time"   # role: event_time
const EVT_TYPE = "event_type"   # role: event_type
const GROUP    = "group"        # role: group

# Data: Phase II oncology trial, anti-PD-1 + chemo vs. chemo alone; one row per event, one row for a patient without events
Random.seed!(42)
n_pat = 25
arms = shuffle(vcat(fill("Arm A — Experimental", 13), fill("Arm B — Control", 12)))
exp_arm = "Arm A — Experimental"
dur_raw = [a == exp_arm ? 10.0 + rand() * 42.0 : 4.0 + rand() * 28.0 for a in arms]
cont_raw = [a == exp_arm ? rand() < 0.46 : rand() < 0.25 for a in arms]
order = sortperm(dur_raw)
rows_pid, rows_dur, rows_t, rows_ev, rows_grp = String[], Float64[], Union{Missing, Float64}[], Union{Missing, String}[], String[]
for k in order
    d, a = dur_raw[k], arms[k]
    evs = Tuple{String, Float64}[]
    if d > 6.0 && rand() < (a == exp_arm ? 0.65 : 0.40)
        push!(evs, ("partial_response", d * (0.15 + rand() * 0.35)))
    end
    if d > 22.0 && rand() < (a == exp_arm ? 0.38 : 0.10)
        push!(evs, ("complete_response", d * (0.42 + rand() * 0.28)))
    end
    if !cont_raw[k] && rand() < (a == exp_arm ? 0.22 : 0.58)
        push!(evs, ("progressive_disease", min(d * (0.68 + rand() * 0.28), d * 0.97)))
    end
    if rand() < 0.38
        push!(evs, ("adverse_event", d * (0.08 + rand() * 0.65)))
    end
    cont_raw[k] && push!(evs, ("ongoing", d))
    for (ev, t) in (isempty(evs) ? [(missing, missing)] : evs)
        push!(rows_pid, "PT-$(lpad(k, 3, '0'))")
        push!(rows_dur, d)
        push!(rows_t, t)
        push!(rows_ev, ev)
        push!(rows_grp, a)
    end
end
df = DataFrame(PATIENT => rows_pid, DURATION => rows_dur, EVT_TIME => rows_t, EVT_TYPE => rows_ev, GROUP => rows_grp)

# Plot
patients = sort(unique(dropmissing(df, [PATIENT, DURATION, GROUP]), PATIENT), DURATION)   # ascending: longest bar at the top
labels = patients[!, PATIENT]
n_patients = length(labels)
ypos = Dict(p => i for (i, p) in enumerate(labels))
groups = sort(unique(patients[!, GROUP]))
group_color(g) = IMPRINT_PALETTE[findfirst(==(g), groups)]
ongoing_ids = Set(df[df[!, EVT_TYPE] .=== ONGOING, PATIENT])
max_dur = maximum(patients[!, DURATION])

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

title_str = "swimmer-clinical-timeline · julia · makie · anyplot.ai"
title_sz  = round(Int, 20 * min(1.0, 67 / length(title_str)))

ax = Axis(
    fig[1, 1];
    title             = title_str,
    titlesize         = title_sz,
    titlecolor        = INK,
    xlabel            = "Time on Study (weeks)",
    xlabelsize        = 14,
    xlabelcolor       = INK,
    xticklabelsize    = 12,
    yticklabelsize    = 12,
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
    yticks            = (1:n_patients, labels),
)

# One bar per patient, colored by arm
bar_h = 0.52
for (i, row) in enumerate(eachrow(patients))
    c = group_color(row[GROUP])
    poly!(ax, Rect2f(0.0, i - bar_h / 2, row[DURATION], bar_h);
        color       = (c, 0.78),
        strokewidth = 0.5,
        strokecolor = c,
    )
end

# Rightward arrow on bars of patients still on treatment at data cutoff
arrow_len = max_dur * 0.055
for (i, row) in enumerate(eachrow(patients))
    row[PATIENT] in ongoing_ids || continue
    arrows2d!(ax, [row[DURATION]], [Float64(i)], [arrow_len], [0.0];
        color       = group_color(row[GROUP]),
        shaftwidth  = 2.5,
        tipwidth    = 12,
        tiplength   = 12,
    )
end

# Event markers, one scatter call per event type
present = Set(skipmissing(df[!, EVT_TYPE]))
legend_events = Pair{String, Any}[]
for (ev, (c, mk, sz)) in EVENT_STYLES
    ev in present || continue
    sub = dropmissing(df[df[!, EVT_TYPE] .=== ev, :], [PATIENT, EVT_TIME])
    sub = sub[[haskey(ypos, p) for p in sub[!, PATIENT]], :]
    scatter!(ax, Float64.(sub[!, EVT_TIME]), [Float64(ypos[p]) for p in sub[!, PATIENT]];
        color       = c,
        marker      = mk,
        markersize  = sz,
        strokewidth = 1.2,
        strokecolor = INK,
    )
    push!(legend_events, titlecase(replace(ev, "_" => " ")) =>
        MarkerElement(color = c, marker = mk, markersize = 12, strokecolor = INK, strokewidth = 1.2))
end

# Landmark assessment line
vlines!(ax, [REF_WEEK]; color = (INK_MUTED, 0.45), linestyle = :dash, linewidth = 1.5)
text!(ax, REF_WEEK + 0.4, n_patients + 0.55; text = "Wk $(round(Int, REF_WEEK))", fontsize = 12, color = INK_MUTED, align = (:left, :top))

xlims!(ax, -0.015 * max_dur, max_dur * 1.13)
ylims!(ax, 0.25, n_patients + 0.75)

# Legend: arms, events, ongoing mark
arm_elems = [PolyElement(polycolor = (group_color(g), 0.78), polystrokecolor = group_color(g), polystrokewidth = 0.5) for g in groups]
ongoing_elem = MarkerElement(color = INK_SOFT, marker = :rtriangle, markersize = 12)
Legend(fig[1, 2],
    vcat(arm_elems, [e.second for e in legend_events], [ongoing_elem]),
    vcat(groups, [e.first for e in legend_events], ["Ongoing at cutoff"]),
    "Treatment & Events";
    framevisible    = true,
    framecolor      = INK_SOFT,
    backgroundcolor = ELEVATED_BG,
    labelcolor      = INK,
    titlecolor      = INK,
    labelsize       = 11,
    titlesize       = 12,
    patchsize       = (22, 14),
    rowgap          = 4,
)

colsize!(fig.layout, 1, Relative(0.78))

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
