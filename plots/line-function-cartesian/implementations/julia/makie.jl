# anyplot.ai
# line-function-cartesian: Function Graph on a Cartesian Plane with Key Points and Asymptotes
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: 86/100 | Created: 2026-12-24

using CairoMakie
using Colors
using DataFrames
using Printf

# Theme tokens
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const BRAND = colorant"#009E73"  # Imprint palette position 1 — the curve is a single series

# Constants: the function, its asymptotes and its formula belong to the script, not to df
const KQ = 8.99  # Coulomb constant times 1 nC, in V·m
potential(x) = KQ * (4 / abs(x) - 1 / abs(x - 3))  # +4 nC at x = 0 m and −1 nC at x = 3 m
const VERTICAL_ASYMPTOTES = [0.0, 3.0]           # x positions of the two charges
const OTHER_ASYMPTOTE = (slope = 0.0, intercept = 0.0)  # V → 0 far from both charges
const FORMULA = "V(x) = kq · (4/|x| − 1/|x − 3|),   kq = 8.99 V·m"
nice_step(span, n) = (s = 10.0^floor(log10(span / n)); r = span / n / s; (r < 1.5 ? 1 : r < 3.5 ? 2 : r < 7.5 ? 5 : 10) * s)
fmt(v) = (abs(v) < 1e-12 ? "0" : abs(v) < 0.01 ? @sprintf("%.2g", v) :
          isinteger(round(v; digits = 2)) ? string(Int(round(v))) : string(round(v; digits = 2))) |>
         s -> replace(s, "-" => "−")

# Columns: set these to your table's column names
const SEGMENT = "Segment"           # role: segment
const POSITION = "x (m)"            # role: x
const VOLTAGE = "V (V)"             # role: y
const POINT = "Point"               # role: point

# Data: replace this block with your own table, for example df = CSV.read("curve.csv", DataFrame)
x_left, x_right = -4.0, 14.0
edges = [x_left; VERTICAL_ASYMPTOTES; x_right]
slope(x) = (potential(x + 1e-6) - potential(x - 1e-6)) / 2e-6
function bisect(g, a, b)
    for _ in 1:200
        m = (a + b) / 2
        sign(g(m)) == sign(g(a)) ? (a = m) : (b = m)
    end
    return (a + b) / 2
end
df = DataFrame(SEGMENT => Int[], POSITION => Float64[], VOLTAGE => Float64[], POINT => String[])
for (s, (a, b)) in enumerate(zip(edges[1:(end - 1)], edges[2:end]))
    lo = a in VERTICAL_ASYMPTOTES ? a + 1e-3 : a
    hi = b in VERTICAL_ASYMPTOTES ? b - 1e-3 : b
    xs = collect(range(lo, hi; length = 400))
    a in VERTICAL_ASYMPTOTES && append!(xs, lo .+ 10 .^ range(-4, 0; length = 60))
    b in VERTICAL_ASYMPTOTES && append!(xs, hi .- 10 .^ range(-4, 0; length = 60))
    xs = sort(unique(filter(x -> lo <= x <= hi, xs)))
    marks = Tuple{Float64, Float64, String}[]
    for (u, v) in zip(xs[1:(end - 1)], xs[2:end])
        potential(u) == 0 && push!(marks, (u, 0.0, "root"))
        potential(u) * potential(v) < 0 && push!(marks, (bisect(potential, u, v), 0.0, "root"))
        if slope(u) * slope(v) < 0
            t = bisect(slope, u, v)
            abs(potential(t)) < 1e-9 && push!(marks, (t, 0.0, "root"))  # a root where the curve only touches zero
            push!(marks, (t, potential(t), slope(u) > 0 ? "maximum" : "minimum"))
        end
    end
    lo < 0 < hi && push!(marks, (0.0, potential(0.0), "y-intercept"))
    for x in xs
        push!(df, (s, x, potential(x), ""))
    end
    sort!(marks)
    starts = [k for k in eachindex(marks) if k == 1 || marks[k][1] - marks[k - 1][1] > 1e-6]
    for (k, stop) in zip(starts, [starts[2:end] .- 1; length(marks)])
        group = marks[k:stop]
        kinds = sort(unique(last.(group)); by = n -> findfirst(==(n), ["root", "y-intercept", "maximum", "minimum"]))
        label = length(kinds) == 1 ? kinds[1] : join(kinds[1:(end - 1)], ", ") * " and " * kinds[end]
        x = "y-intercept" in kinds ? 0.0 : group[1][1]
        push!(df, (s, x, "root" in kinds ? 0.0 : potential(x), label))
    end
