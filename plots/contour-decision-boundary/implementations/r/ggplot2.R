#' anyplot.ai
#' contour-decision-boundary: Decision Boundary Classifier Visualization
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(class)
library(ragg)

# --- Theme tokens ------------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint palette: all eight positions, one per class in order
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
K_NEIGHBORS <- 9   # neighbors the k-NN classifier votes over
GRID_RES    <- 150 # mesh resolution per axis

# Columns: set these to your table's column names
PETAL_LENGTH <- "Petal Length (cm)"  # role: X1
PETAL_WIDTH  <- "Petal Width (cm)"   # role: X2
SPECIES      <- "Species"            # role: y

# Data: replace this block with your own table, for example df <- read.csv("points.csv", check.names = FALSE)
set.seed(42)
df <- tibble::tibble(
  !!PETAL_LENGTH := iris$Petal.Length,
  !!PETAL_WIDTH  := iris$Petal.Width,
  !!SPECIES      := as.character(iris$Species)
)

# Plot: reads only df and the constants above
df <- df[stats::complete.cases(df), ]  # k-NN cannot classify rows with a missing value
df[[SPECIES]] <- factor(df[[SPECIES]], levels = unique(df[[SPECIES]]))
features <- c(PETAL_LENGTH, PETAL_WIDTH)

# Dense mesh grid spanning the feature space, for the decision surface
x_range <- range(df[[PETAL_LENGTH]], na.rm = TRUE)
y_range <- range(df[[PETAL_WIDTH]], na.rm = TRUE)
x_pad   <- diff(x_range) * 0.08
y_pad   <- diff(y_range) * 0.08

grid_df <- expand.grid(
  seq(x_range[1] - x_pad, x_range[2] + x_pad, length.out = GRID_RES),
  seq(y_range[1] - y_pad, y_range[2] + y_pad, length.out = GRID_RES)
)
names(grid_df) <- features

grid_df$predicted <- class::knn(
  train = as.data.frame(df[, features]),
  test  = grid_df[, features],
  cl    = df[[SPECIES]],
  k     = K_NEIGHBORS
)

# Leave-one-out predictions on the training points flag misclassifications
loo_pred <- class::knn.cv(
  train = as.data.frame(df[, features]),
  cl    = df[[SPECIES]],
  k     = K_NEIGHBORS
)
df$status <- ifelse(loo_pred == df[[SPECIES]], "Correctly classified", "Misclassified")

class_colors <- rep_len(IMPRINT_PALETTE, nlevels(df[[SPECIES]]))

title_text <-"Iris Species by Petal Size · contour-decision-boundary · r · ggplot2 · anyplot.ai"

p <- ggplot() +
  geom_raster(
    data = grid_df,
    aes(x = .data[[PETAL_LENGTH]], y = .data[[PETAL_WIDTH]], fill = predicted),
    alpha = 0.32
  ) +
  geom_point(
    data = df,
    aes(x = .data[[PETAL_LENGTH]], y = .data[[PETAL_WIDTH]],
        color = .data[[SPECIES]], shape = status),
    size = 2.5, stroke = 1.5
  ) +
  scale_fill_manual(values = class_colors, guide = "none") +
  scale_color_manual(values = class_colors, name = SPECIES) +
  scale_shape_manual(
    values = c("Correctly classified" = 16, "Misclassified" = 4),
    name = "Prediction"
  ) +
  guides(color = guide_legend(order = 2), shape = guide_legend(order = 1, override.aes = list(color = INK))) +
  labs(
    title = title_text,
    x = PETAL_LENGTH,
    y = PETAL_WIDTH
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid        = element_blank(),
    axis.title        = element_text(color = INK, size = 10),
    axis.text         = element_text(color = INK_SOFT, size = 8),
    axis.line         = element_line(color = INK_SOFT),
    plot.title        = element_text(color = INK, size = 12, face = "bold"),
    legend.background = element_rect(fill = ELEVATED_BG, color = INK_SOFT, linewidth = 0.3),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.title      = element_text(color = INK, size = 10),
    legend.key        = element_rect(fill = PAGE_BG, color = NA)
  )

# --- Save ----------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 8,
  height   = 4.5,
  units    = "in",
  dpi      = 400
)
