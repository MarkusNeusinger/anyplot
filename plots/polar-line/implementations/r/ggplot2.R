#' anyplot.ai
#' polar-line: Polar Line Plot
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(ragg)

# --- Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome") ----
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
# Grid: INK mixed 18 % into the page colour as an opaque hex, so the radial
# spokes stay subtle where they cross the compass labels
GRID_RULE   <- colorRampPalette(c(PAGE_BG, INK))(101)[19]
# Imprint palette
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
FULL_TURN <- 360  # degrees in one cycle, where the closing point sits

# Columns: set these to your table's column names
BEARING  <- "Bearing (degrees)"                         # role: theta
STATIONS <- c("Coastal site", "Valley site", "Ridge site")    # role: radius

# Data: replace this block with your own table, for example df <- read.csv("wind.csv", check.names = FALSE)
set.seed(42)
bearings <- seq(0, 350, by = 10)
prevailing_bearing <- c(0, 120, 240)
mean_speed <- c(18, 14, 21)
gust_amplitude <- c(8, 6, 9)

speeds <- sapply(seq_along(STATIONS), \(i) {
  pmax(mean_speed[i] + gust_amplitude[i] * cos((bearings - prevailing_bearing[i]) * pi / 180) +
    rnorm(length(bearings), 0, 1.2), 2)
})
colnames(speeds) <- STATIONS
df <- tibble::as_tibble(cbind(setNames(data.frame(bearings), BEARING), speeds), .name_repair = "minimal")

# Plot: reads only df and the constants above
# Chrome
anyplot_theme <- theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major  = element_line(color = GRID_RULE, linewidth = 0.3),
    panel.grid.minor  = element_blank(),
    axis.line         = element_blank(),
    axis.title        = element_text(color = INK, size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    plot.title        = element_text(color = INK, size = 12),
    legend.position   = "bottom",
    legend.background = element_blank(),
    legend.key        = element_rect(fill = PAGE_BG, color = NA),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.title      = element_text(color = INK, size = 10)
  )

SPEED_LABEL <- "Wind speed (km/h)"
df_long <- df |>
  tidyr::pivot_longer(all_of(STATIONS), names_to = "station", values_to = "speed") |>
  mutate(station = factor(station, levels = STATIONS))

# Duplicate the bearing-0 point at 360 so each station's line closes into a loop
df_closed <- df_long |>
  filter(.data[[BEARING]] == min(.data[[BEARING]])) |>
  mutate(!!BEARING := FULL_TURN) |>
  bind_rows(df_long) |>
  arrange(station, .data[[BEARING]])

p <- ggplot(df_closed, aes(x = .data[[BEARING]], y = speed, color = station)) +
  geom_path(linewidth = 1.1) +
  geom_point(data = filter(df_closed, .data[[BEARING]] != FULL_TURN), size = 1.8) +
  scale_color_manual(values = IMPRINT_PALETTE) +
  scale_x_continuous(
    breaks = seq(0, 315, by = 45),
    labels = c("N", "NE", "E", "SE", "S", "SW", "W", "NW"),
    limits = c(0, FULL_TURN)
  ) +
  scale_y_continuous(limits = c(0, NA), expand = expansion(mult = c(0, 0.08))) +
  coord_polar(theta = "x", start = 0, direction = 1) +
  labs(
    title = "polar-line · r · ggplot2 · anyplot.ai",
    x = NULL,
    y = SPEED_LABEL,
    color = "Station"
  ) +
  anyplot_theme

# --- Save ------------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)
