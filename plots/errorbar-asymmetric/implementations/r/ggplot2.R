#' anyplot.ai
#' errorbar-asymmetric: Asymmetric Error Bars Plot
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(scales)
library(ragg)

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
# Imprint palette, canonical order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")
BRAND <- IMPRINT_PALETTE[1]

# Columns: set these to your table's column names
STATION     <- "Station"                 # role: x
MEDIAN_MM   <- "Annual rainfall (mm)"    # role: y
ERROR_LOWER <- "Lower error (mm)"        # role: error_lower
ERROR_UPPER <- "Upper error (mm)"        # role: error_upper

# Data: replace this block with your own table, for example df <- read.csv("rainfall.csv", check.names = FALSE)
# Annual rainfall is right-skewed (occasional very wet years pull the upper
# tail out further than the lower tail), so the 10th-90th percentile range
# around the median is naturally asymmetric.
# Annual rainfall in mm per station (NOAA GHCN, since 1961): 10th percentile,
# median, 90th percentile.
stations <- c("Manaus", "Mumbai", "Singapore", "Jakarta", "Miami", "Lagos",
              "Bangkok", "Tokyo", "Houston", "Sydney", "Honolulu", "Phoenix")
p10 <- c(1950, 1560, 1530, 1480, 1170, 1120, 1130, 1140, 990, 850, 280, 110)
p50 <- c(2310, 2270, 2100, 1890, 1600, 1600, 1590, 1520, 1240, 1210, 420, 180)
p90 <- c(2760, 2800, 2710, 2390, 2020, 1970, 2100, 1860, 1600, 1610, 800, 270)
df <- tibble::tibble(
  !!STATION     := stations,
  !!MEDIAN_MM   := p50,
  !!ERROR_LOWER := p50 - p10,
  !!ERROR_UPPER := p90 - p50
)

# Plot: reads only df and the constants above
# Stations sorted ascending by median so the chart reads as a ranking.
df <- df |>
  mutate(!!STATION := factor(.data[[STATION]], levels = .data[[STATION]][order(.data[[MEDIAN_MM]])]))

p <- ggplot(df, aes(x = .data[[STATION]], y = .data[[MEDIAN_MM]])) +
  geom_errorbar(
    aes(ymin = .data[[MEDIAN_MM]] - .data[[ERROR_LOWER]],
        ymax = .data[[MEDIAN_MM]] + .data[[ERROR_UPPER]]),
    color = BRAND, width = 0.4, linewidth = 1.0
  ) +
  geom_point(color = BRAND, size = 2.6) +
  coord_flip() +
  scale_y_continuous(
    limits = c(0, max(df[[MEDIAN_MM]] + df[[ERROR_UPPER]]) * 1.05),
    breaks = pretty_breaks(n = 6),
    expand = expansion(mult = c(0, 0.02)),
    labels = label_comma()
  ) +
  labs(
    title    = "errorbar-asymmetric · r · ggplot2 · anyplot.ai",
    subtitle = "Median annual rainfall with 10th–90th percentile range",
    x        = NULL,
    y        = MEDIAN_MM
  ) +
  theme_minimal(base_size = 7) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major  = element_line(color = alpha(INK, 0.15), linewidth = 0.4),
    panel.grid.minor  = element_blank(),
    panel.grid.major.y = element_blank(),
    axis.line.x       = element_line(color = INK_SOFT),
    axis.ticks        = element_blank(),
    axis.title        = element_text(color = INK, size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    plot.title        = element_text(color = INK, size = 12, face = "bold"),
    plot.subtitle     = element_text(color = INK_SOFT, size = 9),
    plot.margin       = margin(22, 16, 12, 12)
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
