# anyplot.ai
# column-stratigraphic: Stratigraphic Column with Lithology Patterns
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames
using Random

# --- Theme tokens (Imprint palette, theme-adaptive chrome) ------------------
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED   = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"

# Imprint categorical palette — first series is always brand green
const IMPRINT_PALETTE = [
    colorant"#009E73",  # 1 — brand green
    colorant"#C475FD",  # 2 — lavender
    colorant"#4467A3",  # 3 — blue
    colorant"#BD8233",  # 4 — ochre
    colorant"#AE3030",  # 5 — matte red (deferred semantic anchor — skipped here)
    colorant"#2ABCCD",  # 6 — cyan
    colorant"#954477",  # 7 — rose
    colorant"#99B314",  # 8 — lime
]

const FILL_ALPHA = THEME == "light" ? 0.42 : 0.52
const PATTERN_INK = RGBAf(INK.r, INK.g, INK.b, 0.82)

# Coal is rendered with a theme-stable dark fill so it always reads as
# semantic black/coal (rather than flipping to the near-white INK token in
# dark mode); its cleat partings use a fixed pale stroke that shows on it in
# both themes.
const COAL_FILL  = colorant"#2E2E28"
const COAL_CLEAT = RGBAf(0.80, 0.79, 0.73, 0.65)

# Columns: set these to your table's column names
const TOP       = "Top (m)"          # role: top
const BOTTOM    = "Bottom (m)"       # role: bottom
const LITHOLOGY = "Lithology"        # role: lithology
const FORMATION = "Formation"        # role: formation
const AGE       = "Age"              # role: age

# Constants
const COAL = "Coal"                  # lithology drawn solid dark (semantic black)
# Lithology → FGDC/USGS-style texture; a lithology missing here is drawn as a plain tinted block
const TEXTURE = Dict("Sandstone" => :stipple, "Shale" => :laminae, "Limestone" => :brick,
                     "Siltstone" => :dashes, "Conglomerate" => :clasts,
                     "Dolostone" => :rhombs, COAL => :coal)
const UNCONFORMITY = 120.0           # depth (m) of the unconformity, drawn wavy
const X_RANGE = (0.8, 10.8)          # horizontal layout space for column, labels, legend

# Data: synthetic borehole section, depth increases downward (metres)
Random.seed!(42)
df = DataFrame(
    TOP => [0.0, 24.0, 58.0, 82.0, 120.0, 140.0, 176.0, 200.0, 214.0],
    BOTTOM => [24.0, 58.0, 82.0, 120.0, 140.0, 176.0, 200.0, 214.0, 232.0],
    LITHOLOGY => ["Sandstone", "Shale", "Limestone", "Siltstone", "Conglomerate",
                  "Dolostone", "Sandstone", "Coal", "Shale"],
    FORMATION => ["Aeolian Sand Mbr", "Marl Bay Shale", "Reefal Limestone",
                  "Prodelta Siltstone", "Basal Conglomerate", "Tidal Dolostone",
                  "Fluvial Sandstone", "Cyclothem Coal", "Black Basinal Shale"],
    AGE => ["Neogene", "Paleogene", "Late Cretaceous", "Early Cretaceous",
            "Jurassic", "Triassic", "Permian", "Pennsylvanian", "Mississippian"],
)

# Plot: reads only df and the constants above
rows      = dropmissing(df, [TOP, BOTTOM, LITHOLOGY])
tops      = rows[!, TOP]
bottoms   = rows[!, BOTTOM]
lithology = rows[!, LITHOLOGY]
lith_order = unique(lithology)

# Lithology → fill colour (Imprint order, red kept back; coal reads as semantic black)
lith_color = Dict(l => IMPRINT_PALETTE[mod1(k + (k >= 5), length(IMPRINT_PALETTE))]
                  for (k, l) in enumerate(lith_order))
lith_color[COAL] = COAL_FILL

title_str = "column-stratigraphic · julia · makie · anyplot.ai"
title_sz  = round(Int, 20 * min(1.0, 67 / length(title_str)))

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    backgroundcolor   = PAGE_BG,
    title             = title_str,
    titlesize         = title_sz,
    titlecolor        = INK,
    titlegap          = 14,
    ylabel            = "Depth (m)",
    ylabelsize        = 17,
    ylabelcolor       = INK,
    yticks            = 0:40:ceil(Int, maximum(skipmissing(bottoms))),
    yticklabelsize    = 15,
    yticklabelcolor   = INK_SOFT,
    ytickcolor        = INK_SOFT,
    leftspinecolor    = INK_SOFT,
    topspinevisible   = false,
    rightspinevisible = false,
    bottomspinevisible = false,
    xgridvisible      = false,
    ygridvisible      = false,
)

