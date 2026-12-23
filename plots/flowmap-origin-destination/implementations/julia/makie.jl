# anyplot.ai
# flowmap-origin-destination: Origin-Destination Flow Map
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: pending | Updated: 2026-12-23

using CairoMakie
using Colors
using ColorSchemes
using DataFrames

# --- Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome") -
const THEME     = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG   = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK       = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT  = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
# Land is an opaque tint of the ink so that touching polygons do not darken
const LAND_FILL = weighted_color_mean(THEME == "light" ? 0.07 : 0.11, INK, PAGE_BG)
const LAND_LINE = weighted_color_mean(0.30, INK, PAGE_BG)
const BRAND     = colorant"#009E73"  # Imprint palette position 1 — city nodes
# Imprint imprint_seq marks ramp (colored lines on the page) — flow magnitude
const FLOW_CMAP = THEME == "light" ?
    cgrad([colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.687, 1.0]) :
    cgrad([colorant"#6F7E20", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.21, 1.0])

# Columns: set these to your table's column names
const ORIGIN_NAME = "origin_name"   # role: label
const DEST_NAME   = "dest_name"     # role: label
const ORIGIN_LON  = "origin_lon"    # role: x
const ORIGIN_LAT  = "origin_lat"    # role: y
const DEST_LON    = "dest_lon"      # role: x
const DEST_LAT    = "dest_lat"      # role: y
const FLOW        = "Flow volume (thousands / year)"  # role: value

# Data: migration corridors between world cities; replace with your own table
city_coords = Dict(
    "New York" => (-74.0, 40.7), "London" => (-0.1, 51.5), "Paris" => (2.35, 48.85),
    "Berlin" => (13.4, 52.5), "Moscow" => (37.6, 55.75), "Beijing" => (116.4, 39.9),
    "Tokyo" => (139.7, 35.7), "Delhi" => (77.2, 28.6), "Dubai" => (55.3, 25.2),
    "Lagos" => (3.4, 6.5), "Cairo" => (31.2, 30.0), "Nairobi" => (36.8, -1.3),
    "Johannesburg" => (28.0, -26.2), "Sao Paulo" => (-46.6, -23.5),
    "Mexico City" => (-99.1, 19.4), "Los Angeles" => (-118.2, 34.0),
    "Toronto" => (-79.4, 43.7), "Sydney" => (151.2, -33.9), "Singapore" => (103.8, 1.35),
    "Mumbai" => (72.8, 19.1), "Istanbul" => (28.98, 41.0), "Seoul" => (126.98, 37.57),
    "Bangkok" => (100.5, 13.75), "Jakarta" => (106.8, -6.2),
)
flows = [
    ("Mexico City", "Los Angeles", 180), ("Mumbai", "Dubai", 150),
    ("Beijing", "Toronto", 90), ("Lagos", "London", 70), ("Cairo", "Dubai", 60),
    ("Jakarta", "Singapore", 130), ("Istanbul", "Berlin", 85), ("Delhi", "London", 95),
    ("Sao Paulo", "New York", 55), ("Moscow", "Berlin", 40), ("Seoul", "Los Angeles", 65),
    ("Bangkok", "Tokyo", 30), ("Nairobi", "London", 45), ("Johannesburg", "London", 50),
    ("Mexico City", "New York", 75), ("Mumbai", "New York", 60), ("Lagos", "New York", 35),
    ("Cairo", "Paris", 40), ("Istanbul", "Paris", 55), ("Delhi", "Dubai", 200),
    ("Jakarta", "Sydney", 25), ("Beijing", "Los Angeles", 100), ("Seoul", "Tokyo", 20),
    ("Toronto", "New York", 15), ("Nairobi", "Dubai", 30), ("Johannesburg", "Beijing", 20),
    ("Sao Paulo", "Toronto", 25), ("Bangkok", "Singapore", 40), ("Mumbai", "Singapore", 45),
    ("Lagos", "Dubai", 28),
]
df = DataFrame(
    ORIGIN_NAME => [f[1] for f in flows],
    DEST_NAME => [f[2] for f in flows],
    ORIGIN_LON => [city_coords[f[1]][1] for f in flows],
    ORIGIN_LAT => [city_coords[f[1]][2] for f in flows],
    DEST_LON => [city_coords[f[2]][1] for f in flows],
    DEST_LAT => [city_coords[f[2]][2] for f in flows],
    FLOW => [f[3] for f in flows],
)

