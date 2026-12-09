# anyplot.ai
# barcode-ean13: EAN-13 Barcode
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors

# --- Theme tokens -----------------------------------------------------------
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# A real EAN-13 needs a light quiet zone to stay scannable, so the label
# stock and bar ink are fixed rather than theme-adaptive — like a printed
# barcode photographed on a page, this "data" doesn't flip with the theme.
const LABEL_BG   = colorant"#FBF9F2"
const BAR_INK    = colorant"#15130F"
const PAPER_TEXT = colorant"#4A4A44"  # fixed muted ink for text on the paper card

# Constants
# 7-module digit patterns: L (left, odd parity), G (left, even parity), R (right)
const L_CODE = ["0001101", "0011001", "0010011", "0111101", "0100011",
                "0110001", "0101111", "0111011", "0110111", "0001011"]
const G_CODE = ["0100111", "0110011", "0011011", "0100001", "0011101",
                "0111001", "0000101", "0010001", "0001001", "0010111"]
const R_CODE = ["1110010", "1100110", "1101100", "1000010", "1011100",
                "1001110", "1010000", "1000100", "1001000", "1110100"]

# Which of the 6 left digits use L vs. G code, keyed by the leading digit
const PARITY = Dict(
    0 => "LLLLLL", 1 => "LLGLGG", 2 => "LLGGLG", 3 => "LLGGGL", 4 => "LGLLGG",
    5 => "LGGLLG", 6 => "LGGGLL", 7 => "LGLGLG", 8 => "LGLGGL", 9 => "LGGLGL",
)

const START_GUARD  = "101"
const CENTER_GUARD = "01010"
const END_GUARD    = "101"
const QUIET        = 9      # quiet-zone module widths (spec minimum on each side)
const BAR_H        = 70.0   # data-bar height, in module-width units
const GUARD_H      = 75.0   # guard bars run 5 modules deeper than data bars (GS1 spec)

# Data: replace the code below with your own 12 or 13 digit string
# GS1 prefix "400" identifies Germany; the remaining digits are a
# manufacturer reference, product reference, and check digit.
code   = "4006381333931"
digits = [parse(Int, c) for c in code[1:12]]

# The check digit is always recomputed from the first 12 digits (odd
# positions x1, even positions x3, mod 10), so a 12-digit input works too.
odd_sum  = sum(digits[i] for i in 1:2:11)
even_sum = sum(digits[i] for i in 2:2:12)
push!(digits, (10 - (odd_sum + 3 * even_sum) % 10) % 10)

# Plot
first_digit    = digits[1]
left_digits    = digits[2:7]
right_digits   = digits[8:13]
parity         = PARITY[first_digit]
left_patterns  = [parity[i] == 'L' ? L_CODE[left_digits[i] + 1] : G_CODE[left_digits[i] + 1]
                  for i in 1:6]
right_patterns = [R_CODE[right_digits[i] + 1] for i in 1:6]

# Lay out modules left to right: the bit string of the whole symbol, with the
# guards as bars of their own height
pattern = START_GUARD * join(left_patterns) * CENTER_GUARD * join(right_patterns) * END_GUARD
guard_modules = vcat(1:length(START_GUARD),
                     (length(START_GUARD) + 43):(length(START_GUARD) + 42 + length(CENTER_GUARD)),
                     (length(pattern) - length(END_GUARD) + 1):length(pattern))
module_h = [pattern[k] == '1' ? (k in guard_modules ? GUARD_H : BAR_H) : 0.0
            for k in eachindex(pattern)]
# One rectangle per run of consecutive modules of the same height, so wide bars
# are single solid shapes (x start, width, height)
bars = Tuple{Float64,Float64,Float64}[]
let k = 1
    while k <= length(module_h)
        if module_h[k] > 0
            j = k
            while j < length(module_h) && module_h[j + 1] == module_h[k]
                j += 1
            end
            push!(bars, (Float64(QUIET + k - 1), Float64(j - k + 1), module_h[k]))
            k = j + 1
        else
            k += 1
        end
    end
