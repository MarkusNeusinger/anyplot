#' anyplot.ai
#' star-chart-constellation: Star Chart with Constellations
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-31

library(ggplot2)
library(dplyr)
library(tidyr)
library(scales)
library(ragg)

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"

# Stars are near-black on the light page and off-white on the dark sky; magnitude is carried by size
STAR_COLOR <- INK

# Projection: azimuthal equidistant around the north celestial pole, out to this declination
DEC_LIMIT <- -15

# Layout: half-width of the plotting square in chart units (the sky disc takes 70 % of the canvas)
# and how many chart units one inch of the canvas holds; both feed the label placement below
PLOT_HALF    <- 137
UNITS_PER_IN <- 2 * PLOT_HALF / 5.5

# Columns: set these to your table's column names
STAR_ID       <- "star_id"        # role: star_id
RA            <- "ra"             # role: ra
DEC           <- "dec"            # role: dec
MAGNITUDE     <- "magnitude"      # role: magnitude
CONSTELLATION <- "constellation"  # role: constellation
LINKS         <- "links"          # role: links

# Data: replace this block with your own table, for example df <- read.csv("stars.csv", check.names = FALSE)
# ra in hours (0-24), dec in degrees, magnitude = apparent visual magnitude,
# links = ids of the stars this star's stick-figure lines run to, separated by ";"
# Every row is a real star at its catalogue position (J2000) and visual magnitude.
set.seed(42)
named <- tibble::tribble(
    ~star_id,       ~ra,    ~dec,    ~magnitude,  ~constellation,
    # Ursa Major (Big Dipper)
    "Dubhe",        11.06,  61.75,   1.79,  "Ursa Major",
    "Merak",        11.03,  56.38,   2.37,  "Ursa Major",
    "Phecda",       11.90,  53.69,   2.44,  "Ursa Major",
    "Megrez",       12.26,  57.03,   3.31,  "Ursa Major",
    "Alioth",       12.90,  55.96,   1.77,  "Ursa Major",
    "Mizar",        13.40,  54.93,   2.04,  "Ursa Major",
    "Alkaid",       13.79,  49.31,   1.86,  "Ursa Major",
    # Ursa Minor (Little Dipper)
    "Polaris",       2.53,  89.26,   1.98,  "Ursa Minor",
    "Yildun",       17.54,  86.59,   4.36,  "Ursa Minor",
    "Epsilon UMi",  16.77,  82.04,   4.21,  "Ursa Minor",
    "Zeta UMi",     15.73,  77.79,   4.32,  "Ursa Minor",
    "Eta UMi",      16.29,  75.76,   4.95,  "Ursa Minor",
    "Kochab",       14.85,  74.16,   2.08,  "Ursa Minor",
    "Pherkad",      15.35,  71.83,   3.05,  "Ursa Minor",
    # Cassiopeia (W)
    "Caph",          0.15,  59.15,   2.27,  "Cassiopeia",
    "Schedar",       0.68,  56.54,   2.24,  "Cassiopeia",
    "Gamma Cas",     0.95,  60.72,   2.47,  "Cassiopeia",
    "Ruchbah",       1.43,  60.24,   2.68,  "Cassiopeia",
    "Segin",         1.91,  63.67,   3.38,  "Cassiopeia",
    # Cygnus (Northern Cross)
    "Deneb",        20.69,  45.28,   1.25,  "Cygnus",
    "Sadr",         20.37,  40.26,   2.23,  "Cygnus",
    "Gienah Cyg",   20.77,  33.97,   2.48,  "Cygnus",
    "Delta Cyg",    19.75,  45.13,   2.87,  "Cygnus",
    "Albireo",      19.51,  27.96,   3.18,  "Cygnus",
    # Lyra
    "Vega",         18.62,  38.78,   0.03,  "Lyra",
    "Sheliak",      18.83,  33.36,   3.52,  "Lyra",
    "Sulafat",      18.98,  32.69,   3.25,  "Lyra",
    "Zeta Lyr",     18.75,  37.60,   4.36,  "Lyra",
    "Delta Lyr",    18.90,  36.90,   4.30,  "Lyra",
    # Bootes (the Kite)
    "Arcturus",     14.26,  19.18,  -0.05,  "Bootes",
    "Izar",         14.75,  27.07,   2.35,  "Bootes",
    "Seginus",      14.53,  38.31,   3.03,  "Bootes",
    "Nekkar",       15.03,  40.39,   3.49,  "Bootes",
    "Delta Boo",    15.26,  33.31,   3.47,  "Bootes",
    "Rho Boo",      14.53,  30.37,   3.58,  "Bootes",
    # Leo
    "Regulus",      10.14,  11.97,   1.36,  "Leo",
    "Eta Leo",      10.12,  16.76,   3.48,  "Leo",
    "Algieba",      10.33,  19.84,   2.08,  "Leo",
    "Adhafera",     10.28,  23.42,   3.43,  "Leo",
    "Zosma",        11.24,  20.52,   2.56,  "Leo",
    "Chort",        11.24,  15.43,   3.33,  "Leo",
    "Denebola",     11.82,  14.57,   2.14,  "Leo",
    # Gemini
    "Pollux",        7.76,  28.03,   1.14,  "Gemini",
    "Castor",        7.58,  31.89,   1.58,  "Gemini",
    "Alhena",        6.63,  16.40,   1.93,  "Gemini",
    "Mebsuta",       6.73,  25.13,   3.06,  "Gemini",
    "Tejat",         6.38,  22.51,   2.87,  "Gemini",
    # Orion
    "Betelgeuse",    5.92,   7.41,   0.42,  "Orion",
    "Bellatrix",     5.42,   6.35,   1.64,  "Orion",
    "Rigel",         5.24,  -8.20,   0.18,  "Orion",
    "Saiph",         5.80,  -9.67,   2.07,  "Orion",
    "Alnitak",       5.68,  -1.94,   1.77,  "Orion",
    "Alnilam",       5.60,  -1.20,   1.69,  "Orion",
    "Mintaka",       5.53,  -0.30,   2.23,  "Orion",
    # Auriga
    "Capella",       5.28,  46.00,   0.08,  "Auriga",
    "Menkalinan",    5.99,  44.95,   1.90,  "Auriga",
    "Mahasim",       5.99,  37.21,   2.62,  "Auriga",
    "Hassaleh",      4.95,  33.17,   2.69,  "Auriga",
    # Taurus (Elnath and Zeta Tau tip the horns, the V of the Hyades points to Aldebaran)
    "Elnath",        5.44,  28.61,   1.65,  "Taurus",
    "Aldebaran",     4.60,  16.51,   0.87,  "Taurus",
    "Theta2 Tau",    4.48,  15.87,   3.40,  "Taurus",
    "Gamma Tau",     4.33,  15.63,   3.65,  "Taurus",
    "Delta1 Tau",    4.38,  17.54,   3.76,  "Taurus",
    "Epsilon Tau",   4.48,  19.18,   3.53,  "Taurus",
    "Zeta Tau",      5.63,  21.14,   2.97,  "Taurus",
    # Andromeda (Alpheratz also closes the Great Square of Pegasus)
    "Alpheratz",     0.14,  29.09,   2.06,  "Andromeda",
    "Delta And",     0.66,  30.86,   3.27,  "Andromeda",
    "Mirach",        1.16,  35.62,   2.06,  "Andromeda",
    "Almach",        2.07,  42.33,   2.26,  "Andromeda",
    "Mu And",        0.95,  38.50,   3.87,  "Andromeda",
    "Nu And",        0.83,  41.08,   4.53,  "Andromeda",
    # Perseus
    "Mirfak",        3.41,  49.86,   1.79,  "Perseus",
    "Algol",         3.14,  40.96,   2.12,  "Perseus",
    "Gamma Per",     3.08,  53.51,   2.93,  "Perseus",
    "Delta Per",     3.72,  47.79,   3.01,  "Perseus",
    "Epsilon Per",   3.96,  40.01,   2.89,  "Perseus",
    "Zeta Per",      3.90,  31.88,   2.85,  "Perseus",
    # Pegasus (Great Square plus neck and head)
    "Markab",       23.08,  15.21,   2.49,  "Pegasus",
    "Scheat",       23.06,  28.08,   2.42,  "Pegasus",
    "Algenib",       0.22,  15.18,   2.83,  "Pegasus",
    "Enif",         21.74,   9.88,   2.39,  "Pegasus",
    "Homam",        22.69,  10.83,   3.40,  "Pegasus",
    "Biham",        22.17,   6.20,   3.53,  "Pegasus",
    "Matar",        22.72,  30.22,   2.94,  "Pegasus",
    # Aquila
    "Altair",       19.85,   8.87,   0.77,  "Aquila",
    "Tarazed",      19.77,  10.61,   2.72,  "Aquila",
    "Alshain",      19.92,   6.41,   3.71,  "Aquila",
    "Delta Aql",    19.43,   3.11,   3.36,  "Aquila",
    "Zeta Aql",     19.09,  13.86,   2.99,  "Aquila",
    "Theta Aql",    20.19,  -0.82,   3.23,  "Aquila",
    "Lambda Aql",   19.10,  -4.88,   3.44,  "Aquila",
    # Draco
    "Eltanin",      17.94,  51.49,   2.23,  "Draco",
    "Rastaban",     17.51,  52.30,   2.79,  "Draco",
    "Nu Dra",       17.54,  55.17,   4.88,  "Draco",
    "Grumium",      17.89,  56.87,   3.75,  "Draco",
    "Eta Dra",      16.40,  61.51,   2.74,  "Draco",
    "Zeta Dra",     17.15,  65.71,   3.17,  "Draco",
    "Chi Dra",      18.35,  72.73,   3.57,  "Draco",
    "Altais",       19.21,  67.66,   3.07,  "Draco",
    "Edasich",      15.42,  58.97,   3.29,  "Draco",
    "Thuban",       14.07,  64.38,   3.65,  "Draco",
    # Cepheus
    "Alderamin",    21.31,  62.59,   2.45,  "Cepheus",
    "Alfirk",       21.48,  70.56,   3.23,  "Cepheus",
    "Errai",        23.66,  77.63,   3.21,  "Cepheus",
    "Iota Cep",     22.83,  66.20,   3.52,  "Cepheus",
    "Zeta Cep",     22.18,  58.20,   3.35,  "Cepheus",
    # Hercules (the Keystone and its arms)
    "Kornephoros",  16.50,  21.49,   2.77,  "Hercules",
    "Zeta Her",     16.69,  31.60,   2.81,  "Hercules",
    "Eta Her",      16.72,  38.92,   3.53,  "Hercules",
    "Pi Her",       17.25,  36.81,   3.16,  "Hercules",
    "Epsilon Her",  17.01,  30.93,   3.92,  "Hercules",
    "Sarin",        17.25,  24.84,   3.14,  "Hercules",
    "Rasalgethi",   17.24,  14.39,   3.37,  "Hercules",
    # Corona Borealis
    "Theta CrB",    15.55,  31.36,   4.13,  "Corona Borealis",
    "Nusakan",      15.46,  29.11,   3.68,  "Corona Borealis",
    "Alphecca",     15.58,  26.71,   2.23,  "Corona Borealis",
    "Gamma CrB",    15.71,  26.30,   3.84,  "Corona Borealis",
    "Delta CrB",    15.83,  26.07,   4.63,  "Corona Borealis",
    "Epsilon CrB",  15.96,  26.88,   4.15,  "Corona Borealis",
    # Aries
    "Hamal",         2.12,  23.46,   2.00,  "Aries",
    "Sheratan",      1.91,  20.81,   2.64,  "Aries",
    "Mesarthim",     1.89,  19.29,   3.86,  "Aries",
    "41 Ari",        2.83,  27.26,   3.63,  "Aries",
    # Canis Minor
    "Procyon",       7.66,   5.22,   0.34,  "Canis Minor",
    "Gomeisa",       7.45,   8.29,   2.89,  "Canis Minor",
    # Virgo
    "Spica",        13.42, -11.16,   0.97,  "Virgo",
    "Heze",         13.58,  -0.60,   3.37,  "Virgo",
    "Porrima",      12.69,  -1.45,   2.74,  "Virgo",
    "Zavijava",     11.84,   1.77,   3.61,  "Virgo",
    "Minelauva",    12.93,   3.40,   3.38,  "Virgo",
    "Vindemiatrix", 13.04,  10.96,   2.83,  "Virgo",
    # Hydra (head and Alphard)
    "Alphard",       9.46,  -8.66,   1.98,  "Hydra",
    "Delta Hya",     8.63,   5.70,   4.16,  "Hydra",
    "Epsilon Hya",   8.78,   6.42,   3.38,  "Hydra",
    "Zeta Hya",      8.92,   5.95,   3.11,  "Hydra",
    "Eta Hya",       8.72,   3.40,   4.30,  "Hydra",
    # Ophiuchus
    "Rasalhague",   17.58,  12.56,   2.08,  "Ophiuchus",
    "Cebalrai",     17.72,   4.57,   2.77,  "Ophiuchus",
    "Kappa Oph",    16.96,   9.38,   3.20,  "Ophiuchus",
    "Yed Prior",    16.24,  -3.69,   2.74,  "Ophiuchus",
    "Yed Posterior", 16.30, -4.69,   3.24,  "Ophiuchus",
    "Zeta Oph",     16.62, -10.57,   2.56,  "Ophiuchus"
)

