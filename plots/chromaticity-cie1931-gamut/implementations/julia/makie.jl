# anyplot.ai
# chromaticity-cie1931-gamut: CIE 1931 Chromaticity Diagram with Color Gamuts
# Library: makie 0.24.16 | Julia 1.13.6
# Quality: 89/100 | Created: 2026-12-31

using CairoMakie
using Colors
using DataFrames
using Printf

# Theme tokens
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"

# Imprint palette: all eight positions, one per gamut in order
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
const LAYER_LOCUS = "locus"
const LAYER_GAMUT = "gamut"
const LAYER_WHITE = "white point"
const LABEL_STEP_NM = 10      # wavelength labels sit on multiples of this step
const LABEL_MIN_GAP = 0.03    # labels closer than this (in x, y units) along the locus are thinned out
const FILL_LUMINANCE = 1.0    # fixed luminance Y for the fill colors, normalized afterwards

# CIE xy at luminance Y to normalized, gamma-encoded sRGB (clipped outside the sRGB gamut)
function xy_to_srgb(x, y)
    big_x, big_z = FILL_LUMINANCE * x / y, FILL_LUMINANCE * (1 - x - y) / y
    lin = [3.2406 -1.5372 -0.4986; -0.9689 1.8758 0.0415; 0.0557 -0.2040 1.0570] * [big_x, FILL_LUMINANCE, big_z]
    lin = max.(lin, 0.0)
    lin = lin ./ max(maximum(lin), eps())
    enc = [c <= 0.0031308 ? 12.92c : 1.055c^(1 / 2.4) - 0.055 for c in lin]
    return RGBf(enc...)
end

# Ray-casting test: is the point (px, py) inside the closed polygon (xs, ys)?
function inside_polygon(px, py, xs, ys)
    inside = false
    j = length(xs)
    for i in eachindex(xs)
        if (ys[i] > py) != (ys[j] > py) && px < (xs[j] - xs[i]) * (py - ys[i]) / (ys[j] - ys[i]) + xs[i]
            inside = !inside
        end
        j = i
    end
    return inside
end

# Shoelace area of a closed polygon
polygon_area(xs, ys) = abs(sum(xs[i] * ys[mod1(i + 1, length(xs))] - xs[mod1(i + 1, length(xs))] * ys[i] for i in eachindex(xs))) / 2

# Does the segment (a, b) touch the box (x0, x1, y0, y1)? Clipped by Liang-Barsky
function segment_hits_box(a, b, box)
    x0, x1, y0, y1 = box
    t0, t1 = 0.0, 1.0
    dx, dy = b[1] - a[1], b[2] - a[2]
    for (p, q) in ((-dx, a[1] - x0), (dx, x1 - a[1]), (-dy, a[2] - y0), (dy, y1 - a[2]))
        if p == 0
            q < 0 && return false
        else
            t = q / p
            p < 0 ? (t0 = max(t0, t)) : (t1 = min(t1, t))
            t0 > t1 && return false
        end
    end
    return true
end
turn(o, a, b) = (a[1] - o[1]) * (b[2] - o[2]) - (a[2] - o[2]) * (b[1] - o[1])
segments_cross(p, q, a, b) = turn(p, q, a) * turn(p, q, b) < 0 && turn(a, b, p) * turn(a, b, q) < 0
boxes_overlap(a, b) =a[1] < b[2] && b[1] < a[2] && a[3] < b[4] && b[3] < a[4]

# Columns: set these to your table's column names
const LAYER = "Layer"               # role: layer
const NAME = "Name"                 # role: name
const WAVELENGTH = "Wavelength (nm)" # role: wavelength_nm
const CIE_X = "CIE x"               # role: x
const CIE_Y = "CIE y"               # role: y

