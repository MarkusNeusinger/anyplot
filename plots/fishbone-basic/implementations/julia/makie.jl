# anyplot.ai
# fishbone-basic: Fishbone Diagram for Root Cause Analysis (Ishikawa)
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: 88/100 | Created: 2026-12-22

using CairoMakie
using Colors
using DataFrames

# Theme tokens
const THEME = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const ELEVATED_BG = THEME == "light" ? colorant"#FFFDF6" : colorant"#242420"
const INK = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# Imprint palette: all eight positions, one per category bone in order
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Constants
const PROBLEM = "Medication errors on ward 4B"  # the effect at the head: set this to your problem statement
const LEAN = 0.5       # horizontal run of a bone per unit of height, leaning away from the head
const ROW = 44.0      # vertical room per rib label, in layout units (1 unit = 1 px at full text size)
const CHAR_W = 0.56    # average glyph width as a share of the font size
textw(s, fs) = length(s) * fs * CHAR_W

# Columns: set these to your table's column names
const CATEGORY = "Category"     # role: category
const CAUSE = "Cause"           # role: cause
const SUB_CAUSE = "Sub-cause"   # role: sub_cause

# Data: replace this block with your own table, for example df = CSV.read("causes.csv", DataFrame)
df = DataFrame(
    CATEGORY => [
        "Staff", "Staff", "Staff",
        "Procedures", "Procedures", "Procedures", "Procedures",
        "Equipment", "Equipment",
        "Medication supply", "Medication supply", "Medication supply",
        "Environment", "Environment", "Environment",
        "Communication", "Communication", "Communication",
    ],
    CAUSE => [
        "Fatigue on night shifts", "New agency nurses", "Dose calculation slips",
        "Rushed shift handover", "Verbal orders accepted", "Outdated dosing chart", "Unclear PRN rules",
        "Infusion pump alarms ignored", "Barcode scanner offline",
        "Look-alike packaging", "Stock-outs force substitutes", "Unlabelled syringes",
        "Frequent interruptions", "Poor light in prep room", "Crowded medication room",
        "Illegible prescriptions", "Allergy info not shared", "Language barriers",
    ],
    SUB_CAUSE => [
        "12-hour rotations", missing, "No independent double-check",
        "No handover checklist", missing, missing, missing,
        "Alarm fatigue", "Weak Wi-Fi in east wing",
        "Same supplier label design", missing, missing,
        "Phone at the med station", missing, missing,
        missing, "Separate record systems", missing,
    ],
)

# Plot: reads only df and the constants above
CAUSE_FS, SUB_FS, CAT_FS, HEAD_FS = 17.0, 15.0, 19.0, 20.0
RIB, TWIG_AT, TWIG = 34.0, 16.0, 22.0
categories = unique(df[!, CATEGORY])
has_sub(v) = !ismissing(v) && !isempty(strip(string(v)))

# Rows of each bone, its height and the widest label that must fit between two bones
bone_rows = [df[isequal.(df[!, CATEGORY], c), :] for c in categories]
n_slots = [nrow(r) + count(has_sub, r[!, SUB_CAUSE]) for r in bone_rows]
bone_h = 25 .+ n_slots .* ROW .+ 15
cause_extent = maximum(RIB + 8 + textw(string(c), CAUSE_FS) for c in df[!, CAUSE])
sub_extent = maximum((TWIG_AT + TWIG + 6 + textw(string(s), SUB_FS) for s in df[!, SUB_CAUSE] if has_sub(s)); init = 0.0)
cat_extent = maximum(textw(string(c), CAT_FS) for c in categories)
spacing = max(cause_extent, sub_extent, cat_extent) + 50

# Head box with the problem statement, wrapped to short lines
words = split(PROBLEM)
head_lines = [String(words[1])]
for w in words[2:end]
    if length(head_lines[end]) + 1 + length(w) <= 18
        head_lines[end] *= " " * w
    else
        push!(head_lines, String(w))
    end
end
head_w = maximum(textw(l, HEAD_FS) for l in head_lines) + 44
head_h = length(head_lines) * HEAD_FS * 1.35 + 30

# Bones: opposite pairs share a joint on the spine, column 1 nearest the head
joint_x = [-60 - (cld(i, 2) - 1) * spacing for i in eachindex(categories)]
side = [isodd(i) ? 1.0 : -1.0 for i in eachindex(categories)]
tail_x = minimum(joint_x) - 70

# Layout extents set the limits; text shrinks when the layout outgrows the canvas
x_min = minimum(joint_x[i] - bone_h[i] * LEAN - max(cause_extent, sub_extent, cat_extent / 2) for i in eachindex(categories))
y_top = maximum(bone_h) + 20 + CAT_FS
x_lo, x_hi = min(x_min, tail_x) - 20, head_w + 20
k = min(1.0, 1540 / (x_hi - x_lo), 790 / (2 * y_top))

fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)
ax = Axis(
    fig[1, 1];
    title = "fishbone-basic · julia · makie · anyplot.ai",
    titlesize = 20,
    titlecolor = INK,
    backgroundcolor = PAGE_BG,
    autolimitaspect = 1,
)
hidedecorations!(ax)
hidespines!(ax)

# Spine and head
lines!(ax, [tail_x, 0.0], [0.0, 0.0]; color = INK, linewidth = 6)
poly!(ax, Rect(0.0, -head_h / 2, head_w, head_h); color = ELEVATED_BG, strokecolor = INK, strokewidth = 3)
text!(ax, head_w / 2, 0.0; text = join(head_lines, "\n"), align = (:center, :center),
      fontsize = HEAD_FS * k, font = :bold, color = INK, lineheight = 1.2)

for (i, rows) in enumerate(bone_rows)
    color = IMPRINT_PALETTE[i]
    s, h, x0 = side[i], bone_h[i], joint_x[i]
    tip_x = x0 - h * LEAN
    lines!(ax, [x0, tip_x], [0.0, s * h]; color = color, linewidth = 5)
    text!(ax, tip_x, s * (h + 12); text = string(categories[i]),
          align = (:center, s > 0 ? :bottom : :top), fontsize = CAT_FS * k, font = :bold, color = INK)

    ribs = Point2f[]
    cause_pos, cause_txt, sub_pos, sub_txt = Point2f[], String[], Point2f[], String[]
    slot = 0
    for r in eachrow(rows)
        y = h - 25 - slot * ROW
        xb = x0 - y * LEAN
        push!(ribs, Point2f(xb, s * y), Point2f(xb - RIB, s * y))
        push!(cause_pos, Point2f(xb - RIB - 8, s * y))
        push!(cause_txt, string(r[CAUSE]))
        slot += 1
        if has_sub(r[SUB_CAUSE])
            ys = h - 25 - slot * ROW
            xt = xb - TWIG_AT
            push!(ribs, Point2f(xt, s * y), Point2f(xt, s * ys), Point2f(xt, s * ys), Point2f(xt - TWIG, s * ys))
            push!(sub_pos, Point2f(xt - TWIG - 6, s * ys))
            push!(sub_txt, string(r[SUB_CAUSE]))
            slot += 1
        end
    end
    linesegments!(ax, ribs; color = color, linewidth = 2.5)
    text!(ax, cause_pos; text = cause_txt, align = (:right, :center), fontsize = CAUSE_FS * k, color = INK)
    isempty(sub_txt) || text!(ax, sub_pos; text = sub_txt, align = (:right, :center),
                              fontsize = SUB_FS * k, font = :italic, color = INK_SOFT)
end

limits!(ax, x_lo, x_hi, -y_top, y_top)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
