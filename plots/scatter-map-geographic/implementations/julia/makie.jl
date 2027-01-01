# anyplot.ai
# scatter-map-geographic: Scatter Map with Geographic Points
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: pending | Updated: 2026-12-26

using CairoMakie
using Colors
using DataFrames

# --- Theme tokens -------------------------------------------------------
THEME       = get(ENV, "ANYPLOT_THEME", "light")
PAGE_BG     = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
ELEVATED_BG = THEME == "light" ? colorant"#F2ECDD" : colorant"#2F2F29"
INK         = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
INK_SOFT    = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
LAND_FILL   = THEME == "light" ? colorant"#EFEADA" : colorant"#242420"

# Imprint palette, marks ramp: colored points sit on the page (style guide, "Continuous Data")
IMPRINT_SEQ = THEME == "light" ?
    cgrad([colorant"#009E73", colorant"#024582", colorant"#351E45"], [0.0, 0.687, 1.0]) :
    cgrad([colorant"#6F7E20", colorant"#009E73", colorant"#CDD9FF"], [0.0, 0.21, 1.0])

# --- Robinson projection ---------------------------------------------------
# CairoMakie has no map projections installed, so the Robinson table (Robinson
# 1974, every 5 degrees of latitude) is interpolated here and applied to the
# basemap, the graticule and the points alike.
ROB_X = [1.0000, 0.9986, 0.9954, 0.9900, 0.9822, 0.9730, 0.9600, 0.9427, 0.9216, 0.8962,
         0.8679, 0.8350, 0.7986, 0.7597, 0.7186, 0.6732, 0.6213, 0.5722, 0.5322]
ROB_Y = [0.0000, 0.0620, 0.1240, 0.1860, 0.2480, 0.3100, 0.3720, 0.4340, 0.4958, 0.5571,
         0.6176, 0.6769, 0.7346, 0.7903, 0.8435, 0.8936, 0.9394, 0.9761, 1.0000]

function robinson(lon, lat)
    t = clamp(abs(lat), 0, 90) / 5
    i = min(floor(Int, t) + 1, length(ROB_X) - 1)
    f = t - (i - 1)
    plen = ROB_X[i] + f * (ROB_X[i + 1] - ROB_X[i])
    pdfe = ROB_Y[i] + f * (ROB_Y[i + 1] - ROB_Y[i])
    return Point2f(0.8487 * plen * deg2rad(lon), sign(lat) * 1.3523 * pdfe)
end

# A coastline is a ring of (lon, lat) vertices; edges are subdivided before
# projecting so they bend with the projection.
function project_ring(vertices)
    pts = Point2f[]
    for k in eachindex(vertices)
        (lon1, lat1) = vertices[k]
        (lon2, lat2) = vertices[mod1(k + 1, length(vertices))]
        steps = max(1, ceil(Int, max(abs(lon2 - lon1), abs(lat2 - lat1)) / 2))
        for s in 0:(steps - 1)
            push!(pts, robinson(lon1 + (lon2 - lon1) * s / steps, lat1 + (lat2 - lat1) * s / steps))
        end
    end
    return pts
end

