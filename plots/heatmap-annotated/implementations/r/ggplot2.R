#' anyplot.ai
#' heatmap-annotated: Annotated Heatmap
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(ragg)

# --- Theme tokens -------------------------------------------------------
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
LIGHT_TEXT  <- "#FFFDF6"  # near-white overlay text for saturated red/blue cells
# Light theme's near-white midpoint keeps mid-magnitude cells pale, so white text
# needs a much higher |value| threshold there than on the dark theme's near-black midpoint.
TEXT_THRESHOLD <- if (THEME == "light") 0.68 else 0.3

# Columns: set these to your table's column names
COLUMN_METRIC <- "Column metric"  # role: x
ROW_METRIC    <- "Row metric"     # role: y
CORRELATION   <- "Correlation"    # role: value

# Data: replace this block with your own table, for example df <- read.csv("correlations.csv", check.names = FALSE)
set.seed(42)
metrics <- mtcars[, c("mpg", "cyl", "disp", "hp", "drat", "wt", "qsec")]
names(metrics) <- c("MPG", "Cylinders", "Displacement", "Horsepower",
                    "Rear Axle", "Weight", "Quarter Mile")
corr_matrix <- cor(metrics)
df <- tibble::tibble(
  !!COLUMN_METRIC := rep(colnames(corr_matrix), times = ncol(corr_matrix)),
  !!ROW_METRIC    := rep(rownames(corr_matrix), each = nrow(corr_matrix)),
  !!CORRELATION   := as.vector(corr_matrix)
)

# Plot: reads only df and the constants above
df <- df |>
  mutate(
    across(all_of(c(COLUMN_METRIC, ROW_METRIC)), \(v) factor(v, levels = unique(v))),
    label      = sprintf("%.2f", .data[[CORRELATION]]),
    text_color = ifelse(abs(.data[[CORRELATION]]) > TEXT_THRESHOLD, LIGHT_TEXT, INK)
  )

p <- ggplot(df, aes(x = .data[[COLUMN_METRIC]], y = .data[[ROW_METRIC]],
                    fill = .data[[CORRELATION]])) +
  geom_tile(color = PAGE_BG, linewidth = 2) +
  geom_text(aes(label = label, color = text_color), size = 3.4, fontface = "bold") +
  scale_fill_gradient2(
    low = "#AE3030", mid = PAGE_BG, high = "#4467A3",
    midpoint = 0, limits = c(-1, 1), name = CORRELATION
  ) +
  scale_color_identity() +
  guides(fill = guide_colorbar(
    position = "bottom", title.position = "top", title.hjust = 0.5,
    theme = theme(legend.key.width = unit(3, "in"), legend.key.height = unit(0.2, "in"))
  )) +
  coord_fixed() +
  scale_x_discrete(position = "top") +
  labs(
    title = "Car Performance Correlations · heatmap-annotated · r · ggplot2 · anyplot.ai",
    x = NULL, y = NULL
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background   = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background  = element_rect(fill = PAGE_BG, color = NA),
    panel.grid        = element_blank(),
    axis.text.x       = element_text(color = INK_SOFT, size = 8, angle = 30, hjust = 0, vjust = 0),
    axis.text.y       = element_text(color = INK_SOFT, size = 8),
    axis.title        = element_text(color = INK, size = 10),
    plot.title        = element_text(color = INK, size = 8.5, hjust = 0.5),
    legend.background = element_rect(fill = PAGE_BG, color = NA),
    legend.text       = element_text(color = INK_SOFT, size = 8),
    legend.position   = "bottom",
    legend.title      = element_text(color = INK, size = 10),
    plot.margin       = margin(8, 8, 8, 8)
  )

# --- Save -------------------------------------------------------------------
ggsave(
  filename = sprintf("plot-%s.png", THEME),
  plot     = p,
  device   = ragg::agg_png,
  width    = 6,
  height   = 6,
  units    = "in",
  dpi      = 400
)
