#' anyplot.ai
#' skewt-logp-atmospheric: Skew-T Log-P Atmospheric Diagram
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"

# Imprint palette
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
SKEW          <- 112  # degrees C of skew per decade of pressure, tuned so isotherms read at 45 degrees on this panel
STD_LEVELS    <- c(1000, 850, 700, 500, 400, 300, 200, 100)  # labelled isobars (hPa)
MOIST_STARTS  <- c(4, 10, 16, 22, 28, 34)    # surface temperatures of the pseudo-adiabats (C)
DRY_THETAS    <- seq(265, 390, by = 10)      # potential temperatures of the dry adiabats (K)
ISO_TEMPS     <- seq(-80, 60, by = 10)       # isotherms (C)
MIX_RATIOS    <- c(1, 2, 4, 8, 16)           # saturation mixing ratios (g/kg)
TICK_STEP     <- 10                          # spacing of the temperature ticks (C)

# Vertical axis: negative log10 pressure puts the surface at the bottom
log_p <- function(p_hpa) -log10(p_hpa)

# Horizontal axis: temperature plus the skew offset that tilts the isotherms
skew_x <- function(t_c, p_hpa) t_c + SKEW * log10(1000 / p_hpa)

# Saturation vapour pressure (hPa), Bolton 1980
es_hpa <- function(t_c) 6.112 * exp(17.67 * t_c / (t_c + 243.5))

# Saturation mixing ratio (kg/kg)
ws_kgkg <- function(t_c, p_hpa) {
    es <- pmin(es_hpa(t_c), p_hpa * 0.99)
    0.622 * es / (p_hpa - es)
}

# Pseudo-adiabat: Euler integration of a rising saturated parcel
moist_adiabat <- function(t0_c, p_levels) {
    lv <- 2.501e6; rd <- 287.0; cp <- 1004.0
    t_c <- numeric(length(p_levels))
    t_c[1] <- t0_c
    for (i in 2:length(p_levels)) {
        t_k <- t_c[i - 1] + 273.15
        p   <- p_levels[i - 1]
        ws  <- ws_kgkg(t_c[i - 1], p)
        num <- rd * t_k / p + lv * ws / p
        den <- cp + lv^2 * ws * 0.622 / (rd * t_k^2)
        t_c[i] <- t_c[i - 1] + (num / den) * (p_levels[i] - p)
    }
    t_c
}

# Columns: set these to your table's column names
PRESSURE    <- "Pressure (hPa)"          # role: pressure
TEMPERATURE <- "Temperature (°C)"        # role: temperature
DEWPOINT    <- "Dewpoint (°C)"           # role: dewpoint

# Data: replace this block with your own table, for example df <- read.csv("sounding.csv", check.names = FALSE)
set.seed(42)
# Tropical pre-storm radiosonde sounding, surface to 100 hPa
df <- tibble::tibble(
    !!PRESSURE    := c(1000, 925, 850, 750, 700, 650, 600, 550, 500, 450,
                       400, 350, 300, 250, 200, 150, 100),
    !!TEMPERATURE := c(30, 25, 20.5, 14, 10, 6, 2, -3, -8, -14,
                       -21, -28, -35, -45, -56, -68, -78),
    !!DEWPOINT    := c(25, 22, 18, 8, 3, -3, -10, -17, -24, -32,
                       -40, -48, -55, -62, -70, -78, -86)
)

# Plot: reads only df and the constants above
p_bottom <- max(df[[PRESSURE]], na.rm = TRUE) * 1.05
p_top    <- min(df[[PRESSURE]], na.rm = TRUE) * 0.95

# Sounding, interpolated smoothly in log-pressure
p_fine <- exp(seq(log(max(df[[PRESSURE]], na.rm = TRUE)),
                  log(min(df[[PRESSURE]], na.rm = TRUE)), length.out = 120))
t_fine  <- approx(log(df[[PRESSURE]]), df[[TEMPERATURE]], xout = log(p_fine))$y
td_fine <- approx(log(df[[PRESSURE]]), df[[DEWPOINT]],    xout = log(p_fine))$y
snd_long <- rbind(
    data.frame(y = log_p(p_fine), x = skew_x(t_fine,  p_fine), series = "Temperature"),
    data.frame(y = log_p(p_fine), x = skew_x(td_fine, p_fine), series = "Dewpoint")
)

# Reference families
p_ref <- exp(seq(log(p_bottom), log(p_top), length.out = 400))

iso_df <- do.call(rbind, lapply(ISO_TEMPS, function(t0) {
    data.frame(group = t0, y = log_p(p_ref), x = skew_x(t0, p_ref), series = "Isotherms")
}))

# Dry adiabats: Poisson, T = theta * (P / 1000)^0.286
dry_df <- do.call(rbind, lapply(DRY_THETAS, function(theta) {
    t_c <- theta * (p_ref / 1000)^0.286 - 273.15
    data.frame(group = theta, y = log_p(p_ref), x = skew_x(t_c, p_ref), series = "Dry Adiabats")
}))

p_moist <- exp(seq(log(1000), log(p_top), length.out = 200))
moist_df <- do.call(rbind, lapply(MOIST_STARTS, function(t0) {
    data.frame(group = t0, y = log_p(p_moist), x = skew_x(moist_adiabat(t0, p_moist), p_moist),
               series = "Moist Adiabats")
}))

