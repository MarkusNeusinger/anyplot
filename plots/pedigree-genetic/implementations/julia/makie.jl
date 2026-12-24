# anyplot.ai
# pedigree-genetic: Pedigree Chart for Genetic Inheritance
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: 86/100 | Created: 2026-12-23

using CairoMakie
using Colors
using DataFrames

# Theme tokens
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const BRAND = colorant"#009E73"  # Imprint palette position 1 — the one data colour: the affected fill

# Constants
const MALE, FEMALE, UNKNOWN = "male", "female", "unknown"  # the spec's sex codes
const SYMBOL = Dict(MALE => :rect, FEMALE => :circle, UNKNOWN => :diamond)
const SEX_LABEL = Dict(MALE => "Stallion (male)", FEMALE => "Mare (female)", UNKNOWN => "Sex unknown")
const NUMERALS = [(10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]

to_roman(n) = n == 0 ? "" : (p = first(t for t in NUMERALS if t[1] <= n); p[2] * to_roman(n - p[1]))

# Columns: set these to your table's column names
const PERSON = "Horse"          # role: person_id
const FATHER = "Sire"           # role: father_id
const MOTHER = "Dam"            # role: mother_id
const SEX = "Sex"               # role: sex
const AFFECTED = "Grey coat"    # role: affected
const DECEASED = "Deceased"     # role: deceased
const PROBAND = "Proband"       # role: proband

# Data: replace this block with your own table, for example df = CSV.read("pedigree.csv", DataFrame)
# A show-jumping horse line in which the grey coat, a fully penetrant dominant trait, is traced
df = DataFrame(
    PERSON => ["I-1", "I-2",
               "II-1", "II-2", "II-3", "II-4", "II-5", "II-6",
               "III-1", "III-2", "III-3", "III-4", "III-5", "III-6", "III-7", "III-8", "III-9",
               "IV-1", "IV-2", "IV-3", "IV-4", "IV-5"],
    FATHER => ["", "",
               "", "I-1", "I-1", "", "I-1", "",
               "", "II-1", "II-1", "II-1", "II-3", "II-3", "II-5", "II-5", "",
               "III-1", "III-1", "III-1", "III-8", "III-8"],
    MOTHER => ["", "",
               "", "I-2", "I-2", "", "I-2", "",
               "", "II-2", "II-2", "II-2", "II-4", "II-4", "II-6", "II-6", "",
               "III-2", "III-2", "III-2", "III-9", "III-9"],
    SEX => ["male", "female",
            "male", "female", "male", "female", "male", "female",
            "male", "female", "male", "female", "male", "female", "female", "male", "female",
            "male", "female", "female", "male", "female"],
    AFFECTED => [true, false,
                 false, true, false, false, true, false,
                 false, true, false, true, false, false, false, true, false,
                 true, false, true, false, true],
    DECEASED => [true, true,
                 true, false, false, false, false, false,
                 false, false, false, false, false, false, false, false, false,
                 false, false, false, false, false],
    PROBAND => [false, false,
                false, false, false, false, false, false,
                false, false, false, false, false, false, false, true, false,
                false, false, false, false, false],
)

# Plot: reads only df and the constants above
ids = String.(coalesce.(df[!, PERSON], ""))
father = String.(coalesce.(df[!, FATHER], ""))
mother = String.(coalesce.(df[!, MOTHER], ""))
sex = [s in keys(SYMBOL) ? s : UNKNOWN for s in lowercase.(String.(coalesce.(df[!, SEX], UNKNOWN)))]
affected = Bool.(coalesce.(df[!, AFFECTED], false))
deceased = Bool.(coalesce.(df[!, DECEASED], false))
proband = Bool.(coalesce.(df[!, PROBAND], false))

# Couples follow from shared children; each person has at most one partner
row_of = Dict(ids[i] => i for i in eachindex(ids))
couples = unique([(row_of[father[i]], row_of[mother[i]]) for i in eachindex(ids)
                  if haskey(row_of, father[i]) && haskey(row_of, mother[i])])
couple_of = Dict(p => c for c in couples for p in c)
partner = Dict(p => (p == c[1] ? c[2] : c[1]) for (p, c) in couple_of)
children = Dict(c => [i for i in eachindex(ids)
                      if get(row_of, father[i], 0) == c[1] && get(row_of, mother[i], 0) == c[2]] for c in couples)
parents_of = Dict(i => c for (c, kids) in children for i in kids)

# Generations follow from descent: a child sits one row below its parents, a partner in the row of the other
gen = ones(Int, length(ids))
for _ in eachindex(ids)
    for i in eachindex(ids)
        haskey(parents_of, i) && (gen[i] = maximum(gen[collect(parents_of[i])]) + 1)
        haskey(partner, i) && !haskey(parents_of, i) && (gen[i] = gen[partner[i]])
    end
end
generations = sort(unique(gen))
rows = [findall(==(g), gen) for g in generations]  # row order is the table's order, as the IDs number it
pos = zeros(Int, length(ids))
for row in rows
    pos[row] .= eachindex(row)
end

# Layout: a person keeps the order of the row; children centre under their parents and
# parents over their children, with at least one unit between neighbours in a row
x = Float64.(pos)
for _ in 1:6
    for (pass, order) in ((:down, rows), (:up, reverse(rows)))
        for row in order
            want = copy(x)
            for i in row
                if pass == :down && haskey(parents_of, i)
                    f, m = parents_of[i]
                    kids = children[(f, m)]
                    want[i] = (x[f] + x[m]) / 2 + findfirst(==(i), kids) - (length(kids) + 1) / 2
                elseif pass == :up && haskey(couple_of, i)
                    c = couple_of[i]
                    want[i] = sum(x[children[c]]) / length(children[c]) + (i == c[1] ? -0.5 : 0.5)
                end
            end
            for i in row
                if !haskey(parents_of, i) && haskey(partner, i) && haskey(parents_of, partner[i]) && pass == :down
                    want[i] = want[partner[i]] + (i == couple_of[i][1] ? -1.0 : 1.0)  # the father stands left
                end
            end
            left = [want[i] for i in row]
            right = copy(left)
            for k in 2:length(row)
                left[k] = max(left[k], left[k - 1] + 1)
            end
            for k in (length(row) - 1):-1:1
                right[k] = min(right[k], right[k + 1] - 1)
            end
            x[row] .= (left .+ right) ./ 2
        end
    end
end
x .-= minimum(x)
y = [-(findfirst(==(g), generations) - 1) * 1.0 for g in gen]

# Pedigree lines: mating line, drop to the sibship line, short drop to each child
mating = Point2f[]
descent = Point2f[]
for ((f, m), kids) in children
    push!(mating, Point2f(x[f], y[f]), Point2f(x[m], y[m]))
    mid = (x[f] + x[m]) / 2
    sib_y = y[f] - 0.5
    push!(descent, Point2f(mid, y[f]), Point2f(mid, sib_y))
    push!(descent, Point2f(min(mid, minimum(x[kids])), sib_y), Point2f(max(mid, maximum(x[kids])), sib_y))
    for k in kids
        push!(descent, Point2f(x[k], sib_y), Point2f(x[k], y[k]))
    end
end

title = "Grey Coat in a Show-Jumping Line · pedigree-genetic · julia · makie · anyplot.ai"
fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)
ax = Axis(
    fig[1, 1];
    title = title,
    titlesize = round(Int, 20 * min(1.0, 67 / length(title))),
    titlecolor = INK,
    titlegap = 18,
    ylabel = "Generation",
    ylabelsize = 14,
    ylabelcolor = INK,
    yticks = ([-(k - 1) * 1.0 for k in eachindex(generations)],
              to_roman.(eachindex(generations))),
    yticklabelsize = 18,
    yticklabelcolor = INK,
    yticksvisible = false,
    xticksvisible = false,
    xticklabelsvisible = false,
    backgroundcolor = PAGE_BG,
    leftspinevisible = false,
    rightspinevisible = false,
    topspinevisible = false,
    bottomspinevisible = false,
    xgridvisible = false,
    ygridvisible = false,
)