end
sort!(df, [SEGMENT, POSITION])

# Plot: reads only df and the constants above
xv = Float64.(coalesce.(df[!, POSITION], NaN))
yv = Float64.(coalesce.(df[!, VOLTAGE], NaN))
point_names = String.(coalesce.(df[!, POINT], ""))
segments = coalesce.(df[!, SEGMENT], -1)
is_key = point_names .!= ""

finite_x = filter(isfinite, xv)
x_span = maximum(finite_x) - minimum(finite_x)
xlo = min(minimum(finite_x), 0.0) - 0.02 * x_span
xhi = max(maximum(finite_x), 0.0) + 0.07 * x_span
edge_y = filter(isfinite, yv[(xv .== minimum(finite_x)) .| (xv .== maximum(finite_x))])
ref = maximum(abs, filter(isfinite, [yv[is_key]; edge_y; 0.0]))
ref = ref > 0 ? ref : 1.0
ylo, yhi = -1.35 * ref, 1.45 * ref

x_symbol = split(POSITION, " (")[1]
y_symbol = split(VOLTAGE, " (")[1]
title = "Potential of Two Point Charges · line-function-cartesian · julia · makie · anyplot.ai"

fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)
ax = Axis(
    fig[1, 1];
    title = title,
    titlesize = max(14, round(20 * min(1, 67 / length(title)))),
    titlecolor = INK,
    titlegap = 14,
    backgroundcolor = PAGE_BG,
    xgridcolor = RGBAf(INK.r, INK.g, INK.b, 0.08),
    ygridcolor = RGBAf(INK.r, INK.g, INK.b, 0.08),
)
hidespines!(ax)
hidexdecorations!(ax; grid = false)
hideydecorations!(ax; grid = false)
limits!(ax, xlo, xhi, ylo, yhi)
x_step = nice_step(xhi - xlo, 10)
y_step = nice_step(yhi - ylo, 8)
ax.xticks = collect((ceil(xlo / x_step) * x_step):x_step:xhi)
ax.yticks = collect((ceil(ylo / y_step) * y_step):y_step:yhi)
resize_to_layout!(fig)
W, H = ax.scene.viewport[].widths

# Placement in figure pixels: every label checks its box against the curve, the lines and earlier boxes
to_px(x, y) = ((x - xlo) / (xhi - xlo) * W, (y - ylo) / (yhi - ylo) * H)
text_box(p, str, fs, ha, va) = begin
    w, h = 0.56 * fs * length(str), 1.15 * fs
    x0 = ha == :left ? p[1] : ha == :right ? p[1] - w : p[1] - w / 2
    y0 = va == :bottom ? p[2] : va == :top ? p[2] - h : p[2] - h / 2
    (x0, y0, x0 + w, y0 + h)
end
grow(b, d) = (b[1] - d, b[2] - d, b[3] + d, b[4] + d)
overlaps(a, b) = a[1] < b[3] && b[1] < a[3] && a[2] < b[4] && b[2] < a[4]
function segment_hits(b, p, q)
    t0, t1 = 0.0, 1.0
    for (d, lo, hi, s) in ((q[1] - p[1], b[1], b[3], p[1]), (q[2] - p[2], b[2], b[4], p[2]))
        if d == 0
            (s < lo || s > hi) && return false
        else
            ta, tb = minmax((lo - s) / d, (hi - s) / d)
            t0, t1 = max(t0, ta), min(t1, tb)
            t0 > t1 && return false
        end
    end
    return true
end