# Stick-figure lines as pairs of star ids; each line is listed at its first star
figure_lines <- tibble::tribble(
    ~from,          ~to,
    "Dubhe", "Merak", "Merak", "Phecda", "Phecda", "Megrez", "Megrez", "Dubhe",
    "Megrez", "Alioth", "Alioth", "Mizar", "Mizar", "Alkaid",
    "Polaris", "Yildun", "Yildun", "Epsilon UMi", "Epsilon UMi", "Zeta UMi",
    "Zeta UMi", "Eta UMi", "Eta UMi", "Pherkad", "Pherkad", "Kochab", "Kochab", "Zeta UMi",
    "Caph", "Schedar", "Schedar", "Gamma Cas", "Gamma Cas", "Ruchbah", "Ruchbah", "Segin",
    "Deneb", "Sadr", "Sadr", "Albireo", "Delta Cyg", "Sadr", "Sadr", "Gienah Cyg",
    "Vega", "Zeta Lyr", "Zeta Lyr", "Delta Lyr", "Delta Lyr", "Sulafat",
    "Sulafat", "Sheliak", "Sheliak", "Zeta Lyr",
    "Arcturus", "Izar", "Izar", "Delta Boo", "Delta Boo", "Nekkar",
    "Nekkar", "Seginus", "Seginus", "Rho Boo", "Rho Boo", "Arcturus",
    "Regulus", "Eta Leo", "Eta Leo", "Algieba", "Algieba", "Adhafera",
    "Algieba", "Zosma", "Zosma", "Denebola", "Denebola", "Chort", "Chort", "Regulus",
    "Castor", "Pollux", "Castor", "Mebsuta", "Mebsuta", "Tejat", "Pollux", "Alhena",
    "Betelgeuse", "Bellatrix", "Betelgeuse", "Alnitak", "Bellatrix", "Mintaka",
    "Alnitak", "Alnilam", "Alnilam", "Mintaka", "Alnitak", "Saiph",
    "Mintaka", "Rigel", "Saiph", "Rigel",
    "Capella", "Menkalinan", "Menkalinan", "Mahasim", "Mahasim", "Elnath",
    "Elnath", "Hassaleh", "Hassaleh", "Capella", "Elnath", "Aldebaran",
    "Zeta Tau", "Aldebaran", "Aldebaran", "Theta2 Tau", "Theta2 Tau", "Gamma Tau",
    "Gamma Tau", "Delta1 Tau", "Delta1 Tau", "Epsilon Tau",
    "Alpheratz", "Delta And", "Delta And", "Mirach", "Mirach", "Almach",
    "Mirach", "Mu And", "Mu And", "Nu And",
    "Gamma Per", "Mirfak", "Mirfak", "Delta Per", "Delta Per", "Epsilon Per",
    "Epsilon Per", "Zeta Per", "Mirfak", "Algol",
    "Alpheratz", "Scheat", "Scheat", "Markab", "Markab", "Algenib", "Algenib", "Alpheratz",
    "Markab", "Homam", "Homam", "Biham", "Biham", "Enif", "Scheat", "Matar",
    "Zeta Aql", "Tarazed", "Tarazed", "Altair", "Altair", "Alshain", "Altair", "Delta Aql",
    "Delta Aql", "Lambda Aql", "Delta Aql", "Theta Aql",
    "Eltanin", "Rastaban", "Rastaban", "Nu Dra", "Nu Dra", "Grumium", "Grumium", "Eltanin",
    "Grumium", "Eta Dra", "Eta Dra", "Zeta Dra", "Zeta Dra", "Chi Dra", "Chi Dra", "Altais",
    "Altais", "Zeta Dra", "Eta Dra", "Edasich", "Edasich", "Thuban",
    "Alderamin", "Alfirk", "Alfirk", "Errai", "Errai", "Iota Cep", "Iota Cep", "Alderamin",
    "Alderamin", "Zeta Cep", "Zeta Cep", "Iota Cep",
    "Zeta Her", "Eta Her", "Eta Her", "Pi Her", "Pi Her", "Epsilon Her", "Epsilon Her", "Zeta Her",
    "Kornephoros", "Zeta Her", "Epsilon Her", "Sarin", "Sarin", "Rasalgethi",
    "Theta CrB", "Nusakan", "Nusakan", "Alphecca", "Alphecca", "Gamma CrB",
    "Gamma CrB", "Delta CrB", "Delta CrB", "Epsilon CrB",
    "41 Ari", "Hamal", "Hamal", "Sheratan", "Sheratan", "Mesarthim",
    "Procyon", "Gomeisa",
    "Zavijava", "Porrima", "Porrima", "Minelauva", "Minelauva", "Vindemiatrix",
    "Porrima", "Heze", "Heze", "Spica",
    "Delta Hya", "Epsilon Hya", "Epsilon Hya", "Zeta Hya", "Zeta Hya", "Eta Hya", "Eta Hya", "Delta Hya",
    "Zeta Hya", "Alphard",
    "Rasalhague", "Kappa Oph", "Kappa Oph", "Yed Prior", "Yed Prior", "Yed Posterior",
    "Yed Posterior", "Zeta Oph", "Rasalhague", "Cebalrai", "Cebalrai", "Zeta Oph"
) %>%
    group_by(from) %>%
    summarise(links = paste(to, collapse = ";"), .groups = "drop")

