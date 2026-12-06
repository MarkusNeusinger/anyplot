#' anyplot.ai
#' confusion-matrix: Confusion Matrix Heatmap
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-09-04

library(ggplot2)
library(dplyr)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
ANNOT_DARK  <- "#1A1A17"
ANNOT_LIGHT <- "#F0EFE8"

# Imprint sequential ramp for filled cells (fields stops, per theme)
SEQ_FIELDS <- if (THEME == "light") {
  list(colours = c("#66E2B2", "#009E73", "#024582", "#351E45"), values = c(0, 0.369, 0.803, 1))
} else {
  list(colours = c("#404C02", "#009E73", "#CDD9FF"), values = c(0, 0.487, 1))
}

# Columns: set these to your table's column names
TRUE_LABELS      <- "True Label"       # role: true_labels
PREDICTED_LABELS <- "Predicted Label"  # role: predicted_labels

# Data: bird-species image classifier on a held-out test set; replace with your own table, for example df <- read.csv("predictions.csv", check.names = FALSE)
set.seed(42)
class_names <- c("Sparrow", "Finch", "Robin", "Cardinal", "Jay")
class_sizes <- c(150, 130, 90, 70, 60)  # class imbalance in the test set
confusion_probs <- matrix(c(
  0.88, 0.06, 0.02, 0.02, 0.02,
  0.08, 0.82, 0.04, 0.03, 0.03,
  0.03, 0.05, 0.85, 0.04, 0.03,
  0.02, 0.03, 0.05, 0.87, 0.03,
  0.03, 0.04, 0.03, 0.05, 0.85
), nrow = length(class_names), byrow = TRUE)
predicted <- unlist(lapply(seq_along(class_names), function(i) {
  sample(class_names, size = class_sizes[i], replace = TRUE, prob = confusion_probs[i, ])
}))
df <- tibble::tibble(
  !!TRUE_LABELS      := rep(class_names, times = class_sizes),
  !!PREDICTED_LABELS := predicted
)

# Plot: reads only df and the constants above
classes <- unique(c(df[[TRUE_LABELS]], df[[PREDICTED_LABELS]]))

cm <- df %>%
  transmute(
    true_label      = factor(.data[[TRUE_LABELS]], levels = classes),
    predicted_label = factor(.data[[PREDICTED_LABELS]], levels = classes)
  ) %>%
  count(true_label, predicted_label, .drop = FALSE, name = "count") %>%
  mutate(is_diagonal = true_label == predicted_label)

# Text colour per cell from the luminance of its fill on the Imprint ramp
cell_fill <- scales::gradient_n_pal(SEQ_FIELDS$colours, SEQ_FIELDS$values)(
  scales::rescale(cm$count, from = c(0, max(cm$count)))
)
lum_of <- function(hex) {
  srgb <- col2rgb(hex) / 255
  colSums(ifelse(srgb <= 0.03928, srgb / 12.92, ((srgb + 0.055) / 1.055)^2.4) * c(0.2126, 0.7152, 0.0722))
}
cell_lum <- lum_of(cell_fill)
contrast_with <- function(lum, hex) (pmax(lum, lum_of(hex)) + 0.05) / (pmin(lum, lum_of(hex)) + 0.05)
cm$label_color <- ifelse(
  contrast_with(cell_lum, ANNOT_LIGHT) > contrast_with(cell_lum, ANNOT_DARK), ANNOT_LIGHT, ANNOT_DARK
)

# Normalization margins: recall (row), precision (column), overall accuracy
diag_cells  <- filter(cm, is_diagonal)
row_totals  <- cm %>% group_by(true_label) %>% summarise(total = sum(count), .groups = "drop")
col_totals  <- cm %>% group_by(predicted_label) %>% summarise(total = sum(count), .groups = "drop")
overall_acc <- sum(diag_cells$count) / sum(cm$count)

recall_df <- diag_cells %>%
  left_join(row_totals, by = "true_label") %>%
  transmute(x = "Recall", y = as.character(true_label), label = sprintf("%.0f%%", 100 * count / total))

precision_df <- diag_cells %>%
  left_join(col_totals, by = "predicted_label") %>%
  transmute(x = as.character(predicted_label), y = "Precision", label = sprintf("%.0f%%", 100 * count / total))

corner_df <- data.frame(x = "Recall", y = "Precision", label = sprintf("%.0f%%", 100 * overall_acc))

margin_df <- bind_rows(recall_df, precision_df, corner_df)

x_levels <- c(classes, "Recall")
y_levels <- c("Precision", rev(classes))

p <- ggplot(cm, aes(x = predicted_label, y = true_label, fill = count)) +
  geom_tile(color = PAGE_BG, linewidth = 1.5) +
  geom_tile(
    data = filter(cm, is_diagonal),
    fill = NA, color = INK, linewidth = 1.2
  ) +
  geom_text(aes(label = count, color = label_color), size = 4.2, fontface = "bold") +
  geom_tile(
    data = margin_df, aes(x = x, y = y),
    inherit.aes = FALSE, fill = ELEVATED_BG, color = PAGE_BG, linewidth = 1.5
  ) +
  geom_text(
    data = margin_df, aes(x = x, y = y, label = label),
    inherit.aes = FALSE, color = INK, size = 4.0, fontface = "italic"
  ) +
  scale_color_identity() +
  scale_fill_gradientn(colours = SEQ_FIELDS$colours, values = SEQ_FIELDS$values, name = "Count") +
  scale_x_discrete(limits = x_levels, expand = c(0, 0)) +
  scale_y_discrete(limits = y_levels, expand = c(0, 0)) +
  coord_fixed() +
  labs(
    x     = PREDICTED_LABELS,
    y     = TRUE_LABELS,
    title = "confusion-matrix · r · ggplot2 · anyplot.ai"
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid         = element_blank(),
    axis.title         = element_text(color = INK, size = 10),
    axis.text          = element_text(color = INK_SOFT, size = 8),
    axis.ticks         = element_blank(),
    plot.title         = element_text(color = INK, size = 12),
    legend.background  = element_rect(fill = PAGE_BG, color = NA),
    legend.text        = element_text(color = INK_SOFT, size = 8),
    legend.title       = element_text(color = INK, size = 10),
    legend.key.height  = unit(0.9, "cm"),
    legend.key.width   = unit(0.4, "cm")
  )

# Save
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)
