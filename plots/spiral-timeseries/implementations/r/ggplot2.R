#' anyplot.ai
#' spiral-timeseries: Spiral Time Series Chart
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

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

# Bridge rows close each lap: the next year's first day, drawn at theta = 1 on the
# previous lap's group, so the path runs on into the next lap without wrapping back
bridge <- df %>%
  group_by(cycle_year) %>%
  slice_min(.data[[DATE]], n = 1) %>%
  ungroup() %>%
  filter(cycle_index > 0) %>%
  mutate(cycle_year = cycle_year - 1L, cycle_frac = 1)
df_path <- bind_rows(df, bridge)

# Month subdivisions on the angle axis
month_frac <- (0:11) / 12

# One label per revolution, at its start on the spiral
cycle_labels <- df %>%
  distinct(cycle_year, cycle_index) %>%
  mutate(x = 0, y = R0 + GAP * cycle_index + 0.2)

# Title (length-scaled fontsize; see prompts/plot-generator.md)
plot_title <- "spiral-timeseries · r · ggplot2 · anyplot.ai"
title_size <- max(8, round(12 * min(1, 67 / nchar(plot_title))))

p <- ggplot() +
  geom_path(data = df_path,
            aes(x = cycle_frac, y = radius, color = .data[[TEMPERATURE]], group = cycle_year),
            linewidth = 1.3, lineend = "round") +
  geom_text(data = cycle_labels, aes(x, y, label = cycle_year),
            color = INK_SOFT, size = 3.2) +
  scale_x_continuous(limits = c(0, 1), breaks = month_frac, labels = month.abb) +
  scale_y_continuous(limits = c(0, r_max), breaks = R0 + GAP * (0:N_CYCLES)) +
  scale_color_gradientn(colours = SEQ_MARKS$colours, values = SEQ_MARKS$values,
                        name = TEMPERATURE) +
  coord_radial(theta = "x", start = 0, end = 2 * pi,
               inner.radius = R0 / r_max, expand = FALSE) +
  labs(title = plot_title,
       subtitle = "One revolution per year, 2021 at the center; 2024 on the outer lap") +
  theme_void(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    plot.title        = element_text(color = INK, size = title_size,
                                      hjust = 0.5, margin = margin(b = 4)),
    plot.subtitle     = element_text(color = INK_SOFT, size = 8,
                                      hjust = 0.5, margin = margin(b = 10)),
    axis.text.theta   = element_text(color = INK_SOFT, size = 8, margin = margin(5, 5, 5, 5)),
    panel.grid.major   = element_line(colour = alpha(INK, 0.18), linewidth = 0.3),
    legend.position    = "bottom",
    legend.key.width   = unit(1.4, "cm"),
    legend.key.height  = unit(0.5, "cm"),
    legend.background  = element_rect(fill = ELEVATED_BG, color = NA),
    legend.title       = element_text(color = INK, size = 10),
    legend.text        = element_text(color = INK_SOFT, size = 8),
    legend.box.spacing = unit(2, "pt"),
    legend.title.position = "top",
    plot.margin        = margin(8, 8, 8, 8)
  )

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
