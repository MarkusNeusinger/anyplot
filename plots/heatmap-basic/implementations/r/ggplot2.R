#' anyplot.ai
#' heatmap-basic: Basic Heatmap
#' Library: ggplot2 3.5.1 | R 4.4.1
#' Quality: pending | Created: 2026-05-28

library(ggplot2)
library(tidyr)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
# Imprint diverging ramp: the page color is the midpoint for filled cells
DIV_MID     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"

# Columns: set these to your table's column names
COLUMN_VAR <- "Column variable"  # role: x
ROW_VAR    <- "Row variable"     # role: y
CORR       <- "Correlation (r)"  # role: value

# Data: replace this block with your own table, for example df <- read.csv("matrix.csv", check.names = FALSE)
# Pairwise correlations across mtcars vehicle performance metrics
selected_vars <- c("mpg", "cyl", "disp", "hp", "drat", "wt", "qsec", "gear")
var_labels    <- c("MPG", "Cylinders", "Displacement", "Horsepower",
                   "Rear Axle", "Weight", "1/4 Mile", "Gears")

cor_mat <- cor(mtcars[, selected_vars])
dimnames(cor_mat) <- list(var_labels, var_labels)

# Order variables by hierarchical clustering so similar variables sit together
hc_labels <- var_labels[hclust(as.dist(1 - cor_mat))$order]

df <- pivot_longer(
  data.frame(row_var = rownames(cor_mat), cor_mat, check.names = FALSE),
  cols = -row_var, names_to = COLUMN_VAR, values_to = CORR
)
names(df)[names(df) == "row_var"] <- ROW_VAR

# Lower triangle including the diagonal removes the mirrored duplicates
keep <- match(df[[ROW_VAR]], hc_labels) >= match(df[[COLUMN_VAR]], hc_labels)
df   <- df[keep, ]
df[[COLUMN_VAR]] <- factor(df[[COLUMN_VAR]], levels = hc_labels)
df[[ROW_VAR]]    <- factor(df[[ROW_VAR]], levels = rev(hc_labels))

# Plot: reads only df and the constants above
# In-cell numbers switch to the page color on the saturated light-theme tiles
label_ink <- if (THEME == "light") {
  ifelse(abs(df[[CORR]]) > 0.75, PAGE_BG, INK)
} else {
  INK
}

p <- ggplot(df, aes(x = .data[[COLUMN_VAR]], y = .data[[ROW_VAR]], fill = .data[[CORR]])) +
  geom_tile(color = PAGE_BG, linewidth = 0.8) +
  geom_text(aes(label = sprintf("%.2f", .data[[CORR]])), color = label_ink, size = 3.4) +
  scale_fill_gradient2(
    low      = "#AE3030",
    mid      = DIV_MID,
    high     = "#4467A3",
    midpoint = 0,
    limits   = c(-1, 1)
  ) +
  coord_fixed() +
  labs(
    title    = "heatmap-basic · r · ggplot2 · anyplot.ai",
    subtitle = "MPG clusters negatively with Weight, Displacement, and Cylinders",
    x = NULL, y = NULL, fill = "r"
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.border      = element_rect(color = INK_SOFT, fill = NA, linewidth = 0.3),
    panel.grid        = element_blank(),
    axis.text.x       = element_text(color = INK_SOFT, size = 9,
                                     angle = 35, hjust = 1, vjust = 1),
    axis.text.y       = element_text(color = INK_SOFT, size = 9),
    plot.title        = element_text(color = INK, size = 12, face = "bold",
                                     margin = margin(b = 4)),
    plot.subtitle     = element_text(color = INK_SOFT, size = 9,
                                     margin = margin(b = 10)),
    legend.background = element_rect(fill = ELEVATED_BG, color = NA),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.title      = element_text(color = INK, size = 10),
    plot.margin       = margin(20, 20, 20, 20)
  )

# Save — square canvas (2400×2400 px = 6in × 6in @ 400 dpi)
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)