df <- named %>%
    left_join(figure_lines, by = c("star_id" = "from")) %>%
    mutate(links = coalesce(links, "")) %>%
    rename(
        !!STAR_ID       := star_id,
        !!RA            := ra,
        !!DEC           := dec,
        !!MAGNITUDE     := magnitude,
        !!CONSTELLATION := constellation,
        !!LINKS         := links
    )

# Plot: reads only df and the constants above
# Azimuthal-equidistant projection centred on the north celestial pole:
#   radius = 90 - dec (degrees from pole), angle = RA. Brighter -> larger point.
SKY_RADIUS <- 90 - DEC_LIMIT
stars <- df %>%
    filter(!is.na(.data[[RA]]), !is.na(.data[[DEC]])) %>%
    mutate(
        ang    = .data[[RA]] * pi / 12,
        radius = 90 - .data[[DEC]],
        x      = radius * sin(ang),
        y      = radius * cos(ang),
        # a star without a magnitude is drawn as the faintest one
        mag    = coalesce(.data[[MAGNITUDE]], max(.data[[MAGNITUDE]], na.rm = TRUE))
    ) %>%
    filter(radius <= SKY_RADIUS)

# Dot size follows magnitude: radius in mm, so the belt of Orion stays three separate dots
SIZE_RANGE <- c(0.35, 2.0)
DOT_UNITS  <- 0.74   # chart units of dot radius per unit of size
mag_breaks <- seq(ceiling(min(stars$mag)), floor(max(stars$mag)))

