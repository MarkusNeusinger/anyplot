# anyplot.ai
# box-significance-brackets: Box Plot with Significance Brackets for Pairwise Comparisons
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: 88/100 | Created: 2026-12-23

using CairoMakie
using Colors
using DataFrames
using Printf
using Random
using Statistics

# Theme tokens
const THEME     = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG   = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK       = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT  = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"

# Imprint palette: all eight positions, one per group in order
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
# Two-sided p-value of Student's t: tail area of the t density, integrated in θ with x = √ν·tan θ
t_two_sided_p(t, nu; n = 4000) = begin
    θ0 = atan(abs(t) / sqrt(nu))
    tail = sum(cos(θ0 + (i - 0.5) * (π / 2 - θ0) / n)^(nu - 1) for i in 1:n) * (π / 2 - θ0) / n
    whole = sum(cos((i - 0.5) * (π / 2) / n)^(nu - 1) for i in 1:n) * (π / 2) / n
    tail / whole
end

# Columns: set these to your table's column names
const PROGRAM = "Training program"                  # role: group
const JUMP = "Countermovement jump height (cm)"     # role: value

# Data: replace this block with your own table, for example df = CSV.read("jumps.csv", DataFrame)
Random.seed!(42)
programs = ["Control", "Plyometric", "Strength", "Combined"]
mean_jump = [36.5, 39.2, 37.4, 41.8]
n_athletes = 18
heights = [round.(m .+ 3.4 .* randn(n_athletes); digits = 1) for m in mean_jump]
heights[1][3] = 47.6   # one unusually explosive athlete in the control squad
heights[3][7] = 28.4   # one athlete returning from injury in the strength squad
df = DataFrame(
    PROGRAM => repeat(programs; inner = n_athletes),
    JUMP => reduce(vcat, heights),
)

# Plot: reads only df and the constants above
rows = dropmissing(df, [PROGRAM, JUMP])
groups = unique(rows[!, PROGRAM])
k = length(groups)
gidx = [findfirst(==(g), groups) for g in rows[!, PROGRAM]]
samples = [rows[gidx .== i, JUMP] for i in 1:k]

# Pooled-SD t tests over every pair, Benjamini–Hochberg adjusted over all of them
n_total = sum(length, samples)
dof = n_total - k
pooled_sd = sqrt(sum((length(s) - 1) * var(s) for s in samples) / dof)
comparisons = [(a, b) for a in 1:k for b in (a + 1):k]
raw_p = [t_two_sided_p((mean(samples[a]) - mean(samples[b])) /
                       (pooled_sd * sqrt(1 / length(samples[a]) + 1 / length(samples[b]))), dof)
         for (a, b) in comparisons]
m = length(raw_p)
order = sortperm(raw_p)
adj_p = similar(raw_p)
running = 1.0
for r in m:-1:1
    global running = min(running, raw_p[order[r]] * m / r)
    adj_p[order[r]] = running
end
p_label(p) = p < 0.001 ? "P < 0.001" : @sprintf("P = %.3f", p)

# Bracket layout: shortest spans first, each on the lowest level clear of the marks and brackets below it
data_lo, data_hi = extrema(rows[!, JUMP])
span = data_hi - data_lo
gap = 0.05 * span
level_step = 0.1 * span
tick = 0.03 * span
bracket_order = sortperm([b - a for (a, b) in comparisons])
bracket_y = zeros(m)
for (j, idx) in enumerate(bracket_order)
    a, b = comparisons[idx]
    level = maximum(maximum(samples[i]) for i in a:b) + gap
    for prev in bracket_order[1:(j - 1)]
        pa, pb = comparisons[prev]
        if pa <= b && pb >= a
            level = max(level, bracket_y[prev] + level_step)
        end
    end
    bracket_y[idx] = level
end

fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)

ax = Axis(
    fig[1, 1];
    title              = "box-significance-brackets · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    titlegap           = 14,
    xlabel             = PROGRAM,
    ylabel             = JUMP,
    xlabelsize         = 15,
    ylabelsize         = 15,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticks             = (1:k, groups),
    xticklabelsize     = 14,
    yticklabelsize     = 13,
    xticklabelcolor    = INK,
    yticklabelcolor    = INK_SOFT,
    xticksvisible      = false,
    ytickcolor         = INK_SOFT,
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridvisible       = false,
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.12),
    yminorgridvisible  = false,
)

box_colors = IMPRINT_PALETTE[mod1.(gidx, length(IMPRINT_PALETTE))]
boxplot!(
    ax, gidx, rows[!, JUMP];
    color        = box_colors,
    width        = 0.55,
    strokecolor  = INK_SOFT,
    strokewidth  = 1.5,
    mediancolor  = INK,
    medianlinewidth = 3.5,
    whiskercolor = INK_SOFT,
    whiskerlinewidth = 2,
    whiskerwidth = 0.35,
    show_outliers = true,
    outliercolor = INK,
    markersize   = 13,
)

for (idx, (a, b)) in enumerate(comparisons)
    y = bracket_y[idx]
    linesegments!(
        ax,
        [Point2f(a, y), Point2f(b, y), Point2f(a, y), Point2f(a, y - tick), Point2f(b, y), Point2f(b, y - tick)];
        color = INK, linewidth = 2,
    )
    significant = adj_p[idx] <= 0.05
    text!(
        ax, (a + b) / 2, y;
        text = p_label(adj_p[idx]),
        align = (:center, :bottom),
        offset = (0, 4),
        fontsize = 14,
        font = significant ? :bold : :regular,
        color = significant ? INK : INK_SOFT,
    )
end

ylims!(ax, data_lo - 0.08 * span, maximum(bracket_y; init = data_hi) + 0.11 * span)
xlims!(ax, 0.45, k + 0.55)

Label(
    fig[2, 1],
    "Two-sided t tests with the standard deviation pooled over all $(k) groups (df = $(dof)); " *
    "P-values Benjamini–Hochberg adjusted over all $(m) pairwise comparisons. Bold: adjusted P ≤ 0.05.";
    fontsize = 13, color = INK_MUTED, halign = :left, tellwidth = false,
)
rowgap!(fig.layout, 1, 10)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
