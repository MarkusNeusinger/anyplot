# anyplot.ai
# area-mountain-panorama: Mountain Panorama Profile with Labeled Peaks
# Library: makie 0.24.16 | Julia 1.13.4
# Quality: pending | Updated: 2026-12-31

using CairoMakie
using Colors
using DataFrames

# Theme tokens
const THEME    = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG  = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK      = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const BRAND    = colorant"#009E73"  # Imprint palette position 1
# Sky: pale at the horizon, deeper toward the zenith; rock: darkest for the nearest ridge,
# stepping toward the sky for the farther ones
const SKY_HORIZON = THEME == "light" ? colorant"#EEF3F3" : colorant"#8FA9CE"
const SKY_ZENITH  = THEME == "light" ? colorant"#86B1DA" : colorant"#2D4468"
const ROCK_NEAR   = THEME == "light" ? colorant"#1D2127" : colorant"#07090D"
const ROCK_FAR    = THEME == "light" ? colorant"#8A9AB0" : colorant"#46597A"
const ROCK_TEXT   = colorant"#F0EFE8"  # small print sits on rock in both themes

# Constants
const EYE_LEVEL = 0.0   # a viewing angle of 0 is the observer's eye level, where the sky is palest
const ANCHOR = "Dom"    # best-known summit of the range, set in bold type
# Staggered label rows above the skyline, as fractions of the skyline's angular height
const LEVEL_FRACS = [0.10, 0.21, 0.32, 0.43, 0.54]
const LABEL_HEIGHT_FRAC = 0.13   # height of a two-line label
const CHAR_FRAC = 0.0049         # width of one character of label text, as a fraction of the bearing range
const COMPASS = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]

# Columns: set these to your table's column names
const BEARING = "bearing_deg"         # role: bearing_deg
const ANGLE = "view_angle_deg"        # role: view_angle_deg
const RIDGE = "ridge"                 # role: ridge
const PEAK = "peak"                   # role: peak
const ELEVATION = "elevation_m"       # role: elevation_m