# Constellation stick-figure edges, read from the links column
link_ids   <- strsplit(stars[[LINKS]], ";", fixed = TRUE)
from_i     <- rep(seq_along(link_ids), lengths(link_ids))
to_i       <- match(unlist(link_ids), stars[[STAR_ID]])
edge_lines <- tibble::tibble(
    x = stars$x[from_i], y = stars$y[from_i],
    xend = stars$x[to_i], yend = stars$y[to_i]
) %>%
    filter(!is.na(xend))

# --- Sky scaffolding: disc, declination circles, RA spokes, boundary --------
disc <- tibble::tibble(t = seq(0, 2 * pi, length.out = 240)) %>%
    mutate(x = SKY_RADIUS * cos(t), y = SKY_RADIUS * sin(t))

dec_circles <- tidyr::expand_grid(lat = c(0, 30, 60), t = seq(0, 2 * pi, length.out = 240)) %>%
    mutate(r = 90 - lat, x = r * cos(t), y = r * sin(t))

ra_spokes <- tibble::tibble(hour = seq(0, 22, by = 2)) %>%
    mutate(
        ang  = hour * pi / 12,
        xend = SKY_RADIUS * sin(ang),
        yend = SKY_RADIUS * cos(ang),
        lx   = (SKY_RADIUS + 6) * sin(ang),
        ly   = (SKY_RADIUS + 6) * cos(ang),
        lab  = paste0(hour, "h")
    )

