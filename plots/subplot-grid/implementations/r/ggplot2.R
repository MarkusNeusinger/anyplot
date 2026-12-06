#' anyplot.ai
#' subplot-grid: Subplot Grid Layout
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(scales)
library(ragg)
library(gridExtra)

grDevices::pdf(NULL)  # null device so building text grobs pre-render doesn't leave a stray Rplots.pdf

# --- Theme tokens ------------------------------------------------------
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint palette
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
DATE     <- "Date"          # role: x
TEMP     <- "Temp (°C)"     # role: y
HUMIDITY <- "Humidity (%)"  # role: extra
RAIN     <- "Rain (mm)"     # role: extra

# Data: a 12-week weather-station log; replace this block with your own table, for example df <- read.csv("station.csv", check.names = FALSE)
# Four complementary views of the same station (daily temperature, weekly
# rainfall, humidity distribution, temperature-humidity relationship): the
# point of a subplot grid is mixing distinct plot types, not repeating one geom.
set.seed(42)
n_days  <- 84
day_idx <- seq_len(n_days)
temp_c  <- 17 + 7 * sin(pi * day_idx / n_days) + rnorm(n_days, mean = 0, sd = 1.3)
humidity_pct <- 78 - 0.55 * (temp_c - min(temp_c)) + rnorm(n_days, mean = 0, sd = 5)
humidity_pct <- pmin(pmax(humidity_pct, 25), 95)
precip_mm <- rgamma(n_days, shape = 0.35, scale = 6) * rbinom(n_days, 1, 0.4)
df <- tibble::tibble(
  !!DATE     := seq(as.Date("2024-06-01"), by = "day", length.out = n_days),
  !!TEMP     := temp_c,
  !!HUMIDITY := humidity_pct,
  !!RAIN     := precip_mm
)

# Plot: reads only df and the constants above
# Weekly rainfall totals, bars placed at each week's first day
weekly <- df |>
  mutate(week_start = min(.data[[DATE]]) + 7 * ((row_number() - 1) %/% 7)) |>
  group_by(week_start) |>
  summarise(total = sum(.data[[RAIN]], na.rm = TRUE), .groups = "drop")

# Shared date axis for the top row: temperature and rainfall use one range,
# padded by half the bar width so the first and last bars are not clipped.
BAR_WIDTH  <- 5
date_range <- range(df[[DATE]]) + c(-1, 1) * BAR_WIDTH / 2

# Title
title_text <- "subplot-grid · r · ggplot2 · anyplot.ai"
title_fontsize <- if (nchar(title_text) > 67) round(12 * 67 / nchar(title_text)) else 12
title_fontsize <- max(title_fontsize, 8)
FONT_FAMILY <- "sans"

# Shared chrome
anyplot_theme <- theme_minimal(base_size = 8, base_family = FONT_FAMILY) +
  theme(
    plot.background     = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background    = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.minor    = element_blank(),
    panel.grid.major.x  = element_blank(),
    panel.grid.major.y  = element_line(color = alpha(INK, 0.15), linewidth = 0.4),
    axis.line           = element_line(color = INK_SOFT, linewidth = 0.35),
    axis.ticks          = element_blank(),
    axis.title          = element_text(color = INK, size = 10),
    axis.text           = element_text(color = INK_SOFT, size = 8),
    plot.title          = element_text(color = INK, size = 12, face = "plain"),
    plot.margin         = margin(t = 14, r = 16, b = 10, l = 12)
  )

# Panel 1: daily temperature (line), shared date axis with panel 2
p_temp <- ggplot(df, aes(x = .data[[DATE]], y = .data[[TEMP]])) +
  geom_line(color = IMPRINT_PALETTE[1], linewidth = 1.0) +
  scale_x_date(limits = date_range, date_labels = "%b") +
  labs(title = "Daily Temperature", x = DATE, y = TEMP) +
  anyplot_theme

# Panel 2: weekly rainfall (bar), blue for the water association
p_precip <- ggplot(weekly, aes(x = week_start, y = total)) +
  geom_col(fill = IMPRINT_PALETTE[3], width = BAR_WIDTH) +
  scale_x_date(limits = date_range, date_labels = "%b") +
  labs(title = "Weekly Rainfall", x = DATE, y = RAIN) +
  anyplot_theme

# Panel 3: humidity distribution (histogram), independent axes
p_humidity <- ggplot(df, aes(x = .data[[HUMIDITY]])) +
  geom_histogram(fill = IMPRINT_PALETTE[2], color = PAGE_BG, bins = 14) +
  labs(title = "Humidity Distribution", x = HUMIDITY, y = "Days") +
  anyplot_theme

# Panel 4: temperature vs humidity (scatter with linear fit)
p_scatter <- ggplot(df, aes(x = .data[[TEMP]], y = .data[[HUMIDITY]])) +
  geom_point(color = IMPRINT_PALETTE[1], size = 3, alpha = 0.75) +
  geom_smooth(method = "lm", formula = y ~ x, se = FALSE,
              color = INK_SOFT, linewidth = 0.8, linetype = "dashed") +
  annotate("text", x = min(df[[TEMP]]), y = min(df[[HUMIDITY]]), label = "Dashed line: linear fit",
           hjust = 0, vjust = 0, size = 3.2, color = INK_SOFT) +
  labs(title = "Temp vs Humidity", x = TEMP, y = HUMIDITY) +
  anyplot_theme

# Combine into a 2x2 grid with the shared anyplot title
combined <- arrangeGrob(
  p_temp, p_precip, p_humidity, p_scatter,
  ncol = 2, nrow = 2,
  top = grid::textGrob(
    title_text,
    gp = grid::gpar(col = INK, fontsize = title_fontsize, fontfamily = FONT_FAMILY)
  ),
  padding = grid::unit(10, "pt")
)

# Save
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = combined,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400,
  bg       = PAGE_BG
)
