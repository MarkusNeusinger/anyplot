#' anyplot.ai
#' line-cycle-seasonal: Cycle Plot (Seasonal Subseries)
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-06-15

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
RULE_COLOR  <- if (THEME == "light") "#1A1A1726" else "#F0EFE826"

# Imprint palette
IMPRINT_PALETTE <- c(
  "#009E73",  # 1 brand green
  "#C475FD",  # 2 lavender
  "#4467A3",  # 3 blue
  "#BD8233",  # 4 ochre
  "#AE3030",  # 5 matte red
  "#2ABCCD",  # 6 cyan
  "#954477",  # 7 rose
  "#99B314"   # 8 lime
)

# Constants
HALF_W      <- 0.36  # half-width of each season's group on the x axis
TREND_LABEL <- "Within-month trend"
MEAN_LABEL  <- "Seasonal mean"

# Columns: set these to your table's column names
MONTH <- "Month"                 # role: season
YEAR  <- "Year"                  # role: cycle
TEMP  <- "Avg. temperature (°C)" # role: value

# Data: replace this block with your own table, for example df <- read.csv("temperature.csv", check.names = FALSE)
# Synthetic monthly mean temperature of a temperate Northern Hemisphere city, 2000-2024
set.seed(42)
month_labels  <- c("Jan", "Feb", "Mar", "Apr", "May", "Jun",
                   "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
seasonal_base <- c(-1.8, 0.6, 5.4, 11.2, 16.5, 20.8, 23.1, 22.4, 17.3, 10.9, 4.5, -0.5)
years         <- 2000:2024
grid          <- expand.grid(year = years, month = seq_along(month_labels))
df <- tibble::tibble(
  !!MONTH := month_labels[grid$month],
  !!YEAR  := grid$year,
  !!TEMP  := seasonal_base[grid$month] + (grid$year - min(years)) * 0.05 +
    rnorm(nrow(grid), 0, 0.85)
)

# Plot: reads only df and the constants above
df <- df |>
  mutate(season = as.integer(factor(.data[[MONTH]], levels = unique(.data[[MONTH]])))) |>
  group_by(season) |>
  mutate(
    span  = max(.data[[YEAR]]) - min(.data[[YEAR]]),
    # position inside the group: the first cycle at the left edge, the last at the right
    x_pos = season + if_else(span > 0, (.data[[YEAR]] - min(.data[[YEAR]])) / span - 0.5, 0) * 2 * HALF_W
  ) |>
  ungroup() |>
  arrange(season, .data[[YEAR]])

season_labels <- levels(factor(df[[MONTH]], levels = unique(df[[MONTH]])))
n_seasons     <- length(season_labels)

group_means <- df |>
  group_by(season) |>
  summarise(mean_temp = mean(.data[[TEMP]], na.rm = TRUE), .groups = "drop")

# Pooled within-season trend per year: season effects removed, one slope for all
trend_fit  <- lm(y ~ s + x, data = data.frame(y = df[[TEMP]], s = factor(df$season), x = df[[YEAR]]))
trend_rate <- unname(coef(trend_fit)["x"])
year_min   <- as.integer(min(df[[YEAR]]))
year_max   <- as.integer(max(df[[YEAR]]))

# Annotate the warmest season: highest mean, so the slope has the most room above it
peak_season <- group_means$season[which.max(group_means$mean_temp)]
peak_top    <- max(df[[TEMP]][df$season == peak_season], na.rm = TRUE)
step        <- diff(range(df[[TEMP]], na.rm = TRUE)) * 0.035

# Scale title font size proportionally when title > 67 chars
plot_title <- paste0(
  "Monthly Temperature Trends · line-cycle-seasonal · ",
  "r · ggplot2 · anyplot.ai"
)
title_size <- max(8L, round(12L * 67L / nchar(plot_title)))

p <- ggplot() +
  # Subtle vertical dividers between season groups
  geom_vline(
    xintercept = seq_len(n_seasons - 1) + 0.5,
    color      = INK_MUTED,
    linewidth  = 0.25,
    alpha      = 0.45
  ) +
  # Within-season chronological trend lines (Imprint green, first series)
  geom_line(
    data      = df,
    aes(x = x_pos, y = .data[[TEMP]], group = season, color = TREND_LABEL),
    linewidth = 1.05
  ) +
  # Seasonal mean reference segments (Imprint lavender, second series)
  geom_segment(
    data = group_means,
    aes(
      x     = season - HALF_W,
      xend  = season + HALF_W,
      y     = mean_temp,
      yend  = mean_temp,
      color = MEAN_LABEL
    ),
    linewidth = 2
  ) +
  annotate(
    "label",
    x         = peak_season,
    y         = peak_top + 2 * step,
    label     = sprintf("%+.1f °C trend, %d–%d", trend_rate * (year_max - year_min), year_min, year_max),
    color     = INK_SOFT,
    fill      = PAGE_BG,
    linewidth = 0,
    size      = 3.2,
    hjust     = 0.5
  ) +
  annotate(
    "segment",
    x         = peak_season - HALF_W,
    xend      = peak_season + HALF_W,
    y         = peak_top + step,
    yend      = peak_top + step,
    color     = INK_MUTED,
    linewidth = 0.3
  ) +
  scale_x_continuous(
    breaks = seq_len(n_seasons),
    labels = season_labels,
    expand = expansion(add = 0.55)
  ) +
  scale_color_manual(
    values = setNames(c(IMPRINT_PALETTE[1], IMPRINT_PALETTE[2]), c(TREND_LABEL, MEAN_LABEL)),
    name   = NULL
  ) +
  labs(
    x        = NULL,
    y        = TEMP,
    title    = plot_title,
    subtitle = sprintf(
      "%d–%d  |  Each line traces one month’s values across %d years; horizontal bar = that month’s mean",
      year_min, year_max, year_max - year_min + 1L
    ),
    caption  = sprintf("Synthetic data — fitted warming trend ≈ %.2f °C / yr", trend_rate)
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG,  color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG,  color = NA),
    panel.border       = element_blank(),
    panel.grid.major.x = element_blank(),
    panel.grid.minor   = element_blank(),
    panel.grid.major.y = element_line(color = RULE_COLOR, linewidth = 0.4),
    axis.line.x        = element_line(color = INK_SOFT, linewidth = 0.35),
    axis.ticks         = element_blank(),
    axis.title.y       = element_text(color = INK,      size = 10),
    axis.text.x        = element_text(color = INK_SOFT, size = 9),
    axis.text.y        = element_text(color = INK_SOFT, size = 8),
    plot.title         = element_text(color = INK,      size = title_size, face = "bold"),
    plot.subtitle      = element_text(color = INK_SOFT, size = 8, margin = margin(b = 6)),
    plot.caption       = element_text(color = INK_MUTED, size = 7, hjust = 0),
    legend.background  = element_rect(fill = ELEVATED_BG, color = NA),
    legend.text        = element_text(color = INK_SOFT, size = 8),
    legend.position    = "top",
    legend.justification = "right",
    legend.key.width   = unit(20, "pt"),
    plot.margin        = margin(16, 20, 12, 16, "pt")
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
