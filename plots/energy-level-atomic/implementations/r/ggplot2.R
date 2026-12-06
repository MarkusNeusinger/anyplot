#' anyplot.ai
#' energy-level-atomic: Atomic Energy Level Diagram
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-11-28

library(ggplot2)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
# Imprint palette: one color per spectral series, in order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
SERIES        <- c("Lyman (UV)", "Balmer (visible)", "Paschen (IR)")  # spectral regions
SERIES_EDGES  <- c(0, 400, 750)         # nm: lower bound of each region
SERIES_LINES  <- c("Ly", "H", "Pa")     # name prefix of a series' first line (alpha)
SERIES_X      <- list(c(0.14, 0.44), c(0.52, 0.66), c(0.72, 0.89))  # schematic x span of each series' arrows
X_LEFT        <- 0.08                  # schematic x range of the level lines
X_RIGHT       <- 0.90
ARROW_GAP     <- 0.015                  # display units: arrowhead stops above the lower line

# Columns: set these to your table's column names
LEVEL         <- "Level"            # role: level
ENERGY        <- "Energy (eV)"      # role: energy
TRANSITION_TO <- "Transition to"    # role: transition_to
WAVELENGTH    <- "Wavelength (nm)"  # role: wavelength

# Data: replace this block with your own table, for example df <- read.csv("levels.csv", check.names = FALSE)
# Hydrogen atom, E_n = -13.6 / n^2 eV; one row per emission transition (upper level -> lower level)
n_vals <- 1:5
e_n    <- -13.6 / n_vals^2
upper  <- c(2, 3, 4, 3, 4, 4, 5)
lower  <- c(1, 1, 1, 2, 2, 3, 3)
df <- tibble::tibble(
  !!LEVEL         := paste0("n = ", upper),
  !!ENERGY        := e_n[upper],
  !!TRANSITION_TO := paste0("n = ", lower),
  !!WAVELENGTH    := 1239.84 / (e_n[upper] - e_n[lower])
)
# the ground state starts no transition: one row with an empty transition_to
df <- rbind(df, tibble::tibble(
  !!LEVEL         := "n = 1",
  !!ENERGY        := e_n[1],
  !!TRANSITION_TO := NA_character_,
  !!WAVELENGTH    := NA_real_
))

# Plot: reads only df and the constants above
# Display y = -sqrt(E / E_ground): spaces the converging upper levels so they stay
# legible; the axis ticks show the real energies.
levels_df <- df[!duplicated(df[[LEVEL]]), ]
levels_df$y <- -sqrt(levels_df[[ENERGY]] / min(levels_df[[ENERGY]]))

tr <- df[!is.na(df[[TRANSITION_TO]]), ]
tr$y_start <- levels_df$y[match(tr[[LEVEL]], levels_df[[LEVEL]])]
tr$y_end   <- levels_df$y[match(tr[[TRANSITION_TO]], levels_df[[LEVEL]])] + ARROW_GAP
tr$y_mid   <- (tr$y_start + tr$y_end) / 2
tr$series  <- SERIES[findInterval(tr[[WAVELENGTH]], SERIES_EDGES)]
tr$x_pos   <- NA_real_
for (i in seq_along(SERIES)) {
  in_series <- which(tr$series == SERIES[i])
  tr$x_pos[in_series] <- seq(SERIES_X[[i]][1], SERIES_X[[i]][2], length.out = length(in_series))
}
tr$wl_label <- ""
first_of_series <- !duplicated(tr$series)
tr$wl_label[first_of_series] <- sprintf(
  "%sα %.0f nm",
  SERIES_LINES[findInterval(tr[[WAVELENGTH]][first_of_series], SERIES_EDGES)],
  tr[[WAVELENGTH]][first_of_series]
)
wl_df <- tr[first_of_series, ]
series_colors <- setNames(IMPRINT_PALETTE[seq_along(SERIES)], SERIES)
series_x <- aggregate(x_pos ~ series, data = tr, FUN = mean)
series_x$color <- series_colors[series_x$series]
y_floor <- min(levels_df$y) * 1.09

title_str  <- "Hydrogen Atom · energy-level-atomic · r · ggplot2 · anyplot.ai"
title_size <- max(8, round(12 * 67 / nchar(title_str)))

p <- ggplot() +
  # Ionization limit
  geom_hline(yintercept = 0, color = INK_SOFT,
             linetype = "dashed", linewidth = 0.45) +
  # Energy level lines
  geom_segment(
    data = levels_df,
    aes(x = X_LEFT, xend = X_RIGHT, y = y, yend = y),
    color = INK, linewidth = 0.9
  ) +
  # Quantum number labels (right side)
  geom_text(
    data = levels_df,
    aes(x = X_RIGHT + 0.02, y = y, label = .data[[LEVEL]]),
    hjust = 0, color = INK_SOFT, size = 3.0
  ) +
  # Emission transition arrows, colored by spectral series
  geom_segment(
    data = tr,
    aes(x = x_pos, xend = x_pos, y = y_start, yend = y_end, color = series),
    arrow       = arrow(length = unit(0.065, "inches"), type = "closed"),
    linewidth   = 1.1,
    show.legend = FALSE
  ) +
  # Wavelength annotation for the first line of each series
  geom_text(
    data = wl_df,
    aes(x = x_pos + 0.018, y = y_mid, label = wl_label),
    color = INK_SOFT, size = 2.8, hjust = 0, fontface = "italic"
  ) +
  # Series labels below the ground level, in the series colors (they act as the key)
  geom_text(
    data = series_x,
    aes(x = x_pos, y = y_floor, label = series, color = series),
    size = 2.9, fontface = "bold", show.legend = FALSE
  ) +
  # Ionization label above the dashed line
  annotate("text", x = (X_LEFT + X_RIGHT) / 2, y = 0, vjust = -0.8,
           label = "Ionization limit (0 eV)", color = INK_SOFT, size = 3.0) +
  scale_color_manual(values = series_colors) +
  scale_x_continuous(limits = c(-0.03, 1.05), expand = c(0, 0)) +
  scale_y_continuous(
    name   = ENERGY,
    breaks = c(levels_df$y, 0),
    labels = c(sprintf("%.2f eV", levels_df[[ENERGY]]), "0 eV"),
    limits = c(min(levels_df$y) * 1.15, 0.06)
  ) +
  coord_cartesian(clip = "off") +
  labs(title = title_str, x = NULL) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background  = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major = element_blank(),
    panel.grid.minor = element_blank(),
    panel.border     = element_blank(),
    axis.title.y     = element_text(color = INK,      size = 10),
    axis.title.x     = element_blank(),
    axis.text.y      = element_text(color = INK_SOFT, size = 8),
    axis.text.x      = element_blank(),
    axis.ticks.x     = element_blank(),
    axis.ticks.y     = element_line(color = INK_SOFT, linewidth = 0.4),
    axis.line.y      = element_line(color = INK_SOFT, linewidth = 0.5),
    plot.title       = element_text(color = INK, size = title_size, face = "plain"),
    legend.position  = "none",
    plot.margin      = margin(15, 15, 15, 5)
  )

# Save
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)
