#' anyplot.ai
#' histogram-stepwise: Step Histogram
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-09-05

library(ggplot2)
library(dplyr)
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

# Columns: set these to your table's column names
REACTION  <- c("Reaction Time (ms)")  # role: values
CONDITION <- "Condition"           # role: group

# Data: replace this block with your own table, for example df <- read.csv("trials.csv", check.names = FALSE)
set.seed(42)
n_trials <- 1200
df <- tibble::tibble(
  !!REACTION  := c(rnorm(n_trials, mean = 320, sd = 45), rnorm(n_trials, mean = 370, sd = 55)),
  !!CONDITION := rep(c("Bright light", "Dim light"), each = n_trials)
)

# Plot: reads only df and the constants above
df <- df |> mutate(!!CONDITION := factor(.data[[CONDITION]], levels = unique(.data[[CONDITION]])))

# Shared bin edges for all groups, then counts per bin and group
bin_width <- 12
breaks <- seq(
  floor(min(df[[REACTION]], na.rm = TRUE) / bin_width) * bin_width,
  ceiling(max(df[[REACTION]], na.rm = TRUE) / bin_width) * bin_width,
  by = bin_width
)
steps_df <- df |>
  group_by(.data[[CONDITION]]) |>
  reframe(
    bin_start = breaks,
    count     = c(hist(.data[[REACTION]], breaks = breaks, plot = FALSE)$counts, NA)
  ) |>
  group_by(.data[[CONDITION]]) |>
  # the last edge closes the final step at the right-hand bin edge
  mutate(count = if_else(is.na(count), lag(count), count)) |>
  ungroup()

means <- df |>
  group_by(.data[[CONDITION]]) |>
  summarise(mean_value = mean(.data[[REACTION]], na.rm = TRUE))
gap_label <- sprintf("+%.0f ms slower under dim light", diff(means$mean_value))
peak      <- max(steps_df$count, na.rm = TRUE)

p <- ggplot(steps_df, aes(x = bin_start, y = count, color = .data[[CONDITION]])) +
  geom_segment(
    data = means,
    aes(x = mean_value, xend = mean_value, y = 0, yend = peak * 1.04, color = .data[[CONDITION]]),
    linetype = "dashed", linewidth = 0.5, alpha = 0.6, show.legend = FALSE
  ) +
  geom_step(linewidth = 1.1, direction = "hv") +
  annotate(
    "text",
    x     = mean(means$mean_value),
    y     = peak * 1.14,
    label = gap_label,
    color = INK_SOFT,
    size  = 3.5,
    hjust = 0.5
  ) +
  scale_color_manual(values = IMPRINT_PALETTE) +
  scale_y_continuous(expand = expansion(mult = c(0, 0.05))) +
  labs(
    title = "histogram-stepwise · r · ggplot2 · anyplot.ai",
    x     = REACTION,
    y     = "Number of Trials",
    color = CONDITION
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.x = element_blank(),
    panel.grid.minor   = element_blank(),
    panel.grid.major.y = element_line(color = GRID, linewidth = 0.3),
    axis.title         = element_text(color = INK, size = 10),
    axis.text          = element_text(color = INK_SOFT, size = 8),
    axis.line          = element_line(color = INK_SOFT),
    plot.title         = element_text(color = INK, size = 12),
    legend.position    = "top",
    legend.title       = element_text(color = INK, size = 10),
    legend.text        = element_text(color = INK_SOFT, size = 8),
    legend.background  = element_blank(),
    legend.key         = element_blank()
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