# --- Basemap: hand-digitized low-resolution coastlines (lon, lat) ----------
north_america = [(-168, 65.5), (-163, 68), (-166, 68.8), (-156.5, 71.3), (-141, 69.7), (-128, 70),
    (-115, 68.5), (-100, 67.8), (-95, 68.7), (-90, 68.5), (-85, 69.5), (-82, 67), (-86, 66),
    (-89, 64), (-94, 61), (-93, 58.8), (-88, 56.5), (-82, 55.3), (-82, 52.5), (-79, 51.5),
    (-78.5, 55), (-77, 58.5), (-78, 62.2), (-73.5, 62.2), (-70, 59), (-64, 60), (-62, 57),
    (-56, 52), (-60, 50), (-67, 49), (-64.5, 48.5), (-65, 46), (-61, 45.5), (-66, 44.2),
    (-70, 43.5), (-70.5, 41.8), (-74, 40.5), (-75.5, 38), (-76, 35), (-78, 33.8), (-81, 31.5),
    (-80, 27), (-80.3, 25.2), (-81.8, 26.2), (-82.7, 28), (-84, 30), (-87.5, 30.3), (-89.5, 30.2),
    (-89, 29), (-91, 29.3), (-94, 29.5), (-97.2, 27.5), (-97.5, 24), (-97.8, 22), (-96, 19),
    (-94, 18.2), (-91, 18.7), (-90.5, 21), (-87, 21.5), (-88, 18.5), (-88.5, 16), (-84, 15.8),
    (-83.3, 12.5), (-83.5, 10.8), (-81.5, 9), (-79.5, 9.5), (-77.5, 8.7), (-78.5, 8.2),
    (-80.5, 7.3), (-83, 8.3), (-85.7, 10), (-87.5, 13), (-91.5, 14), (-94.5, 16), (-96, 15.7),
    (-100, 17), (-105.5, 20), (-105.5, 22.5), (-108, 25.5), (-110.5, 27.8), (-112.8, 31),
    (-114.8, 31.7), (-113, 28), (-110.5, 24.3), (-109.7, 23), (-112, 24.8), (-114.5, 28),
    (-116, 30.5), (-117.1, 32.5), (-120.5, 34.5), (-122.5, 37.8), (-124.2, 40.5), (-124, 46.2),
    (-123, 48.4), (-125, 50), (-130, 54.5), (-134, 58), (-140, 59.8), (-146, 60.8), (-150, 59.5),
    (-154, 57.5), (-158, 56), (-162, 55), (-158, 58.5), (-162, 59.8), (-165, 61.5), (-161, 64),
    (-166, 64.5)]
south_america = [(-77.5, 8.7), (-76, 9.5), (-75.5, 11), (-72, 12), (-71.5, 10.5), (-71, 12),
    (-68, 10.5), (-64, 10.5), (-61.5, 10.5), (-60, 8.5), (-57, 6), (-54, 5.8), (-51, 4.5),
    (-50, 1.5), (-50, -0.5), (-47, -1), (-44, -2.5), (-40, -3), (-35, -5.2), (-34.8, -8),
    (-37, -11.5), (-39, -14), (-39, -18), (-41, -22), (-44.5, -23), (-48.5, -26), (-48.7, -28.5),
    (-52, -32), (-54, -34.5), (-56, -34.8), (-58.5, -34.2), (-57.2, -36.5), (-57.5, -38),
    (-62, -39), (-62.3, -41), (-65, -41), (-64, -42.8), (-65.5, -45), (-67.5, -46.5), (-66, -48),
    (-69, -51.5), (-68.5, -52.7), (-71, -54), (-74, -52), (-75, -47), (-73.7, -43), (-73.5, -37),
    (-71.7, -33), (-71.5, -30), (-70.3, -23), (-70.3, -18.3), (-75, -15.5), (-76.3, -13.5),
    (-78.5, -10), (-81, -6), (-81, -4.5), (-80, -2.7), (-80.5, -1), (-80, 1), (-78.8, 1.8),
    (-77.3, 4), (-77.5, 7)]
africa = [(32.3, 31.3), (29, 30.9), (25, 31.7), (20, 30.9), (15, 32.3), (11, 33), (10.5, 37),
    (8, 36.9), (3, 36.8), (-2, 35.2), (-5.3, 35.8), (-6.8, 34), (-9.5, 30.5), (-10, 29),
    (-13, 27.7), (-16, 23.5), (-17, 21), (-16.5, 16), (-17.4, 14.7), (-16.8, 12.5), (-13.5, 9.5),
    (-11.5, 7), (-7.5, 4.4), (-4, 5.2), (0, 5.8), (3, 6.4), (6, 4.3), (8.5, 4.5), (9.8, 3.5),
    (9.5, 1), (9.3, -2), (11, -4.5), (12.3, -6), (13.5, -11.5), (11.8, -17), (14.5, -22.5),
    (15, -26), (16.5, -28.6), (18.3, -32.8), (20, -35), (25, -34), (27, -33.5), (30, -31),
    (32.5, -28.5), (32.8, -26), (35.5, -24), (35, -20), (40.5, -15), (40.5, -10.5), (39, -6),
    (41, -2), (43.5, 1), (48, 5), (51, 10.5), (51, 12), (43.2, 11.8), (43, 12.7), (41, 14.5),
    (38.5, 18), (37, 21), (35, 24.5), (33.5, 27.2), (32.6, 29.9)]