# Ecliptic: the Sun's apparent annual path (obliquity 23.44 degrees)
ecliptic <- tibble::tibble(lambda = seq(0, 360, length.out = 720)) %>%
    mutate(
        lam = lambda * pi / 180,
        eps = 23.44 * pi / 180,
        lat = asin(sin(eps) * sin(lam)) * 180 / pi,
        hour = (atan2(cos(eps) * sin(lam), cos(lam)) * 12 / pi) %% 24,
        r   = 90 - lat,
        ang = hour * pi / 12,
        # break the path (NA) where the ecliptic dips outside the sky boundary
        x   = ifelse(r <= SKY_RADIUS, r * sin(ang), NA_real_),
        y   = ifelse(r <= SKY_RADIUS, r * cos(ang), NA_real_)
    )

# --- Label placement: names and declination labels stand clear of dots, lines and each other
# Text size in geom_text is in mm; EM converts it to chart units per em
RA_SIZE <- 3.0
DEC_SIZE <- 2.7
NAME_SIZE <- 3.0
EM <- UNITS_PER_IN * 2.845 / 72

# Obstacles: every star (its dot radius plus a gap), points sampled along every stick-figure line
# and points along the dashed ecliptic
t_along <- seq(0, 1, length.out = 16)
ecl_pts <- ecliptic %>% filter(!is.na(x)) %>% slice(seq(1, n(), by = 3))
obstacles <- tibble::tibble(
    x   = c(stars$x, outer(edge_lines$x, 1 - t_along) + outer(edge_lines$xend, t_along), ecl_pts$x),
    y   = c(stars$y, outer(edge_lines$y, 1 - t_along) + outer(edge_lines$yend, t_along), ecl_pts$y),
    pad = c(
        DOT_UNITS * rescale(-stars$mag, to = SIZE_RANGE, from = range(-stars$mag)) + 1.2,
        rep(0.9, length(edge_lines$x) * length(t_along)),
        rep(0.9, nrow(ecl_pts))
    )
)

