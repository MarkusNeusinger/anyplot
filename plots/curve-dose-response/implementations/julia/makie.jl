# anyplot.ai
# curve-dose-response: Pharmacological Dose-Response Curve
# Library: makie 0.24.16 | Julia 1.13.6
# Quality: pending | Updated: 2027-01-02

using CairoMakie
using Colors
using DataFrames
using Printf
using Random
using Statistics

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette: all eight positions, one per group in order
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
const N_BOOT = 200                                   # residual-bootstrap replicates for the 95% band

# Concentration tick label with an SI prefix: 1e-9 -> "1 nM", 1e-6 -> "1 µM"
function conc_label(log_c)
    units = Dict(-12 => "pM", -9 => "nM", -6 => "µM", -3 => "mM", 0 => "M")
    e = Int(log_c)
    base = 3 * fld(e, 3)
    return string(round(Int, 10.0^(e - base)), " ", get(units, base, "× 10^$(base) M"))
end

# 4PL sigmoid: bottom + (top - bottom) / (1 + (EC50 / x)^hill)
function four_pl(x, bottom, top, ec50, hill)
    return bottom .+ (top - bottom) ./ (1.0 .+ (ec50 ./ x) .^ hill)
end

# Least-squares 4PL fit: grid over log10(EC50) and Hill slope; bottom and top are linear for each pair
function fit_4pl(x, y)
    best = (Inf, 0.0, 0.0, 0.0, 0.0)
    for log_ec50 in range(log10(minimum(x)), log10(maximum(x)); length = 241), hill in range(0.4, 4.0; length = 49)
        s = four_pl(x, 0.0, 1.0, 10.0^log_ec50, hill)
        design = [1.0 .- s s]
        coef = design \ y
        sse = sum(abs2, y .- design * coef)
        sse < best[1] && (best = (sse, coef[1], coef[2], 10.0^log_ec50, hill))
    end
    return best[2:5]
end

# Columns: set these to your table's column names
const COMPOUND = "Compound"             # role: compound
const CONC     = "Concentration (M)"    # role: concentration
const RESPONSE = "Response (%)"         # role: response
const SEM      = "SEM (%)"              # role: response_sem

# Data: replace this block with your own table, for example df = CSV.read("dose_response.csv", DataFrame)
Random.seed!(42)
compound_names = ["Compound α", "Compound β"]
true_params    = [(2.0, 97.0, 50e-9, 1.8), (3.0, 91.0, 500e-9, 1.2)]   # bottom, top, EC50 (M), Hill slope
conc_series    = exp10.(range(-9.0, -4.0, length = 9))
conc_all, resp_all, sem_all = Float64[], Float64[], Float64[]
for p in true_params
    append!(conc_all, conc_series)
    append!(resp_all, clamp.([four_pl(c, p...) + 5.0 * randn() for c in conc_series], 0.0, 100.0))
    append!(sem_all, 2.0 .+ rand(length(conc_series)) .* 2.0)
end
df = DataFrame(
    COMPOUND => repeat(compound_names; inner = length(conc_series)),
    CONC => conc_all,
    RESPONSE => resp_all,
    SEM => sem_all,
)

# Plot: reads only df and the constants above
rows = dropmissing(df, [COMPOUND, CONC, RESPONSE, SEM])
compounds = unique(rows[!, COMPOUND])
log_lo = floor(log10(minimum(rows[!, CONC])))
log_hi = ceil(log10(maximum(rows[!, CONC])))
log_fit = collect(range(log10(minimum(rows[!, CONC])), log10(maximum(rows[!, CONC])); length = 300))
decades = collect(log_lo:log_hi)

# Title font sizing — scale down for long titles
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
    xticks             = (decades, [conc_label(d) for d in decades]),
    yautolimitmargin   = (0.08, 0.08),
)
xlims!(ax, log_lo - 0.5, log_hi + 0.5)

for (i, name) in enumerate(compounds)
    sub = rows[rows[!, COMPOUND] .== name, :]
    x, y, sem = sub[!, CONC], sub[!, RESPONSE], sub[!, SEM]
    color = IMPRINT_PALETTE[mod1(i, length(IMPRINT_PALETTE))]
    bottom, top, ec50, hill = fit_4pl(x, y)
    curve = four_pl(10.0 .^ log_fit, bottom, top, ec50, hill)
    half_max = (bottom + top) / 2

    # Top and bottom asymptotes of the fitted curve
    hlines!(ax, [bottom, top]; color = (color, 0.25), linestyle = :dash, linewidth = 1.2)

    # 95% CI band from a residual bootstrap of the 4PL fit, for the first compound
    if i == 1
        fitted = four_pl(x, bottom, top, ec50, hill)
        resid = y .- fitted
        boot = reduce(hcat, [
            four_pl(10.0 .^ log_fit, fit_4pl(x, fitted .+ resid[rand(1:length(y), length(y))])...)
            for _ in 1:N_BOOT
        ])
        band!(ax, log_fit, [quantile(r, 0.025) for r in eachrow(boot)], [quantile(r, 0.975) for r in eachrow(boot)];
            color = (color, 0.15), label = "95% CI ($name)")
    end

    lines!(ax, log_fit, curve;
        color = color, linewidth = 2.5,
        label = @sprintf("%s  (EC50 = %.3g nM)", name, ec50 * 1e9))

    # EC50 reference lines meet on the curve at its half-maximal response
    vlines!(ax, [log10(ec50)]; color = (color, 0.55), linestyle = :dash, linewidth = 1.5)
    hlines!(ax, [half_max]; color = (color, 0.55), linestyle = :dash, linewidth = 1.5)

    errorbars!(ax, log10.(x), y, sem; color = color, linewidth = 1.5, whiskerwidth = 8)
    scatter!(ax, log10.(x), y; color = color, markersize = 10, strokewidth = 1.0, strokecolor = PAGE_BG)
end

# Legend key for the dashed reference lines (EC50 crosshairs and plateaus)
lines!(ax, [NaN], [NaN]; color = INK_SOFT, linestyle = :dash, linewidth = 1.5, label = "EC50 crosshairs, plateaus")

axislegend(ax;
    position        = :lt,
    backgroundcolor = ELEVATED_BG,
    labelcolor      = INK,
    framecolor      = INK_SOFT,
    framewidth      = 0.5,
    padding         = (8, 8, 8, 8),
    rowgap          = 4,
)

save("plot-$(THEME).png", fig; px_per_unit = 2)