# --- Simplified world coastlines (stylized, hand-digitised lon/lat) -----------
north_america = Point2f[
    (-168, 66), (-162, 70), (-156, 71), (-140, 70), (-128, 70), (-115, 68), (-110, 68),
    (-95, 68), (-90, 64), (-94, 59), (-88, 56), (-82, 53), (-79, 55), (-78, 60),
    (-72, 62), (-65, 60), (-61, 56), (-56, 52), (-60, 47), (-66, 45), (-70, 43),
    (-70, 41.5), (-74, 40), (-76, 35), (-81, 31), (-80, 26), (-82, 27), (-84, 30),
    (-89, 30), (-94, 29), (-97, 26), (-97, 22), (-95, 18.5), (-91, 19), (-90, 21),
    (-87, 21), (-88, 16), (-84, 15.5), (-83, 10), (-79, 9), (-77, 8), (-80, 7.5),
    (-85, 10), (-87, 13), (-92, 15), (-97, 16), (-105, 20), (-110, 27), (-114, 31),
    (-117, 32.5), (-121, 35), (-124, 40), (-124, 47), (-128, 51), (-133, 56),
    (-140, 60), (-148, 60.5), (-152, 58), (-158, 56), (-164, 55), (-158, 58.5),
    (-162, 61), (-165, 64), (-168, 66),
]
greenland = Point2f[
    (-55, 60), (-45, 60), (-40, 65), (-22, 70), (-20, 76), (-18, 82), (-40, 83),
    (-60, 82), (-70, 78), (-58, 75), (-52, 70), (-55, 60),
]
south_america = Point2f[
    (-77, 8), (-72, 12), (-63, 10.5), (-52, 5), (-50, 0), (-44, -2), (-35, -5),
    (-35, -9), (-39, -15), (-41, -22), (-48, -26), (-53, -34), (-58, -35), (-57, -38),
    (-62, -39), (-65, -42), (-65, -47), (-68, -50), (-69, -52), (-66, -55), (-71, -54),
    (-75, -50), (-74, -42), (-72, -35), (-71, -28), (-70, -18), (-76, -14), (-81, -6),
    (-80, -2), (-78, 2), (-77, 8),
]
africa = Point2f[
    (-17, 21), (-13, 27), (-9, 32), (-6, 35.8), (10, 37), (11, 33), (20, 32), (25, 32),
    (32.5, 30), (35, 24), (38, 18), (43, 12), (51, 12), (48, 5), (41, -2), (40, -10),
    (40, -16), (35, -22), (33, -27), (30, -31), (25, -34), (19, -34.5), (15, -27),
    (12, -17), (13, -9), (9, -1), (9, 4), (5, 5), (-3, 5), (-8, 4.5), (-13, 8),
    (-17, 14), (-17, 21),
]
eurasia = Point2f[
    (-9, 37), (-9, 43), (-2, 43.5), (-1, 46), (-4.5, 48.5), (2, 51), (5, 53), (8, 55),
    (8, 57), (10.5, 57.5), (10, 54.5), (14, 54), (20, 54.5), (21, 57), (24, 57.5),
    (23.5, 59.5), (30, 60), (33, 66), (40, 66), (44, 68), (60, 69), (70, 73), (80, 73),
    (100, 77), (115, 74), (140, 72), (160, 70), (170, 70), (180, 68), (180, 65),
    (170, 60), (162, 56), (157, 51), (156, 57), (150, 59.5), (143, 59), (137, 54),
    (141, 52), (140, 48), (135, 43), (130, 42.5), (129, 38), (129, 35), (126, 34.5),
    (126, 37.5), (125, 39.5), (121, 39), (122, 41), (118, 39), (119, 37), (122, 37),
    (120, 34), (122, 30), (120, 26), (116, 23), (110, 21), (108, 21.5), (106, 18),
    (109, 13), (105, 9), (103, 10.5), (100, 13), (99, 9), (101, 6.5), (103, 4),
    (104, 1.5), (101, 3), (98, 8), (98, 16), (94, 17), (92, 21), (90, 22), (87, 21.5),
    (85, 19.5), (80, 15), (80, 10), (77.5, 8), (76, 11), (73, 17), (72.8, 21), (70, 21),
    (68, 23.5), (66, 25), (61, 25), (57, 26), (56, 27), (52, 28), (50, 30), (48, 30),
    (50, 26), (51, 24.5), (54, 24), (56, 26), (56.5, 24.5), (59, 22.5), (55, 17),
    (52, 16), (45, 13), (43, 13), (39, 21), (35, 28), (34.5, 29.5), (34, 31), (35, 34),
    (36, 36.5), (30, 36.5), (27, 37), (26.5, 40.5), (23, 40), (24, 38), (22, 37),
    (21, 39), (19, 42), (14, 45), (12.5, 44), (16, 41.5), (18, 40), (16, 38),
    (15.7, 40), (12, 42), (10, 44), (7, 43.5), (3, 43), (3, 41.5), (0, 39),
    (-1, 37.5), (-5, 36), (-9, 37),
]
scandinavia = Point2f[
    (5, 59), (5, 62), (14, 67), (20, 70), (28, 71), (31, 70), (25, 66), (21, 63),
    (18, 60), (16, 56), (12, 56), (11, 59), (8, 58), (5, 59),
]
britain = Point2f[
    (-5, 50), (1.5, 51), (1.5, 53), (-0.5, 54.5), (-2, 56), (-2, 57.7), (-4, 58.6),
    (-6, 57), (-5, 55), (-3, 54.5), (-4.5, 53), (-5, 51.5), (-5, 50),
]
ireland = Point2f[(-10, 52), (-6, 52), (-6, 54.5), (-8, 55), (-10, 53.5)]
japan = Point2f[
    (130, 31), (132, 34), (135, 34), (140, 35), (141, 38), (142, 41.5), (140, 41),
    (139.5, 38), (136.5, 37), (133, 35.5), (130, 34), (130, 31),
]
australia = Point2f[
    (114, -22), (114, -26), (115, -34), (118, -35), (124, -33.5), (131, -31.5),
    (135, -34.5), (138, -35), (140, -38), (146, -39), (150, -37.5), (153, -31),
    (153, -25), (146, -19), (145.5, -15), (142.5, -10.7), (141.5, -13), (139, -17),
    (136, -12), (132, -11.5), (129, -15), (125, -14), (122, -17), (114, -22),
]
sumatra = Point2f[(95, 5.5), (98, 4), (104, -1), (106, -6), (102, -4), (98, 0), (95, 5.5)]
java = Point2f[(105.5, -6.5), (114.5, -7.5), (114, -8.7), (106, -7.5), (105.5, -6.5)]
borneo = Point2f[
    (109, 1.5), (111, 1.8), (117, 7), (119, 5), (118, 1), (116, -3.8), (110, -3), (109, 1.5),
]
new_guinea = Point2f[
    (131, -1), (138, -1.8), (147, -6), (150, -10), (143, -9), (138, -8), (132, -4), (131, -1),
]
madagascar = Point2f[(44, -25), (47, -25), (50, -15), (49, -12), (47, -15), (44, -20), (44, -25)]
continents = [
    north_america, greenland, south_america, africa, eurasia, scandinavia, britain,
    ireland, japan, australia, sumatra, java, borneo, new_guinea, madagascar,
]

