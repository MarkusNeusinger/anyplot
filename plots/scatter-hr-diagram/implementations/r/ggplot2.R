#' anyplot.ai
#' scatter-hr-diagram: Hertzsprung-Russell Diagram
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(scales)
library(ragg)

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
GRID        <- alpha(INK, 0.15)  # INK at 15 %
GRID_MINOR  <- alpha(INK, 0.05)  # INK at 5 %

# Spectral type colors — semantic exception: conventional stellar color sequence
# O/B are blue, A is pale lavender (white-ish), F/G are warm yellow-ochre,
# K is rose (nearest Imprint to orange), M is matte red — all Imprint palette
SPECTRAL_COLORS <- c(
    "O" = "#4467A3",  # blue — O stars are intensely blue-hot
    "B" = "#2ABCCD",  # cyan — B stars are blue-white
    "A" = "#C475FD",  # lavender — A stars are white/pale blue-white
    "F" = "#99B314",  # lime — F stars are yellow-white
    "G" = "#BD8233",  # ochre — G stars are yellow (Sun-like)
    "K" = "#954477",  # rose — K stars are orange-red
    "M" = "#AE3030"   # matte red — M stars are red
)

# Columns: set these to your table's column names
TEMPERATURE   <- "temperature"    # role: temperature
LUMINOSITY    <- "luminosity"     # role: luminosity
SPECTRAL_TYPE <- "spectral_type"  # role: spectral_type
REGION        <- "region"         # role: region
STAR_NAME     <- "star_name"      # role: star_name

# Data: replace this block with your own table of stars
set.seed(42)

# Main sequence: log L rises about 4x per dex of T below the Sun and about 6.5x
# above it (mass-luminosity relation), so O stars reach ~1e5 L_sun
n_ms    <- 280
ms_temp <- 10^runif(n_ms, log10(3100), log10(38000))
ms_dlog <- log10(ms_temp) - log10(5778)
ms_lum  <- 10^(ifelse(ms_dlog > 0, 6.5, 4.0) * ms_dlog + rnorm(n_ms, sd = 0.25))

# Red giants: evolved stars, cool and moderately luminous
n_rg    <- 70
rg_temp <- runif(n_rg, 3400, 5400)
rg_lum  <- 10^(runif(n_rg, 1.2, 2.9) + rnorm(n_rg, sd = 0.12))

# Supergiants: extremely luminous across a wide temperature range
n_sg    <- 22
sg_temp <- c(runif(11, 3500, 7000), runif(11, 8000, 28000))
sg_lum  <- 10^(runif(n_sg, 4.3, 5.8) + rnorm(n_sg, sd = 0.18))

# White dwarfs: compact remnants of roughly constant radius, so L ~ T^4:
# log L = 4 * log10(T / 5778) - 4 (a 30,000 K dwarf is ~0.1 L_sun)
n_wd    <- 45
wd_temp <- runif(n_wd, 9000, 38000)
wd_lum  <- 10^(4 * log10(wd_temp / 5778) - 4 + rnorm(n_wd, sd = 0.2))

# Named stars close the table: the Sun (5,778 K, 1 L_sun) and three notable stars
all_temp <- c(ms_temp, rg_temp, sg_temp, wd_temp, 5778, 3500,   9940, 12000)
all_lum  <- c(ms_lum,  rg_lum,  sg_lum,  wd_lum,  1.0,  1.26e5, 25.4, 1.3e5)
all_reg  <- c(rep("Main Sequence", n_ms), rep("Red Giants", n_rg),
              rep("Supergiants",   n_sg), rep("White Dwarfs", n_wd),
              "Main Sequence", "Supergiants", "Main Sequence", "Supergiants")
all_name <- c(rep(NA_character_, n_ms + n_rg + n_sg + n_wd),
              "Sun", "Betelgeuse", "Sirius", "Rigel")

df <- tibble::tibble(
    !!TEMPERATURE   := all_temp,
    !!LUMINOSITY    := all_lum,
    !!STAR_NAME     := all_name,
    !!REGION        := factor(all_reg, levels = c("Main Sequence", "Red Giants",
                                                  "Supergiants", "White Dwarfs")),
    !!SPECTRAL_TYPE := factor(
        cut(all_temp,
            breaks = c(-Inf, 3700, 5200, 6000, 7500, 10000, 30000, Inf),
            labels = c("M", "K", "G", "F", "A", "B", "O"),
            right  = FALSE),
        levels = c("O", "B", "A", "F", "G", "K", "M")
    )
)

# Plot
title_str <- "scatter-hr-diagram · r · ggplot2 · anyplot.ai"

is_labeled  <- !is.na(df[[STAR_NAME]])
# The Sun is the least luminous of the named stars
is_sun      <- is_labeled & df[[LUMINOSITY]] == min(df[[LUMINOSITY]][is_labeled])
is_named    <- is_labeled & !is_sun
sun         <- df[is_sun, ]
named_stars <- df[is_named, ]

