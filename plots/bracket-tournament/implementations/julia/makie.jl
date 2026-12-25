# anyplot.ai
# bracket-tournament: Knockout Tournament Bracket with Scores and the Champion's Path
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: pending | Created: 2026-12-25

using CairoMakie
using Colors
using DataFrames

# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
const THEME       = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED   = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"

# Imprint palette: the bracket uses only position 1 (brand green) for the champion's path
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]
const BRAND = IMPRINT_PALETTE[1]

# Constants: canvas and type sizes of the bracket, in figure pixels
const AX_W = 1540
const AX_H = 800
const HEADER_H = 34
const NAME_SIZE = 15
const NOTE_SIZE = 12
const CHAR_W = 0.6 * NAME_SIZE  # width of one bold character, for sizing the slots
const ROUND_NAMES = Dict(2 => "Final", 4 => "Semifinals", 8 => "Quarterfinals")  # by teams left

# Columns: set these to your table's column names
const ROUND = "Round"                     # role: round
const MATCH = "Match"                     # role: match
const TEAM_A = "Upper school"             # role: team_a
const TEAM_B = "Lower school"             # role: team_b
const SCORE_A = "Upper score (points)"    # role: score_a
const SCORE_B = "Lower score (points)"    # role: score_b
const WINNER = "Winner"                   # role: winner
const TIEBREAK = "Tiebreak"               # role: tiebreak
const SEED_A = "Upper seed"               # role: seed_a
const SEED_B = "Lower seed"               # role: seed_b

# Data: replace this block with your own table, for example df = CSV.read("bracket.csv", DataFrame)
df = DataFrame(
    ROUND => [1, 1, 1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 4],
    MATCH => [1, 2, 3, 4, 5, 6, 7, 8, 1, 2, 3, 4, 1, 2, 1],
    TEAM_A => ["Ashcombe Grammar", "Thornwick College", "Kingsmere Academy", "Northgate Lyceum",
               "Oakhurst Gymnasium", "Marlow Hill School", "Pinecrest Institute", "Calder Valley High",
               "Ashcombe Grammar", "Kingsmere Academy", "Westbury Prep", "Pinecrest Institute",
               "Ashcombe Grammar", "Marlow Hill School", "Ashcombe Grammar"],
    TEAM_B => ["Fernvale High", "Holloway Park School", "Larchfield Collegiate", "Riverton Day School",
               "Westbury Prep", "Elmstead Academy", "Ravensworth College", "Quillmoor School",
               "Holloway Park School", "Northgate Lyceum", "Marlow Hill School", "Calder Valley High",
               "Northgate Lyceum", "Calder Valley High", "Calder Valley High"],
    SCORE_A => [420, 260, 310, 345, 205, 385, 275, 360, 330, 270, 290, 225, 365, 280, 295],
    SCORE_B => [135, 260, 285, 190, 240, 150, 230, 175, 215, 305, 290, 340, 250, 310, 320],
    WINNER => ["Ashcombe Grammar", "Holloway Park School", "Kingsmere Academy", "Northgate Lyceum",
               "Westbury Prep", "Marlow Hill School", "Pinecrest Institute", "Calder Valley High",
               "Ashcombe Grammar", "Northgate Lyceum", "Marlow Hill School", "Calder Valley High",
               "Ashcombe Grammar", "Calder Valley High", "Calder Valley High"],
    TIEBREAK => ["", "tiebreak question 0–10", "", "", "", "", "", "",
                 "", "", "tiebreak question 0–10", "", "", "", ""],
    SEED_A => [1, 8, 5, 4, 6, 3, 7, 2, 1, 5, 11, 7, 1, 3, 1],
    SEED_B => [16, 9, 12, 13, 11, 14, 10, 15, 9, 4, 3, 2, 4, 2, 2],
)

# Plot: reads only df and the constants above
label(v) = ismissing(v) ? "" : string(v)

bracket = dropmissing(df, [ROUND, MATCH])
round_levels = sort(unique(bracket[!, ROUND]))
rounds = [findfirst(==(v), round_levels) for v in bracket[!, ROUND]]
matches = ceil.(Int, bracket[!, MATCH])
n_rounds = length(round_levels)
n_leaves = max(2^(n_rounds - 1), maximum(matches .* 2 .^ (rounds .- 1)))
leaf_pitch = (AX_H - HEADER_H) / n_leaves
slot_h = min(30.0, 0.32 * leaf_pitch)
names_all = vcat(label.(bracket[!, TEAM_A]), label.(bracket[!, TEAM_B]))
n_teams = length(unique(filter(!isempty, names_all)))
score_w = CHAR_W * maximum(length.(vcat(label.(bracket[!, SCORE_A]), label.(bracket[!, SCORE_B]))))
seed_w = 2.2 * 0.8 * CHAR_W
slot_w = 10 + seed_w + 6 + CHAR_W * maximum(length.(names_all)) + 14 + score_w + 10
pitch = (AX_W - slot_w) / n_rounds

# Layout: the column from the round, the height from the match, each match centered on its two feeders
col_x(r) = (r - 1) * pitch
match_y(r, m) = HEADER_H + (m - 0.5) * 2^(r - 1) * leaf_pitch

final_row = findfirst(==(n_rounds), rounds)
champion = label(bracket[final_row, WINNER])

fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)
Label(fig[1, 1], "bracket-tournament · julia · makie · anyplot.ai";
      fontsize = 20, color = INK, font = :bold, halign = :left, padding = (8, 0, 0, 0))