# --- Plot -------------------------------------------------------------------
fig = Figure(size = (1600, 900), fontsize = 14, backgroundcolor = PAGE_BG)

ax = Axis(
    fig[1, 1];
    title = "flowmap-origin-destination · julia · makie · anyplot.ai",
    titlesize = 20,
    titlecolor = INK,
    backgroundcolor = PAGE_BG,
    aspect = DataAspect(),
)
hidedecorations!(ax)
hidespines!(ax)
xlims!(ax, -170, 180)
ylims!(ax, -57, 80)

for continent in continents
    poly!(ax, continent; color = LAND_FILL, strokecolor = LAND_LINE, strokewidth = 1.0)
end

# Node totals in first-appearance order (deterministic, no Dict iteration order)
node_names = unique(vcat(df[!, ORIGIN_NAME], df[!, DEST_NAME]))
node_totals = [
    sum(df[df[!, ORIGIN_NAME] .== n, FLOW]) + sum(df[df[!, DEST_NAME] .== n, FLOW])
    for n in node_names
]
node_pos = Dict(
    vcat(
        [r[ORIGIN_NAME] => (r[ORIGIN_LON], r[ORIGIN_LAT]) for r in eachrow(df)],
        [r[DEST_NAME] => (r[DEST_LON], r[DEST_LAT]) for r in eachrow(df)],
    ),
)