# Boxes already taken by text: the RA labels first, then each placed label
placed <- tibble::tibble(
    cx = ra_spokes$lx, cy = ra_spokes$ly,
    w  = nchar(ra_spokes$lab) * 0.6 * RA_SIZE * EM, h = RA_SIZE * EM
)

# TRUE when a label box centred on (cx, cy) touches a star, a line or a placed label
collides <- function(cx, cy, w, h) {
    hits_obstacle <- abs(obstacles$x - cx) < w / 2 + obstacles$pad &
        abs(obstacles$y - cy) < h / 2 + obstacles$pad
    hits_label <- abs(placed$cx - cx) < (placed$w + w) / 2 + 2.5 &
        abs(placed$cy - cy) < (placed$h + h) / 2 + 2
    any(hits_obstacle) || any(hits_label)
}

# Names: the free spot nearest the centroid of the figure that is closer to its own stars than to any other
named_stars <- stars %>% filter(!is.na(.data[[CONSTELLATION]]))
con_labels <- named_stars %>%
    group_by(.data[[CONSTELLATION]]) %>%
    summarise(x = mean(x), y = mean(y), n = n(), .groups = "drop") %>%
    mutate(
        # stars within 45 chart units: the crowded figures pick their spot first
        crowd = mapply(\(cx, cy) sum(sqrt((stars$x - cx)^2 + (stars$y - cy)^2) < 45), x, y),
        name  = .data[[CONSTELLATION]],
        w     = nchar(name) * 0.6 * NAME_SIZE * EM,
        h     = 0.85 * NAME_SIZE * EM
    ) %>%
    arrange(desc(crowd))
