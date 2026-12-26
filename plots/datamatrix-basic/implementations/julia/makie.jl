# anyplot.ai
# datamatrix-basic: Basic Data Matrix 2D Barcode
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-09

using CairoMakie
using Colors
using DataFrames

const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# A printed Data Matrix code is black-on-white for scanner contrast under any
# lighting, so it does not follow the page theme the way surrounding chrome
# does — these two stay fixed instead of branching on THEME.
const DM_BG  = colorant"#FFFDF6"
const DM_INK = colorant"#1A1A17"

# Constants
const QUIET = 3  # ISO/IEC 16022 quiet zone, in modules (spec asks for >= 1)

# ECC 200 square symbols with one data region and one Reed-Solomon block:
# (side in modules, data codewords, check codewords)
const SQUARE_SIZES = [(10, 3, 5), (12, 5, 7), (14, 8, 10), (16, 12, 12), (18, 18, 14),
                      (20, 22, 18), (22, 30, 20), (24, 36, 24), (26, 44, 28)]

# Galois field GF(256) with the Data Matrix polynomial 0x12D
const GF_EXP = zeros(Int, 512)
const GF_LOG = zeros(Int, 256)
let v = 1
    for i in 0:254
        GF_EXP[i + 1] = v
        GF_LOG[v + 1] = i
        v <<= 1
        v >= 256 && (v = xor(v, 0x12D))
    end
    for i in 255:511
        GF_EXP[i + 1] = GF_EXP[i - 254]
    end
end
gf_mul(a, b) = (a == 0 || b == 0) ? 0 : GF_EXP[GF_LOG[a + 1] + GF_LOG[b + 1] + 1]

# ASCII encodation: character value + 1, a pair of digits as 130 + its number
function ascii_codewords(text)
    chars = collect(text)
    isnum(c) = '0' <= c <= '9'
    words = Int[]
    i = 1
    while i <= length(chars)
        if i < length(chars) && isnum(chars[i]) && isnum(chars[i + 1])
            push!(words, 130 + parse(Int, string(chars[i], chars[i + 1])))
            i += 2
        else
            push!(words, Int(chars[i]) + 1)
            i += 1
        end
    end
    return words
end

# Pad to the data capacity: first pad 129, then the 253-state randomised pads
function pad_codewords(words, capacity)
    padded = copy(words)
    for pos in (length(words) + 1):capacity
        pad = pos == length(words) + 1 ? 129 : 129 + (149 * pos) % 253 + 1
        push!(padded, pad > 254 ? pad - 254 : pad)
    end
    return padded
end

# Reed-Solomon check codewords with generator roots 2^1 .. 2^nc
function rs_check_codewords(data, nc)
    gen = [1]
    for i in 1:nc
        nxt = zeros(Int, length(gen) + 1)
        for (j, c) in enumerate(gen)
            nxt[j] = xor(nxt[j], c)
            nxt[j + 1] = xor(nxt[j + 1], gf_mul(c, GF_EXP[i + 1]))
        end
        gen = nxt
    end
    check = zeros(Int, nc)
    for d in data
        f = xor(d, check[1])
        check = vcat(check[2:end], 0)
        for j in 1:nc
            check[j] = xor(check[j], gf_mul(gen[j + 1], f))
        end
    end
    return check
end

# Annex F placement of module (row, col) of bit `bit` of codeword `pos` (wraps at the edges)
function put_bit!(bits, words, row, col, pos, bit)
    nr, nc = size(bits)
    if row < 0
        row += nr
        col += 4 - (nr + 4) % 8
    end
    if col < 0
        col += nc
        row += 4 - (nc + 4) % 8
    end
    bits[row + 1, col + 1] = (words[pos] >> (8 - bit)) & 1
end

function utah!(bits, words, row, col, pos)
    shape = ((-2, -2), (-2, -1), (-1, -2), (-1, -1), (-1, 0), (0, -2), (0, -1), (0, 0))
    for (bit, (dr, dc)) in enumerate(shape)
        put_bit!(bits, words, row + dr, col + dc, pos, bit)
    end
end

function corner!(bits, words, kind, pos)
    nr, nc = size(bits)
    shapes = (
        ((nr - 1, 0), (nr - 1, 1), (nr - 1, 2), (0, nc - 2), (0, nc - 1), (1, nc - 1), (2, nc - 1), (3, nc - 1)),
        ((nr - 3, 0), (nr - 2, 0), (nr - 1, 0), (0, nc - 4), (0, nc - 3), (0, nc - 2), (0, nc - 1), (1, nc - 1)),
        ((nr - 3, 0), (nr - 2, 0), (nr - 1, 0), (0, nc - 2), (0, nc - 1), (1, nc - 1), (2, nc - 1), (3, nc - 1)),
        ((nr - 1, 0), (nr - 1, nc - 1), (0, nc - 3), (0, nc - 2), (0, nc - 1), (1, nc - 3), (1, nc - 2), (1, nc - 1)),
    )
    for (bit, (r, c)) in enumerate(shapes[kind])
        put_bit!(bits, words, r, c, pos, bit)
    end
