# anyplot.ai
# qrcode-basic: Basic QR Code Generator
# Library: makie 0.24 | Julia 1.11
# Quality: pending | Created: 2026-06-24

using CairoMakie
using Colors
using DataFrames

# Theme tokens (Imprint palette chrome)
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"

# A QR code is always dark modules on a light tile, so scanners read it in both themes
const QR_MODULE = colorant"#1A1A17"
const QR_TILE   = colorant"#FFFDF6"

# Constants: ISO/IEC 18004 quiet zone, and per version 1-3 at level M the
# data codewords, error-correction codewords and byte-mode capacity
const QUIET   = 4
const DATA_CW = [16, 28, 44]
const EC_CW   = [10, 16, 26]

# Columns: set these to your table's column names
const CONTENT    = "Content"           # role: content
const ERROR_CORR = "Error correction"  # role: error_correction

# Data: replace this block with your own text, for example df = DataFrame(CONTENT => ["WIFI:T:WPA;S:Home;P:secret;;"], ERROR_CORR => ["M"])
df = DataFrame(CONTENT => ["https://anyplot.ai"], ERROR_CORR => ["M"])

# Encode: byte mode, Reed-Solomon over GF(256), mask 0, level M
gf_exp = zeros(Int, 512)
gf_log = zeros(Int, 256)
let v = 1
    for i in 0:254
        gf_exp[i+1] = v
        gf_log[v+1] = i
        v <<= 1
        v >= 256 && (v = xor(v, 0x11d))
    end
    gf_exp[256:512] .= gf_exp[1:257]
end
gf_mul(a, b) = (a == 0 || b == 0) ? 0 : gf_exp[gf_log[a+1]+gf_log[b+1]+1]

payload = collect(codeunits(df[1, CONTENT]))
version = findfirst(>=(length(payload)), DATA_CW .- 2)
version === nothing && error("content too long for this encoder (max 42 bytes)")
n_data, n_ec, size = DATA_CW[version], EC_CW[version], 17 + 4 * version

bits = Bool[]
for (value, width) in [(4, 4); (length(payload), 8); [(b, 8) for b in payload]; (0, 4)]
    append!(bits, [(value >> k) & 1 == 1 for k in (width-1):-1:0])
end
while length(bits) % 8 != 0
    push!(bits, false)
end
codewords = [sum(Int(bits[8i+j]) << (8 - j) for j in 1:8) for i in 0:(length(bits)÷8-1)]
for pad in Iterators.cycle([0xec, 0x11])
    length(codewords) >= n_data && break
    push!(codewords, pad)
end

generator = [1]
for i in 0:(n_ec-1)
    next = zeros(Int, length(generator) + 1)
    for (j, g) in enumerate(generator)
        next[j] = xor(next[j], g)
        next[j+1] = xor(next[j+1], gf_mul(g, gf_exp[i+1]))
    end
    global generator = next
end
remainder = zeros(Int, n_ec)
for cw in codewords
    factor = xor(cw, remainder[1])
    global remainder = [remainder[2:end]; 0]
    global remainder = [xor(remainder[k], gf_mul(generator[k+1], factor)) for k in 1:n_ec]
end
stream = vcat(codewords, remainder)
stream_bits = [(cw >> k) & 1 == 1 for cw in stream for k in 7:-1:0]

# Function patterns: finders with separators, timing, alignment, dark module
modules  = falses(size, size)
reserved = falses(size, size)
function place!(row, col, dark)   # 0-based row and column
    modules[row+1, col+1] = dark
    reserved[row+1, col+1] = true
end
for i in 0:(size-1)
    place!(6, i, iseven(i))
    place!(i, 6, iseven(i))
end
finder_centers = [(3, 3), (3, size - 4), (size - 4, 3)]
for (cr, cc) in finder_centers, dr in -4:4, dc in -4:4
    r, c = cr + dr, cc + dc
    (0 <= r < size && 0 <= c < size) || continue
    place!(r, c, max(abs(dr), abs(dc)) ∉ (2, 4))
end
if version >= 2
    for dr in -2:2, dc in -2:2
        place!(size - 7 + dr, size - 7 + dc, max(abs(dr), abs(dc)) != 1)
    end
end
for k in 0:8
    reserved[9, k+1] = reserved[k+1, 9] = true
end
for k in 0:7
    reserved[size-k, 9] = reserved[9, size-k] = true
end
place!(size - 8, 8, true)

# Data modules in the zigzag order, masked with pattern 0 ((row + col) even)
bit_index = 1
for right in (size-1):-2:1
    right == 6 && (right = 5)
    for vert in 0:(size-1), j in 0:1
        c = right - j
        r = ((right + 1) & 2) == 0 ? size - 1 - vert : vert
        reserved[r+1, c+1] && continue
        bit = bit_index <= length(stream_bits) ? stream_bits[bit_index] : false
        modules[r+1, c+1] = xor(bit, iseven(r + c))
        global bit_index += 1
    end
end

# Format information: level M (00), mask 0, BCH(15,5), both copies
format = 0
for _ in 1:10
    global format = (format << 1) ⊻ ((format >> 9) * 0x537)
end
format = format ⊻ 0x5412
fbit(i) = (format >> i) & 1 == 1
for i in 0:5
    place!(i, 8, fbit(i))
end
place!(7, 8, fbit(6)); place!(8, 8, fbit(7)); place!(8, 7, fbit(8))
for i in 9:14
    place!(8, 14 - i, fbit(i))
end
for i in 0:7
    place!(8, size - 1 - i, fbit(i))
end
for i in 8:14
    place!(size - 15 + i, 8, fbit(i))
end

# Quiet zone of 4 modules on every side
total  = size + 2 * QUIET
padded = falses(total, total)
padded[QUIET+1:QUIET+size, QUIET+1:QUIET+size] .= modules
z = Float64.(padded')

# Plot
fig = Figure(
    size            = (1200, 1200),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    aspect             = DataAspect(),
    backgroundcolor    = QR_TILE,
    title              = "Encode URL as QR Code · qrcode-basic · julia · makie · anyplot.ai",
    titlesize          = 22,
    titlecolor         = INK,
    xlabel             = "Encodes: $(df[1, CONTENT])  ·  $(ERROR_CORR): $(df[1, ERROR_CORR]) (15%)",
    xlabelsize         = 18,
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
    yreversed          = true,
)

heatmap!(ax, z;
    colormap   = [QR_TILE, QR_MODULE],
    colorrange = (0.0, 1.0),
)

save("plot-$(THEME).png", fig; px_per_unit = 2)