p <- ggplot(df[is.na(df[[STAR_NAME]]), ],
            aes(x = .data[[TEMPERATURE]], y = .data[[LUMINOSITY]], color = .data[[SPECTRAL_TYPE]])) +
    geom_point(size = 1.8, alpha = 0.72) +
    # Sun: amber filled diamond — distinct reference marker
    geom_point(
        data        = sun,
        aes(x = .data[[TEMPERATURE]], y = .data[[LUMINOSITY]]),
        color       = INK,
        fill        = "#DDCC77",
        size        = 5.5,
        shape       = 23,
        stroke      = 0.8,
        inherit.aes = FALSE
    ) +
    # Named star markers (filled triangles to distinguish from scatter)
    geom_point(
        data        = named_stars,
        aes(x = .data[[TEMPERATURE]], y = .data[[LUMINOSITY]]),
        color       = INK,
        fill        = INK_SOFT,
        size        = 3.5,
        shape       = 24,
        stroke      = 0.6,
        inherit.aes = FALSE
    ) +
    # Named star labels
    geom_text(
        data        = named_stars,
        aes(x = .data[[TEMPERATURE]], y = .data[[LUMINOSITY]], label = .data[[STAR_NAME]]),
        color       = INK_SOFT,
        size        = 2.5,
        fontface    = "italic",
        hjust       = rep_len(c(1.1, 1.2, -0.15), nrow(named_stars)),
        vjust       = rep_len(c(-0.4, 1.8, -0.4), nrow(named_stars)),
        inherit.aes = FALSE
    ) +
    # Stellar region annotations guide the viewer through populations
    annotate("text",
        x = 12000, y = 9e5,
        label = "SUPERGIANTS", color = INK_MUTED,
        size = 3.0, fontface = "italic"
    ) +
    annotate("text",
        x = 5400, y = 300,
        label = "RED GIANTS", color = INK_MUTED,
        size = 3.0, fontface = "italic", hjust = 1
    ) +
    annotate("text",
        x = 15000, y = 1.2,
        label = "MAIN SEQUENCE", color = INK_MUTED,
        size = 3.0, fontface = "italic", angle = -20
    ) +
    annotate("text",
        x = 24000, y = 4e-4,
        label = "WHITE DWARFS", color = INK_MUTED,
        size = 3.0, fontface = "italic"
    ) +
    # Sun label, left of the diamond in the empty gap
    annotate("text",
        x = 7800, y = 0.45,
        label = sun[[STAR_NAME]], color = INK,
        size = 3.0, fontface = "bold"
    ) +
    # Reversed x-axis (astrophysical convention: hot on left, cool on right)
    # Log scale spreads the cool populations over a fair share of the width
    scale_x_continuous(
        name     = "Surface Temperature (K)",
        transform = c("log10", "reverse"),
        breaks   = c(30000, 20000, 10000, 5000, 3000),
        labels   = scales::label_comma(),
        limits   = c(42000, 2700),
        expand   = c(0.01, 0),
        sec.axis = sec_axis(
            transform = ~ .,
            breaks    = c(35000, 20000, 8750, 6750, 5600, 4450, 3350),
            labels    = c("O", "B", "A", "F", "G", "K", "M"),
            name      = "Spectral Class"
        )
    ) +
    # Log-scale luminosity axis with scientific notation tick labels
    scale_y_log10(
        name   = "Luminosity (solar units)",
        breaks = 10^c(-4, -2, 0, 2, 4, 6),
        labels = scales::trans_format("log10", scales::math_format(10^.x)),
        limits = c(5e-5, 5e6),
        expand = c(0.01, 0)
    ) +
    scale_color_manual(values = SPECTRAL_COLORS, name = "Spectral Type") +
    labs(title = title_str) +
    theme_minimal(base_size = 8) +
    theme(
        plot.background   = element_rect(fill = PAGE_BG,     color = PAGE_BG),
        panel.background  = element_rect(fill = PAGE_BG,     color = NA),
        panel.grid.major  = element_line(color = GRID,        linewidth = 0.3),
        panel.grid.minor  = element_line(color = GRID_MINOR,  linewidth = 0.2),
        panel.border      = element_blank(),
        axis.line         = element_line(color = INK_SOFT,   linewidth = 0.4),
        axis.title        = element_text(color = INK,        size = 10),
        axis.text         = element_text(color = INK_SOFT,   size = 8),
        axis.title.x.top  = element_text(color = INK,        size = 10,
                                         margin = margin(b = 4)),
        axis.text.x.top   = element_text(color = INK_SOFT,   size = 9),
        plot.title        = element_text(color = INK,        size = 12,
                                         hjust = 0.5,
                                         margin = margin(b = 10)),
        legend.background = element_rect(fill = ELEVATED_BG, color = NA),
        legend.text       = element_text(color = INK_SOFT,   size = 8),
        legend.title      = element_text(color = INK,        size = 10),
        legend.key        = element_rect(fill = PAGE_BG,     color = NA),
        legend.position   = "right",
        plot.margin       = margin(12, 15, 12, 12)
    )

# --- Save -------------------------------------------------------------------
ggsave(
    filename = sprintf("plot-%s.png", THEME),
    plot     = p,
    device   = ragg::agg_png,
    width    = 8,
    height   = 4.5,
    units    = "in",
    dpi      = 400
)
