#' anyplot.ai
#' spiral-timeseries: Spiral Time Series Chart
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-09-09

library(ggplot2)
library(dplyr)
library(tibble)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint palette (continuous marks ramp: coloured lines on the page)
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")
SEQ_MARKS <- if (THEME == "light") {
  list(colours = c("#009E73", "#024582", "#351E45"), values = c(0, 0.687, 1))
} else {
  list(colours = c("#6F7E20", "#009E73", "#CDD9FF"), values = c(0, 0.21, 1))
}

# Columns: set these to your table's column names
DATE         <- "Date"                  # role: date
TEMPERATURE  <- "Avg temp (°C)"         # role: value
CYCLE_PERIOD <- "Cycle period"          # role: cycle_period

# Data: replace this block with your own table, for example df <- read.csv("temperature.csv", check.names = FALSE)
set.seed(42)
dates <- seq(as.Date("2021-01-01"), as.Date("2024-12-31"), by = "day")
day_of_year <- as.integer(format(dates, "%j"))
years_since_start <- as.integer(format(dates, "%Y")) - 2021L
df <- tibble::tibble(
  !!DATE         := dates,
  !!TEMPERATURE  := 10 - 15 * cos(2 * pi * (day_of_year - 1) / 365.25) +
    0.05 * years_since_start + rnorm(length(dates), mean = 0, sd = 1.8),
  !!CYCLE_PERIOD := "year"
)

# Plot: reads only df and the constants above
# One lap per cycle: theta is the position inside the year (0-1), the radius
# grows by a constant GAP per lap, which coord_radial() draws as an Archimedean spiral.
df <- df %>%
  mutate(
    cycle_year  = as.integer(format(.data[[DATE]], "%Y")),
    cycle_index = cycle_year - min(cycle_year),
    cycle_frac  = (as.integer(format(.data[[DATE]], "%j")) - 1) /
      ifelse(cycle_year %% 4 == 0, 366, 365)
  )

R0       <- 0.6                       # inner radius (spiral start)
GAP      <- 1.0                       # radial distance added per full cycle
N_CYCLES <- max(df$cycle_index) + 1
r_max    <- R0 + GAP * N_CYCLES

df <- df %>% mutate(radius = R0 + GAP * (cycle_index + cycle_frac))

df_earlier <- df %>% filter(cycle_index < max(cycle_index))
df_latest  <- df %>% filter(cycle_index == max(cycle_index))

# Concentric rings mark each full-cycle boundary
circles <- do.call(rbind, lapply(0:N_CYCLES, function(i) {
  tibble(x = seq(0, 1, length.out = 200), y = R0 + GAP * i, ring = i)
}))

# Radial spokes mark month subdivisions, labelled around the rim
month_frac <- (0:11) / 12
spokes <- tibble(x = month_frac, xend = month_frac, y = R0, yend = r_max)

# One label per revolution, at its start on the spiral
cycle_labels <- df %>%
  distinct(cycle_year, cycle_index) %>%
  mutate(x = 0, y = R0 + GAP * cycle_index + 0.2)

# Title (length-scaled fontsize; see prompts/plot-generator.md)
plot_title <- "spiral-timeseries · r · ggplot2 · anyplot.ai"
title_size <- max(8, round(12 * min(1, 67 / nchar(plot_title))))

p <- ggplot() +
  geom_path(data = circles, aes(x, y, group = ring),
            color = INK, linewidth = 0.3, alpha = 0.18) +
  geom_segment(data = spokes, aes(x = x, y = y, xend = xend, yend = yend),
               color = INK, linewidth = 0.3, alpha = 0.18) +
  geom_path(data = df_earlier,
            aes(x = cycle_frac, y = radius, color = .data[[TEMPERATURE]], group = 1),
            linewidth = 1.1, lineend = "round") +
  geom_path(data = df_latest,
            aes(x = cycle_frac, y = radius, color = .data[[TEMPERATURE]], group = 1),
            linewidth = 2.2, lineend = "round") +
  geom_text(data = cycle_labels, aes(x, y, label = cycle_year),
            color = INK_SOFT, size = 3.2) +
  scale_x_continuous(limits = c(0, 1), breaks = month_frac, labels = month.abb) +
  scale_y_continuous(limits = c(0, r_max)) +
  scale_color_gradientn(colours = SEQ_MARKS$colours, values = SEQ_MARKS$values,
                        name = TEMPERATURE) +
  coord_radial(theta = "x", start = 0, end = 2 * pi,
               inner.radius = R0 / r_max, expand = FALSE) +
  labs(title = plot_title,
       subtitle = "One revolution per year, 2021 at the center; bold outer ring = most recent year") +
  theme_void(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    plot.title        = element_text(color = INK, size = title_size,
                                      hjust = 0.5, margin = margin(b = 4)),
    plot.subtitle     = element_text(color = INK_SOFT, size = 8,
                                      hjust = 0.5, margin = margin(b = 10)),
    axis.text.theta   = element_text(color = INK_SOFT, size = 8, margin = margin(5, 5, 5, 5)),
    legend.position    = "right",
    legend.background  = element_rect(fill = ELEVATED_BG, color = NA),
    legend.title       = element_text(color = INK, size = 10),
    legend.text        = element_text(color = INK_SOFT, size = 8),
    legend.box.spacing = unit(4, "pt"),
    plot.margin        = margin(8, 4, 2, 4)
  ) +
  guides(color = guide_colorbar(barwidth = unit(0.5, "cm"),
                                 barheight = unit(6, "cm")))

# Save (square canvas: symmetric radial layout)
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)