offsets <- tidyr::expand_grid(dx = seq(-100, 100, by = 2), dy = seq(-100, 100, by = 2)) %>%
    mutate(d = sqrt(dx^2 + dy^2)) %>%
    arrange(d)
for (i in seq_len(nrow(con_labels))) {
    own   <- named_stars[named_stars[[CONSTELLATION]] == con_labels$name[i], ]
    other <- named_stars[named_stars[[CONSTELLATION]] != con_labels$name[i], ]
    cx_all <- con_labels$x[i] + offsets$dx
    cy_all <- con_labels$y[i] + offsets$dy
    inside <- sqrt((abs(cx_all) + con_labels$w[i] / 2)^2 + (abs(cy_all) + con_labels$h[i] / 2)^2) < SKY_RADIUS - 2
    free_k <- NA_integer_
    for (k in which(inside)) {
        # distance from the label box (not its centre) to the nearest star of each group
        d_own   <- min(sqrt(pmax(abs(own$x - cx_all[k]) - con_labels$w[i] / 2, 0)^2 +
            pmax(abs(own$y - cy_all[k]) - con_labels$h[i] / 2, 0)^2))
        d_other <- if (nrow(other) > 0) {
            min(sqrt(pmax(abs(other$x - cx_all[k]) - con_labels$w[i] / 2, 0)^2 +
                pmax(abs(other$y - cy_all[k]) - con_labels$h[i] / 2, 0)^2))
        } else Inf
        if (!collides(cx_all[k], cy_all[k], con_labels$w[i], con_labels$h[i])) {
            # keep the nearest free spot as a fallback; stop at the first one closer to its own figure
            if (is.na(free_k)) free_k <- k
            if (d_own < d_other) {
                free_k <- k
                break
            }
        }
    }
    if (!is.na(free_k)) {
        con_labels$x[i] <- cx_all[free_k]
        con_labels$y[i] <- cy_all[free_k]
    }
    placed <- bind_rows(placed, tibble::tibble(
        cx = con_labels$x[i], cy = con_labels$y[i], w = con_labels$w[i], h = con_labels$h[i]
    ))
}