# Saturation mixing ratio lines, lower troposphere only
p_mix <- exp(seq(log(p_bottom), log(500), length.out = 200))
mix_df <- do.call(rbind, lapply(MIX_RATIOS, function(w_gpkg) {
    w_kg <- w_gpkg / 1000
    es   <- w_kg * p_mix / (0.622 + w_kg)
    t_c  <- 243.5 * log(es / 6.112) / (17.67 - log(es / 6.112))
    data.frame(group = w_gpkg, y = log_p(p_mix), x = skew_x(t_c, p_mix), series = "Mixing Ratios")
}))

# Axis breaks and limits follow the data
p_labeled <- STD_LEVELS[STD_LEVELS <= p_bottom & STD_LEVELS >= p_top]
x_lo <- floor(min(snd_long$x, na.rm = TRUE) / TICK_STEP) * TICK_STEP - TICK_STEP
x_hi <- ceiling(max(snd_long$x, na.rm = TRUE) / TICK_STEP) * TICK_STEP + 3 * TICK_STEP

series_order <- c("Temperature", "Dewpoint", "Isotherms",
                  "Dry Adiabats", "Moist Adiabats", "Mixing Ratios")

color_values <- c(
    "Temperature"    = IMPRINT_PALETTE[1],  # brand green
    "Dewpoint"       = IMPRINT_PALETTE[2],  # lavender
    "Isotherms"      = INK_MUTED,           # theme-adaptive grey
    "Dry Adiabats"   = IMPRINT_PALETTE[5],  # matte red
    "Moist Adiabats" = IMPRINT_PALETTE[4],  # ochre
    "Mixing Ratios"  = IMPRINT_PALETTE[6]   # cyan
)

linetype_values <- c(
    "Temperature"    = "solid",
    "Dewpoint"       = "dashed",
    "Isotherms"      = "solid",
    "Dry Adiabats"   = "dashed",
    "Moist Adiabats" = "dotted",
    "Mixing Ratios"  = "longdash"
)

p <- ggplot() +
    geom_hline(yintercept = log_p(p_labeled), color = INK_MUTED, linewidth = 0.2, alpha = 0.40) +
    geom_path(data = iso_df,
              aes(x = x, y = y, group = group, color = series, linetype = series),
              linewidth = 0.28, alpha = 0.55) +
    geom_path(data = dry_df,
              aes(x = x, y = y, group = group, color = series, linetype = series),
              linewidth = 0.4, alpha = 0.7) +
    geom_path(data = moist_df,
              aes(x = x, y = y, group = group, color = series, linetype = series),
              linewidth = 0.5, alpha = 0.8) +
    geom_path(data = mix_df,
              aes(x = x, y = y, group = group, color = series, linetype = series),
              linewidth = 0.4, alpha = 0.7) +
    geom_path(data = snd_long,
              aes(x = x, y = y, color = series, linetype = series),
              linewidth = 1.5) +
    scale_color_manual(name = NULL, values = color_values, breaks = series_order) +
    scale_linetype_manual(name = NULL, values = linetype_values, breaks = series_order) +
    scale_y_continuous(breaks = log_p(p_labeled), labels = as.character(p_labeled),
                       limits = c(log_p(p_bottom), log_p(p_top))) +
    scale_x_continuous(breaks = seq(ceiling(x_lo / TICK_STEP) * TICK_STEP, x_hi, by = TICK_STEP)) +
    coord_cartesian(xlim = c(x_lo, x_hi)) +
    labs(
        x     = TEMPERATURE,
        y     = PRESSURE,
        title = "Tropical Radiosonde Sounding · skewt-logp-atmospheric · r · ggplot2 · anyplot.ai"
    ) +
    theme_minimal(base_size = 8) +
    theme(
        plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
        panel.background  = element_rect(fill = PAGE_BG, color = NA),
        panel.grid.major  = element_blank(),
        panel.grid.minor  = element_blank(),
        panel.border      = element_rect(color = INK_SOFT, fill = NA, linewidth = 0.5),
        axis.title        = element_text(color = INK,      size = 10),
        axis.text         = element_text(color = INK_SOFT, size = 8),
        plot.title        = element_text(color = INK,      size = 11, face = "bold"),
        legend.background = element_rect(fill = ELEVATED_BG, color = INK_SOFT, linewidth = 0.3),
        legend.key        = element_rect(fill = ELEVATED_BG, color = NA),
        legend.key.width  = unit(1.4, "cm"),
        legend.text       = element_text(color = INK_SOFT, size = 8),
        plot.margin       = margin(20, 30, 15, 20)
    ) +
    guides(
        color = guide_legend(
            override.aes = list(
                linewidth = c(1.5, 1.5, 0.5, 0.6, 0.7, 0.6),
                alpha     = c(1.0, 1.0, 0.9, 0.9, 0.9, 0.9)
            )
        ),
        linetype = "legend"
    )

ggsave(
    filename = sprintf("plot-%s.png", THEME),
    plot     = p,
    device   = ragg::agg_png,
    width    = 8,
    height   = 4.5,
    units    = "in",
    dpi      = 400
)