hidexdecorations!(ax)
xlims!(ax, X_RANGE...)
ylims!(ax, maximum(skipmissing(bottoms)) + 8, minimum(skipmissing(tops)) - 24)   # inverted y: 0 m at top

# Column geometry
const X0 = 2.4
const X1 = 5.0
const X_AGE  = 2.2    # age labels — right-aligned, to the left of the column
const X_FORM = 5.3    # formation labels — left-aligned, to the right of the column

# Legend swatches sit in the same drawing loop as the column layers.
sw_x0 = 8.4
sw_x1 = 9.5
sw_h  = 17.0
legend_y = [6.0 + (k - 1) * 29.0 for k in eachindex(lith_order)]

# Every block: (lithology, x0, x1, top, bottom, stroke around the block)
blocks = [(lithology[i], X0, X1, tops[i], bottoms[i], 0.0) for i in eachindex(tops)]
append!(blocks, [(l, sw_x0, sw_x1, legend_y[k] - sw_h / 2, legend_y[k] + sw_h / 2, 1.2)
                 for (k, l) in enumerate(lith_order)])

# --- Blocks: tinted fill + FGDC/USGS-style lithology texture ----------------
for (lith, x0, x1, ytop, ybot, outline) in blocks
    c     = lith_color[lith]
    fillc = lith == COAL ? RGBAf(c.r, c.g, c.b, 1.0) : RGBAf(c.r, c.g, c.b, FILL_ALPHA)
    poly!(ax, Rect2f(x0, ytop, x1 - x0, ybot - ytop);
          color = fillc, strokecolor = INK_SOFT, strokewidth = outline)

    w  = x1 - x0
    h  = ybot - ytop
    px = w * 0.05

    texture = get(TEXTURE, lith, :plain)

    if texture == :stipple
        # stipple dots
        n = clamp(round(Int, w * h * 0.55), 12, 360)
        scatter!(ax, x0 .+ px .+ rand(n) .* (w - 2px), ytop .+ rand(n) .* h;
                 marker = :circle, markersize = 2.6, color = PATTERN_INK, strokewidth = 0)

    elseif texture == :laminae
        # fine continuous laminae
        segs = Point2f[]
        yy = ytop + 4.0
        while yy < ybot - 0.5
            push!(segs, Point2f(x0 + px, yy), Point2f(x1 - px, yy))
            yy += 4.6
        end
        linesegments!(ax, segs; color = PATTERN_INK, linewidth = 0.8)

    elseif texture == :brick
        # brick: horizontal courses + staggered vertical joints
        bh = 7.5
        bw = w / 4
        segs = Point2f[]
        yy = ytop
        while yy <= ybot + 0.01
            push!(segs, Point2f(x0, min(yy, ybot)), Point2f(x1, min(yy, ybot)))
            yy += bh
        end
        yy = ytop
        row = 0
        while yy < ybot - 0.5
            xx = x0 + (isodd(row) ? bw / 2 : 0.0)
            while xx <= x1 + 0.01
                push!(segs, Point2f(xx, yy), Point2f(xx, min(yy + bh, ybot)))
                xx += bw
            end
            yy += bh
            row += 1
        end
        linesegments!(ax, segs; color = PATTERN_INK, linewidth = 0.9)

    elseif texture == :dashes
        # broken, staggered dashes
        dyl = 6.0
        dl  = w / 6
        gap = dl * 0.7
        segs = Point2f[]
        yy = ytop + dyl
        row = 0
        while yy < ybot - 0.5
            xx = x0 + px + (isodd(row) ? (dl + gap) / 2 : 0.0)
            while xx < x1 - px
                push!(segs, Point2f(xx, yy), Point2f(min(xx + dl, x1 - px), yy))
                xx += dl + gap
            end
            yy += dyl
            row += 1
        end
        linesegments!(ax, segs; color = PATTERN_INK, linewidth = 1.0)

    elseif texture == :clasts
        # scattered clasts (open circles of varying size) over a faint matrix
        n = clamp(round(Int, w * h * 0.10), 5, 70)
        scatter!(ax, x0 .+ 1.5px .+ rand(n) .* (w - 3px), ytop .+ 0.06h .+ rand(n) .* (h * 0.88);
                 marker = :circle, markersize = 8.0 .+ rand(n) .* 12.0,
                 color = RGBAf(0, 0, 0, 0), strokecolor = PATTERN_INK, strokewidth = 1.2)
        nm = clamp(round(Int, w * h * 0.18), 8, 120)
        scatter!(ax, x0 .+ px .+ rand(nm) .* (w - 2px), ytop .+ rand(nm) .* h;
                 marker = :circle, markersize = 1.4, color = PATTERN_INK, strokewidth = 0)

    elseif texture == :rhombs
        # rhombic texture: staggered open diamonds
        dx = w / 4
        dy = 9.0
        cx = Float64[]
        cy = Float64[]
        yy = ytop + dy / 2
        row = 0
        while yy < ybot - dy / 4
            xx = x0 + dx / 2 + (isodd(row) ? dx / 2 : 0.0)
            while xx < x1 - dx / 4
                push!(cx, xx)
                push!(cy, yy)
                xx += dx
            end
            yy += dy
            row += 1
        end
        scatter!(ax, cx, cy; marker = :diamond, markersize = 11,
                 color = RGBAf(0, 0, 0, 0), strokecolor = PATTERN_INK, strokewidth = 1.0)

    elseif texture == :coal
        # solid block already filled; add a few light cleat partings
        segs = Point2f[]
        for f in (0.3, 0.55, 0.78)
            push!(segs, Point2f(x0 + px, ytop + f * h), Point2f(x1 - px, ytop + f * h))
        end
        linesegments!(ax, segs; color = COAL_CLEAT, linewidth = 1.2)
    end
