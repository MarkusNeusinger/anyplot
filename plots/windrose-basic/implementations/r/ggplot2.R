#' anyplot.ai
#' windrose-basic: Wind Rose Chart
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(tidyr)
library(scales)
library(ragg)

# --- Theme tokens -------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID        <- alpha(INK, 0.15)

# Imprint palette, canonical order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
COMPASS <- c(
  "N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
  "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"
)
SPEED_BREAKS <- c(0, 3, 6, 9, 12, Inf)
SPEED_LABELS <- c("0-3", "3-6", "6-9", "9-12", "12+")

# imprint_seq marks ramp (ordered speed bins, calm -> strong), the theme's own stops
SEQ_MARKS <- if (THEME == "light") {
  list(colours = c("#009E73", "#024582", "#351E45"), values = c(0, 0.687, 1))
} else {
  list(colours = c("#6F7E20", "#009E73", "#CDD9FF"), values = c(0, 0.21, 1))
}

# Columns: set these to your table's column names
DIRECTION <- "Wind direction (degrees)"  # role: direction
SPEED     <- "Wind speed (m/s)"          # role: speed

# Data: replace this block with your own table, for example df <- read.csv("wind.csv", check.names = FALSE)
# Simulated hourly wind observations from a coastal weather station over one
# year (8,760 hours): mostly south-westerly flow plus a background of variable
# winds. The mean speed follows the direction: about 8 m/s from the
# south-west, about 4.5 m/s from the north-east.
set.seed(42)
n <- 8760
from_prevailing <- runif(n) < 0.62
direction_raw <- ifelse(
  from_prevailing,
  rnorm(n, mean = 225, sd = 36),
  runif(n, 0, 360)
)
direction <- direction_raw %% 360
weibull_shape <- 2.2
mean_speed <- 6.25 + 1.75 * cos((direction - 225) * pi / 180)
df <- tibble::tibble(
  !!DIRECTION := direction,
  !!SPEED     := rweibull(n, shape = weibull_shape, scale = mean_speed / gamma(1 + 1 / weibull_shape))
)

# Plot: reads only df and the constants above
sector_idx <- floor(((df[[DIRECTION]] + 11.25) %% 360) / 22.5) + 1
wind <- tibble::tibble(
  sector    = factor(COMPASS[sector_idx], levels = COMPASS),
  speed_bin = cut(df[[SPEED]], breaks = SPEED_BREAKS, labels = SPEED_LABELS, right = FALSE)
)

wind_freq <- wind %>%
  count(sector, speed_bin, name = "n") %>%
  complete(sector, speed_bin, fill = list(n = 0)) %>%
  mutate(pct = 100 * n / sum(n)) %>%
  filter(n > 0)

# Outer ring: the longest spoke rounded up to the next 5 %; rings every 5 %
ring_max <- 5 * ceiling(max(count(wind, sector)$n) / nrow(wind) * 100 / 5)
ring_breaks <- seq(5, ring_max, by = 5)
# Ring labels sit between the NE and ENE spokes (x = 3.5), just outside their rings
ring_labels <- tibble::tibble(x = 3.5, y = ring_breaks + 0.15 * ring_max / 4, label = paste0(ring_breaks, "%"))

speed_colors <- scales::gradient_n_pal(SEQ_MARKS$colours, SEQ_MARKS$values)(
  seq(0, 1, length.out = length(SPEED_LABELS))
)
names(speed_colors) <- SPEED_LABELS

p <- ggplot(wind_freq, aes(x = sector, y = pct, fill = speed_bin)) +
  geom_col(
    width = 1,
    color = PAGE_BG,
    linewidth = 0.08,
    position = position_stack(reverse = TRUE)
  ) +
  coord_polar(start = -pi / 16) +
  geom_text(
    data = ring_labels, aes(x = x, y = y, label = label), inherit.aes = FALSE,
    color = INK_SOFT, size = 3, hjust = 0.5, vjust = 0.5
  ) +
  scale_x_discrete(name = NULL, drop = FALSE) +
  scale_y_continuous(
    name = NULL,
    limits = c(0, ring_max),
    oob = scales::oob_keep,
    breaks = ring_breaks,
    expand = expansion(mult = 0)
  ) +
  scale_fill_manual(values = speed_colors, name = SPEED, limits = SPEED_LABELS, drop = FALSE) +
  labs(title = "windrose-basic · r · ggplot2 · anyplot.ai") +
  guides(fill = guide_legend(title.position = "top", nrow = 1)) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major   = element_line(color = GRID, linewidth = 0.3),
    panel.grid.minor   = element_blank(),
    axis.text.x        = element_text(color = INK_SOFT, size = 9),
    axis.text.y        = element_blank(),
    axis.ticks         = element_blank(),
    plot.title         = element_text(color = INK, size = 12, hjust = 0.5),
    legend.position     = "bottom",
    legend.direction    = "horizontal",
    legend.background   = element_rect(fill = ELEVATED_BG, color = NA),
    legend.text         = element_text(color = INK_SOFT, size = 8),
    legend.title         = element_text(color = INK, size = 10, hjust = 0.5),
    plot.margin         = margin(10, 10, 10, 10)
  )

# --- Save -----------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)
