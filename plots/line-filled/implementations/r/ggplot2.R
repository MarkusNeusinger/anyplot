#' anyplot.ai
#' line-filled: Filled Line Plot
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-09-05

library(ggplot2)
library(ragg)

# Theme tokens
THEME    <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG  <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK      <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
GRID     <- alpha(INK, 0.15)

# Imprint palette
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")
BRAND <- IMPRINT_PALETTE[1]

# Columns: set these to your table's column names
DAY        <- "Day of Month"  # role: x
PAGE_VIEWS <- "Page Views"    # role: y

# Data: replace this block with your own table, for example df <- read.csv("views.csv", check.names = FALSE)
# Daily page views for a product landing page over one month: a gradual ramp,
# day-to-day noise and a weekend dip.
set.seed(42)
day <- 1:30
weekend_dip <- ifelse(day %% 7 %in% c(6, 0), -800, 0)
views <- pmax(4200 + 60 * day + weekend_dip + rnorm(30, mean = 0, sd = 350), 0)
df <- tibble::tibble(
  !!DAY        := day,
  !!PAGE_VIEWS := views
)

# Plot: reads only df and the constants above
avg_views  <- mean(df[[PAGE_VIEWS]], na.rm = TRUE)
peak_idx   <- which.max(df[[PAGE_VIEWS]])
peak_day   <- df[[DAY]][peak_idx]
peak_views <- df[[PAGE_VIEWS]][peak_idx]
x_min      <- min(df[[DAY]], na.rm = TRUE)
x_max      <- max(df[[DAY]], na.rm = TRUE)
peak_hjust <- if (peak_day > x_min + 0.8 * (x_max - x_min)) 1 else if (peak_day < x_min + 0.1 * (x_max - x_min)) 0 else 0.5

title_text <- "line-filled · r · ggplot2 · anyplot.ai"

p <- ggplot(df, aes(x = .data[[DAY]], y = .data[[PAGE_VIEWS]])) +
  geom_area(fill = BRAND, alpha = 0.35) +
  geom_hline(yintercept = avg_views, linetype = "dashed", color = INK_SOFT, linewidth = 0.4) +
  geom_line(color = BRAND, linewidth = 1.4) +
  geom_point(color = BRAND, size = 2.3, alpha = 0.9) +
  annotate("point", x = peak_day, y = peak_views, size = 4, color = BRAND) +
  annotate(
    "text", x = peak_day, y = peak_views, hjust = peak_hjust, vjust = -0.8,
    label = sprintf("Peak: %s views (day %d)", scales::label_comma()(round(peak_views)), peak_day),
    color = INK, size = 3.6
  ) +
  annotate(
    "text", x = x_min - 0.5, y = avg_views, hjust = 0, vjust = -0.6,
    label = sprintf("Monthly avg: %s", scales::label_comma()(round(avg_views))),
    color = INK_SOFT, size = 3.2
  ) +
  scale_x_continuous(breaks = scales::breaks_width(5)) +
  scale_y_continuous(labels = scales::label_comma(), limits = c(0, NA), expand = expansion(mult = c(0, 0.2))) +
  coord_cartesian(clip = "off") +
  labs(title = title_text, x = DAY, y = PAGE_VIEWS) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.x = element_blank(),
    panel.grid.minor   = element_blank(),
    panel.grid.major.y = element_line(color = GRID, linewidth = 0.3),
    axis.title         = element_text(color = INK, size = 10),
    axis.text          = element_text(color = INK_SOFT, size = 8),
    axis.ticks         = element_blank(),
    plot.title         = element_text(color = INK, size = 12)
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