# Data: replace this block with your own table, for example df = CSV.read("chromaticities.csv", DataFrame)
# Spectral locus, CIE 1931 2-degree observer: National Bureau of Standards Monograph 104,
# Colorimetry (1968), Table 2(a), a public-domain work of the US government
locus_table = [
    380 0.1741 0.0050; 385 0.1740 0.0050; 390 0.1738 0.0049; 395 0.1736 0.0049; 400 0.1733 0.0048
    405 0.1730 0.0048; 410 0.1726 0.0048; 415 0.1721 0.0048; 420 0.1714 0.0051; 425 0.1703 0.0058
    430 0.1689 0.0069; 435 0.1669 0.0086; 440 0.1644 0.0109; 445 0.1611 0.0138; 450 0.1566 0.0177
    455 0.1510 0.0227; 460 0.1440 0.0297; 465 0.1355 0.0399; 470 0.1241 0.0578; 475 0.1096 0.0868
    480 0.0913 0.1327; 485 0.0687 0.2007; 490 0.0454 0.2950; 495 0.0235 0.4127; 500 0.0082 0.5384
    505 0.0039 0.6548; 510 0.0139 0.7502; 515 0.0389 0.8120; 520 0.0743 0.8338; 525 0.1142 0.8262
    530 0.1547 0.8059; 535 0.1929 0.7816; 540 0.2296 0.7543; 545 0.2658 0.7243; 550 0.3016 0.6923
    555 0.3373 0.6589; 560 0.3731 0.6245; 565 0.4087 0.5896; 570 0.4441 0.5547; 575 0.4788 0.5202
    580 0.5125 0.4866; 585 0.5448 0.4544; 590 0.5752 0.4242; 595 0.6029 0.3965; 600 0.6270 0.3725
    605 0.6482 0.3514; 610 0.6658 0.3340; 615 0.6801 0.3197; 620 0.6915 0.3083; 625 0.7006 0.2993
    630 0.7079 0.2920; 635 0.7140 0.2859; 640 0.7190 0.2809; 645 0.7230 0.2770; 650 0.7260 0.2740
    655 0.7283 0.2717; 660 0.7300 0.2700; 665 0.7311 0.2689; 670 0.7320 0.2680; 675 0.7327 0.2673
    680 0.7334 0.2666; 685 0.7340 0.2660; 690 0.7344 0.2656; 695 0.7346 0.2654; 700 0.7347 0.2653
]
n_locus = size(locus_table, 1)
# Gamut primaries (ITU-R BT.709 / sRGB and ITU-R BT.2020), the D65 white point, and invented
# chromaticities of street and signal lights: the samples are made up for this example
others = [
    (LAYER_GAMUT, "sRGB", 0.640, 0.330), (LAYER_GAMUT, "sRGB", 0.300, 0.600), (LAYER_GAMUT, "sRGB", 0.150, 0.060),
    (LAYER_GAMUT, "Rec. 2020", 0.708, 0.292), (LAYER_GAMUT, "Rec. 2020", 0.170, 0.797), (LAYER_GAMUT, "Rec. 2020", 0.131, 0.046),
    (LAYER_WHITE, "D65", 0.3127, 0.3290),
    ("sample", "Amber street LED", 0.500, 0.420),
    ("sample", "Warm-white street LED", 0.430, 0.390),
    ("sample", "Neutral-white office LED", 0.370, 0.360),
    ("sample", "Red signal LED", 0.600, 0.330),
    ("sample", "Green signal LED", 0.125, 0.560),
    ("sample", "Blue beacon LED", 0.150, 0.090),
]
df = DataFrame(
    LAYER => vcat(fill(LAYER_LOCUS, n_locus), first.(others)),
    NAME => vcat(fill("Spectral locus", n_locus), getindex.(others, 2)),
    WAVELENGTH => vcat(Vector{Union{Missing, Float64}}(locus_table[:, 1]), fill(missing, length(others))),
    CIE_X => vcat(locus_table[:, 2], getindex.(others, 3)),
    CIE_Y => vcat(locus_table[:, 3], getindex.(others, 4)),
)

# Plot: reads only df and the constants above
rows = dropmissing(df, [CIE_X, CIE_Y])
locus = sort(dropmissing(rows[isequal.(rows[!, LAYER], LAYER_LOCUS), :], WAVELENGTH), WAVELENGTH)
gamut_rows = rows[isequal.(rows[!, LAYER], LAYER_GAMUT), :]
gamut_names = unique(gamut_rows[!, NAME])
white_rows = rows[isequal.(rows[!, LAYER], LAYER_WHITE), :]
sample_rows = rows[[!any(isequal(l), (LAYER_LOCUS, LAYER_GAMUT, LAYER_WHITE)) for l in rows[!, LAYER]], :]
lx, ly, lwl = locus[!, CIE_X], locus[!, CIE_Y], locus[!, WAVELENGTH]
has_outline = length(lx) >= 3
outline_area = has_outline ? polygon_area(lx, ly) : NaN

