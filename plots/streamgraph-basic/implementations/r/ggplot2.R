#' anyplot.ai
#' streamgraph-basic: Basic Stream Graph
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-08-05

library(ggplot2)
library(dplyr)
library(tidyr)
library(tibble)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
# Imprint palette
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
MONTH  <- "Month"                       # role: time
GENRE  <- "Genre"                       # role: category
HOURS  <- "Streaming hours (thousands)" # role: value

# Data: monthly streaming hours (thousands) by music genre over 2 years
set.seed(42)
months <- seq(as.Date("2022-01-01"), by = "month", length.out = 24)
genre_params <- tibble::tribble(
  ~genre,        ~level, ~trend, ~amp, ~phase,
  "Pop",          420,     2.5,   80,  0.3,
  "Hip-Hop",      310,     4.0,   65,  1.8,
  "Electronic",   220,     5.5,   50,  3.4,
  "Rock",         180,    -1.5,   35,  0.9,
  "Jazz",          90,     0.8,   20,  5.1
)
df <- genre_params %>%
  tidyr::crossing(month_idx = 0:23) %>%
  mutate(
    month = months[month_idx + 1],
    value = pmax(
      level + trend * month_idx + amp * sin(2 * pi * month_idx / 12 + phase) +
        rnorm(n(), 0, level * 0.04),
      5
    )
  ) %>%
  transmute(!!MONTH := month, !!GENRE := genre, !!HOURS := value)

# Plot: reads only df and the constants above
# Stack order: largest total genre first, so it gets the brand color
genre_order <- df %>%
  group_by(.data[[GENRE]]) %>%
  summarise(total = sum(.data[[HOURS]]), .groups = "drop") %>%
  arrange(desc(total)) %>%
  pull(1)

# Smooth interpolation (natural cubic spline) for flowing curves
time_numeric <- as.numeric(unique(df[[MONTH]]))
fine_time    <- seq(min(time_numeric), max(time_numeric), length.out = 200)

interp_data <- lapply(genre_order, function(g) {
  sub <- df %>% filter(.data[[GENRE]] == g) %>% arrange(.data[[MONTH]])
  fit <- spline(x = as.numeric(sub[[MONTH]]), y = sub[[HOURS]], xout = fine_time, method = "natural")
  tibble(!!GENRE := g, time_num = fit$x, value = pmax(fit$y, 0))
}) %>%
  bind_rows() %>%
  mutate(!!GENRE := factor(.data[[GENRE]], levels = genre_order))

# Symmetric (silhouette) baseline: centered around the x-axis
stream_data <- interp_data %>%
  group_by(time_num) %>%
  arrange(.data[[GENRE]], .by_group = TRUE) %>%
  mutate(
    ymax = cumsum(value) - sum(value) / 2,
    ymin = ymax - value
  ) %>%
  ungroup() %>%
  mutate(time = as.Date(time_num, origin = "1970-01-01"))

p <- ggplot(stream_data, aes(x = time, ymin = ymin, ymax = ymax, fill = .data[[GENRE]])) +
  geom_ribbon(color = PAGE_BG, linewidth = 0.15, alpha = 0.92) +
  scale_fill_manual(values = setNames(IMPRINT_PALETTE[seq_along(genre_order)], genre_order), name = GENRE) +
  scale_x_date(date_labels = "%b %Y", date_breaks = "4 months",
               expand = expansion(mult = c(0.01, 0.05))) +
  labs(
    title    = "streamgraph-basic · r · ggplot2 · anyplot.ai",
    x        = MONTH,
    y        = HOURS
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid        = element_blank(),
    axis.title.x      = element_text(color = INK, size = 10),
    axis.title.y      = element_text(color = INK, size = 8),
    axis.text.x       = element_text(color = INK_SOFT, size = 8),
    axis.text.y       = element_blank(),
    axis.ticks        = element_blank(),
    axis.line.x       = element_line(color = INK_SOFT, linewidth = 0.3),
    plot.title        = element_text(color = INK, size = 12),
    legend.position   = "bottom",
    legend.background = element_rect(fill = ELEVATED_BG, color = NA),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.title      = element_text(color = INK, size = 10)
  )

# --- Save --------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)