eurasia = [(-9, 37), (-9, 43), (-2, 43.5), (-1.5, 46), (-4.5, 48.5), (-1, 49.5), (2, 51),
    (5, 53.5), (8.5, 55), (8.5, 57.2), (10.5, 57.7), (10.5, 55), (12, 54.3), (19, 54.5), (21, 57),
    (24, 57.5), (24, 59.5), (30, 60), (22, 60.5), (21.5, 63), (25, 65.3), (22, 65.8), (17.5, 62.5),
    (18.5, 60), (16.5, 57), (14.5, 56), (12.5, 56), (11.5, 58.5), (8, 58), (5.5, 59), (5, 62),
    (10, 64), (14, 67.5), (19, 70), (25, 71), (31, 70), (40, 67.5), (41, 66.5), (44, 68),
    (54, 68.5), (60, 69.5), (68, 69), (73, 72.5), (80, 73), (87, 75), (100, 77.5), (105, 77),
    (113, 74), (128, 72.5), (140, 72.5), (150, 71), (160, 69.5), (170, 70), (180, 68.5),
    (180, 65), (172, 62), (164, 60), (162, 56), (156, 51), (155.5, 57), (155, 59.5), (143, 59.3),
    (135, 55), (141, 53), (140, 48), (135, 43.5), (131, 42.5), (129.5, 40.5), (128, 38.5),
    (129.5, 35.5), (126.5, 34.5), (126.5, 37.5), (125, 39.5), (121.5, 39), (118, 39), (122, 37),
    (119, 35), (121.5, 31.5), (122, 29), (119.5, 25.5), (116, 22.5), (110, 21), (108, 21.5),
    (106.5, 19), (109, 15), (109, 11.5), (105, 8.7), (105, 10), (103, 10.5), (100.5, 13.3),
    (99.5, 10), (101, 6.5), (103.5, 4), (104.2, 1.4), (101, 2.8), (100.3, 6), (98.3, 8.2),
    (98.5, 12), (97.7, 16.5), (94.5, 16.3), (94, 19), (92, 21), (90.5, 22.3), (87, 21.5),
    (86.5, 20), (80.2, 15.5), (80, 13), (79.8, 10.3), (78, 8.3), (77, 8.1), (76, 10.5),
    (74.5, 14.5), (73, 18), (72.8, 21), (70, 21), (68.5, 23.5), (66.5, 25.3), (61.5, 25.2),
    (57, 25.7), (56.5, 27), (54, 26.7), (51, 28), (48.8, 30), (48, 29.8), (50, 26), (51.5, 24.5),
    (54, 24), (56.3, 26), (56.5, 24.5), (59.8, 22.5), (58.5, 20.5), (55, 17), (52, 16),
    (48, 14), (45, 12.8), (43.3, 12.8), (42.8, 15), (41, 19), (39, 22), (36.8, 26), (34.8, 28.2),
    (34.3, 27.8), (34.9, 29.5), (34.2, 31.3), (35.5, 33), (36, 36), (32, 36.2), (29, 36.5),
    (27, 37), (26.5, 39.5), (26.2, 40.5), (24, 40), (22.8, 40.3), (23.5, 38), (22.7, 36.5),
    (21.5, 37), (19.5, 40), (19, 42), (15.5, 45), (13.5, 45.5), (12.3, 45.3), (12.5, 43.8),
    (16, 41.8), (18.5, 40.2), (16.5, 38.5), (15.7, 38), (16, 39.8), (15.5, 40), (12, 41.5),
    (10.5, 43), (8.8, 44.3), (6.5, 43.2), (3.3, 43.2), (3, 42), (0.8, 41), (-0.3, 39.5),
    (0, 38.7), (-1.5, 37.2), (-5.3, 36.2), (-6.3, 36.7)]
