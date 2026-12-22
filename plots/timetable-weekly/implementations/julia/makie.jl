# anyplot.ai
# timetable-weekly: Weekly Timetable with Event Blocks
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: 88/100 | Created: 2026-12-22

using CairoMakie
using Colors
using DataFrames
using Dates
using Printf

# Theme tokens
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette: all eight positions, one per category in order
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
const WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
const MIN_TIMED_BLOCK = 1.0  # hours: shorter blocks carry their title alone
const LIGHT_TEXT = colorant"#FAF8F1"
const DARK_TEXT = colorant"#1A1A17"

to_hours(t::Union{Dates.Time, Dates.DateTime}) = hour(t) + minute(t) / 60
to_hours(t::AbstractString) = (p = split(strip(t), ":"); parse(Int, p[1]) + parse(Int, p[2]) / 60)
span_hours(a::Dates.DateTime, b::Dates.DateTime) = Dates.value(b - a) / 3_600_000
span_hours(a, b) = to_hours(b) - to_hours(a)
clock(h) = @sprintf("%02d:%02d", floor(Int, h + 1e-9), round(Int, (h - floor(h + 1e-9)) * 60))
srgb_linear(v) = v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055)^2.4
luminance(c) = 0.2126srgb_linear(red(c)) + 0.7152srgb_linear(green(c)) + 0.0722srgb_linear(blue(c))

# Columns: set these to your table's column names
const DAY = "Day"            # role: day
const START = "Start"        # role: start
const FINISH = "End"         # role: end
const EVENT = "Event"        # role: title
const PROGRAM = "Programme"  # role: category

# Data: replace this block with your own table, for example df = CSV.read("program.csv", DataFrame)
events = [
    ("Monday", "09:00", "10:30", "Script lab", "Workshop"),
    ("Monday", "11:00", "13:00", "Competition A", "Screening"),
    ("Monday", "14:00", "15:30", "Shorts block 1", "Screening"),
    ("Monday", "14:30", "15:30", "Meet the jury", "Talk"),
    ("Monday", "19:00", "21:30", "Opening gala", "Screening"),
    ("Monday", "21:30", "23:30", "Opening party", "Night event"),
    ("Tuesday", "10:00", "12:00", "Doc focus", "Screening"),
    ("Tuesday", "10:00", "11:30", "Editing class", "Workshop"),
    ("Tuesday", "13:00", "14:00", "Director Q&A", "Talk"),
    ("Tuesday", "15:00", "17:00", "Competition B", "Screening"),
    ("Tuesday", "21:00", "23:00", "Late horror", "Screening"),
    ("Wednesday", "09:30", "12:30", "Sound lab", "Workshop"),
    ("Wednesday", "11:00", "12:00", "Producers", "Talk"),
    ("Wednesday", "14:00", "16:00", "Competition C", "Screening"),
    ("Wednesday", "16:00", "17:00", "Critics table", "Talk"),
    ("Wednesday", "20:00", "23:00", "Rooftop cinema", "Night event"),
    ("Thursday", "10:00", "11:00", "Pitch breakfast", "Talk"),
    ("Thursday", "11:30", "13:30", "Animation", "Screening"),
    ("Thursday", "12:00", "14:00", "Storyboard", "Workshop"),
    ("Thursday", "12:30", "13:30", "Actors", "Talk"),
    ("Thursday", "18:30", "20:30", "Competition D", "Screening"),
    ("Thursday", "22:00", "23:30", "DJ night", "Night event"),
    ("Friday", "10:00", "12:00", "Shorts block 2", "Screening"),
    ("Friday", "13:00", "16:00", "Camera lab", "Workshop"),
    ("Friday", "14:00", "15:00", "Funding", "Talk"),
    ("Friday", "19:00", "21:00", "Competition E", "Screening"),
    ("Friday", "21:00", "23:30", "Festival club", "Night event"),
    ("Saturday", "10:00", "12:30", "Family matinee", "Screening"),
    ("Saturday", "13:00", "14:30", "Kids animation lab", "Workshop"),
    ("Saturday", "15:00", "16:00", "Awards press", "Talk"),
    ("Saturday", "19:30", "22:00", "Awards ceremony", "Night event"),
    ("Sunday", "11:00", "13:00", "Audience award", "Screening"),
    ("Sunday", "14:00", "15:00", "Closing talk", "Talk"),
]
festival_monday = Date(2026, 7, 6)
event_date = [festival_monday + Day(findfirst(==(e[1]), WEEKDAYS) - 1) for e in events]
df = DataFrame(
    DAY => getindex.(events, 1),
    START => DateTime.(event_date, Time.(getindex.(events, 2))),
    FINISH => DateTime.(event_date, Time.(getindex.(events, 3))),
    EVENT => getindex.(events, 4),
    PROGRAM => getindex.(events, 5),
)

# Plot: reads only df and the constants above
rows = dropmissing(df, [DAY, START, FINISH])
day_col = string.(rows[!, DAY])
t0 = to_hours.(rows[!, START])
t1 = t0 .+ span_hours.(rows[!, START], rows[!, FINISH])
titles = string.(coalesce.(rows[!, EVENT], ""))
cats = string.(coalesce.(rows[!, PROGRAM], "—"))

