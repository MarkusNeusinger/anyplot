#' anyplot.ai
#' biplot-pca: PCA Biplot with Scores and Loading Vectors
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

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

# Correlation biplot: a loading times its component's standard deviation is the variable's
# correlation with that component; one common factor enlarges arrows and circle alike
LOADING_SCALE <- 3.2
correlations <- pca_result$rotation[, 1:2, drop = FALSE] %*% diag(pca_result$sdev[1:2], 2)
loadings_scaled <- data.frame(
  variable = rownames(pca_result$rotation),
  PC1 = correlations[, 1] * LOADING_SCALE,
  PC2 = correlations[, 2] * LOADING_SCALE
)

# Reference circle: correlation 1, drawn in the same scaled units
theta <- seq(0, 2 * pi, length.out = 200)
unit_circle <- data.frame(x = LOADING_SCALE * cos(theta), y = LOADING_SCALE * sin(theta))

# Names stand beyond their own arrow tip, anchored on the side facing away from the origin
LABEL_MM <- 3.4
label_gap <- 0.2 * LOADING_SCALE / 3.2
label_radius <- pmax(sqrt(loadings_scaled$PC1^2 + loadings_scaled$PC2^2), LOADING_SCALE) + label_gap
tip_angle <- atan2(loadings_scaled$PC2, loadings_scaled$PC1)
loadings_scaled$lx <- label_radius * cos(tip_angle)
loadings_scaled$ly <- label_radius * sin(tip_angle)
loadings_scaled$hj <- (1 - cos(tip_angle)) / 2
loadings_scaled$vj <- (1 - sin(tip_angle)) / 2

# Names on one side are pushed apart vertically until their lines no longer touch
panel_in <- 5.0
label_in <- LABEL_MM * 2.845 / 72
span_x <- 9
for (pass in 1:3) {
  units_per_in <- span_x / panel_in
  text_h <- label_in * 1.25 * units_per_in
  for (side in c(TRUE, FALSE)) {
    idx <- which((loadings_scaled$lx > 0) == side)
    idx <- idx[order(loadings_scaled$ly[idx])]
    if (length(idx) > 1) {
      for (i in 2:length(idx)) {
        gap <- loadings_scaled$ly[idx[i]] - loadings_scaled$ly[idx[i - 1]]
        if (gap < text_h) {
          loadings_scaled$ly[idx[i]] <- loadings_scaled$ly[idx[i - 1]] + text_h
        }
      }
      loadings_scaled$ly[idx] <- loadings_scaled$ly[idx] -
        (mean(loadings_scaled$ly[idx]) - mean(label_radius[idx] * sin(tip_angle[idx])))
    }
  }
  name_w <- nchar(loadings_scaled$variable) * 0.56 * LABEL_MM * 2.845 / 72 * units_per_in
  x_hi <- max(LOADING_SCALE, pca_scores$PC1, loadings_scaled$lx + (1 - loadings_scaled$hj) * name_w) + 0.1
  x_lo <- min(-LOADING_SCALE, pca_scores$PC1, loadings_scaled$lx - loadings_scaled$hj * name_w) - 0.1
  span_x <- x_hi - x_lo
}
y_hi <- max(LOADING_SCALE, pca_scores$PC2, loadings_scaled$ly + text_h) + 0.1
y_lo <- min(-LOADING_SCALE, pca_scores$PC2, loadings_scaled$ly - text_h) - 0.1

# Tick step: 2 units, wider on longer axes
tick_step <- function(lo, hi) 2 * max(1, ceiling((hi - lo) / 18))
x_breaks <- seq(ceiling(x_lo / tick_step(x_lo, x_hi)) * tick_step(x_lo, x_hi), x_hi, by = tick_step(x_lo, x_hi))
y_breaks <- seq(ceiling(y_lo / tick_step(y_lo, y_hi)) * tick_step(y_lo, y_hi), y_hi, by = tick_step(y_lo, y_hi))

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
    plot.caption      = element_text(color = INK_SOFT, size = 8, hjust = 0.5),
    plot.caption.position = "plot",
    panel.border      = element_blank(),
    axis.line         = element_line(color = INK_SOFT, linewidth = 0.5)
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
  # Variable labels just beyond each arrow tip; plain text, so no backing hides a score point
  geom_text(
    data = loadings_scaled,
    aes(x = lx, y = ly, label = variable, hjust = hj, vjust = vj),
    color = INK,
    size = LABEL_MM,
    fontface = "italic"
  ) +
  scale_color_manual(values = rep_len(IMPRINT_PALETTE, nlevels(pca_scores[[SPECIES]]))) +
  labs(
    title = "biplot-pca · r · ggplot2 · anyplot.ai",
    x = sprintf("PC1 (%.1f%%)", var_explained[1]),
    y = sprintf("PC2 (%.1f%%)", var_explained[2]),
    color = SPECIES,
    caption = "Arrows: correlations of each variable with PC1 and PC2; the dashed circle marks 1."
  ) +
  scale_x_continuous(breaks = x_breaks) +
  scale_y_continuous(breaks = y_breaks) +
  coord_fixed(xlim = c(x_lo, x_hi), ylim = c(y_lo, y_hi), expand = FALSE) +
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
