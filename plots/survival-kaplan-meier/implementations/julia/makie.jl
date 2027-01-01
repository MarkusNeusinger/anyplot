# anyplot.ai
# survival-kaplan-meier: Kaplan-Meier Survival Plot
# Library: makie 0.24.16 | Julia 1.13.6
# Quality: pending | Updated: 2027-01-01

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

# Imprint palette
const IMPRINT_PALETTE = [
    colorant"#009E73",
    colorant"#C475FD",
    colorant"#4467A3",
    colorant"#BD8233",
    colorant"#AE3030",
    colorant"#2ABCCD",
    colorant"#954477",
    colorant"#99B314",
]

# Constants
const MEDIAN_LEVEL = 0.5  # survival level that defines the median survival time
const MAX_TIME_LABELS = 7  # at most this many labeled times on the time axes and in the at-risk table
const STEP_MULTIPLES = [1, 2, 3, 5, 6, 10]  # round tick steps: these times a power of ten
const COMPARED     = 2    # the log-rank test compares exactly this many groups

# Kaplan-Meier estimator with Greenwood's formula for the standard error
function kaplan_meier(time, event)
    event_times = sort(unique(time[event .== 1]))
    survival = Float64[]
    stderr   = Float64[]

    s = 1.0
    greenwood_sum = 0.0
    for et in event_times
        n_risk = count(>=(et), time)
        d      = count(==(et), time[event .== 1])
        s *= (1 - d / n_risk)
        push!(survival, s)
        if n_risk > d
            greenwood_sum += d / (n_risk * (n_risk - d))
        end
        push!(stderr, s * sqrt(greenwood_sum))
    end

    censor_times = time[event .== 0]
    return event_times, survival, stderr, censor_times
end

# Step-function coordinates for the curve and its 95% confidence band
function km_step(event_times, survival, stderr, t_start, t_end)
    xs, ys, lo, hi = Float64[t_start], Float64[1.0], Float64[1.0], Float64[1.0]
    for i in eachindex(event_times)
        push!(xs, event_times[i]); push!(ys, ys[end]); push!(lo, lo[end]); push!(hi, hi[end])
        push!(xs, event_times[i]); push!(ys, survival[i])
        push!(lo, clamp(survival[i] - 1.96 * stderr[i], 0.0, 1.0))
        push!(hi, clamp(survival[i] + 1.96 * stderr[i], 0.0, 1.0))
    end
    push!(xs, t_end); push!(ys, ys[end]); push!(lo, lo[end]); push!(hi, hi[end])
    return xs, ys, lo, hi
end

survival_at(event_times, survival, t) = isempty(event_times) || t < event_times[1] ? 1.0 :
    survival[findlast(<=(t), event_times)]

# Standard normal CDF (Abramowitz & Stegun 26.2.17) — avoids a SpecialFunctions dependency
function normal_cdf(x)
    z = abs(x)
    t = 1 / (1 + 0.2316419 * z)
    poly = t * (0.319381530 + t * (-0.356563782 + t * (1.781477937 +
           t * (-1.821255978 + t * 1.330274429))))
    phi = 1 - poly * exp(-z^2 / 2) / sqrt(2π)
    return x >= 0 ? phi : 1 - phi
end

# Columns: set these to your table's column names
const TIME  = "Time Since Signup (months)"  # role: time
const EVENT = "Churned (1 = yes, 0 = censored)"  # role: event
const GROUP = "Plan"                        # role: group

# Data: replace this block with your own table, for example df = CSV.read("retention.csv", DataFrame)
Random.seed!(42)
n_free    = 220
n_premium = 220
study_end = 36.0

churn_free     = 14.0 .* (-log.(rand(n_free))) .^ (1 / 1.3)
churn_premium  = 26.0 .* (-log.(rand(n_premium))) .^ (1 / 1.3)
censor_free    = min.(study_end, 40.0 .* (-log.(rand(n_free))))
censor_premium = min.(study_end, 40.0 .* (-log.(rand(n_premium))))

df = DataFrame(
    GROUP => vcat(fill("Free Tier", n_free), fill("Premium Tier", n_premium)),
    TIME  => vcat(min.(churn_free, censor_free), min.(churn_premium, censor_premium)),
    EVENT => vcat(Int.(churn_free .<= censor_free), Int.(churn_premium .<= censor_premium)),
)

# Plot: reads only df and the constants above
rows   = dropmissing(df, [GROUP, TIME, EVENT])
groups = unique(rows[!, GROUP])
t_end  = maximum(rows[!, TIME])

times  = [Float64.(rows[rows[!, GROUP] .== g, TIME]) for g in groups]
events = [Int.(rows[rows[!, GROUP] .== g, EVENT] .> 0) for g in groups]
fits   = [kaplan_meier(times[i], events[i]) for i in eachindex(groups)]
steps  = [km_step(f[1], f[2], f[3], 0.0, t_end) for f in fits]
cens_y = [[survival_at(f[1], f[2], t) for t in f[4]] for f in fits]

medians = map(fits) do f
    idx = findfirst(<=(MEDIAN_LEVEL), f[2])
    idx === nothing ? nothing : f[1][idx]
end

