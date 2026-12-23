# anyplot.ai
# line-marey-timetable: Marey Train Schedule (Time-Distance Diagram)
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: 84/100 | Created: 2026-12-23

using CairoMakie
using Colors
using DataFrames
using Dates
using Printf
using Random

# Theme tokens
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
hours_of_day(t) = hour(t) + minute(t) / 60 + second(t) / 3600

# Columns: set these to your table's column names
const TRIP = "Trip"                        # role: trip_id
const STATION = "Station"                  # role: station
const DISTANCE = "Distance (km)"           # role: distance_km
const TIME = "Time of day"                 # role: time
const DIRECTION = "Direction"              # role: direction

# Data: replace this block with your own table, for example df = CSV.read("timetable.csv", DataFrame)
# Morning service on an invented line from the wholesale port to an outlet village,
# stopping trains every 20 minutes and hourly expresses in both directions.
Random.seed!(42)
stations = ["Port Wholesale Market", "Freight Yard Road", "Warehouse Quarter", "Arcade Street",
            "Central Bazaar", "Fairground Halls", "Merchants Cross", "Mill Outlet",
            "Retail Park North", "Commerce Junction", "Outlet Village"]
km = [0.0, 4.2, 7.9, 12.8, 16.0, 21.5, 27.9, 31.4, 38.6, 43.0, 51.7]
major = Set(["Central Bazaar", "Merchants Cross", "Commerce Junction"])
service_day = DateTime(2026, 3, 2)
headway = 2.0                                  # minutes between trains on one track
trips = []                                     # (id, direction, station indices, arrivals, departures) in minutes
# Minute at which a planned train passes position x, running at constant speed between its stops
function pass_time(pos, arr, dep, x)
    j = findfirst(==(x), pos)
    j === nothing || return j == length(pos) ? arr[j] : dep[j]
    for q in 1:length(pos) - 1
        if min(pos[q], pos[q + 1]) <= x <= max(pos[q], pos[q + 1])
            return x == pos[q] ? dep[q] : dep[q] + abs(x - pos[q]) / abs(pos[q + 1] - pos[q]) * (arr[q + 1] - dep[q])
        end
    end
    return NaN
end
for (dir, order) in (("Outbound", collect(1:11)), ("Inbound", collect(11:-1:1)))
    plans = Any[]
    # Expresses first: they keep their path, stopping trains wait for them at stations
    for (k, start) in enumerate([6 * 60 + 5, 7 * 60 + 5, 8 * 60 + 5, 9 * 60 + 5] .+ (dir == "Inbound" ? 12 : 0))
        stops = [i for i in order if i in (order[1], order[end]) || stations[i] in major]
        arr, dep = Float64[], Float64[]
        t = Float64(start)
        for (j, i) in enumerate(stops)
            j > 1 && (t += abs(km[i] - km[stops[j - 1]]) / 105 * 60)
            push!(arr, t)
            t += (j == 1 || j == length(stops)) ? 0.0 : 1.0
            push!(dep, t)
        end
        push!(plans, (dir == "Outbound" ? "X$(100 + 2k - 1)" : "X$(100 + 2k)", dir, stops, arr, dep))
    end
    # Stopping trains: hold at a station whenever a faster train would catch them on the next section
    for (k, start) in enumerate((5 * 60 + 40):20:(9 * 60 + 40))
        arr, dep = Float64[], Float64[]
        t = start + (dir == "Inbound" ? 8.0 : 0.0) + rand(-1:1)
        for (j, i) in enumerate(order)
            j > 1 && (t += abs(km[i] - km[order[j - 1]]) / 62 * 60 + 0.6)
            push!(arr, t)
            if j < length(order)
                t += j == 1 ? 0.0 : (stations[i] in major ? 2.0 : 1.0)
                nxt = order[j + 1]
                run = abs(km[nxt] - km[i]) / 62 * 60 + 0.6
                moved = true
                while moved
                    moved = false
                    for (_, _, s, a, d) in plans
                        ti, tn = pass_time(km[s], a, d, km[i]), pass_time(km[s], a, d, km[nxt])
                        if ti > t - headway + 1e-6 && tn < t + run + headway
                            t = ti + headway
                            moved = true
                        end
                    end
                end
            end
            push!(dep, t)
        end
        push!(plans, (dir == "Outbound" ? "S$(200 + 2k - 1)" : "S$(200 + 2k)", dir, order, arr, dep))
    end
    append!(trips, plans)
end
rows = NamedTuple[]
for (id, dir, stops, arr, dep) in trips, (j, i) in enumerate(stops)
    times = arr[j] == dep[j] ? [arr[j]] : [arr[j], dep[j]]
    for m in times
        push!(rows, (id = id, station = stations[i], km = km[i], time = service_day + Second(round(Int, m * 60)), dir = dir))
    end
end
df = DataFrame(
    TRIP => [r.id for r in rows],
    STATION => [r.station for r in rows],
    DISTANCE => [r.km for r in rows],
    TIME => [r.time for r in rows],
    DIRECTION => [r.dir for r in rows],
)

# Plot: reads only df and the constants above
drawn = dropmissing(df, [TRIP, TIME, DISTANCE])
directions = unique(skipmissing(df[!, DIRECTION]))
station_rows = unique(dropmissing(df, [STATION, DISTANCE])[!, [STATION, DISTANCE]], STATION)
hours = hours_of_day.(drawn[!, TIME])
first_hour, last_hour = floor(Int, minimum(hours)), ceil(Int, maximum(hours))

fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)
ax = Axis(
    fig[1, 1];
    title              = "Morning Service, Market Line · line-marey-timetable · julia · makie · anyplot.ai",
    titlesize          = 16,
    titlecolor         = INK,
    titlealign         = :left,
    xlabel             = TIME,
    ylabel             = DISTANCE,
    xlabelsize         = 14,
    ylabelsize         = 14,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticks             = (first_hour:last_hour, [@sprintf("%02d:00", h) for h in first_hour:last_hour]),
    yticks             = (station_rows[!, DISTANCE], [@sprintf("%s  %.1f", s, d) for (s, d) in zip(station_rows[!, STATION], station_rows[!, DISTANCE])]),
    xticklabelsize     = 12,
    yticklabelsize     = 12,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    yreversed          = true,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.12),
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.12),
)
xlims!(ax, first_hour, last_hour)

for trip in groupby(drawn, TRIP; sort = false)
    leg = sort(trip, TIME)
    dir_index = findfirst(==(coalesce(leg[1, DIRECTION], "")), directions)
    colour = dir_index === nothing ? INK_SOFT : IMPRINT_PALETTE[mod1(dir_index, length(IMPRINT_PALETTE))]
    lines!(ax, hours_of_day.(leg[!, TIME]), Float64.(leg[!, DISTANCE]); color = colour, linewidth = 1.8)
end

Legend(
    fig[1, 2],
    [LineElement(color = IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))], linewidth = 4) for i in eachindex(directions)],
    collect(directions),
    DIRECTION;
    titlesize = 14, labelsize = 13, titlecolor = INK, labelcolor = INK,
    backgroundcolor = PAGE_BG, framevisible = false, valign = :top,
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