linesegments!(ax, mating; color = INK_SOFT, linewidth = 2.5)
linesegments!(ax, descent; color = INK_SOFT, linewidth = 2.5)

markersize = 44
scatter!(ax, x, y;
         marker = [SYMBOL[s] for s in sex],
         markersize = [s == UNKNOWN ? markersize * 1.15 : markersize for s in sex],
         color = [a ? BRAND : PAGE_BG for a in affected],
         strokecolor = INK, strokewidth = 2.5)

dead = findall(deceased)
scatter!(ax, x[dead], y[dead]; marker = :rect, markersize = Vec2f(3.5, markersize * 1.8),
         rotation = -π / 4, color = INK)

text!(ax, x, y; text = string.(pos), align = (:center, :top), offset = (0, -30),
      fontsize = 14, color = INK_SOFT)

pro = findall(proband)
isempty(pro) || arrows2d!(ax, x[pro] .- 0.62, y[pro] .- 0.36, fill(0.36, length(pro)), fill(0.21, length(pro));
                          shaftwidth = 3, tipwidth = 16, tiplength = 16, color = INK)

xlims!(ax, -0.9, maximum(x) + 0.6)
ylims!(ax, minimum(y) - 0.55, 0.4)

# Legend: every marking in use
present = [s for s in (MALE, FEMALE, UNKNOWN) if s in sex]
open_sym(s) = MarkerElement(marker = SYMBOL[s], color = PAGE_BG, strokecolor = INK, strokewidth = 2, markersize = 22)
elements = Any[open_sym(s) for s in present]
labels = [SEX_LABEL[s] for s in present]
push!(elements, MarkerElement(marker = :rect, color = BRAND, strokecolor = INK, strokewidth = 2, markersize = 20))
push!(labels, "$(AFFECTED) (affected)")
push!(elements, open_sym(present[1]))
push!(labels, "Not affected")
if any(deceased)
    push!(elements, [open_sym(present[1]),
                     LineElement(points = Point2f[(0.12, 0.12), (0.88, 0.88)], color = INK, linewidth = 2.5)])
    push!(labels, DECEASED)
end
if any(proband)
    push!(elements, [LineElement(points = Point2f[(0.1, 0.15), (0.72, 0.72)], color = INK, linewidth = 3),
                     MarkerElement(marker = :utriangle, rotation = -π / 4, markersize = 14, color = INK,
                                   points = Point2f[(0.8, 0.8)])])
    push!(labels, "$(PROBAND) (first studied)")
end
Legend(fig[1, 2], elements, labels;
       framevisible = true, framecolor = INK_SOFT, backgroundcolor = ELEVATED_BG,
       labelcolor = INK, labelsize = 14, patchsize = (30, 30), rowgap = 8, padding = (14, 14, 12, 12),
       valign = :center)
colgap!(fig.layout, 1, 30)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