# Data: replace this block with your own table, for example df = CSV.read("panorama.csv", DataFrame)
BEARING_START = 194.1
BEARING_STEP = 0.2
# Ridge lines computed from swisstopo DHM25, summit names and heights from swissNAMES3D, © swisstopo
# Each ridge is a list of text lines of viewing angles in hundredths of a degree, 1 = nearest
RIDGE_LINES = [
    [
        "238 245 246 244 254 265 272 282 296 303 318 335 342 343 350 358 372 386 389 395 399 384 360 344 322 304 291 281 273 259 245 232 222 210 200 190 183 168 151 136 119 104 91",
        "77 61 44 28 13 0 -11 -21 -31 -42 -50 -53 -63 -74 -84 -93 -102 -110 -103 -99 -97 -97 -107 -135 -162 -180 -190 -194 -199 -206 -213 -218 -223 -226 -231 -236 -244 -255 -266",
        "-278 -289 -302 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315",
        "-315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315",
        "-315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315",
        "-315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315",
        "-315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315",
        "-315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315",
        "-315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315",
        "-315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315",
        "-315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315",
        "-315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315",
    ],
    [
        "238 245 246 244 254 265 272 282 296 303 318 335 342 343 350 358 372 386 389 395 399 384 360 344 322 304 291 281 273 259 245 232 222 210 200 190 183 168 151 136 119 104 91",
        "77 61 44 28 13 0 -11 -21 -31 -42 -50 -53 -63 -74 -84 -93 -102 -110 -103 -99 -97 -97 -107 -135 -162 -180 -190 -194 -199 -206 -213 -218 -223 -226 -231 -236 -244 -255 -266",
        "-278 -289 -302 -315 -315 -315 -315 -308 -292 -277 -259 -237 -220 -202 -186 -168 -147 -128 -110 -91 -77 -69 -60 -55 -66 -81 -100 -114 -135 -145 -159 -171 -182 -199 -211",
        "-219 -232 -244 -255 -272 -284 -298 -301 -306 -308 -311 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315",
        "-315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315",
        "-315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315",
        "-315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315",
        "-315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -315 -308 -301 -297 -296 -295 -293 -290 -286 -282 -277 -270 -251",
        "-232 -213 -200 -187 -174 -162 -152 -147 -148 -148 -147 -149 -147 -128 -109 -93 -90 -81 -68 -66 -56 -45 -36 -31 -19 -10 -1 3 13 30 50 67 78 77 73 69 64 58 56 61 61 61 60",
        "53 46 30 11 -9 -21 -26 -30 -34 -37 -42 -46 -50 -54 -58 -62 -67 -70 -74 -77 -81 -83 -85 -87 -90 -94 -97 -99 -101 -102 -101 -99 -93 -78 -70 -50 -38 -41 -52 -55 -57 -65 -67",
        "-68 -67 -58 -46 -38 -33 -31 -22 -11 0 17 28 29 28 17 10 10 12 20 28 38 43 41 37 25 11 -6 -16 -28 -37 -46 -56 -52 -41 -35 -37 -34 -31",
    ],
    [
        "238 245 246 244 254 265 272 282 296 303 318 335 342 343 350 358 372 386 389 395 399 384 360 344 322 304 291 281 273 259 245 232 222 210 200 190 183 168 151 136 119 104 91",
        "77 61 54 72 90 110 126 136 141 144 147 150 151 152 151 149 146 143 139 132 122 113 107 104 101 99 98 95 90 84 78 73 68 60 53 49 47 46 45 45 44 43 43 45 48 65 84 106 137",
        "154 174 190 212 228 248 266 273 274 273 274 280 288 304 318 340 348 350 352 349 340 331 319 303 287 273 259 258 258 253 254 254 256 259 263 269 282 285 285 285 284 280",
        "277 271 263 255 255 256 257 259 260 262 262 261 258 254 248 241 244 248 252 258 269 279 289 295 299 303 305 310 313 319 326 332 341 349 362 382 400 414 418 420 422 423",
        "424 424 425 426 423 421 426 427 427 427 425 423 420 414 401 380 361 345 325 300 295 298 314 325 338 343 347 350 359 367 377 388 392 402 416 427 434 434 442 447 458 467",
        "477 488 500 514 529 552 577 581 572 566 558 552 540 522 517 510 509 519 529 533 540 547 552 554 566 587 594 607 625 638 646 638 623 618 601 587 573 559 548 537 524 511",
        "498 486 496 501 516 529 541 571 578 574 563 556 550 544 539 532 534 536 541 544 558 564 577 586 583 578 563 548 538 533 529 523 522 527 528 502 486 477 488 500 500 493",
        "480 465 452 441 433 420 411 400 387 376 364 349 350 358 368 371 378 387 393 400 395 377 366 354 338 323 320 325 321 313 307 295 288 282 260 245 245 246 247 251 261 269",
        "270 265 261 261 269 274 286 287 302 316 328 335 347 358 366 367 370 371 365 356 341 331 323 327 332 334 341 346 348 351 352 351 347 339 335 330 322 310 298 288 288 286",
        "284 282 280 278 271 267 261 256 251 246 241 237 232 221 208 195 176 163 156 150 143 136 125 108 98",
    ],
    [
        "238 245 246 244 254 265 272 282 296 303 318 335 342 343 350 358 372 386 389 395 399 384 360 344 322 304 291 281 273 259 245 246 284 290 284 277 275 278 283 292 297 289",
        "282 292 315 314 320 314 309 296 287 283 275 260 255 250 257 289 321 331 332 338 345 346 343 338 332 322 321 317 312 304 298 292 284 276 269 262 255 251 248 241 233 221",
        "211 204 200 201 202 214 233 260 289 320 346 350 337 330 327 326 315 302 286 280 288 304 318 340 348 350 352 349 340 331 319 303 287 273 259 258 258 253 254 254 256 259",
        "263 269 282 285 285 285 284 280 277 271 263 255 255 256 257 259 260 262 262 261 258 254 248 241 244 248 252 258 269 279 289 295 299 303 305 310 313 319 326 332 341 349",
        "362 382 400 414 418 420 422 423 424 424 425 426 423 421 426 427 427 427 425 423 420 414 401 380 361 345 325 300 295 298 314 325 338 343 347 350 359 367 377 388 392 402",
        "416 427 434 434 442 447 458 467 477 488 500 514 529 552 577 581 572 566 558 552 540 522 517 510 509 519 529 533 540 547 552 554 566 587 594 607 625 638 646 638 623 618",
        "601 587 573 559 548 537 524 511 498 486 496 501 516 529 541 571 578 574 563 556 550 544 539 532 534 536 541 544 558 564 577 586 583 578 563 548 538 533 529 523 522 527",
        "528 502 486 477 488 500 500 493 480 465 452 441 433 420 411 400 387 376 364 349 350 358 368 371 378 387 393 400 395 377 366 354 338 323 320 325 321 313 307 295 288 282",
        "260 245 245 246 247 251 261 269 270 265 261 261 269 274 286 287 302 316 328 335 347 358 366 367 370 371 365 356 341 331 323 327 332 334 341 346 348 351 352 351 347 339",
        "335 330 322 310 298 288 288 286 284 282 280 278 271 267 261 256 251 246 241 237 232 221 208 195 176 163 156 150 143 136 125 108 98",
    ],
]
SUMMIT_LINES = [
    "Trifthorn; 198.1; 3395",
    "Nordend; 203.3; 4608",
    "Strahlhorn; 206.7; 4190",
    "Rimpfischhorn; 213.1; 4199",
    "Allalinhorn; 216.1; 4027",
    "Alphubel; 229.7; 4203",
    "Täschhorn; 239.1; 4491",
    "Dom; 243.7; 4546",
    "Lenzspitze; 247.7; 4293",
    "Nadelhorn; 250.7; 4327",
    "Dürrenhorn; 258.3; 4035",
    "Balfrin; 266.3; 3795",
]
ridge_angles = [parse.(Int, split(join(lines, " "))) ./ 100 for lines in RIDGE_LINES]
n_bearings = length(first(ridge_angles))
n_ridges = length(ridge_angles)
peak = fill("", n_bearings * n_ridges)
elevation = Vector{Union{Missing, Float64}}(missing, n_bearings * n_ridges)
for line in SUMMIT_LINES
    name, bearing_text, height_text = split(line, "; ")
    i = round(Int, (parse(Float64, bearing_text) - BEARING_START) / BEARING_STEP) + 1
    peak[(n_ridges - 1) * n_bearings + i] = name   # summits stand on the farthest ridge, the skyline
    elevation[(n_ridges - 1) * n_bearings + i] = parse(Float64, height_text)