day_rank(d) = something(findfirst(==(lowercase(d)), lowercase.(WEEKDAYS)), length(WEEKDAYS) + 1)
days = sort(unique(day_col); by = day_rank)  # stable: unknown names keep their data order
categories = unique(cats)
col = [findfirst(==(d), days) for d in day_col]
group = [findfirst(==(c), categories) for c in cats]
n = length(t0)

# Side-by-side lanes: events that overlap in time share a cluster; touching events don't overlap
lane = zeros(Int, n)
nlanes = ones(Int, n)
for d in eachindex(days)
    idx = sort(findall(==(d), col); by = i -> (t0[i], t1[i]))
    cluster = Int[]
    lane_ends = Float64[]
    cluster_end = -Inf
    for i in idx
        if t0[i] >= cluster_end
            nlanes[cluster] .= length(lane_ends)
            empty!(cluster)
            empty!(lane_ends)
        end
        k = findfirst(<=(t0[i]), lane_ends)
        if k === nothing
            push!(lane_ends, t1[i])
            k = length(lane_ends)
        else
            lane_ends[k] = t1[i]
        end
        lane[i] = k
        push!(cluster, i)
        cluster_end = max(cluster_end, t1[i])
    end
    nlanes[cluster] .= length(lane_ends)
end

pad = 0.04
inner = 1 - 2pad
x0 = [col[i] - 0.5 + pad + (lane[i] - 1) * inner / nlanes[i] for i in 1:n]
widths = [inner / nlanes[i] for i in 1:n]
fills = IMPRINT_PALETTE[mod1.(group, length(IMPRINT_PALETTE))]
text_colors = [luminance(c) > 0.3 ? DARK_TEXT : LIGHT_TEXT for c in fills]

first_hour = floor(Int, minimum(t0))
last_hour = ceil(Int, maximum(t1))

fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)
ax = Axis(
    fig[1, 1];
    title = "Film Festival Week · timetable-weekly · julia · makie · anyplot.ai",
    titlesize = 20,
    titlecolor = INK,
    titlegap = 14,
    ylabel = "Time of day",
    ylabelsize = 14,
    ylabelcolor = INK,
    xaxisposition = :top,
    xticks = (1:length(days), days),
    xticklabelsize = 15,
    xticklabelfont = :bold,
    xticklabelcolor = INK,
    xticksvisible = false,
    yticks = (first_hour:last_hour, [@sprintf("%02d:00", h) for h in first_hour:last_hour]),
    yticklabelsize = 12,
    yticklabelcolor = INK_SOFT,
    ytickcolor = INK_SOFT,
    yreversed = true,
    backgroundcolor = PAGE_BG,
    xgridvisible = false,
    ygridcolor = RGBAf(INK.r, INK.g, INK.b, 0.12),
    ygridwidth = 1,
    topspinecolor = INK_SOFT,
    leftspinecolor = INK_SOFT,
    bottomspinevisible = false,
    rightspinevisible = false,
)
xlims!(ax, 0.5, length(days) + 0.5)
ylims!(ax, last_hour, first_hour)

# Day separators
vlines!(ax, 1.5:1:(length(days) - 0.5); color = RGBAf(INK.r, INK.g, INK.b, 0.18), linewidth = 1)

rects = [Rect2f(x0[i], t0[i] + 0.03, widths[i], t1[i] - t0[i] - 0.06) for i in 1:n]
poly!(ax, rects; color = fills, strokecolor = PAGE_BG, strokewidth = 1)

# Block labels: wrap to the block's on-screen width
col_px = lift(vp -> vp.widths[1] / length(days), ax.scene.viewport)
for i in 1:n
    timed = t1[i] - t0[i] >= MIN_TIMED_BLOCK * (nlanes[i] > 2 ? 1.5 : 1)  # narrow lanes wrap the time onto two lines
    label = timed ? rich(rich(titles[i]; font = :bold), "\n", clock(t0[i]), nlanes[i] > 2 ? " –\n" : " – ", clock(t1[i])) :
        rich(titles[i]; font = :bold)
    text!(
        ax, x0[i] + 0.025, t0[i] + 0.08;
        text = label,
        align = (:left, :top),
        fontsize = nlanes[i] > 1 ? 11 : 12,
        color = text_colors[i],
        lineheight = 1.05,
        word_wrap_width = lift(w -> w * (widths[i] - 0.05), col_px),
    )
end

Legend(
    fig[2, 1],
    [PolyElement(color = IMPRINT_PALETTE[mod1(g, length(IMPRINT_PALETTE))],strokecolor = PAGE_BG) for g in eachindex(categories)],
    categories,
    PROGRAM;
    orientation = :horizontal,
    titleposition = :left,
    framevisible = false,
    backgroundcolor = PAGE_BG,
    labelcolor = INK,
    titlecolor = INK,
    labelsize = 14,
    titlesize = 14,
    patchsize = (22, 14),
    colgap = 22,
    tellheight = true,
    tellwidth = false,
)
rowgap!(fig.layout, 1, 10)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
