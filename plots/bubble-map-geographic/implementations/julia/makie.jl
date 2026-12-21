# anyplot.ai
# bubble-map-geographic: Bubble Map with Sized Geographic Markers
# Library: makie 0.24.16 | Julia 1.13.5
# Quality: pending | Updated: 2026-12-21

using CairoMakie
using Colors
using DataFrames

# --- Theme tokens ------------------------------------------------------------
const THEME     = get(ENV, "ANYPLOT_THEME", "light")
const PAGE_BG   = THEME == "light" ? colorant"#FAF8F1" : colorant"#1A1A17"
const INK       = THEME == "light" ? colorant"#1A1A17" : colorant"#F0EFE8"
const INK_SOFT  = THEME == "light" ? colorant"#4A4A44" : colorant"#B8B7B0"
const INK_MUTED = THEME == "light" ? colorant"#6B6A63" : colorant"#A8A79F"

const LAND_FILL = THEME == "light" ?
    RGBAf(0.87f0, 0.85f0, 0.80f0, 1.0f0) :
    RGBAf(0.24f0, 0.24f0, 0.22f0, 1.0f0)
const COAST_COLOR = THEME == "light" ?
    RGBAf(0.58f0, 0.56f0, 0.52f0, 1.0f0) :
    RGBAf(0.40f0, 0.40f0, 0.37f0, 1.0f0)

const GRAT_ALPHA = THEME == "light" ? 0.08f0 : 0.13f0
const GRAT_COLOR = RGBAf(INK.r, INK.g, INK.b, GRAT_ALPHA)

# Imprint palette — canonical order, one colour per region group
const IMPRINT_PALETTE = [
    colorant"#009E73", colorant"#C475FD", colorant"#4467A3", colorant"#BD8233",
    colorant"#AE3030", colorant"#2ABCCD", colorant"#954477", colorant"#99B314",
]

# Columns: set these to your table's column names
const CITY = "City"                  # role: label
const LAT = "Latitude (°)"           # role: y
const LON = "Longitude (°)"          # role: x
const POP = "Population (millions)"  # role: value
const REGION = "Region"              # role: group

# Data: major world cities by metro population (millions); replace with your own table
cities = [
    ("Tokyo", 35.68, 139.65, 37.4, "Asia"), ("Delhi", 28.61, 77.23, 32.9, "Asia"),
    ("Shanghai", 31.23, 121.47, 29.9, "Asia"), ("Dhaka", 23.81, 90.41, 22.4, "Asia"),
    ("Beijing", 39.90, 116.41, 21.9, "Asia"), ("Mumbai", 19.08, 72.88, 21.3, "Asia"),
    ("Osaka", 34.69, 135.50, 19.1, "Asia"), ("Karachi", 24.86, 67.01, 16.8, "Asia"),
    ("Istanbul", 41.01, 28.98, 15.5, "Asia"), ("Manila", 14.60, 120.98, 14.4, "Asia"),
    ("Bangkok", 13.76, 100.50, 10.7, "Asia"), ("Seoul", 37.57, 126.98, 9.8, "Asia"),
    ("Cairo", 30.04, 31.24, 21.3, "Africa"), ("Lagos", 6.52, 3.38, 15.4, "Africa"),
    ("Kinshasa", -4.32, 15.31, 15.6, "Africa"), ("Johannesburg", -26.20, 28.05, 6.2, "Africa"),
    ("Nairobi", -1.29, 36.82, 5.1, "Africa"),
    ("Moscow", 55.76, 37.62, 12.6, "Europe"), ("Paris", 48.86, 2.35, 11.1, "Europe"),
    ("London", 51.51, -0.13, 9.5, "Europe"), ("Madrid", 40.42, -3.70, 6.7, "Europe"),
    ("Berlin", 52.52, 13.40, 3.7, "Europe"),
    ("Mexico City", 19.43, -99.13, 22.1, "North America"), ("New York", 40.71, -74.01, 18.9, "North America"),
    ("Los Angeles", 34.05, -118.24, 12.4, "North America"), ("Chicago", 41.88, -87.63, 8.9, "North America"),
    ("Toronto", 43.65, -79.38, 6.3, "North America"),
    ("Sao Paulo", -23.55, -46.63, 22.6, "South America"), ("Buenos Aires", -34.60, -58.38, 15.6, "South America"),
    ("Rio de Janeiro", -22.91, -43.17, 13.7, "South America"), ("Bogota", 4.71, -74.07, 11.3, "South America"),
    ("Lima", -12.05, -77.04, 11.0, "South America"),
    ("Sydney", -33.87, 151.21, 5.4, "Oceania"), ("Melbourne", -37.81, 144.96, 5.2, "Oceania"),
    ("Auckland", -36.85, 174.76, 1.7, "Oceania"),
]
df = DataFrame(
    CITY => [c[1] for c in cities],
    LAT => [c[2] for c in cities],
    LON => [c[3] for c in cities],
    POP => [c[4] for c in cities],
    REGION => [c[5] for c in cities],
)

