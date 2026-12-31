#' anyplot.ai
#' star-chart-constellation: Star Chart with Constellations
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(tidyr)
library(ragg)

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"

# Stars are drawn in the theme's ink: off-white on the dark sky, near-black on the light page
STAR_COLOR <- INK

# Projection: azimuthal equidistant around the north celestial pole, out to this declination
DEC_LIMIT <- -15

# Columns: set these to your table's column names
STAR_ID       <- "star_id"        # role: star_id
RA            <- "ra"             # role: ra
DEC           <- "dec"            # role: dec
MAGNITUDE     <- "magnitude"      # role: magnitude
CONSTELLATION <- "constellation"  # role: constellation
LINKS         <- "links"          # role: links

# Data: replace this block with your own table, for example df <- read.csv("stars.csv", check.names = FALSE)
# Real stars only (J2000): ra in hours (0-24), dec in degrees, magnitude = apparent visual magnitude,
# links = ids of the stars this star's stick-figure lines run to, separated by ";"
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
    "Elnath",        5.44,  28.61,   1.65,  "Auriga",
    # Taurus (the V of the Hyades)
    "Aldebaran",     4.60,  16.51,   0.87,  "Taurus",
    "Theta2 Tau",    4.48,  15.87,   3.40,  "Taurus",
    "Gamma Tau",     4.33,  15.63,   3.65,  "Taurus",
    "Delta1 Tau",    4.38,  17.54,   3.76,  "Taurus",
    "Ain",           4.48,  19.18,   3.53,  "Taurus",
    "Tianguan",      5.63,  21.14,   3.00,  "Taurus",
    # Andromeda (Alpheratz also closes the Great Square of Pegasus)
    "Alpheratz",     0.14,  29.09,   2.06,  "Andromeda",
    "Delta And",     0.66,  30.86,   3.27,  "Andromeda",
    "Mirach",        1.16,  35.62,   2.05,  "Andromeda",
    "Almach",        2.07,  42.33,   2.26,  "Andromeda",
    "Mu And",        0.95,  38.50,   3.87,  "Andromeda",
    "Nu And",        0.83,  41.08,   4.53,  "Andromeda",
    # Pegasus
    "Scheat",       23.06,  28.08,   2.42,  "Pegasus",
    "Markab",       23.08,  15.21,   2.49,  "Pegasus",
    "Algenib",       0.22,  15.18,   2.83,  "Pegasus",
    "Enif",         21.74,   9.88,   2.39,  "Pegasus",
    "Homam",        22.69,  10.83,   3.40,  "Pegasus",
    "Matar",        22.72,  30.22,   2.94,  "Pegasus",
    # Perseus
    "Mirfak",        3.41,  49.86,   1.79,  "Perseus",
    "Algol",         3.14,  40.96,   2.12,  "Perseus",
    "Gamma Per",     3.08,  53.51,   2.93,  "Perseus",
    "Eta Per",       2.85,  55.90,   3.76,  "Perseus",
    "Delta Per",     3.72,  47.79,   3.01,  "Perseus",
    "Epsilon Per",   3.96,  40.01,   2.89,  "Perseus",
    "Zeta Per",      3.90,  31.88,   2.85,  "Perseus",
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
    "Grumium",      17.89,  56.87,   3.75,  "Draco",
    "Nu Dra",       17.54,  55.17,   4.88,  "Draco",
    "Altais",       19.21,  67.66,   3.07,  "Draco",
    "Aldhibah",     17.15,  65.71,   3.17,  "Draco",
    "Eta Dra",      16.40,  61.51,   2.74,  "Draco",
    "Edasich",      15.42,  59.04,   3.29,  "Draco",
    "Thuban",       14.07,  64.38,   3.65,  "Draco",
    # Cepheus
    "Alderamin",    21.31,  62.59,   2.51,  "Cepheus",
    "Alfirk",       21.48,  70.56,   3.23,  "Cepheus",
    "Errai",        23.66,  77.63,   3.21,  "Cepheus",
    "Iota Cep",     22.83,  66.20,   3.52,  "Cepheus",
    "Zeta Cep",     22.18,  58.20,   3.35,  "Cepheus",
    # Hercules
    "Kornephoros",  16.50,  21.49,   2.77,  "Hercules",
    "Zeta Her",     16.69,  31.60,   2.81,  "Hercules",
    "Eta Her",      16.72,  38.92,   3.53,  "Hercules",
    "Pi Her",       17.25,  36.81,   3.16,  "Hercules",
    "Epsilon Her",  17.01,  30.93,   3.92,  "Hercules",
    "Sarin",        17.25,  24.84,   3.14,  "Hercules",
    "Rasalgethi",   17.24,  14.39,   3.31,  "Hercules",
    # Corona Borealis
    "Theta CrB",    15.55,  31.36,   4.14,  "Corona Borealis",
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
    "Porrima",      12.69,  -1.45,   2.74,  "Virgo",
    "Vindemiatrix", 13.04,  10.96,   2.83,  "Virgo",
    "Zavijava",     11.85,   1.76,   3.59,  "Virgo",
    "Minelauva",    12.93,   3.40,   3.38,  "Virgo",
    "Heze",         13.58,  -0.60,   3.37,  "Virgo",
    # Hydra (head and Alphard)
    "Alphard",       9.46,  -8.66,   1.98,  "Hydra",
    "Theta Hya",     9.24,   2.31,   3.88,  "Hydra",
    "Zeta Hya",      8.92,   5.95,   3.11,  "Hydra",
    "Epsilon Hya",   8.78,   6.42,   3.38,  "Hydra",
    "Delta Hya",     8.63,   5.71,   4.16,  "Hydra",
    "Sigma Hya",     8.65,   3.34,   4.44,  "Hydra",
    "Eta Hya",       8.72,   3.40,   4.30,  "Hydra",
    "Rho Hya",       8.81,   5.84,   4.35,  "Hydra",
    # Ophiuchus
    "Rasalhague",   17.58,  12.56,   2.08,  "Ophiuchus",
    "Cebalrai",     17.72,   4.57,   2.77,  "Ophiuchus",
    "Kappa Oph",    16.96,   9.38,   3.20,  "Ophiuchus",
    "Lambda Oph",   16.52,   1.98,   3.82,  "Ophiuchus",
    "Yed Prior",    16.24,  -3.69,   2.74,  "Ophiuchus",
    "Yed Posterior", 16.31, -4.69,   3.24,  "Ophiuchus",
    "Han",          16.62, -10.57,   2.54,  "Ophiuchus"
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
    "Aldebaran", "Theta2 Tau", "Theta2 Tau", "Gamma Tau", "Gamma Tau", "Delta1 Tau",
    "Delta1 Tau", "Ain", "Aldebaran", "Tianguan",
    "Alpheratz", "Delta And", "Delta And", "Mirach", "Mirach", "Almach",
    "Mirach", "Mu And", "Mu And", "Nu And",
    "Alpheratz", "Scheat", "Scheat", "Markab", "Markab", "Algenib", "Algenib", "Alpheratz",
    "Markab", "Homam", "Homam", "Enif", "Scheat", "Matar",
    "Mirfak", "Algol", "Mirfak", "Delta Per", "Delta Per", "Epsilon Per",
    "Epsilon Per", "Zeta Per", "Mirfak", "Gamma Per", "Gamma Per", "Eta Per",
    "Tarazed", "Altair", "Altair", "Alshain", "Altair", "Delta Aql",
    "Delta Aql", "Zeta Aql", "Delta Aql", "Lambda Aql", "Alshain", "Theta Aql",
    "Eltanin", "Rastaban", "Eltanin", "Grumium", "Grumium", "Nu Dra", "Nu Dra", "Rastaban",
    "Grumium", "Altais", "Altais", "Aldhibah", "Aldhibah", "Eta Dra",
    "Eta Dra", "Edasich", "Edasich", "Thuban",
    "Alderamin", "Alfirk", "Alfirk", "Errai", "Errai", "Iota Cep",
    "Iota Cep", "Zeta Cep", "Zeta Cep", "Alderamin",
    "Eta Her", "Zeta Her", "Zeta Her", "Epsilon Her", "Epsilon Her", "Pi Her", "Pi Her", "Eta Her",
    "Zeta Her", "Kornephoros", "Pi Her", "Sarin", "Sarin", "Rasalgethi",
    "Theta CrB", "Nusakan", "Nusakan", "Alphecca", "Alphecca", "Gamma CrB",
    "Gamma CrB", "Delta CrB", "Delta CrB", "Epsilon CrB",
    "Mesarthim", "Sheratan", "Sheratan", "Hamal", "Hamal", "41 Ari",
    "Gomeisa", "Procyon",
    "Zavijava", "Porrima", "Porrima", "Minelauva", "Minelauva", "Vindemiatrix",
    "Porrima", "Spica", "Porrima", "Heze",
    "Delta Hya", "Sigma Hya", "Sigma Hya", "Eta Hya", "Eta Hya", "Rho Hya",
    "Rho Hya", "Zeta Hya", "Zeta Hya", "Epsilon Hya", "Epsilon Hya", "Delta Hya",
    "Zeta Hya", "Theta Hya", "Theta Hya", "Alphard",
    "Rasalhague", "Kappa Oph", "Kappa Oph", "Lambda Oph", "Lambda Oph", "Yed Prior",
    "Yed Prior", "Yed Posterior", "Yed Posterior", "Han", "Rasalhague", "Cebalrai"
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
        y      = radius * cos(ang)
    ) %>%
    filter(radius <= SKY_RADIUS)