end
df = DataFrame(
    BEARING => repeat(round.(BEARING_START .+ BEARING_STEP .* (0:n_bearings - 1); digits = 1), n_ridges),
    ANGLE => vcat(ridge_angles...),
    RIDGE => repeat(1:n_ridges; inner = n_bearings),
    PEAK => peak,
    ELEVATION => elevation,
)

# Plot: reads only df and the constants above
rows = dropmissing(df, [BEARING, ANGLE, RIDGE])
x_lo, x_hi = extrema(rows[!, BEARING])
y_lo, y_max = extrema(rows[!, ANGLE])
span = y_max - y_lo
ridges = sort(unique(rows[!, RIDGE]))   # nearest first

# Summits, left to right; each takes the lowest label row that clears the labels and leaders around it
summits = sort(filter(r -> !ismissing(r[PEAK]) && r[PEAK] != "" && !ismissing(r[ELEVATION]), rows), BEARING)
label_texts = ["$(r[PEAK])\n$(round(Int, r[ELEVATION])) m" for r in eachrow(summits)]
label_scale = [r[PEAK] == ANCHOR ? 1.25 : 1.0 for r in eachrow(summits)]
half_widths = [0.5 * max(length(r[PEAK]), 7) * CHAR_FRAC * (x_hi - x_lo) * s
               for (r, s) in zip(eachrow(summits), label_scale)]
gap = 0.012 * (x_hi - x_lo)
levels = zeros(Int, nrow(summits))
for i in 1:nrow(summits)
    for l in eachindex(LEVEL_FRACS)
        ok = all(1:i-1) do j
            dx = summits[i, BEARING] - summits[j, BEARING]
            l == levels[j] ? dx >= half_widths[i] + half_widths[j] + gap :
            l > levels[j]  ? dx >= half_widths[j] + gap :
                             dx >= half_widths[i] + gap
        end
        levels[i] = l
        ok && break
    end
end
top_frac = LEVEL_FRACS[isempty(levels) ? 1 : maximum(levels)] + LABEL_HEIGHT_FRAC
y_hi = y_max + top_frac * span
label_y = y_max .+ span .* LEVEL_FRACS[levels]