# Plot: reads only df and the constants above
regions = unique(df[!, REGION])

# Area-proportional bubble size: markersize scales with sqrt(population), not
# population itself, so visual AREA (not radius) tracks the data value.
pop_min = minimum(skipmissing(df[!, POP]))
pop_max = maximum(skipmissing(df[!, POP]))
const SIZE_MIN, SIZE_MAX = 15.0, 150.0
bubble_size(p) = SIZE_MIN + (SIZE_MAX - SIZE_MIN) * (sqrt(p) - sqrt(pop_min)) / (sqrt(pop_max) - sqrt(pop_min))

# --- Simplified continent basemap (own approximate coastlines) ---------------
# poly! auto-closes each polygon (last point connects back to first).
const _CONTINENTS_RAW = [
    # North America
    [(-168,65.5),(-162,70),(-156,71.3),(-141,69.6),(-128,70),(-115,68),(-95,68),
     (-85,69.5),(-82,66),(-88,64),(-94,60),(-93,57),(-82,55),(-79,51.5),(-78,55),
     (-77,60),(-70,59),(-65,60),(-62,57),(-56,52),(-60,50),(-66,50),(-64,47),
     (-61,46),(-66,44),(-70,43),(-70,41.7),(-74,40.5),(-76,37),(-76,35),(-81,31.5),
     (-80,27),(-80.3,25.2),(-82,26.5),(-83,29.5),(-86,30.3),(-89,30.2),(-90,29),
     (-94,29.5),(-97,27.5),(-97.5,22),(-96,19),(-94.5,18.2),(-91,18.7),(-90.5,21),
     (-87,21.5),(-88,16),(-84,15.8),(-83.3,11),(-81.5,9),(-79.5,9.5),(-77.3,8.5),
     (-78,7.2),(-80,7.3),(-83,8.3),(-86,11),(-87.5,13),(-91,14),(-94,16),(-97,15.8),
     (-101,17.3),(-105.5,20),(-105.5,22.5),(-109,25.5),(-112.5,29.5),(-114.7,31.7),
     (-112.8,27.5),(-110.3,23.5),(-112,24.8),(-114.5,28.5),(-117,32.5),(-118.5,34),
     (-121,35),(-122.5,37.5),(-124,40.5),(-124.5,46),(-124,48.3),(-127,50.5),
     (-130,54.5),(-134,58),(-140,60),(-146,60.8),(-152,59.5),(-157,57),(-163,55),
     (-158,58.5),(-162,60),(-165,62),(-165,64),(-168,65.5)],
    # South America
    [(-77.5,8.5),(-75.5,10.8),(-72,12),(-71.5,10.5),(-68,10.6),(-64,10.6),(-61,10.5),
     (-60,8.5),(-57,6),(-52,5),(-50,1.5),(-50,-0.5),(-44,-2.5),(-39,-3.5),(-35,-5.5),
     (-35,-9),(-39,-13.5),(-39,-18),(-41,-22),(-45,-23.5),(-48.5,-26),(-48.7,-28.5),
     (-52,-32),(-54,-34.5),(-57,-34.8),(-56.5,-36.5),(-57.5,-38),(-62,-39),(-65,-41),
     (-63.5,-42.8),(-65.5,-45),(-67.5,-46.5),(-66,-48),(-69,-51),(-68.5,-52.5),
     (-65,-55),(-70,-55),(-74,-52),(-75.5,-47),(-73.5,-42),(-73.5,-37),(-71.5,-31),
     (-70.5,-23),(-70.3,-18.5),(-76,-14),(-78,-10),(-81,-6),(-80,-3),(-80.5,-1),
     (-79.5,1.5),(-77.5,4),(-77.3,7),(-77.5,8.5)],
    # Europe (Iberia -> Atlantic coast -> Scandinavia -> European Russia -> Black Sea -> Balkans/Italy -> back)
    [(-9.5,36.5),(-9.5,41.5),(-8.5,43.5),(-2,43.5),(-1.5,46.2),(-4.5,48.5),
     (-1.5,49.6),(2,51.1),(4.3,51.3),(8.5,53.6),(8.5,55.7),(10.5,57.7),
     (11,59),(5.5,61),(6,65),(14,68),(21,70.5),(29,69.5),(40,65),(50,68),
     (60,68),(58,50),(47,47),(38,47),(33,44.5),(28.5,43.5),(27,41),
     (23.5,40),(22,36.5),(19,40),(16,38),(12,42),(9,44),(7.5,43.5),
     (3,43.3),(0,41),(-0.3,38),(-5.5,36),(-9.5,36.5)],
    # Africa (Gibraltar -> western bulge -> Gulf of Guinea -> Cape -> Horn of Africa -> Red Sea -> back)
    [(-5.5,35.9),(-6,33.5),(-9.5,30.5),(-13,23),(-17,21),(-16.5,16),
     (-17.5,14.7),(-16,12.5),(-11,7),(-8,5),(-3,5),(1.5,6.3),(4,6.4),
     (8.7,4.3),(9.5,2.2),(9,-0.7),(12,-5.8),(13.4,-8.8),(12.5,-17),
     (12,-22),(14.5,-22.5),(17.9,-32.6),(20,-34.8),(26,-33.9),(32.9,-26.8),
     (35.5,-18.8),(40.5,-14.5),(39.2,-6.8),(41.5,2),(45.5,2),(51.4,10),
     (45,11),(43.3,12.5),(40,15),(37.2,18),(35.5,21),(34.5,27.5),
     (33,31.5),(25,31.5),(19.5,32.8),(11.5,33),(10,37.3),(5,36.8),
     (-1,35.3),(-5.5,35.9)],
    # Asia (Bosphorus -> Siberian arctic coast -> Far East -> Southeast Asia ->
    #        India peninsula -> Arabian coast -> Levant -> back)
    [(29,41),(35,42),(41.5,41.5),(48,40),(54,47),(60,55),(60,70),(75,73),
     (105,73),(140,73),(160,70),(178,68),(179,62),(163,59),(158,51),
     (142,46),(132,43),(127,39),(129,35),(122,31),(120,23),(108,21),
     (109,11),(104,8),(100,6.5),(98.5,3),(98,8),(94,16),(92,21),(90,22),
     (86,20),(80.3,13.1),(79.8,9.5),(76,8.9),(73,15.5),(70,21),(67,24),
     (61,25.5),(56.3,27),(50,30),(48.5,29.5),(50,26),(56,22),(52,17),
     (42.5,16),(38,21),(35.2,27.9),(34.9,29.5),(35.2,31.8),(36,36),
     (29,41)],
    # Australia
    [(114,-22),(116,-33),(129,-32),(138,-35),(148,-38),(153,-28),
     (146,-19),(136,-12),(125,-15),(114,-22)],
    # New Zealand
    [(166,-46),(168,-44),(174,-41),(174,-38),(172,-40),(167,-45),(166,-46)],
    # Japan: Honshu, Hokkaido, Kyushu, Shikoku
    [(130.9,34),(132,35.5),(135.5,35.7),(136.8,37.3),(139,38),(140,40.5),(141.5,41.4),
     (142,39.5),(141,38),(140.8,36),(140.8,35.2),(139.8,35),(138.8,34.6),(137,34.6),
     (135.2,33.5),(135.1,34.5),(133,34.3),(131,33.9)],
    [(140,41.5),(140.3,43),(141.5,45.4),(145.5,43.3),(143,42),(141,42.5)],
    [(130,33.5),(131.5,33.7),(131.9,32.5),(131,31.2),(130.2,31.3),(129.8,32.7)],
    [(132.5,33.8),(134.5,34.2),(134.2,33.4),(133,32.8),(132.3,33.2)],
    # Great Britain and Ireland
    [(-5.5,50),(1.4,51.2),(1.7,52.8),(0,53.5),(-1.5,55),(-2,57.5),(-3.5,58.6),(-5,58.6),
     (-6,56.5),(-5,55),(-3,54.8),(-3,53.4),(-4.5,53.3),(-5,51.7),(-3,51.4)],
    [(-10,51.7),(-6,52),(-6,54),(-7.5,55.3),(-9.5,54.2),(-10,53)],
    # Philippines: Luzon, Visayas, Mindanao
    [(120.5,18.5),(122.2,18.4),(121.8,16),(122,14.2),(124,13.2),(120.7,13.8),(120,16)],
    [(122,11),(123.5,11.5),(125,11),(125,10),(123,9.5)],
    [(122,7),(123.5,8.5),(126.5,9),(126.3,6.5),(125,5.8),(123.5,7)],
    # Indonesia: Sumatra, Java, Borneo, Sulawesi, New Guinea
    [(95.3,5.5),(98,4),(104,-1),(106,-3),(105.8,-5.8),(102,-4),(98.5,0),(95.3,3)],
    [(105.2,-6.8),(108,-6.3),(114.5,-7.8),(114.5,-8.7),(106,-7.5)],
    [(109,1.5),(111,1.8),(117,7),(119,5),(118,1),(116,-3.8),(114,-4),(110,-3),(109,-1)],
    [(119.5,-5.5),(120.5,-2.5),(119.8,0.5),(124.8,1.5),(121,-1),(122.5,-4.8),(121,-3)],
    [(131,-1),(135,-3.3),(138,-1.7),(145,-4.5),(150,-10.5),(143,-9),(141,-9),(138,-8),(134,-4)],
]
const CONTINENTS = [[Point2f(p[1], p[2]) for p in c] for c in _CONTINENTS_RAW]