curve_px = [
    [to_px(xv[i], yv[i]) for i in findall((segments .== s) .& isfinite.(xv) .& isfinite.(yv))]
    for s in unique(segments)
]
dashed_vertical = filter(a -> a != 0, VERTICAL_ASYMPTOTES)
other_on_axis = OTHER_ASYMPTOTE.slope == 0 && OTHER_ASYMPTOTE.intercept == 0
line_px = [
    [(to_px(a, ylo), to_px(a, yhi)) for a in VERTICAL_ASYMPTOTES];
    [(to_px(xlo, OTHER_ASYMPTOTE.intercept + OTHER_ASYMPTOTE.slope * xlo),
      to_px(xhi, OTHER_ASYMPTOTE.intercept + OTHER_ASYMPTOTE.slope * xhi))];
    [(to_px(xlo, 0.0), to_px(xhi, 0.0)), (to_px(0.0, ylo), to_px(0.0, yhi))]
]
taken = [grow(text_box(to_px(xv[i], yv[i]), "o", 16, :center, :center), 2) for i in findall(is_key)]
is_clear(b; lines = true) =
    b[1] > 4 && b[2] > 4 && b[3] < W - 4 && b[4] < H - 4 &&
    !any(t -> overlaps(b, t), taken) &&
    !any(c -> any(k -> segment_hits(b, c[k], c[k + 1]), 1:(length(c) - 1)), curve_px) &&
    !(lines && any(l -> segment_hits(b, l[1], l[2]), line_px))
labels = Tuple{Tuple{Float64, Float64}, String, Int, Tuple{Symbol, Symbol}}[]
add_label!(p, str, fs, ha, va) = (push!(taken, grow(text_box(p, str, fs, ha, va), 3)); push!(labels, (p, str, fs, (ha, va))))

# Axis names beside the arrowheads
add_label!(to_px(xhi, 0.0) .+ (-6.0, -12.0), POSITION, 16,:right, :top)
y_name = argmax(p -> is_clear(grow(text_box(p, VOLTAGE, 16,:left, :top), 3); lines = false) ? 1 : 0,
                [to_px(0.0, yhi) .+ (14.0, -4.0), to_px(0.0, yhi) .+ (-14.0 - 0.56 * 16 * length(VOLTAGE), -4.0)])
add_label!(y_name, VOLTAGE, 16,:left, :top)

# Tick labels beside the axis lines: the other side when the curve runs through, left out when both are crossed
tick_marks = Tuple{Float64, Float64}[]
for t in ax.xticks[]
    (abs(t) < 1e-9 || to_px(t, 0.0)[1] > W - 80) && continue
    for (dy, va) in ((-9.0, :top), (9.0, :bottom))
        b = grow(text_box(to_px(t, 0.0) .+ (0.0, dy), fmt(t), 12, :center, va), 2)
        if is_clear(b; lines = false) && !any(l -> segment_hits(b, l[1], l[2]), line_px[1:(end - 1)])
            add_label!(to_px(t, 0.0) .+ (0.0, dy), fmt(t), 12, :center, va)
            push!(tick_marks, (t, 0.0))
            break
        end
    end
end
for t in ax.yticks[]
    (abs(t) < 1e-9 || to_px(0.0, t)[2] > H - 40) && continue
    for (dx, ha) in ((-9.0, :right), (9.0, :left))
        b = grow(text_box(to_px(0.0, t) .+ (dx, 0.0), fmt(t), 12, ha, :center), 2)
        if is_clear(b; lines = false) && !any(l -> segment_hits(b, l[1], l[2]), line_px[1:(end - 2)])
            add_label!(to_px(0.0, t) .+ (dx, 0.0), fmt(t), 12, ha, :center)
            push!(tick_marks, (0.0, t))
            break
        end
    end
end

# Key points: the first clear spot around each marker, a leader line where the label sits further out
leaders = Tuple{Tuple{Float64, Float64}, Tuple{Float64, Float64}}[]
directions = [(1, 1), (-1, 1), (1, -1), (-1, -1), (0, 1), (0, -1), (1, 0), (-1, 0)]
for i in findall(is_key)
    coords = "(" * fmt(xv[i]) * ", " * fmt(yv[i]) * ")"
    str = occursin("end", point_names[i]) ? coords : point_names[i] * " " * coords
    p = to_px(xv[i], yv[i])
    for r in (14.0, 34.0, 60.0, 95.0, 140.0), (dx, dy) in directions
        ha = dx > 0 ? :left : dx < 0 ? :right : :center
        va = dy > 0 ? :bottom : dy < 0 ? :top : :center
        anchor = p .+ (dx * r, dy * r) ./ (dx != 0 && dy != 0 ? sqrt(2) : 1)
        if is_clear(grow(text_box(anchor, str, 15,ha, va), 3))
            r > 14 && push!(leaders, (p, anchor))
            add_label!(anchor, str, 15,ha, va)
            break
        end
    end