australia = [(113.2, -22), (114, -26), (115, -30), (115, -34), (118, -35), (123.5, -34),
    (126, -32.3), (131, -31.5), (134, -32.8), (135.7, -34.8), (137.5, -33), (138, -35.5),
    (140, -37.8), (144, -38.3), (146.3, -39), (150, -37.5), (151.2, -33.8), (153, -31),
    (153.5, -28), (153, -25.5), (150.8, -22.5), (149, -20.5), (146, -18.5), (145.3, -15),
    (143.8, -14), (142.5, -10.7), (141.5, -13), (141.5, -16.5), (139.5, -17.5), (137, -15.8),
    (135.5, -14.8), (136.8, -12.2), (132.5, -11.5), (130, -13.2), (129.5, -15), (127, -14),
    (125, -15), (122.2, -17.3), (121, -19.5), (117, -20.7), (114, -22)]
islands = [
    [(-5, 50), (1.5, 51), (1.7, 52.8), (-0.5, 54), (-2, 56), (-2, 57.6), (-4, 58.6), (-6, 58),
     (-5, 55.5), (-3, 54.8), (-3, 53.4), (-4.5, 53), (-5, 51.8), (-3.5, 51.3)],           # Great Britain
    [(-10, 52), (-6, 52.2), (-6, 54.5), (-8, 55.2), (-10, 54)],                           # Ireland
    [(-24, 65.5), (-22, 63.8), (-18, 63.5), (-14, 64.5), (-14, 66), (-18, 66.2), (-22, 66.4)],  # Iceland
    [(-73, 78), (-60, 82), (-30, 83.5), (-20, 80), (-18, 75), (-22, 70), (-32, 68), (-40, 65),
     (-43, 60), (-50, 62), (-54, 67), (-56, 72), (-68, 76)],                              # Greenland
    [(-80, 73.5), (-68, 70), (-62, 66.5), (-65, 63), (-72, 63.5), (-78, 64.5), (-74, 68),
     (-85, 70)],                                                                          # Baffin Island
    [(-85, 22), (-82, 23.2), (-77, 21.5), (-74.2, 20.2), (-78, 20.5), (-82, 22.2)],       # Cuba
    [(-74.4, 18.5), (-72, 19.9), (-68.4, 18.6), (-71.5, 17.8)],                           # Hispaniola
    [(130.8, 33.8), (135, 33.5), (137, 34.6), (140, 35), (141, 38), (141.5, 41), (140, 40.5),
     (139.8, 38), (137, 37), (136, 36), (132, 35.5)],                                     # Honshu
    [(140, 42), (141.5, 43.2), (145.5, 43.3), (143, 42)],                                 # Hokkaido
    [(95.3, 5.6), (98.7, 3.7), (103.5, -0.8), (106, -3.2), (105.8, -5.8), (102, -4), (98.5, 0.5)],  # Sumatra
    [(105.5, -6.8), (108, -6.5), (114.5, -7.8), (114.5, -8.7), (106, -7.4)],              # Java
    [(109, 1.5), (111, 1.8), (114, 4.5), (117, 7), (119, 5.2), (118, 1), (116.5, -3.5),
     (114, -4), (111, -3), (110, -1.5)],                                                  # Borneo
    [(131, -1), (135, -3.3), (138, -1.8), (145, -4.5), (147.5, -6.5), (150.5, -10.5), (146, -8),
     (143.5, -9), (141, -9.2), (138, -8.3), (137.5, -5.5), (132.5, -4)],                  # New Guinea
    [(120.5, 18.5), (122.2, 18.4), (121.5, 15.5), (124, 13), (122, 13.5), (120.6, 14.2),
     (119.9, 16.3)],                                                                      # Luzon
    [(122, 7), (125.5, 9.8), (126.5, 7), (125.5, 5.8), (123.5, 7.5)],                     # Mindanao
    [(119.5, -5.5), (119, -3), (120.5, 1), (125, 1.5), (121, -1), (122.5, -4.5)],         # Sulawesi
    [(49.3, -12), (50.5, -15.5), (47.5, -24.5), (45, -25.5), (43.5, -22), (44.5, -16)],   # Madagascar
    [(79.8, 9.8), (81.8, 7.5), (80.5, 6), (79.8, 7.5)],                                   # Sri Lanka
    [(172.7, -34.5), (175.5, -37), (178.5, -37.7), (176, -41.5), (174.8, -41.2),
     (174.5, -39)],                                                                       # New Zealand, North Island
    [(172.7, -40.5), (174.3, -41.7), (171, -44.5), (169, -46.6), (166.5, -46), (170.5, -43)],  # South Island
    [(144.7, -40.8), (148.3, -40.9), (147.9, -43.2), (146, -43.5)],                       # Tasmania
]
inland_seas = [
    [(28, 42), (28.8, 44.5), (30.5, 46), (33.5, 46), (33.5, 44.8), (35, 45), (37.5, 47),
     (38, 46.5), (37.5, 44.5), (41, 41.8), (36, 41.2), (31, 41.1)],                       # Black Sea
    [(47, 45), (50, 46.5), (53, 46.5), (53, 44), (51, 43), (52.5, 41.5), (53, 39.5), (54, 37.2),
     (50.5, 37), (49, 38.5), (49.5, 40.3), (47.8, 42)],                                   # Caspian Sea
]
continents = [project_ring.([north_america, south_america, africa, eurasia, australia]); project_ring.(islands)]
seas = project_ring.(inland_seas)