end

function place_codewords(words, nr, nc)
    bits = fill(-1, nr, nc)
    pos = 1
    row, col = 4, 0
    while true
        if row == nr && col == 0
            corner!(bits, words, 1, pos); pos += 1
        end
        if row == nr - 2 && col == 0 && nc % 4 != 0
            corner!(bits, words, 2, pos); pos += 1
        end
        if row == nr - 2 && col == 0 && nc % 8 == 4
            corner!(bits, words, 3, pos); pos += 1
        end
        if row == nr + 4 && col == 2 && nc % 8 == 0
            corner!(bits, words, 4, pos); pos += 1
        end
        while true
            if row < nr && 0 <= col < nc && bits[row + 1, col + 1] < 0
                utah!(bits, words, row, col, pos); pos += 1
            end
            row -= 2
            col += 2
            (row >= 0 && col < nc) || break
        end
        row += 1
        col += 3
        while true
            if row >= 0 && 0 <= col < nc && row < nr && bits[row + 1, col + 1] < 0
                utah!(bits, words, row, col, pos); pos += 1
            end
            row += 2
            col -= 2
            (row < nr && col >= 0) || break
        end
        row += 3
        col += 1
        (row < nr || col < nc) || break
    end
    if bits[nr, nc] < 0  # fixed 2x2 pattern in the lower right corner
        bits[nr, nc] = 1
        bits[nr - 1, nc - 1] = 1
        bits[nr, nc - 1] = 0
        bits[nr - 1, nc] = 0
    end
    return bits .== 1
end

# Columns: set these to your table's column names
const CONTENT = "Content"  # role: content
const SIZE    = "Size"     # role: size

# Data: replace this block with your own table, for example df = CSV.read("codes.csv", DataFrame)
# Pharmaceutical serialization code, one of the spec's listed applications.
df = DataFrame(CONTENT => ["RX-88451-2024-A7"], SIZE => ["20x20"])

# Plot: reads only df and the constants above
content = df[1, CONTENT]
words = ascii_codewords(content)
wanted = parse(Int, first(split(df[1, SIZE], "x")))  # requested side in modules
# smallest symbol of at least the requested side that holds the content
n, ndata, ncheck = SQUARE_SIZES[findfirst(s -> s[1] >= wanted && s[2] >= length(words), SQUARE_SIZES)]
words = pad_codewords(words, ndata)
words = vcat(words, rs_check_codewords(words, ncheck))
region = place_codewords(words, n - 2, n - 2)

# Symbol matrix, row 1 on top: data region inside the L finder (left, bottom)
# and the alternating clock track (top, right)
sym = falses(n, n)
sym[2:(n - 1), 2:(n - 1)] .= region
sym[:, 1] .= true
sym[n, :] .= true
sym[1, :] .= isodd.(1:n)
sym[:, n] .= iseven.(n .- (1:n))
m = n + 2 * QUIET

title_str      = "Pharmaceutical Serialization · datamatrix-basic · julia · makie · anyplot.ai"
title_fontsize = max(13, round(Int, 20 * min(1.0, 67 / length(title_str))))

fig = Figure(
    size            = (1200, 1200),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    aspect             = DataAspect(),
    backgroundcolor    = DM_BG,
    title              = title_str,
    titlesize          = title_fontsize,
    titlecolor         = INK,
    xlabel             = "Encodes \"$content\" · $(n)×$(n) modules + quiet zone · ISO/IEC 16022",
    xlabelsize         = 16,
    xlabelcolor        = INK_SOFT,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinevisible   = false,
    bottomspinevisible = false,
    xticksvisible      = false,
    yticksvisible      = false,
    xticklabelsvisible = false,
    yticklabelsvisible = false,
    xgridvisible       = false,
    ygridvisible       = false,
)

# One filled square per dark module; the light modules and the quiet zone are
# the card colour of the axis background.
cell(x0, y0) = Point2f[(x0, y0), (x0 + 1, y0), (x0 + 1, y0 + 1), (x0, y0 + 1)]
cells = [cell(QUIET + c - 1, QUIET + n - r) for (r, c) in Tuple.(findall(sym))]
poly!(ax, cells; color = DM_INK, strokecolor = DM_INK, strokewidth = 0.5)

limits!(ax, 0, m, 0, m)

save("plot-$(THEME).png", fig; px_per_unit = 2)