end

# Asymptote equations, each next to its own line
for a in VERTICAL_ASYMPTOTES
    str = x_symbol * " = " * fmt(a)
    for f in 0.92:-0.06:0.08, (dx, ha) in ((10.0, :left), (-10.0, :right))
        anchor = to_px(a, ylo + f * (yhi - ylo)) .+ (dx, 0.0)
        if is_clear(grow(text_box(anchor, str, 15,ha, :center), 3))
            add_label!(anchor, str, 15,ha, :center)
            break
        end
    end
end
m, c = OTHER_ASYMPTOTE
other_str = y_symbol * " = " * (m == 0 ? fmt(c) : fmt(m) * x_symbol * (c == 0 ? "" : (c > 0 ? " + " : " − ") * fmt(abs(c))))
for f in 0.06:0.06:0.94, (dy, va) in ((10.0, :bottom), (-10.0, :top))
    xa = xlo + f * (xhi - xlo)
    anchor = to_px(xa, c + m * xa) .+ (0.0, dy)
    if is_clear(grow(text_box(anchor, other_str, 15,:center, va), 3))
        add_label!(anchor, other_str, 15,:center, va)
        break
    end
end

# Formula: the free spot closest to the curve, kept a margin away from everything
curve_points = reduce(vcat, curve_px)
formula_spots = [(fx * W, fy * H) for fy in 0.1:0.05:0.9, fx in 0.1:0.05:0.9]
free_spots = filter(s -> is_clear(grow(text_box(s, FORMULA, 17, :center, :center), 22)), vec(formula_spots))
formula_at = argmin(s -> minimum(q -> hypot(q[1] - s[1], q[2] - s[2]), curve_points), free_spots)
add_label!(formula_at, FORMULA, 17, :center, :center)

# Axis lines through the origin with arrowheads on the positive side
from_px(p) = (xlo + p[1] / W * (xhi - xlo), ylo + p[2] / H * (yhi - ylo))
arrows2d!(ax, [xlo, 0.0], [0.0, ylo], [xhi - xlo, 0.0], [0.0, yhi - ylo];
          shaftwidth = 1.8, tiplength = 16, tipwidth = 13, color = INK)
linesegments!(ax, [Point2f(from_px(to_px(t...) .+ d)) for t in tick_marks
                   for d in (t[2] == 0 ? ((0.0, -4.0), (0.0, 4.0)) : ((-4.0, 0.0), (4.0, 0.0)))];
              color = INK, linewidth = 1.5)

# Asymptotes: dashed and lighter than the curve; one that lies on an axis is that axis
for a in dashed_vertical
    vlines!(ax, a; color = RGBAf(INK_SOFT.r, INK_SOFT.g, INK_SOFT.b, 0.8), linestyle = :dash, linewidth = 2)
end
other_on_axis || ablines!(ax, c, m; color = RGBAf(INK_SOFT.r, INK_SOFT.g, INK_SOFT.b, 0.8),
                          linestyle = :dash, linewidth = 2)

# Curve: each segment its own line, never joined across a break
for s in unique(segments)
    rows = segments .== s
    lines!(ax, xv[rows], yv[rows]; color = BRAND, linewidth = 3.5)
end

for (p, q) in leaders
    lines!(ax, [Point2f(from_px(p)), Point2f(from_px(q))]; color = INK_SOFT, linewidth = 1)
end
hollow = is_key .& occursin.("open end", point_names)
filled = is_key .& .!hollow
scatter!(ax, xv[filled], yv[filled]; color = BRAND, markersize = 16, strokecolor = PAGE_BG, strokewidth = 2.5)
scatter!(ax, xv[hollow], yv[hollow]; color = PAGE_BG, markersize = 16, strokecolor = BRAND, strokewidth = 3)
for (p, str, fs, al) in labels
    text!(ax, Point2f(from_px(p)); text = str, fontsize = fs, align = al,
          color = fs == 12 ? INK_SOFT : INK)
end

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
