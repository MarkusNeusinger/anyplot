# anyplot.ai
# curve-dose-response: Pharmacological Dose-Response Curve
# Library: makie 0.22.10 | Julia 1.11.9
# Quality: pending | Created: 2026-06-24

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

# 4PL sigmoid: Bottom + (Top - Bottom) / (1 + (EC50/x)^hill)
function four_pl(x, bottom, top, ec50, hill)
    return bottom + (top - bottom) / (1.0 + (ec50 / x)^hill)
end

# Least-squares 4PL fit on log10 concentration: shrinking-step coordinate search
# returns (bottom, top, log10 EC50, Hill slope)
function fit_4pl(logx, y)
    p = [minimum(y), maximum(y), sum(logx) / length(logx), 1.0]
    sse(q) = sum((four_pl(10.0^x, q[1], q[2], 10.0^q[3], q[4]) - v)^2 for (x, v) in zip(logx, y))
    steps = [10.0, 10.0, 1.0, 0.5]
    for _ in 1:60
        for k in 1:4, s in (steps[k], -steps[k])
            q = copy(p)
            q[k] += s
            q[4] = max(q[4], 0.2)
            sse(q) < sse(p) && (p = q)
        end
        steps ./= 1.3
    end
    return p[1], p[2], p[3], p[4]
end

# Superscript form of a decade exponent, e.g. -7 -> "10⁻⁷"
function decade_label(e)
    sup = Dict('-' => '⁻', '0' => '⁰', '1' => '¹', '2' => '²', '3' => '³', '4' => '⁴',
        '5' => '⁵', '6' => '⁶', '7' => '⁷', '8' => '⁸', '9' => '⁹')
    return "10" * join(sup[c] for c in string(e))
end

# Columns: set these to your table's column names
const COMPOUND = "Compound"             # role: compound
const CONC = "Concentration (M)"        # role: concentration
const RESPONSE = "Response (%)"         # role: response
const SEM = "SEM (%)"                   # role: response_sem

# Data: replace this block with your own table, for example df = CSV.read("dose_response.csv", DataFrame)
Random.seed!(42)
conc_points = exp10.(range(-9.0, -4.0, length = 9))
n_points = length(conc_points)
# (name, bottom, top, EC50, Hill slope): a potent steep compound and a weaker shallow one
compounds = [("Compound α", 2.0, 97.0, 50e-9, 1.8), ("Compound β", 3.0, 91.0, 500e-9, 1.2)]
rows = DataFrame(COMPOUND => String[], CONC => Float64[], RESPONSE => Float64[], SEM => Float64[])
for (name, bottom, top, ec50, hill) in compounds
    resp = clamp.([four_pl(c, bottom, top, ec50, hill) + 5.0 * randn() for c in conc_points], 0.0, 100.0)
    sem = 2.0 .+ rand(n_points) .* 2.0
    append!(rows, DataFrame(COMPOUND => fill(name, n_points), CONC => conc_points, RESPONSE => resp, SEM => sem))
end
df = rows

# Plot: reads only df and the constants above
clean = dropmissing(df, [COMPOUND, CONC, RESPONSE, SEM])
names = unique(clean[!, COMPOUND])
log_lo, log_hi = extrema(log10.(clean[!, CONC]))
decades = ceil(Int, log_lo):floor(Int, log_hi)
log_fit = range(log_lo, log_hi, length = 300)

title_str = "Drug Potency Comparison · curve-dose-response · julia · makie · anyplot.ai"
titlesize = max(13, round(Int, 20 * min(1.0, 67 / length(title_str))))

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title              = title_str,
    titlesize          = titlesize,
    titlecolor         = INK,
    xlabel             = CONC,
    ylabel             = RESPONSE,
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
    xgridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.12),
    ygridcolor         = RGBAf(INK.r, INK.g, INK.b, 0.12),
    xminorgridvisible  = false,
    yminorgridvisible  = false,
    xticks             = (collect(decades), decade_label.(decades)),
)

resp_lo, resp_hi = extrema(clean[!, RESPONSE])
xlims!(ax, log_lo - 0.1 * (log_hi - log_lo), log_hi + 0.12 * (log_hi - log_lo))
ylims!(ax, min(0.0, resp_lo) - 6.0, max(100.0, resp_hi) + 8.0)

for (i, name) in enumerate(names)
    sub = sort(clean[clean[!, COMPOUND] .== name, :], CONC)
    color = IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))]
    x_sub = log10.(sub[!, CONC])
    y_sub = sub[!, RESPONSE]

    # Least-squares 4PL fit of this compound's points
    bottom, top, log_ec50, hill = fit_4pl(x_sub, y_sub)
    ec50 = 10.0^log_ec50
    curve = [four_pl(10.0^x, bottom, top, ec50, hill) for x in log_fit]
    half_max = bottom + (top - bottom) / 2.0

    # Asymptote lines (top and bottom plateaus)
    hlines!(ax, [top, bottom]; color = (color, 0.25), linestyle = :dash, linewidth = 1.2)

    # 95% CI band for the first compound (approximate fixed half-width)
    if i == 1
        band!(ax, collect(log_fit), clamp.(curve .- 7.5, 0.0, 100.0), clamp.(curve .+ 7.5, 0.0, 100.0);
            color = (color, 0.15))
    end

    # Fitted sigmoid with EC50 in the legend label
    lines!(ax, collect(log_fit), curve; color = color, linewidth = 2.5,
        label = "$(name)  (EC50 = $(round(Int, ec50 * 1e9)) nM)")

    # EC50 reference lines, vertical and horizontal
    vlines!(ax, [log10(ec50)]; color = (color, 0.55), linestyle = :dash, linewidth = 1.5)
    hlines!(ax, [half_max]; color = (color, 0.55), linestyle = :dash, linewidth = 1.5)

    # Measured points with SEM error bars
    errorbars!(ax, x_sub, y_sub, sub[!, SEM]; color = color, linewidth = 1.5, whiskerwidth = 8)
    scatter!(ax, x_sub, y_sub; color = color, markersize = 10,
        strokewidth = 1.0, strokecolor = PAGE_BG)
end

axislegend(ax;
    position        = :lt,
    backgroundcolor = ELEVATED_BG,
    labelcolor      = INK,
    framecolor      = INK_SOFT,
    framewidth      = 0.5,
    padding         = (8, 8, 8, 8),
    rowgap          = 4,
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
