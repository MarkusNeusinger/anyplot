#' anyplot.ai
#' elbow-curve: Elbow Curve for K-Means Clustering
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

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

# Columns: set these to your table's column names
K       <- "Number of Clusters (k)"                 # role: k_values
INERTIA <- "Inertia (Within-Cluster Sum of Squares)" # role: inertia

# Data: replace this block with your own table, for example df <- read.csv("inertia.csv", check.names = FALSE)
# Customer segmentation: K-means fit on annual spending / visit-frequency
# features across k = 1..10, tracking within-cluster sum of squares (inertia).
set.seed(42)
k_values <- 1:10
df <- tibble::tibble(
  !!K       := k_values,
  !!INERTIA := 5200 * exp(-0.55 * (k_values - 1)) + 180 + rnorm(10, mean = 0, sd = 15)
)

# Plot: reads only df and the constants above
# Kneedle-style elbow detection: point of maximum perpendicular distance
# below the chord connecting the first and last (normalized) points.
norm_k <- (df[[K]] - min(df[[K]], na.rm = TRUE)) / (max(df[[K]], na.rm = TRUE) - min(df[[K]], na.rm = TRUE))
norm_inertia <- (df[[INERTIA]] - min(df[[INERTIA]], na.rm = TRUE)) / (max(df[[INERTIA]], na.rm = TRUE) - min(df[[INERTIA]], na.rm = TRUE))
elbow_idx <- which.max((1 - norm_k) - norm_inertia)
elbow_k <- df[[K]][elbow_idx]
elbow_inertia <- df[[INERTIA]][elbow_idx]

# Post-elbow plateau, shaded to sharpen the "diminishing returns" story.
df_plateau <- df[elbow_idx:nrow(df), ]

p <- ggplot(df, aes(x = .data[[K]], y = .data[[INERTIA]])) +
  geom_ribbon(
    data = df_plateau, aes(ymin = 0, ymax = .data[[INERTIA]]),
    fill = IMPRINT_PALETTE[1], alpha = 0.12, color = NA
  ) +
  geom_vline(
    xintercept = elbow_k, linetype = "dashed",
    color = INK_SOFT, linewidth = 0.5, alpha = 0.6
  ) +
  geom_line(color = IMPRINT_PALETTE[1], linewidth = 1.1) +
  geom_point(color = IMPRINT_PALETTE[1], size = 3.8) +
  geom_point(
    data = df[elbow_idx, ], shape = 21, size = 5.5,
    fill = IMPRINT_PALETTE[1], color = INK, stroke = 0.8
  ) +
  annotate(
    "text", x = elbow_k + 0.3, y = elbow_inertia + 0.07 * max(df[[INERTIA]], na.rm = TRUE),
    label = sprintf("Elbow: k = %d", elbow_k),
    color = INK, size = 3.4, hjust = 0
  ) +
  annotate(
    "text", x = mean(df_plateau[[K]]), y = max(df_plateau[[INERTIA]], na.rm = TRUE) * 1.6,
    label = "Diminishing returns beyond the elbow",
    color = INK_SOFT, size = 3.2, hjust = 0.5
  ) +
  scale_x_continuous(breaks = df[[K]]) +
  scale_y_continuous(limits = c(0, NA), breaks = scales::breaks_width(1000)) +
  labs(
    title = "elbow-curve · r · ggplot2 · anyplot.ai",
    x = K,
    y = INERTIA
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.y = element_line(color = GRID, linewidth = 0.3),
    panel.grid.major.x = element_blank(),
    panel.grid.minor  = element_blank(),
    axis.title        = element_text(color = INK, size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    axis.ticks        = element_blank(),
    plot.title        = element_text(color = INK, size = 12)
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
