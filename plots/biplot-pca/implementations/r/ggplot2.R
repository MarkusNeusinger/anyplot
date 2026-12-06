#' anyplot.ai
#' biplot-pca: PCA Biplot with Scores and Loading Vectors
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-11-22

library(ggplot2)
library(scales)
library(ragg)

# --- Theme tokens ----
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
INK_MUTED   <- if (THEME == "light") "#6B6A63" else "#A8A79F"
# Imprint palette
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Columns: set these to your table's column names
FEATURES <- c("Sepal.Length", "Sepal.Width", "Petal.Length", "Petal.Width")  # role: feature_
SPECIES  <- "Species"  # role: labels

# Data: replace this block with your own table, for example df <- read.csv("measurements.csv", check.names = FALSE)
set.seed(42)
df <- tibble::tibble(
  !!FEATURES[1] := iris$Sepal.Length,
  !!FEATURES[2] := iris$Sepal.Width,
  !!FEATURES[3] := iris$Petal.Length,
  !!FEATURES[4] := iris$Petal.Width,
  !!SPECIES     := factor(iris$Species, levels = unique(iris$Species))
)

# Plot: reads only df and the constants above; PCA on the standardized features first
df_pca <- df[stats::complete.cases(df[, FEATURES]), ]
pca_result <- prcomp(as.data.frame(df_pca[, FEATURES]), scale. = TRUE)

pca_scores <- as.data.frame(pca_result$x[, 1:2])
pca_scores[[SPECIES]] <- factor(df_pca[[SPECIES]], levels = unique(df_pca[[SPECIES]]))

var_explained <- summary(pca_result)$importance[2, 1:2] * 100

# One common factor scales every loading so the arrows sit alongside the scores
LOADING_SCALE <- 3.2
loadings_scaled <- as.data.frame(pca_result$rotation[, 1:2] * LOADING_SCALE)
loadings_scaled$variable <- rownames(pca_result$rotation)

# Reference circle: loading magnitude 1, drawn in the same scaled units
theta <- seq(0, 2 * pi, length.out = 200)
unit_circle <- data.frame(x = LOADING_SCALE * cos(theta), y = LOADING_SCALE * sin(theta))

# --- Custom theme ----
anyplot_theme <- theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid.major  = element_line(color = alpha(INK, 0.12), linewidth = 0.25),
    panel.grid.minor  = element_blank(),
    axis.title        = element_text(color = INK, size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    plot.title        = element_text(color = INK, size = 12, hjust = 0.5),
    legend.background = element_rect(fill = ELEVATED_BG, color = INK_SOFT, linewidth = 0.3),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.title      = element_text(color = INK, size = 10),
    legend.position   = "bottom",
    panel.border      = element_rect(color = INK_SOFT, fill = NA, linewidth = 0.8)
  )

# --- Plot ----
p <- ggplot() +
  # Reference circle (loading magnitude 1)
  geom_path(
    data = unit_circle,
    aes(x = x, y = y),
    color = INK_MUTED,
    linewidth = 0.35,
    alpha = 0.5,
    linetype = "dashed"
  ) +
  # Observation scores as points
  geom_point(
    data = pca_scores,
    aes(x = PC1, y = PC2, color = .data[[SPECIES]]),
    size = 2.2,
    alpha = 0.65
  ) +
  # Loading vectors as arrows from origin
  geom_segment(
    data = loadings_scaled,
    aes(x = 0, y = 0, xend = PC1, yend = PC2),
    arrow = arrow(length = unit(0.09, "inches"), type = "closed"),
    color = INK_SOFT,
    linewidth = 0.7
  ) +
  # Variable labels just beyond each arrow tip, on a page-colored backing
  geom_label(
    data = loadings_scaled,
    aes(
      x = PC1 + ifelse(PC1 > 0, 0.12, -0.12),
      y = PC2 + ifelse(variable == FEATURES[3], 0.22, ifelse(variable == FEATURES[4], -0.22, 0)),
      label = variable,
      hjust = ifelse(PC1 > 0, 0, 1)
    ),
    fill = alpha(PAGE_BG, 0.85),
    color = INK,
    linewidth = 0,
    size = 3.4,
    fontface = "italic"
  ) +
  scale_color_manual(values = rep_len(IMPRINT_PALETTE, nlevels(pca_scores[[SPECIES]]))) +
  labs(
    title = "biplot-pca · r · ggplot2 · anyplot.ai",
    x = sprintf("PC1 (%.1f%%)", var_explained[1]),
    y = sprintf("PC2 (%.1f%%)", var_explained[2]),
    color = SPECIES
  ) +
  coord_fixed() +
  anyplot_theme

# --- Save ----
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot = p,
  device = ragg::agg_png,
  width = 6,
  height = 6,
  units = "in",
  dpi = 400
)