x_max = maximum(rows[!, CIE_X]) * 1.09
y_max = maximum(rows[!, CIE_Y]) * 1.08

fig = Figure(size = (1200, 1200), fontsize = 14, backgroundcolor = PAGE_BG)
title = "chromaticity-cie1931-gamut · julia · makie · anyplot.ai"
ax = Axis(
    fig[1, 1];
    title = title,
    titlesize = 20,
    titlecolor = INK,
    subtitle = "Visible chromaticities with two display gamuts; street and signal light samples are invented",
    subtitlesize = 14,
    subtitlecolor = INK_SOFT,
    xlabel = CIE_X,
    ylabel = CIE_Y,
    xlabelsize = 16,
    ylabelsize = 16,
    xlabelcolor = INK,
    ylabelcolor = INK,
    xticklabelsize = 13,
    yticklabelsize = 13,
    xticklabelcolor = INK_SOFT,
    yticklabelcolor = INK_SOFT,
    xtickcolor = INK_SOFT,
    ytickcolor = INK_SOFT,
    xticks = LinearTicks(9),
    yticks = LinearTicks(10),
    leftspinecolor = INK_SOFT,
    bottomspinecolor = INK_SOFT,
    topspinevisible = false,
    rightspinevisible = false,
    xgridcolor = RGBAf(INK.r, INK.g, INK.b, 0.12),
    ygridcolor = RGBAf(INK.r, INK.g, INK.b, 0.12),
    backgroundcolor = PAGE_BG,
    aspect = DataAspect(),
)
# A small margin below zero keeps the wavelength labels at 380 nm and on the left flank inside the axes
limits!(ax, -0.07x_max, x_max, -0.04y_max, y_max)

# Data units per screen pixel and an estimated text box (~0.58 em per character plus the glow), so labels
# can be kept clear of the lines and of each other
vp, lims = ax.scene.viewport[], ax.finallimits[]
px = max(lims.widths[1] / vp.widths[1], lims.widths[2] / vp.widths[2])
label_box(x, y, label, off, al; fs = 13) = begin
    lines_of = split(label, '\n')
    w, h = (0.58fs * maximum(length, lines_of) + 8) * px, (1.3fs * length(lines_of) + 6) * px
    bx = x + off[1] * px - (al[1] == :right ? w : al[1] == :center ? w / 2 : 0.0)
    by = y + off[2] * px - (al[2] == :top ? h : al[2] == :center ? h / 2 : 0.0)
    (bx, bx + w, by, by + h)
end
grow(box, m_px) = (box[1] - m_px * px, box[2] + m_px * px, box[3] - m_px * px, box[4] + m_px * px)
taken = []   # boxes of drawn labels and marks
edges = []   # segments of drawn lines

