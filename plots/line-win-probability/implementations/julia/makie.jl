# anyplot.ai
# line-win-probability: Win Probability Chart
# Library: makie 0.22.10 | Julia 1.11.9
# Quality: pending | Created: 2026-06-21

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens (Imprint palette, theme-adaptive chrome)
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED   = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"

# Imprint palette, all eight positions in canonical order
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
const HOME_COLOR = IMPRINT_PALETTE[1]  # position 1: brand green, first-series rule
const AWAY_COLOR = IMPRINT_PALETTE[3]  # position 3: blue reads as the adversarial contrast to green

# Constants
const EVENT_COUNT  = 3   # scoring runs annotated on the line
const EVENT_WINDOW = 12  # rows a scoring run is measured over (about three minutes here)

# Columns: set these to your table's column names
const GAME_TIME = "Game Time (minutes)"  # role: game_time
const WIN_PROB  = "Win Probability"      # role: win_probability
const PERIOD    = "Quarter"              # role: extra
const HOME_TEAM = "Home team"            # role: extra
const AWAY_TEAM = "Away team"            # role: extra
const HOME_PTS  = "Home points"          # role: extra
const AWAY_PTS  = "Away points"          # role: extra

# Data: replace this block with your own table, for example df = CSV.read("game.csv", DataFrame)
# NBA playoff game: 200 play-by-play snapshots over 48 minutes; the win probability follows the running score margin
Random.seed!(17)
n          = 200
time       = collect(range(0.0, 48.0, length = n))
period     = ["Q$(clamp(floor(Int, t / 12) + 1, 1, 4))" for t in time]
home_share = Dict("Q1" => 0.58, "Q2" => 0.54, "Q3" => 0.36, "Q4" => 0.45)  # Wolves lead early, Eagles surge later
home_pts   = zeros(Int, n)
away_pts   = zeros(Int, n)
for i in 2:n
    scored = rand() < 0.46 ? rand([2, 2, 2, 3]) : 0
    home   = rand() < home_share[period[i]]
    home_pts[i] = home_pts[i-1] + (home ? scored : 0)
    away_pts[i] = away_pts[i-1] + (home ? 0 : scored)
end
remaining = (48.0 .- time) ./ 48.0
win_prob  = 1 ./ (1 .+ exp.(-(home_pts .- away_pts) ./ (12 .* sqrt.(remaining .+ 0.01))))
df = DataFrame(
    GAME_TIME => time,
    WIN_PROB  => win_prob,
    PERIOD    => period,
    HOME_TEAM => fill("Lakeside Wolves", n),
    AWAY_TEAM => fill("Harbor Eagles", n),
    HOME_PTS  => home_pts,
    AWAY_PTS  => away_pts,
)

# Plot: reads only df and the constants above
x       = Float64.(coalesce.(df[!, GAME_TIME], NaN))
y       = coalesce.(df[!, WIN_PROB], NaN)
home    = df[1, HOME_TEAM]
away    = df[1, AWAY_TEAM]
x_first = minimum(filter(!isnan, x))
x_last  = maximum(filter(!isnan, x))
span    = x_last - x_first

# Fill polygons split at the 50% line, with the exact crossing point inserted between two rows
fill_x = Float64[]
fill_y = Float64[]
for i in eachindex(x)
    if i > 1 && !isnan(y[i-1]) && !isnan(y[i]) && (y[i-1] - 0.5) * (y[i] - 0.5) < 0
        frac = (0.5 - y[i-1]) / (y[i] - y[i-1])
        push!(fill_x, x[i-1] + frac * (x[i] - x[i-1]))
        push!(fill_y, 0.5)
    end
    push!(fill_x, x[i])
    push!(fill_y, y[i])
end
home_upper = max.(fill_y, 0.5)  # home region: the line, floored at 50%
away_lower = min.(fill_y, 0.5)  # away region: the line, capped at 50%
baseline   = fill(0.5, length(fill_x))

# Quarter boundaries: the first row of every period after the first
period_names = collect(unique(skipmissing(df[!, PERIOD])))
period_start = [findfirst(isequal(p), df[!, PERIOD]) for p in period_names]