# Compass points and degrees along the bearing axis
step = 22.5
tick_bearings = step .* (ceil(x_lo / step):floor(x_hi / step))
tick_labels = ["$(COMPASS[mod(round(Int, b / step), length(COMPASS)) + 1]) $(b)°" for b in tick_bearings]

# Composite Makie theme: all chrome in one reusable Theme object
const ANYPLOT_MAKIE_THEME = Theme(
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
    Axis = (
        backgroundcolor   = PAGE_BG,
        titlecolor        = INK,
        xlabelcolor       = INK,
        xticklabelcolor   = INK_SOFT,
        xtickcolor        = INK_SOFT,
        bottomspinecolor  = INK_SOFT,
        topspinevisible   = false,
        rightspinevisible = false,
        xgridvisible      = false,
        ygridvisible      = false,
    ),
)

with_theme(ANYPLOT_MAKIE_THEME) do
    title_str = "Dom and the Mischabel Range from Hohsaas · area-mountain-panorama · julia · makie · anyplot.ai"
    title_sz  = round(Int, 20 * min(1.0, 67 / length(title_str)))

    fig = Figure(size = (1600, 900), backgroundcolor = PAGE_BG)

    ax = Axis(
        fig[2, 1];
        title          = title_str,
        titlesize      = title_sz,
        xlabel         = "Bearing from Hohsaas, clockwise from north (degrees)",
        xlabelsize     = 14,
        xticklabelsize = 14,
        xticks         = (tick_bearings, tick_labels),
    )
    hideydecorations!(ax)
    hidespines!(ax, :l)

    Label(fig[1, 1], "Four ridge lines at increasing distance · vertical position is the viewing angle above eye level";
          fontsize = 13, color = INK_SOFT, tellwidth = false)
    rowgap!(fig.layout, 1, 2)

    xlims!(ax, x_lo, x_hi)
    ylims!(ax, y_lo, y_hi)

    # Sky gradient behind everything
    sky_y = range(y_lo, y_hi; length = 256)
    sky = [get(cgrad([SKY_HORIZON, SKY_ZENITH]), clamp((y - EYE_LEVEL) / (y_hi - EYE_LEVEL), 0, 1))
           for _ in 1:2, y in sky_y]
    image!(ax, x_lo .. x_hi, y_lo .. y_hi, sky)

    # Ridge layers from far to near, each filled down to the lower edge
    rock = cgrad([ROCK_NEAR, ROCK_FAR])
    for (k, r) in reverse(collect(enumerate(ridges)))
        layer = sort(rows[rows[!, RIDGE] .== r, :], BEARING)
        pts = [Point2f(x, y) for (x, y) in zip(layer[!, BEARING], layer[!, ANGLE])]
        push!(pts, Point2f(x_hi, y_lo))
        push!(pts, Point2f(x_lo, y_lo))
        poly!(ax, pts; color = get(rock, (k - 1) / max(length(ridges) - 1, 1)), strokewidth = 0)
    end

    # Leader lines from each summit up to its label, one NaN-separated call per style
    is_anchor = summits[!, PEAK] .== ANCHOR
    leader_x = vec(permutedims(hcat(summits[!, BEARING], summits[!, BEARING], fill(NaN, nrow(summits)))))
    leader_y = vec(permutedims(hcat(summits[!, ANGLE] .+ 0.02 * span, label_y .- 0.015 * span,
                                    fill(NaN, nrow(summits)))))
    anchor_mask = repeat(is_anchor, inner = 3)
    lines!(ax, leader_x[.!anchor_mask], leader_y[.!anchor_mask]; color = INK_SOFT, linewidth = 1.0)
    lines!(ax, leader_x[anchor_mask], leader_y[anchor_mask]; color = BRAND, linewidth = 2.0)

    # Labels: name over height, the anchor summit larger and bold
    text!(ax, summits[.!is_anchor, BEARING], label_y[.!is_anchor]; text = label_texts[.!is_anchor],
          color = INK, fontsize = 14, align = (:center, :bottom))
    text!(ax, summits[is_anchor, BEARING], label_y[is_anchor]; text = label_texts[is_anchor],
          color = INK, fontsize = 17, font = :bold, align = (:center, :bottom))

    # Source in small print on the rock
    text!(ax, 0.99, 0.015; text = "Heights: © swisstopo", space = :relative,
          align = (:right, :bottom), color = ROCK_TEXT, fontsize = 13)

    save("plot-$(THEME).png", fig; px_per_unit = 2)
end