# The Middle East / South Asia corridor cluster crosses over itself the most
# densely, so its arcs get a wider curvature spread and lower alpha.
crowded_hubs = ["Delhi", "Mumbai", "Dubai", "Cairo", "Nairobi", "Istanbul"]
min_flow, max_flow = extrema(df[!, FLOW])

for r in eachrow(df)
    x0, y0, x1, y1 = r[ORIGIN_LON], r[ORIGIN_LAT], r[DEST_LON], r[DEST_LAT]
    dx, dy = x1 - x0, y1 - y0
    is_crowded = r[ORIGIN_NAME] in crowded_hubs && r[DEST_NAME] in crowded_hubs
    curvature = is_crowded ? 0.22 : 0.15
    cx = (x0 + x1) / 2 - dy * curvature
    cy = (y0 + y1) / 2 + dx * curvature
    t = range(0, 1; length = 40)
    arc_x = @. (1 - t)^2 * x0 + 2 * (1 - t) * t * cx + t^2 * x1
    arc_y = @. (1 - t)^2 * y0 + 2 * (1 - t) * t * cy + t^2 * y1
    norm_flow = (r[FLOW] - min_flow) / (max_flow - min_flow)
    lines!(
        ax, arc_x, arc_y;
        color = (get(FLOW_CMAP, norm_flow), is_crowded ? 0.5 : 0.6),
        linewidth = 1.5 + 7.5 * norm_flow,
    )
end

peak_total = maximum(node_totals)
node_size(total) = 8 + 14 * (total / peak_total)
scatter!(
    ax, [node_pos[n][1] for n in node_names], [node_pos[n][2] for n in node_names];
    color = BRAND, markersize = node_size.(node_totals),
    strokecolor = PAGE_BG, strokewidth = 1.5,
)

# Label the five busiest hubs, below their node so the label stays off the arcs
for i in sortperm(node_totals; rev = true)[1:5]
    x, y = node_pos[node_names[i]]
    text!(
        ax, x, y - 4;
        text = node_names[i], color = INK, fontsize = 13,
        align = (:center, :top), font = :bold,
    )
end

# Key row under the map: colour scale for flow volume, marker sizes for city totals
Colorbar(
    fig[2, 1];
    colormap = FLOW_CMAP,
    limits = (min_flow, max_flow),
    vertical = false,
    label = FLOW,
    labelcolor = INK,
    ticklabelcolor = INK_SOFT,
    ticklabelsize = 12,
    labelsize = 14,
    width = Relative(0.38),
    halign = :left,
)
key_totals = round.(Int, range(minimum(node_totals), peak_total; length = 3), RoundNearest)
Legend(
    fig[2, 1],
    [MarkerElement(marker = :circle, color = BRAND, markersize = node_size(v)) for v in key_totals],
    string.(key_totals),
    "City size: total flow (thousands / year)";
    orientation = :horizontal,
    titleposition = :top,
    halign = :right,
    tellwidth = false,
    framevisible = false,
    labelcolor = INK_SOFT,
    titlecolor = INK,
    titlesize = 14,
    labelsize = 12,
)
rowgap!(fig.layout, 1, 4)

# --- Save ---------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