# --- Figure: landscape 1600x900 -> 3200x1800 at px_per_unit=2 ----------------
const title_str = "World's Largest Cities by Population · bubble-map-geographic · julia · makie · anyplot.ai"
const title_sz  = round(Int, 20 * min(1.0, 67 / length(title_str)))

fig = Figure(
    size            = (1600, 900),
    fontsize        = 12,
    backgroundcolor = PAGE_BG,
)

ax = Axis(
    fig[1, 1];
    title             = title_str,
    titlesize         = title_sz,
    titlecolor        = INK,
    xlabel            = LON,
    ylabel            = LAT,
    xlabelsize        = 14,
    ylabelsize        = 14,
    xlabelcolor       = INK,
    ylabelcolor       = INK,
    xticklabelsize    = 12,
    yticklabelsize    = 12,
    xticklabelcolor   = INK_SOFT,
    yticklabelcolor   = INK_SOFT,
    xtickcolor        = INK_SOFT,
    ytickcolor        = INK_SOFT,
    backgroundcolor   = PAGE_BG,
    topspinevisible   = false,
    rightspinevisible = false,
    leftspinecolor    = INK_SOFT,
    bottomspinecolor  = INK_SOFT,
    xgridvisible      = false,
    ygridvisible      = false,
    limits            = (-180, 180, -58, 78),
    xticks            = -180:60:180,
    yticks            = [-60, -30, 0, 30, 60],
)