end
total_width = length(pattern) + 2 * QUIET

left_start  = QUIET + length(START_GUARD)
right_start = left_start + 42 + length(CENTER_GUARD)

title_str  = "barcode-ean13 · julia · makie · anyplot.ai"
title_size = length(title_str) > 67 ? round(Int, 20 * 67 / length(title_str)) : 20

fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)

ax = Axis(
    fig[1, 1];
    title               = title_str,
    titlesize           = title_size,
    titlecolor          = INK,
    subtitle            = "EAN-13 · $(join(digits)) · Germany · retail product identification",
    subtitlesize        = 16,
    subtitlecolor       = INK_SOFT,
    backgroundcolor     = PAGE_BG,
    xticksvisible       = false,
    yticksvisible       = false,
    xticklabelsvisible  = false,
    yticklabelsvisible  = false,
    topspinevisible     = false,
    rightspinevisible   = false,
    leftspinevisible    = false,
    bottomspinevisible  = false,
    xgridvisible        = false,
    ygridvisible        = false,
    xminorgridvisible   = false,
    yminorgridvisible   = false,
)

# Vertical layout, top to bottom: bars -> human-readable digits ->
# colored structure underlines -> segment names -> paper backdrop.
text_top      = -(GUARD_H + 8.0)
underline_y   = text_top - 34.0
underline_h   = 6.0
seg_label_top = underline_y - underline_h - 10.0
paper_top     = 14.0
paper_bottom  = seg_label_top - 20.0

poly!(ax, Rect2f(0.0, paper_bottom, total_width, paper_top - paper_bottom);
      color = LABEL_BG, strokewidth = 0)

# Bars: guard patterns (start, center, end) run deeper than data bars
for (bx, bw, bh) in bars
    poly!(ax, Rect2f(bx, -bh, bw, bh); color = BAR_INK, strokewidth = 0)
end

# Human-readable digits — the leading digit sits left of the start guard
text!(ax, QUIET - 1.0, text_top; text = string(first_digit),
      color = BAR_INK, fontsize = 24, align = (:right, :top))
for (i, d) in enumerate(left_digits)
    text!(ax, left_start + (i - 1) * 7 + 3.5, text_top; text = string(d),
          color = BAR_INK, fontsize = 24, align = (:center, :top))
end
for (i, d) in enumerate(right_digits)
    text!(ax, right_start + (i - 1) * 7 + 3.5, text_top; text = string(d),
          color = BAR_INK, fontsize = 24, align = (:center, :top))
end

# Structure legend: country / manufacturer / product / check digit.
# Imprint positions 1-3 in canonical order for the abstract groups; the
# check digit gets the semantic-red anchor (position 5) instead of the
# next ordinal slot, since its role is error detection, not an abstract
# category (see "Semantic exception" in the default style guide).
segments = [
    (2.0,                left_start + 7.0,   IMPRINT_PALETTE[1], "Country"),
    (left_start + 7.0,   left_start + 42.0,  IMPRINT_PALETTE[2], "Manufacturer"),
    (right_start,        right_start + 35.0, IMPRINT_PALETTE[3], "Product"),
    (right_start + 35.0, right_start + 42.0, IMPRINT_PALETTE[5], "Check"),
]

for (x1, x2, color, label) in segments
    poly!(ax, Rect2f(x1, underline_y, x2 - x1, underline_h); color = color, strokewidth = 0)
    text!(ax, (x1 + x2) / 2, seg_label_top; text = label,
          color = PAPER_TEXT, fontsize = 15, align = (:center, :top))
end

xlims!(ax, -QUIET / 2, total_width + QUIET / 2)
ylims!(ax, paper_bottom - 6.0, paper_top + 6.0)

# Save
save("plot-$(THEME).png", fig; px_per_unit = 2)
