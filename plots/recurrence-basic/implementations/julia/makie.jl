# anyplot.ai
# recurrence-basic: Recurrence Plot for Nonlinear Time Series
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

# Theme tokens
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette: all eight positions
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
const RECURRENCE_RATE = 0.10  # share of all pairs counted as recurrent
const EMBED_DIM = 3           # Takens time-delay embedding dimension
const EMBED_DELAY = 8         # delay between embedded coordinates, in time steps

# Columns: set these to your table's column names
const TIME = "Time Index"  # role: time
const VALUE = "x"          # role: value
const THRESHOLD = "Recurrence rate"  # role: threshold

# Data: replace this block with your own table, for example df = CSV.read("series.csv", DataFrame)
Random.seed!(42)
dt = 0.01
sigma, rho, beta = 10.0, 28.0, 8.0 / 3.0
n_steps = 3000
lx, ly, lz = zeros(n_steps), zeros(n_steps), zeros(n_steps)
lx[1], ly[1], lz[1] = 1.0, 0.0, 0.0
for i in 2:n_steps
    lx[i] = lx[i-1] + dt * sigma * (ly[i-1] - lx[i-1])
    ly[i] = ly[i-1] + dt * (lx[i-1] * (rho - lz[i-1]) - ly[i-1])
    lz[i] = lz[i-1] + dt * (lx[i-1] * ly[i-1] - beta * lz[i-1])
end
keep = 1501:2000  # 500 steps after the transient
df = DataFrame(
    TIME => 1:length(keep),
    VALUE => lx[keep],
    THRESHOLD => fill(RECURRENCE_RATE, length(keep)),
)

# Plot: reads only df and the constants above
series = coalesce.(df[!, VALUE], NaN)
n = length(series) - (EMBED_DIM - 1) * EMBED_DELAY
states = hcat([series[(1:n) .+ (k - 1) * EMBED_DELAY] for k in 1:EMBED_DIM]...)
times = df[!, TIME][1:n]

# Pairwise Euclidean distance in the delay-embedded state space
dist = zeros(Float32, n, n)
for i in 1:n
    for j in 1:n
        d2 = 0.0
        for k in axes(states, 2)
            d2 += (states[i, k] - states[j, k])^2
        end
        dist[i, j] = sqrt(d2)
    end
end

# Threshold at the chosen recurrence rate
n_valid = count(!isnan, dist)
epsilon = partialsort(vec(dist), max(1, round(Int, first(df[!, THRESHOLD]) * n_valid)))
recurrence = Float32.(dist .<= epsilon)
dist = nothing  # release the n × n distance matrix before rendering

# Colormap: non-recurrent → page background, recurrent → Imprint brand green
cmap = cgrad([PAGE_BG, IMPRINT_PALETTE[1]])

fig = Figure(
    size            = (1200, 1200),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = "recurrence-basic · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = TIME,
    ylabel             = TIME,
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
    ygridvisible       = false,
    aspect             = DataAspect(),
)

heatmap!(ax, times, times, recurrence; colormap = cmap, colorrange = (0.0f0, 1.0f0))

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