# Fill: each chromaticity inside the outline in its approximate sRGB color, transparent outside
if has_outline
    grid_x = range(0, x_max; length = 640)
    grid_y = range(0, y_max; length = 720)
    fill_img = [
        inside_polygon(gx, gy, lx, ly) && gy > 0 ? RGBAf(xy_to_srgb(gx, gy), 1.0) : RGBAf(0, 0, 0, 0)
        for gx in grid_x, gy in grid_y
    ]
    image!(ax, (0, x_max), (0, y_max), fill_img; interpolate = true)

    # Spectral locus and the line of purples, with a halo so the outline reads on any fill
    lines!(ax, vcat(lx, lx[1]), vcat(ly, ly[1]); color = PAGE_BG, linewidth = 6)
    lines!(ax, lx, ly; color = INK, linewidth = 2.5)
    lines!(ax, [lx[end], lx[1]], [ly[end], ly[1]]; color = INK_SOFT, linewidth = 2, linestyle = :dash)

    # Wavelength marks: multiples of the step, thinned where the locus crowds, both ends kept
    candidates = findall(w -> w % LABEL_STEP_NM == 0, lwl)
    labeled = Int[]
    for i in candidates
        if isempty(labeled) || hypot(lx[i] - lx[labeled[end]], ly[i] - ly[labeled[end]]) >= LABEL_MIN_GAP
            push!(labeled, i)
        end
    end
    last_i = length(lx)
    if labeled[end] != last_i
        hypot(lx[last_i] - lx[labeled[end]], ly[last_i] - ly[labeled[end]]) < LABEL_MIN_GAP && pop!(labeled)
        push!(labeled, last_i)
    end
    center = (sum(lx) / length(lx), sum(ly) / length(ly))
    for i in labeled
        prev_i, next_i = max(i - 1, 1), min(i + 1, last_i)
        tx, ty = lx[next_i] - lx[prev_i], ly[next_i] - ly[prev_i]
        nx, ny = ty, -tx
        if nx * (lx[i] - center[1]) + ny * (ly[i] - center[2]) < 0
            nx, ny = -nx, -ny
        end
        norm = hypot(nx, ny)
        nx, ny = nx / norm, ny / norm
        lines!(ax, [lx[i], lx[i] + 0.012nx], [ly[i], ly[i] + 0.012ny]; color = INK, linewidth = 2)
        wl_text = @sprintf("%d", lwl[i])
        wl_align = (nx > 0.4 ? :left : nx < -0.4 ? :right : :center, ny > 0.4 ? :bottom : ny < -0.4 ? :top : :center)
        text!(ax, lx[i] + 0.018nx, ly[i] + 0.018ny; text = wl_text, align = wl_align, fontsize = 12, color = INK_SOFT)
        push!(taken, label_box(lx[i] + 0.018nx, ly[i] + 0.018ny, wl_text, (0, 0), wl_align; fs = 12))
        push!(edges, ((lx[i], ly[i]), (lx[i] + 0.012nx, ly[i] + 0.012ny)))
    end
    append!(edges, [((lx[i], ly[i]), (lx[mod1(i + 1, length(lx))], ly[mod1(i + 1, length(lx))])) for i in eachindex(lx)])
end

# Gamut triangles: each in its Imprint color over a contrasting halo, with its share of the outline area
gamut_entries = []
for (i, gname) in enumerate(gamut_names)
    g = gamut_rows[isequal.(gamut_rows[!, NAME], gname), :]
    gx, gy = vcat(g[!, CIE_X], g[1, CIE_X]), vcat(g[!, CIE_Y], g[1, CIE_Y])
    append!(edges, [((gx[k], gy[k]), (gx[k + 1], gy[k + 1])) for k in 1:(length(gx) - 1)])
    style = [:solid, :dash, :dot, :dashdot][mod1(i, 4)]
    lines!(ax, gx, gy; color = INK, linewidth = 7)
    lines!(ax, gx, gy; color = IMPRINT_PALETTE[i], linewidth = 3.5, linestyle = style)
    scatter!(ax, g[!, CIE_X], g[!, CIE_Y]; color = IMPRINT_PALETTE[i], markersize = 13, strokecolor = INK, strokewidth = 2)
    share = has_outline ? @sprintf(" (%.1f %% of visible area)", 100 * polygon_area(g[!, CIE_X], g[!, CIE_Y]) / outline_area) : ""
    push!(gamut_entries, ([LineElement(color = INK, linewidth = 7), LineElement(color = IMPRINT_PALETTE[i], linewidth = 3.5, linestyle = style)], gname * share))
end

# White point and invented samples, labeled beside their marks with a halo for the colored fill
label_style = (fontsize = 13, color = INK, glowcolor = RGBAf(PAGE_BG.r, PAGE_BG.g, PAGE_BG.b, 1.0), glowwidth = 5)
scatter!(ax, white_rows[!, CIE_X], white_rows[!, CIE_Y]; marker = :circle, color = PAGE_BG, markersize = 20, strokecolor = INK, strokewidth = 3)
scatter!(ax, white_rows[!, CIE_X], white_rows[!, CIE_Y]; marker = :cross, color = INK, markersize = 10)
mark_box(x, y) = grow((x, x, y, y), 9)
marks_xy = zip(vcat(gamut_rows[!, CIE_X], white_rows[!, CIE_X]), vcat(gamut_rows[!, CIE_Y], white_rows[!, CIE_Y]))
append!(taken, [mark_box(x, y) for (x, y) in marks_xy])
for r in eachrow(white_rows)
    text!(ax, r[CIE_X], r[CIE_Y]; text = r[NAME], offset = (12, -12), align = (:left, :top), font = :bold, label_style...)
    push!(taken, label_box(r[CIE_X], r[CIE_Y], r[NAME], (12, -12), (:left, :top)))