# Columns: set these to your table's column names
const LONGITUDE = "Longitude (°)"     # role: x
const LATITUDE  = "Latitude (°)"      # role: y
const MAGNITUDE = "Magnitude"         # role: size
const DEPTH     = "Depth (km)"        # role: value

# Data: M6.9+ earthquakes of 2024 and 2025 (USGS catalog, public domain), replace
# this block with your own table, for example df = CSV.read("quakes.csv", DataFrame)
# lat, lon, magnitude, depth (km)
events = [
    (37.5, 137.3, 7.5, 10), (41.3, 78.7, 7.0, 13), (-4.1, 143.1, 6.9, 41), (23.8, 121.6, 7.4, 40),
    (-15.8, -74.5, 7.2, 24), (6.1, 123.2, 7.1, 640), (-23.1, -67.8, 7.4, 127), (31.8, 131.5, 7.1, 24),
    (52.9, 160.1, 7.0, 29), (-19.8, -175.1, 6.9, 96), (40.4, -125, 7.0, 10), (-17.7, 168.1, 7.3, 54),
    (28.6, 87.4, 7.1, 10), (17.7, -82.4, 7.6, 14), (22, 95.9, 7.7, 10), (-20.3, -174.1, 7.0, 29),
    (52.5, -32.1, 6.9, 10), (-6.3, 151.6, 6.9, 9), (-56.8, -68.1, 7.4, 10), (54.6, -160.5, 7.3, 38),
    (52.8, 160.7, 7.4, 34), (-57.6, 157, 7.0, 31), (52.5, 160.2, 8.8, 35), (52.2, 159.8, 6.9, 37),
    (-60.3, -61.9, 7.5, 10), (53.2, 160.2, 7.4, 58), (53.1, 160.7, 7.8, 27), (11.2, 124.1, 6.9, 10),
    (7.3, 126.7, 7.4, 59), (-60.2, -61.8, 7.6, 6), (60.3, -139.5, 7.0, 10), (41, 142.2, 7.6, 41),
]
df = DataFrame(
    LONGITUDE => Float64[e[2] for e in events],
    LATITUDE => Float64[e[1] for e in events],
    MAGNITUDE => Float64[e[3] for e in events],
    DEPTH => Float64[e[4] for e in events],
)

# --- Plot ----------------------------------------------------------------
mag_to_size(m) = 9 + (m - 6.5) * 9.0

fig = Figure(
    size            = (1600, 900),
    fontsize        = 14,
    backgroundcolor = PAGE_BG,
)