# Key scoring runs: the largest swings in win probability over EVENT_WINDOW rows, kept apart from each other
swing  = [i > EVENT_WINDOW && !isnan(y[i]) && !isnan(y[i-EVENT_WINDOW]) ? y[i] - y[i-EVENT_WINDOW] : 0.0 for i in eachindex(y)]
events = Int[]
for i in sortperm(abs.(swing); rev = true)
    length(events) == EVENT_COUNT && break
    abs(swing[i]) > 0 && all(abs(i - e) > EVENT_WINDOW for e in events) && push!(events, i)
end
sort!(events)

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = "line-win-probability · julia · makie · anyplot.ai",
    titlesize         = 20,
    titlecolor        = INK,
    titlefont         = :bold,
    xlabel            = GAME_TIME,
    ylabel            = WIN_PROB,
    xlabelsize        = 14,
    ylabelsize        = 14,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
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
    xgridvisible      = false,
    ygridvisible      = true,
    ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.12),
    xticks            = (filter(!isnan, [x[period_start]; x_last]), string.(round.(Int, filter(!isnan, [x[period_start]; x_last])))),
    yticks            = (0.0:0.25:1.0, ["0%", "25%", "50%", "75%", "100%"]),
)

xlims!(ax, x_first, x_last)
ylims!(ax, 0.0, 1.0)

# Home region above 50% (brand green), away region below 50% (blue)
band!(ax, fill_x, baseline, home_upper; color = (HOME_COLOR, 0.22))
band!(ax, fill_x, away_lower, baseline; color = (AWAY_COLOR, 0.22))

# 50% reference line
hlines!(ax, [0.5]; color = INK_SOFT, linewidth = 2.4)

# Win probability line
lines!(ax, x, y; color = INK, linewidth = 2.0)

# Quarter dividers and labels
for (start, name) in zip(period_start, period_names)
    start > 1 && vlines!(ax, [x[start]]; color = (INK_SOFT, 0.45), linewidth = 1.0, linestyle = :dash)
    text!(ax, x[start] + 0.01 * span, 0.975;
        text     = name,
        fontsize = 12,
        color    = INK_MUTED,
        align    = (:left, :top))
end

# Key scoring runs: a dot on the line and a label that names the run
for e in events
    rows  = (e-EVENT_WINDOW+1):e
    team  = swing[e] > 0 ? home : away
    gain  = swing[e] > 0 ? df[e, HOME_PTS] - df[e-EVENT_WINDOW, HOME_PTS] : df[e, AWAY_PTS] - df[e-EVENT_WINDOW, AWAY_PTS]
    loss  = swing[e] > 0 ? df[e, AWAY_PTS] - df[e-EVENT_WINDOW, AWAY_PTS] : df[e, HOME_PTS] - df[e-EVENT_WINDOW, HOME_PTS]
    above = y[e] > 0.5
    scatter!(ax, [x[e]], [y[e]];
        color       = INK,
        markersize  = 10,
        strokecolor = PAGE_BG,
        strokewidth = 1.5)
    text!(ax, x[e], clamp(above ? y[e] + 0.04 : y[e] - 0.04, 0.05, 0.90);
        text     = "$(last(split(team))) $(gain)–$(loss) run",
        fontsize = 12,
        color    = INK_MUTED,
        align    = (:center, above ? :bottom : :top))
end

# Team labels in their respective probability regions
text!(ax, x_first + 0.01 * span, 0.88;
    text     = "$home (home)",
    fontsize = 13,
    color    = HOME_COLOR,
    align    = (:left, :center))

text!(ax, x_first + 0.01 * span, 0.12;
    text     = "$away (away)",
    fontsize = 13,
    color    = AWAY_COLOR,
    align    = (:left, :center))

# Final score, leading team first
final_home = df[end, HOME_PTS]
final_away = df[end, AWAY_PTS]
leader     = final_home >= final_away ? (home, final_home, away, final_away) : (away, final_away, home, final_home)
text!(ax, x_last - 0.01 * span, 0.975;
    text     = "Final: $(last(split(leader[1]))) $(leader[2])  ·  $(last(split(leader[3]))) $(leader[4])",
    fontsize = 12,
    color    = INK_MUTED,
    align    = (:right, :top))

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