# Declination labels share one meridian: the first angle where all three are free of stars and names
dec_ticks <- tibble::tibble(lat = c(0, 30, 60)) %>%
    mutate(
        lab = ifelse(lat == 0, "0°", paste0("+", lat, "°")),
        w   = nchar(lab) * 0.6 * DEC_SIZE * EM,
        h   = DEC_SIZE * EM
    )
dec_angle <- 15
for (a in seq(15, 345, by = 5)) {
    px <- (90 - dec_ticks$lat) * sin(a * pi / 180)
    py <- (90 - dec_ticks$lat) * cos(a * pi / 180)
    if (!any(mapply(collides, px, py, dec_ticks$w, dec_ticks$h))) {
        dec_angle <- a
        break
    }
}
dec_ticks <- dec_ticks %>%
    mutate(
        x = (90 - lat) * sin(dec_angle * pi / 180),
        y = (90 - lat) * cos(dec_angle * pi / 180)
    )

p <- ggplot() +
    geom_polygon(data = disc, aes(x, y), fill = ELEVATED_BG, color = NA) +
    geom_path(
        data = dec_circles, aes(x, y, group = lat),
        color = INK, alpha = 0.16, linewidth = 0.3
    ) +
    geom_segment(
        data = ra_spokes, aes(x = 0, y = 0, xend = xend, yend = yend),
        color = INK, alpha = 0.13, linewidth = 0.25
    ) +
    geom_path(
        data = ecliptic, aes(x, y),
        color = INK_MUTED, linewidth = 0.45, linetype = "dashed"
    ) +
    geom_path(data = disc, aes(x, y), color = INK_SOFT, linewidth = 0.7) +
    geom_segment(
        data = edge_lines, aes(x = x, y = y, xend = xend, yend = yend),
        color = INK_SOFT, alpha = 0.55, linewidth = 0.3
    ) +
    geom_point(
        data = stars, aes(x, y, size = mag),
        color = STAR_COLOR, shape = 16, stroke = 0
    ) +
    geom_text(
        data = con_labels, aes(x, y, label = name),
        color = INK_SOFT, size = NAME_SIZE, fontface = "italic"
    ) +
    geom_text(
        data = ra_spokes, aes(lx, ly, label = lab),
        color = INK_SOFT, size = RA_SIZE
    ) +
    geom_text(
        data = dec_ticks, aes(x, y, label = lab),
        color = INK_MUTED, size = DEC_SIZE
    ) +
    scale_radius(
        range = SIZE_RANGE, transform = "reverse", breaks = mag_breaks,
        name = "Apparent\nmagnitude"
    ) +
    coord_fixed(xlim = c(-PLOT_HALF, PLOT_HALF), ylim = c(-PLOT_HALF, PLOT_HALF), expand = FALSE) +
    labs(title = "star-chart-constellation · r · ggplot2 · anyplot.ai") +
    theme_void(base_size = 8) +
    theme(
        plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
        panel.background = element_rect(fill = PAGE_BG, color = NA),
        plot.title       = element_text(
            color = INK, size = 12, hjust = 0.5,
            margin = margin(b = 6, t = 4)
        ),
        legend.title     = element_text(color = INK, size = 11),
        legend.text      = element_text(color = INK_SOFT, size = 9),
        legend.position  = "inside",
        legend.position.inside = c(1, 0),
        legend.justification   = c(1, 0),
        legend.key.size  = unit(0.38, "cm"),
        plot.margin      = margin(6, 6, 6, 6)
    )

# --- Save -------------------------------------------------------------------
ggsave(
    filename = sprintf("plot-%s.png", THEME),
    plot     = p,
    device   = ragg::agg_png,
    width    = 6,
    height   = 6,
    units    = "in",
    dpi      = 400
)