# Log-rank test (Mantel-Haenszel chi-square, 1 df), drawn only when two groups are compared
logrank_p = nothing
if length(groups) == COMPARED
    combined_event_times = sort(unique(vcat(fits[1][1], fits[2][1])))
    observed, expected, variance_sum = 0.0, 0.0, 0.0
    for t in combined_event_times
        n1 = count(>=(t), times[1])
        n2 = count(>=(t), times[2])
        d1 = count(==(t), times[1][events[1] .== 1])
        d2 = count(==(t), times[2][events[2] .== 1])
        n, d = n1 + n2, d1 + d2
        if n > 1 && d > 0
            global observed += d1
            global expected += d * n1 / n
            global variance_sum += d * (n1 / n) * (n2 / n) * ((n - d) / (n - 1))
        end
    end
    chi2 = (observed - expected)^2 / variance_sum
    global logrank_p = 2 * (1 - normal_cdf(sqrt(chi2)))
end

# Number-at-risk table gridpoints
raw_step   = t_end / (MAX_TIME_LABELS - 1)
time_step  = first(m * 10.0^floor(log10(raw_step)) for m in STEP_MULTIPLES
                   if m * 10.0^floor(log10(raw_step)) >= raw_step * (1 - 1e-9))
risk_times = collect(0.0:time_step:t_end)
time_pad   = 0.035 * t_end  # room so the counts at both ends stay whole and centred under their ticks
risk_n    = [[count(>=(t), times[i]) for t in risk_times] for i in eachindex(groups)]

# Title (scaled fontsize — descriptive prefix pushes past the 67-char baseline)
title_str  = "Subscription Retention · survival-kaplan-meier · julia · makie · anyplot.ai"
title_size = max(14, round(Int, 20 * min(1.0, 67.0 / length(title_str))))

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = title_str,
    titlesize         = title_size,
    titlecolor        = INK,
    ylabel            = "Survival Probability",
    xlabelsize        = 14,
    ylabelsize        = 14,
    xticklabelsize    = 12,
    yticklabelsize    = 12,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    xgridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.12),
    ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.12),
    xminorgridvisible = false,
    yminorgridvisible = false,
    limits            = (-time_pad, t_end + time_pad, 0.0, 1.05),
    yticks            = 0.0:0.2:1.0,
    xticks =(risk_times, [isinteger(t) ? string(Int(t)) : string(round(t; sigdigits = 3)) for t in risk_times]),
)

# 95% confidence bands (Greenwood's formula) — drawn first, behind the curves
for i in eachindex(groups)
    c = IMPRINT_PALETTE[i]
    band!(ax, steps[i][1], steps[i][3], steps[i][4]; color = RGBAf(c.r, c.g, c.b, 0.15))
end

# Kaplan-Meier step curves, censoring ticks and median reference lines
for i in eachindex(groups)
    c = IMPRINT_PALETTE[i]
    lines!(ax, steps[i][1], steps[i][2]; color = c, linewidth = 3.0, label = groups[i])
    scatter!(ax, fits[i][4], cens_y[i];
        marker = :vline, markersize = 14, color = c, strokewidth = 0)
end

hlines!(ax, [MEDIAN_LEVEL]; color = INK_SOFT, linewidth = 1.0, linestyle = :dot)
for i in eachindex(groups)
    medians[i] !== nothing &&
        vlines!(ax, [medians[i]]; color = IMPRINT_PALETTE[i], linewidth = 1.0, linestyle = :dash)
end

median_strs = [m === nothing ? "not reached" : "$(round(m; digits = 1)) mo" for m in medians]
annotation = "Median survival — " *
    join(["$(replace(groups[i], " Tier" => "")): $(median_strs[i])" for i in eachindex(groups)], " · ")
if logrank_p !== nothing
    p_str = logrank_p < 0.001 ? "p < 0.001" : "p = $(round(logrank_p; digits = 3))"
    annotation *= "\nLog-rank test: $(p_str)"
end

text!(ax, annotation;
    position = Point2f(t_end * 0.97, 0.8),
    align    = (:right, :top),
    color    = INK,
    fontsize = 13,
)

axislegend(ax;
    position        = :rt,
    labelsize       = 12,
    framevisible    = true,
    framecolor      = INK_SOFT,
    backgroundcolor = ELEVATED_BG,
    labelcolor      = INK,
)

# Number-at-risk table: one row per group, first group on top
ng = length(groups)
ax_risk = Axis(
    fig[2, 1];
    backgroundcolor     = PAGE_BG,
    limits              = (-time_pad, t_end + time_pad, 0.0, Float64(ng)),
    xticks = (risk_times, [isinteger(t) ? string(Int(t)) : string(round(t; sigdigits = 3)) for t in risk_times]),
    xgridvisible        = false,
    ygridvisible        = false,
    xlabel              = TIME,
    xlabelsize          = 14,
    xlabelcolor         = INK,
    xticklabelsize      = 12,
    xticklabelcolor     = INK_SOFT,
    xtickcolor          = INK_SOFT,
    yticks              = (collect(ng - 0.5:-1.0:0.5), [replace(g, " Tier" => "") for g in groups]),
    yticklabelsize      = 12,
    yticklabelcolor     = INK_SOFT,
    yticksvisible       = false,
    topspinevisible     = false,
    rightspinevisible   = false,
    leftspinevisible    = false,
    bottomspinecolor    = INK_SOFT,
)
Label(fig[2, 1, Top()], "Number at risk";
    fontsize = 12, color = INK_SOFT, halign = :left, padding = (0, 0, 4, 0))

for i in eachindex(groups), (k, t) in enumerate(risk_times)
    text!(ax_risk, string(risk_n[i][k]);
        position = Point2f(t, ng - i + 0.5), align = (:center, :center),
        color = IMPRINT_PALETTE[i], fontsize = 18)  # 1.5 x the tick labels
end

rowsize!(fig.layout, 2, Relative(min(0.5, 0.1 + 0.06 * ng)))

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