end
scatter!(ax, sample_rows[!, CIE_X], sample_rows[!, CIE_Y]; marker = :diamond, color = INK, markersize = 16, strokecolor = PAGE_BG, strokewidth = 2)
append!(taken, [mark_box(x, y) for (x, y) in zip(sample_rows[!, CIE_X], sample_rows[!, CIE_Y])])

# Each label takes the spot whose text no line, mark or other label touches (kept 5 px clear of the haloed
# lines), preferring spots close to the mark and leaders that cross few lines; long names may wrap at a space
directions = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1)]
wrap(s) = (sp = findall(' ', s); isempty(sp) ? s : (k = sp[argmin(abs.(sp .- length(s) / 2))]; s[1:(k - 1)] * "\n" * s[(k + 1):end]))
for r in eachrow(sample_rows)
    x, y = r[CIE_X], r[CIE_Y]
    first_side = x > x_max / 2 ? -1 : 1
    obstacles = filter(t -> t != mark_box(x, y), taken)
    best, best_cost = nothing, Inf
    for (label, wrap_cost) in unique([(r[NAME], 0), (wrap(r[NAME]), 15)]), dist in (11, 24, 40, 56, 72, 90), d in directions
        off = d .* dist ./ (abs(d[1]) + abs(d[2]) == 2 ? sqrt(2) : 1)
        al = (d[1] > 0 ? :left : d[1] < 0 ? :right : :center, d[2] > 0 ? :bottom : d[2] < 0 ? :top : :center)
        box = label_box(x, y, label, off, al)
        inside = box[1] > lims.origin[1] && box[2] < lims.origin[1] + lims.widths[1] && box[3] > lims.origin[2] && box[4] < lims.origin[2] + lims.widths[2]
        (inside && !any(e -> segment_hits_box(e..., grow(box, 5)), edges) && !any(t -> boxes_overlap(t, box), obstacles)) || continue
        tip = (clamp(x, box[1], box[2]), clamp(y, box[3], box[4]))
        crossings = count(e -> segments_cross((x, y), tip, e...), edges)
        cost = dist + 40crossings + wrap_cost + (d[1] == first_side ? 0 : 3)
        cost < best_cost && ((best, best_cost) = ((label, off, al, tip), cost))
    end
    label, off, al, tip = something(best, (r[NAME], (11first_side, 0), (first_side > 0 ? :left : :right, :center), (x, y)))
    if hypot(off...) > 11
        # Leader from the edge of the diamond to the near side of the label box
        dx, dy = tip[1] - x, tip[2] - y
        len = hypot(dx, dy)
        len > 12px && lines!(ax, [x + 9px * dx / len, tip[1]], [y + 9px * dy / len, tip[2]]; color = INK_SOFT, linewidth = 1.5)
    end
    text!(ax, x, y; text = label, offset = off, align = al, justification = al[1] == :center ? :center : al[1], label_style...)
    push!(taken, label_box(x, y, label, off, al))
end

# Legend
legend_elements = Any[first.(gamut_entries)...]
legend_labels = String[last.(gamut_entries)...]
if nrow(white_rows) > 0
    push!(legend_elements, [MarkerElement(marker = :circle, color = PAGE_BG, markersize = 18, strokecolor = INK, strokewidth = 3), MarkerElement(marker = :cross, color = INK, markersize = 9)])
    push!(legend_labels, "White point")
end
if nrow(sample_rows) > 0
    push!(legend_elements, MarkerElement(marker = :diamond, color = INK, markersize = 16, strokecolor = PAGE_BG, strokewidth = 2))
    push!(legend_labels, "Light sources (invented values)")
end
if has_outline
    push!(legend_elements, LineElement(color = INK, linewidth = 2.5))
    push!(legend_labels, "Spectral locus (nm)")
    push!(legend_elements, LineElement(color = INK_SOFT, linewidth = 2, linestyle = :dash))
    push!(legend_labels, "Line of purples")
end
axislegend(
    ax, legend_elements, legend_labels;
    position = :rt,
    labelsize = 13,
    labelcolor = INK_SOFT,
    backgroundcolor = ELEVATED_BG,
    framecolor = RGBAf(INK.r, INK.g, INK.b, 0.15),
    patchsize = (40, 20),
    padding = (14, 14, 10, 10),
    margin = (0, 10, 0, 10),
)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
