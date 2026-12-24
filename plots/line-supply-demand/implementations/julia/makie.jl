# anyplot.ai
# line-supply-demand: Supply and Demand Diagram with Market Equilibrium and Surplus Areas
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: 86/100 | Created: 2026-12-24

using CairoMakie
using Colors
using DataFrames
using Printf

# Theme tokens
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette: demand and supply take the first two positions
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
unit_of(label) = (m = match(r"\(([^)]*)\)", label); m === nothing ? "" : m.captures[1])
# Unit of quantity × price: "thousand nights per month" × "dollars per night" → "thousand dollars per month"
function area_unit(qunit, punit)
    m = match(r"^(.*?) per (.*)$", punit)
    m === nothing && return "$(qunit) × $(punit)"
    per = Regex("\\b\\Q$(m.captures[2])\\Es?\\b")
    occursin(per, qunit) && return replace(qunit, per => m.captures[1]; count = 1)
    return "$(qunit) × $(punit)"
end
function fmt_num(x)
    v = round(x; sigdigits = 3)
    s = abs(v) >= 100 ? string(round(Int, v)) : @sprintf("%.3g", v)
    return replace(s, r"(?<=\d)(?=(\d{3})+$)" => ",")
end
# Linear interpolation of a curve (xs ascending) at x
function interp(xs, ys, x)
    i = clamp(searchsortedlast(xs, x), 1, length(xs) - 1)
    return ys[i] + (ys[i + 1] - ys[i]) * (x - xs[i]) / (xs[i + 1] - xs[i])
end
# First crossing of two curves on the quantities of the first, interpolated between rows
function crossing(qa, pa, qb, pb)
    lo, hi = max(first(qa), first(qb)), min(last(qa), last(qb))
    qs = filter(q -> lo <= q <= hi, qa)
    gap = [interp(qa, pa, q) - interp(qb, pb, q) for q in qs]
    for i in 1:(length(qs) - 1)
        if gap[i] == 0
            return qs[i], interp(qa, pa, qs[i])
        elseif sign(gap[i]) != sign(gap[i + 1])
            q = qs[i] + (qs[i + 1] - qs[i]) * gap[i] / (gap[i] - gap[i + 1])
            return q, interp(qa, pa, q)
        end
    end
    return nothing
end

# Columns: set these to your table's column names
const CURVE = "Curve"                                     # role: curve
const QUANTITY = "Quantity (thousand room-nights per month)"  # role: quantity
const PRICE = "Price (dollars per room-night)"            # role: price

# Data: replace this block with your own table, for example df = CSV.read("market.csv", DataFrame)
q = collect(0.0:0.5:70.0)
df = DataFrame(
    CURVE => repeat(["Demand", "Supply", "Supply with new resort"]; inner = length(q)),
    QUANTITY => repeat(q, 3),
    PRICE => vcat(320 .- 4 .* q, 40 .+ 3 .* q, 12 .+ 3 .* q),
)

# Plot: reads only df and the constants above
curve_names = unique(skipmissing(df[!, CURVE]))
curves = map(curve_names) do name
    rows = dropmissing(df[isequal.(df[!, CURVE], name), :], [QUANTITY, PRICE])
    sort!(rows, QUANTITY)
    (name = name, q = Float64.(rows[!, QUANTITY]), p = Float64.(rows[!, PRICE]))
end
falling = [c for c in curves if length(c.q) > 1 && last(c.p) < first(c.p)]
rising = [c for c in curves if length(c.q) > 1 && last(c.p) >= first(c.p)]
demand = isempty(falling) ? nothing : first(falling)
supply = isempty(rising) ? nothing : first(rising)
role_color(c) = c in falling ? IMPRINT_PALETTE[1] : IMPRINT_PALETTE[2]
is_shift(c) = c !== demand && c !== supply

qunit, punit = unit_of(QUANTITY), unit_of(PRICE)
qmax = maximum(skipmissing(df[!, QUANTITY]))
pmax = maximum(skipmissing(df[!, PRICE]))

fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)
ax = Axis(
    fig[1, 1];
    title             = "Hotel Room Market · line-supply-demand · julia · makie · anyplot.ai",
    titlesize         = 20,
    titlecolor        = INK,
    titlealign        = :left,
    xlabel            = QUANTITY,
    ylabel            = PRICE,
    xlabelsize        = 15,
    ylabelsize        = 15,
    xticklabelsize    = 13,
    yticklabelsize    = 13,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    topspinevisible   = false,
    rightspinevisible = false,
    backgroundcolor   = PAGE_BG,
    xgridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.10),
    ygridcolor        = RGBAf(INK.r, INK.g, INK.b, 0.10),
    xminorgridvisible = false,
    yminorgridvisible = false,
)