# Land basemap, drawn first so bubbles sit on top of it
for pts in CONTINENTS
    poly!(ax, pts; color = LAND_FILL, strokecolor = COAST_COLOR, strokewidth = 0.6)
end

# Graticule: reference grid lines for geographic context
for lon in -180:30:180
    lines!(ax, [Float64(lon), Float64(lon)], [-58.0, 78.0]; color = GRAT_COLOR, linewidth = 0.5)
end
for lat in -60:30:60
    lines!(ax, [-180.0, 180.0], [Float64(lat), Float64(lat)]; color = GRAT_COLOR, linewidth = 0.5)
end

# Bubbles, one scatter! call per region so each becomes a labeled legend entry
for (i, name) in enumerate(regions)
    rows = dropmissing(df[df[!, REGION] .== name, :], [LON, LAT, POP])
    scatter!(ax, rows[!, LON], rows[!, LAT];
        markersize  = bubble_size.(rows[!, POP]),
        color       = IMPRINT_PALETTE[i],
        alpha       = 0.65,
        strokewidth = 1.0,
        strokecolor = PAGE_BG,
        label       = name,
    )
end

# --- Legends: region color key + bubble size key, stacked in a side column ---
legend_col = fig[1, 2] = GridLayout()

Legend(legend_col[1, 1], ax, REGION;
    titlesize      = 13,
    titlecolor     = INK,
    labelsize      = 12,
    labelcolor     = INK_SOFT,
    framevisible   = false,
    patchsize      = (14, 14),
    rowgap         = 4,
)

# Reference bubbles span the data: smallest, middle and largest population
legend_pops = round.([pop_min, (pop_min + pop_max) / 2, pop_max]; digits = 1)
size_elements = [
    MarkerElement(color = RGBAf(INK_MUTED.r, INK_MUTED.g, INK_MUTED.b, 0.65f0),
                  marker = :circle, markersize = bubble_size(p), strokewidth = 0)
    for p in legend_pops
]

Legend(legend_col[2, 1], size_elements, ["$(p)M" for p in legend_pops], "Population";
    titlesize    = 13,
    titlecolor   = INK,
    labelsize    = 12,
    labelcolor   = INK_SOFT,
    framevisible = false,
    patchsize    = (160, 160),
    rowgap       = 10,
)

colsize!(fig.layout, 2, Fixed(190))

save("plot-$(THEME).png", fig; px_per_unit = 2)