lon_ticks = -180:60:180
lat_ticks = -60:20:80
lat_floor = minimum(df[!, LATITUDE]) - 5  # frame bottom, clear of the southernmost event
ax = Axis(
    fig[1, 1];
    title              = "scatter-map-geographic · julia · makie · anyplot.ai",
    titlesize          = 20,
    titlecolor         = INK,
    xlabel             = LONGITUDE,
    ylabel             = LATITUDE,
    xlabelsize         = 14,
    ylabelsize         = 14,
    xlabelcolor        = INK,
    ylabelcolor        = INK,
    xticklabelsize     = 12,
    yticklabelsize     = 12,
    xticklabelcolor    = INK_SOFT,
    yticklabelcolor    = INK_SOFT,
    xtickcolor         = INK_SOFT,
    ytickcolor         = INK_SOFT,
    # ticks sit where the graticule meets the frame: meridians at the bottom
    # edge, parallels at the left edge
    xticks             = ([robinson(lon, lat_floor).data[1] for lon in lon_ticks], string.(lon_ticks)),
    yticks             = ([robinson(0, lat).data[2] for lat in lat_ticks], string.(lat_ticks)),
    backgroundcolor    = PAGE_BG,
    topspinevisible    = false,
    rightspinevisible  = false,
    leftspinecolor     = INK_SOFT,
    bottomspinecolor   = INK_SOFT,
    xgridvisible       = false,
    ygridvisible       = false,
    aspect             = DataAspect(),
)
xlims!(ax, robinson(-180, 0)[1], robinson(180, 0)[1])
ylims!(ax, robinson(0, lat_floor)[2], robinson(0, last(lat_ticks))[2])

# Graticule: meridians and parallels bend with the projection
grid_color = RGBAf(INK.r, INK.g, INK.b, 0.15)
lat_path = lat_floor:2:last(lat_ticks)
for lon in lon_ticks
    lines!(ax, [robinson(lon, lat) for lat in lat_path]; color = grid_color, linewidth = 1)
end
for lat in lat_ticks
    lines!(ax, [robinson(lon, lat) for lon in -180:5:180]; color = grid_color, linewidth = 1)
end

for outline in continents
    poly!(ax, outline; color = LAND_FILL, strokecolor = INK_SOFT, strokewidth = 0.8)
end
for outline in seas
    poly!(ax, outline; color = PAGE_BG, strokecolor = INK_SOFT, strokewidth = 0.8)
end

depth_range = (0, ceil(maximum(df[!, DEPTH]) / 100) * 100)  # round bounds that span the data
sc = scatter!(
    ax, [robinson(lon, lat) for (lon, lat) in zip(df[!, LONGITUDE], df[!, LATITUDE])];
    markersize  = mag_to_size.(df[!, MAGNITUDE]),
    color       = df[!, DEPTH],
    colormap    = IMPRINT_SEQ,
    colorrange  = depth_range,
    strokewidth = 0.75,
    strokecolor = PAGE_BG,
)

Colorbar(
    fig[2, 1], sc;
    vertical       = false,
    flipaxis       = false,
    width          = Relative(0.4),
    label          = DEPTH,
    ticks          = range(depth_range...; step = 100),
    labelcolor     = INK,
    labelsize      = 13,
    ticklabelsize  = 11,
    ticklabelcolor = INK_SOFT,
    tickcolor      = INK_SOFT,
)

legend_magnitudes = ceil(minimum(df[!, MAGNITUDE]) * 2) / 2:0.5:floor(maximum(df[!, MAGNITUDE]) * 2) / 2
legend_elements = [
    MarkerElement(marker = :circle, color = INK_SOFT, markersize = mag_to_size(m))
    for m in legend_magnitudes
]
Legend(
    fig[1, 1], legend_elements, ["M $(m)" for m in legend_magnitudes], MAGNITUDE;
    tellwidth       = false,
    tellheight      = false,
    halign          = :left,
    valign          = :bottom,
    margin          = (20, 10, 24, 10),
    backgroundcolor = ELEVATED_BG,
    framevisible    = true,
    framecolor      = RGBAf(INK_SOFT.r, INK_SOFT.g, INK_SOFT.b, 0.35),
    framewidth      = 1,
    labelcolor      = INK_SOFT,
    titlecolor      = INK,
    labelsize       = 12,
    titlesize       = 13,
    patchsize       = (20, 20),
)

Label(
    fig[3, 1], "Earthquakes M6.9+, 2024 and 2025, source: USGS";
    color    = INK_SOFT,
    fontsize = 11,
    halign   = :center,
    tellwidth = false,
)

# --- Save ------------------------------------------------------------------
save("plot-$(THEME).png", fig; px_per_unit = 2)