# Constellation stick-figure edges, read from the links column
link_ids   <- strsplit(coalesce(as.character(stars[[LINKS]]), ""), ";", fixed = TRUE)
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

# --- Label placement: names and degree labels stay clear of dots and lines --
# Obstacles are the star dots plus points sampled along every stick-figure line
CHAR_W <- 3.5   # width of one letter of a constellation name, in plot units
CHAR_H <- 5.4   # height of a constellation name
t_seq  <- seq(0, 1, length.out = 16)
obs_x  <- c(stars$x, as.vector(outer(edge_lines$x, 1 - t_seq) + outer(edge_lines$xend, t_seq)))
obs_y  <- c(stars$y, as.vector(outer(edge_lines$y, 1 - t_seq) + outer(edge_lines$yend, t_seq)))
obs_r  <- c(rep(1.6, nrow(stars)), rep(0.9, length(obs_x) - nrow(stars)))
# the dashed ecliptic is a line too
ecl    <- ecliptic[!is.na(ecliptic$x), ]
ecl    <- ecl[seq(1, nrow(ecl), by = 3), ]
obs_x  <- c(obs_x, ecl$x)
obs_y  <- c(obs_y, ecl$y)
obs_r  <- c(obs_r, rep(0.9, nrow(ecl)))

# Declination labels share one angle between two RA spokes, picked where the sky is emptiest
dec_ticks <- tibble::tibble(lat = c(0, 30, 60)) %>%
    mutate(r = 90 - lat, lab = c("0°", "+30°", "+60°"), hw = nchar(lab) * 2.6 + 1.5)