# Surplus areas and equilibrium of the original curves
eq = demand === nothing || supply === nothing ? nothing : crossing(demand.q, demand.p, supply.q, supply.p)
if eq !== nothing
    qe, pe = eq
    qa = vcat(filter(x -> x < qe, demand.q), qe)
    qb = vcat(filter(x -> x < qe, supply.q), qe)
    pd = [interp(demand.q, demand.p, x) for x in qa]
    ps = [interp(supply.q, supply.p, x) for x in qb]
    cs = sum((qa[i + 1] - qa[i]) * ((pd[i] - pe) + (pd[i + 1] - pe)) / 2 for i in 1:(length(qa) - 1); init = 0.0)
    psur = sum((qb[i + 1] - qb[i]) * ((pe - ps[i]) + (pe - ps[i + 1])) / 2 for i in 1:(length(qb) - 1); init = 0.0)
    band!(ax, qa, fill(pe, length(qa)), pd; color = (IMPRINT_PALETTE[1], 0.28))
    band!(ax, qb, ps, fill(pe, length(qb)); color = (IMPRINT_PALETTE[2], 0.30))
    money = area_unit(qunit, punit)
    text!(ax, qe / 3, pe + (first(pd) - pe) / 3;
        text = "Consumer surplus\n$(fmt_num(cs)) $(money)",
        align = (:center, :center), color = INK, fontsize = 15, justification = :center)
    text!(ax, qe / 3, pe - (pe - first(ps)) / 3;
        text = "Producer surplus\n$(fmt_num(psur)) $(money)",
        align = (:center, :center), color = INK, fontsize = 15, justification = :center)
end

# Curves, named at their right end
for c in curves
    style = is_shift(c) ? (:dash, 3.0, 0.75) : (:solid, 4.0, 1.0)
    col = role_color(c)
    lines!(ax, c.q, c.p; color = (col, style[3]), linestyle = style[1], linewidth = style[2])
    text!(ax, last(c.q), last(c.p); text = "  " * c.name, align = (:left, :center),
        color = col, fontsize = 16, font = :bold)
end

# Equilibrium marker, dashed guides to both axes, values at the guide ends
if eq !== nothing
    lines!(ax, [0, qe], [pe, pe]; color = INK_SOFT, linestyle = :dash, linewidth = 1.8)
    lines!(ax, [qe, qe], [0, pe]; color = INK_SOFT, linestyle = :dash, linewidth = 1.8)
    scatter!(ax, [qe], [pe]; color = INK, markersize = 18, strokecolor = PAGE_BG, strokewidth = 2)
    text!(ax, 0, pe; text = " Equilibrium price: $(fmt_num(pe)) $(punit)", align = (:left, :bottom),
        color = INK, fontsize = 14, offset = (4, 4))
    text!(ax, qe, 0; text = "Equilibrium quantity:\n$(fmt_num(qe)) $(qunit)", align = (:left, :bottom),
        color = INK, fontsize = 14, offset = (8, 6))
end

# Shifted curves: their own equilibrium with the other original curve, no shading
for c in filter(is_shift, curves)
    other = c in falling ? supply : demand
    other === nothing && continue
    x = crossing(c.q, c.p, other.q, other.p)
    x === nothing && continue
    scatter!(ax, [x[1]], [x[2]]; color = role_color(c), marker = :diamond, markersize = 18,
        strokecolor = INK, strokewidth = 1.5)
    # Label in the open space below the crossing, with a leader to the marker
    tx, ty = x[1] + 0.02 * qmax, x[2] * 0.5
    lines!(ax, [x[1], tx], [x[2], ty]; color = INK_SOFT, linewidth = 1.2)
    text!(ax, tx, ty;
        text = "$(c.name):\n$(fmt_num(x[2])) $(punit)\n$(fmt_num(x[1])) $(qunit)",
        align = (:left, :top), color = INK, fontsize = 14, offset = (4, 0))
end

xlims!(ax, 0, qmax * 1.24)
ylims!(ax, 0, pmax * 1.06)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