end

# --- Layer boundaries (solid) + wavy unconformities -------------------------
unconf = filter(d -> d == UNCONFORMITY, tops)
boundary_segs = Point2f[]
for d in unique(vcat(tops, bottoms[end]))
    d in unconf && continue
    push!(boundary_segs, Point2f(X0, d), Point2f(X1, d))
end
linesegments!(ax, boundary_segs; color = INK_SOFT, linewidth = 1.6)

wx = collect(range(X0, X1, length = 90))
for d in unconf
    wy = d .+ 2.6 .* sin.((wx .- X0) .* (2π * 3 / (X1 - X0)))
    lines!(ax, wx, wy; color = INK_SOFT, linewidth = 2.4)

    # Annotation: a thin leader carries the label clear of the column edge
    lines!(ax, [X1, 7.0], [d, d]; color = INK_MUTED, linewidth = 1.0, linestyle = :dot)
    text!(ax, 7.1, d; text = "unconformity",
          align = (:left, :center), color = INK_MUTED, fontsize = 13.5)
end

# Column outline (left/right edges)
lines!(ax, [X0, X0], [minimum(skipmissing(tops)), maximum(skipmissing(bottoms))]; color = INK_SOFT, linewidth = 1.6)
lines!(ax, [X1, X1], [minimum(skipmissing(tops)), maximum(skipmissing(bottoms))]; color = INK_SOFT, linewidth = 1.6)

# --- Age (left) and formation (right) labels --------------------------------
for i in eachindex(tops)
    ymid = (tops[i] + bottoms[i]) / 2
    text!(ax, X_AGE, ymid; text = coalesce(rows[i, AGE], ""),
          align = (:right, :center), color = INK_SOFT, fontsize = 15)
    label = string(coalesce(rows[i, FORMATION], ""), "\n", round(Int, tops[i]), "–", round(Int, bottoms[i]), " m")
    text!(ax, X_FORM, ymid; text = label,
          align = (:left, :center), color = INK, fontsize = 15)
end

# --- Lithology legend labels (swatches are drawn with the blocks) ------------
text!(ax, sw_x0, -14.0; text = LITHOLOGY, align = (:left, :center),
      color = INK, fontsize = 16)
for (k, lith) in enumerate(lith_order)
    text!(ax, sw_x1 + 0.15, legend_y[k]; text = lith,
          align = (:left, :center), color = INK_SOFT, fontsize = 15)
end

# --- Save -------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