Label(fig[2, 1], "Regional schools quiz bowl, $(n_teams) teams · scores are quiz points; a level score is settled by a tiebreak question";
      fontsize = 14, color = INK_SOFT, halign = :left, padding = (8, 0, 0, 0))
ax = Axis(fig[3, 1]; width = AX_W, height = AX_H, backgroundcolor = PAGE_BG)
hidedecorations!(ax)
hidespines!(ax)
limits!(ax, -4, AX_W + 4, AX_H, 0)  # y grows downward, so match 1 stands at the top
rowgap!(fig.layout, 1, 4)
rowgap!(fig.layout, 2, 6)

# Round names sit just above the first row of boxes, the same grey for every column
header_y = match_y(1, 1) - slot_h - 12
for r in 1:n_rounds
    left = 2^(n_rounds - r + 1)
    text!(ax, col_x(r) + slot_w / 2, header_y; text = get(ROUND_NAMES, left, "Round of $left"), align = (:center, :center),
          fontsize = 16, font = :bold, color = INK_SOFT)
end
text!(ax, col_x(n_rounds + 1) + slot_w / 2, header_y; text = "Champion",
      align = (:center, :center), fontsize = 16, font = :bold, color = INK_SOFT)

# Connecting lines: from where a match's slots meet to the middle of the slot its winner fills
grey_path = Point2f[]
green_path = Point2f[]
for i in eachindex(rounds)
    r, m = rounds[i], matches[i]
    r == n_rounds && continue
    yc = match_y(r, m)
    yt = match_y(r + 1, cld(m, 2)) + (isodd(m) ? -slot_h / 2 : slot_h / 2)
    x0 = col_x(r) + slot_w
    xm = x0 + (pitch - slot_w) / 2
    x1 = col_x(r + 1)
    path = label(bracket[i, WINNER]) == champion ? green_path : grey_path
    append!(path, [Point2f(x0, yc), Point2f(xm, yc), Point2f(xm, yt), Point2f(x1, yt), Point2f(NaN, NaN)])
end
lines!(ax, grey_path; color = INK_MUTED, linewidth = 1.6, joinstyle = :miter)

# Slots: two equal boxes per match, name on the left, score on the right
slot_rects = Rect2f[]
champ_rects = Rect2f[]
labels = (pos = Point2f[], txt = String[], align = Tuple{Symbol, Symbol}[], size = Float64[],
          font = Symbol[], color = RGB{Float64}[])
add_label!(p, t, a, s, f, c) = (push!(labels.pos, p); push!(labels.txt, t); push!(labels.align, a);
                                push!(labels.size, s); push!(labels.font, f); push!(labels.color, c))
for i in eachindex(rounds)
    r, m = rounds[i], matches[i]
    x, yc = col_x(r), match_y(r, m)
    win_name = label(bracket[i, WINNER])
    for (team, score, seed, top) in ((TEAM_A, SCORE_A, SEED_A, yc - slot_h), (TEAM_B, SCORE_B, SEED_B, yc))
        name = label(bracket[i, team])
        rect = Rect2f(x, top, slot_w, slot_h)
        push!(slot_rects, rect)
        name == champion && push!(champ_rects, rect)
        ink, weight = name == win_name ? (INK, :bold) : (INK_MUTED, :regular)
        ymid = top + slot_h / 2
        seed_txt = label(bracket[i, seed])
        isempty(seed_txt) || add_label!(Point2f(x + 10 + seed_w, ymid), seed_txt, (:right, :center),
                                        0.8 * NAME_SIZE, :regular, INK_SOFT)
        add_label!(Point2f(x + 10 + seed_w + 6, ymid), name, (:left, :center), NAME_SIZE, weight, ink)
        add_label!(Point2f(x + slot_w - 10, ymid), label(bracket[i, score]), (:right, :center), NAME_SIZE, weight, ink)
    end
    note = label(bracket[i, TIEBREAK])
    if isequal(bracket[i, SCORE_A], bracket[i, SCORE_B]) && !isempty(note)
        add_label!(Point2f(x + slot_w, yc + slot_h + 4), note, (:right, :top), NOTE_SIZE, :italic, INK_SOFT)
    end
end
poly!(ax, slot_rects; color = ELEVATED_BG, strokecolor = INK_MUTED, strokewidth = 1.2)
for f in unique(labels.font)
    k = labels.font .== f
    text!(ax, labels.pos[k]; text = labels.txt[k], align = labels.align[k], fontsize = labels.size[k],
          font = f, color = labels.color[k])
end

# Champion's path: its slot in every match, the lines between them, and the champion's box
yf = match_y(n_rounds, matches[final_row])
xf = col_x(n_rounds) + slot_w
xb = col_x(n_rounds + 1)
append!(green_path, [Point2f(xf, yf), Point2f(xb, yf)])
lines!(ax, green_path; color = BRAND, linewidth = 3.2, joinstyle = :miter)
poly!(ax, champ_rects; color = :transparent, strokecolor = BRAND, strokewidth = 3.2)
poly!(ax, Rect2f(xb, yf - slot_h, slot_w, 2 * slot_h);
      color = RGBAf(BRAND.r, BRAND.g, BRAND.b, 0.14), strokecolor = BRAND, strokewidth = 3.2)
text!(ax, xb + slot_w / 2, yf; text = champion, align = (:center, :center),
      fontsize = 18, font = :bold, color = INK)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