dec_angles <- seq(7.5, 352.5, by = 15) * pi / 180
dec_cost <- vapply(dec_angles, function(a) {
    sum(mapply(function(r, hw) {
        sum(abs(obs_x - r * sin(a)) < hw + obs_r & abs(obs_y - r * cos(a)) < 4 + obs_r)
    }, dec_ticks$r, dec_ticks$hw))
}, numeric(1))
dec_angle <- dec_angles[which.min(dec_cost)]
dec_ticks <- dec_ticks %>% mutate(x = r * sin(dec_angle), y = r * cos(dec_angle))

placed_x  <- dec_ticks$x
placed_y  <- dec_ticks$y
placed_hw <- dec_ticks$hw
placed_hh <- rep(4, nrow(dec_ticks))

con_labels <- stars %>%
    filter(!is.na(.data[[CONSTELLATION]]), .data[[CONSTELLATION]] != "") %>%
    group_by(name = .data[[CONSTELLATION]]) %>%
    summarise(n = n(), cx = mean(x), cy = mean(y), .groups = "drop") %>%
    arrange(desc(n)) %>%
    mutate(x = cx, y = cy)

# Each name goes to the candidate spot around its figure with the least clash,
# closer to its own stars than to any other constellation's
offsets <- tidyr::expand_grid(d = seq(0, 60, by = 2), a = seq(0, 350, by = 10) * pi / 180)
for (i in seq_len(nrow(con_labels))) {
    hw  <- nchar(con_labels$name[i]) * CHAR_W / 2 + 0.8
    hh  <- CHAR_H / 2 + 0.4
    px  <- con_labels$cx[i] + offsets$d * sin(offsets$a)
    py  <- con_labels$cy[i] + offsets$d * cos(offsets$a)
    own <- !is.na(stars[[CONSTELLATION]]) & stars[[CONSTELLATION]] == con_labels$name[i]
    d_own   <- apply(outer(px, stars$x[own], "-")^2 + outer(py, stars$y[own], "-")^2, 1, min)^0.5
    d_other <- if (all(own)) rep(Inf, length(px)) else
        apply(outer(px, stars$x[!own], "-")^2 + outer(py, stars$y[!own], "-")^2, 1, min)^0.5
    near  <- abs(obs_x - con_labels$cx[i]) < 70 + hw & abs(obs_y - con_labels$cy[i]) < 70 + hh
    hits  <- vapply(seq_along(px), function(k) {
        sum(abs(obs_x[near] - px[k]) < hw + obs_r[near] & abs(obs_y[near] - py[k]) < hh + obs_r[near])
    }, numeric(1))
    clash <- numeric(length(px))
    for (j in seq_along(placed_x)) {
        clash <- clash + (abs(px - placed_x[j]) < hw + placed_hw[j] &
            abs(py - placed_y[j]) < hh + placed_hh[j])
    }
    outside <- sqrt((abs(px) + hw)^2 + (abs(py) + hh)^2) > SKY_RADIUS - 1
    cost <- 50 * hits + 1000 * clash + 1000 * outside + 1500 * (d_own >= d_other) + 4 * d_own
    best <- which.min(cost)
    con_labels$x[i] <- px[best]
    con_labels$y[i] <- py[best]
    placed_x  <- c(placed_x, px[best])
    placed_y  <- c(placed_y, py[best])
    placed_hw <- c(placed_hw, hw)
    placed_hh <- c(placed_hh, hh)
}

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
        color = INK_SOFT, alpha = 0.55, linewidth = 0.35
    ) +
    geom_point(
        data = stars, aes(x, y, size = .data[[MAGNITUDE]]),
        color = STAR_COLOR, shape = 16, stroke = 0
    ) +
    geom_text(
        data = con_labels, aes(x, y, label = name),
        color = INK_SOFT, size = 2.7, fontface = "italic"
    ) +
    geom_text(
        data = ra_spokes, aes(lx, ly, label = lab),
        color = INK_SOFT, size = 3.0
    ) +
    geom_label(
        data = dec_ticks, aes(x, y, label = lab),
        color = INK_MUTED, fill = ELEVATED_BG, size = 2.7,
        linewidth = 0, border.colour = NA, label.padding = unit(0.08, "lines")
    ) +
    continuous_scale(
        "size", name = "Apparent magnitude", palette = scales::pal_rescale(c(0.35, 1.1)),
        limits = c(-1.5, 6), transform = "reverse",
        breaks = c(0, 1, 2, 3, 4, 5), oob = scales::squish, na.value = 0.25,
        guide = guide_legend(override.aes = list(colour = STAR_COLOR, shape = 16))
    ) +
    coord_fixed(xlim = c(-118, 118), ylim = c(-118, 118), expand = FALSE) +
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
        legend.position  = "right",
        plot.margin      = margin(14, 14, 14, 14)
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
