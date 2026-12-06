#' anyplot.ai
#' silhouette-basic: Silhouette Plot
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-09-09

library(ggplot2)
library(dplyr)
library(cluster)
library(scales)
library(ragg)

# --- Theme tokens -----------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# --- Columns -----------------------------------------------------------------
SAMPLE     <- "Sample"                 # role: samples
CLUSTER    <- "Cluster"                # role: cluster_labels
SILHOUETTE <- "Silhouette coefficient" # role: silhouette_values

# Data: replace this block with your own table, for example df <- read.csv("silhouettes.csv", check.names = FALSE)
# Cluster the iris measurements into 3 groups (species-shaped clusters) with
# k-means, then compute the per-sample silhouette coefficient.
set.seed(42)
features <- scale(iris[, 1:4])
km <- kmeans(features, centers = 3, nstart = 25)
sil <- silhouette(km$cluster, dist(features))
df <- tibble::tibble(
  !!SAMPLE     := seq_len(nrow(sil)),
  !!CLUSTER    := sil[, "cluster"],
  !!SILHOUETTE := sil[, "sil_width"]
)

# Plot: reads only df and the constants above
sil_df <- df %>%
  mutate(!!CLUSTER := factor(.data[[CLUSTER]])) %>%
  arrange(.data[[CLUSTER]], desc(.data[[SILHOUETTE]])) %>%
  mutate(sample_order = factor(row_number()))

avg_sil <- mean(sil_df[[SILHOUETTE]])

cluster_summary <- sil_df %>%
  mutate(row_id = row_number()) %>%
  group_by(.data[[CLUSTER]]) %>%
  summarise(avg_width = mean(.data[[SILHOUETTE]]), mid_order = mean(row_id), .groups = "drop")

sil_min      <- min(sil_df[[SILHOUETTE]])
sil_max      <- max(sil_df[[SILHOUETTE]])
sil_range    <- sil_max - sil_min
label_x      <- sil_min - 0.02
mean_label_x <- min(as.integer(sil_df$sample_order)) + 1

p <- ggplot(sil_df, aes(x = sample_order, y = .data[[SILHOUETTE]], fill = .data[[CLUSTER]])) +
  geom_col(width = 1, color = NA) +
  geom_hline(yintercept = avg_sil, linetype = "dashed",
             linewidth = 0.6, color = INK) +
  geom_text(
    data = cluster_summary,
    aes(x = mid_order, y = label_x,
        label = sprintf("%s %s\navg = %.2f", CLUSTER, .data[[CLUSTER]], avg_width),
        color = .data[[CLUSTER]]),
    inherit.aes = FALSE, hjust = 1, size = 3, lineheight = 0.9, fontface = "bold"
  ) +
  annotate(
    "text", x = mean_label_x, y = avg_sil, label = sprintf("mean = %.2f", avg_sil),
    hjust = -0.1, vjust = -0.6, size = 3.3, color = INK_SOFT
  ) +
  scale_fill_manual(values = rep_len(IMPRINT_PALETTE, nlevels(sil_df[[CLUSTER]]))) +
  scale_color_manual(values = rep_len(IMPRINT_PALETTE, nlevels(sil_df[[CLUSTER]]))) +
  scale_y_continuous(limits = c(label_x - 0.55 * sil_range, sil_max + 0.05 * sil_range)) +
  labs(
    title = "silhouette-basic · r · ggplot2 · anyplot.ai",
    x = "Samples (sorted within cluster)",
    y = SILHOUETTE
  ) +
  coord_flip() +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major.x = element_line(color = scales::alpha(INK, 0.15), linewidth = 0.3),
    panel.grid.major.y = element_blank(),
    panel.grid.minor  = element_blank(),
    axis.title.x      = element_text(color = INK, size = 10),
    axis.title.y      = element_text(color = INK, size = 10),
    axis.text.x       = element_text(color = INK_SOFT, size = 8),
    axis.text.y       = element_blank(),
    axis.ticks.y      = element_blank(),
    plot.title        = element_text(color = INK, size = 12),
    legend.position   = "none"
  )

# --- Save --------------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)
