#' anyplot.ai
#' heatmap-correlation: Correlation Matrix Heatmap
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: pending | Updated: 2026-12-18

library(ggplot2)
library(dplyr)
library(tidyr)
library(ragg)

# Theme tokens (see prompts/default-style-guide.md "Theme-adaptive Chrome")
THEME        <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG      <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
INK          <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT     <- if (THEME == "light") "#4A4A44" else "#B8B7B0"
MIDPOINT     <- PAGE_BG
# Fill colors (imprint_div extremes) are theme-independent, so the label
# color that reads on top of them must be fixed rather than theme-adaptive.
TEXT_ON_FILL <- "#F0EFE8"
# Hairline tile border: ink at 15% alpha (matches the style guide's rule-divider
# token), so it stays visible even for near-zero cells whose fill equals PAGE_BG.
HAIRLINE     <- if (THEME == "light") "#1A1A1726" else "#F0EFE826"

# Imprint palette
IMPRINT_PALETTE <- c("#009E73", "#C475FD", "#4467A3", "#BD8233",
                     "#AE3030", "#2ABCCD", "#954477", "#99B314")

# Constants
# |r| above this sits on a fill dark enough for light text. On the light page the
# mid-tone fills up to about 0.75 are still pale, so they keep the dark INK label;
# on the dark page every fill is dark, so every label is light.
LABEL_CONTRAST <- if (THEME == "light") 0.75 else -1

# Columns: set these to your table's column names
CORRELATION <- "Correlation"  # role: correlation_matrix

# Data: replace this block with your own labeled square matrix, for example df <- read.csv("correlations.csv", row.names = 1, check.names = FALSE)
set.seed(42)
vars <- c("mpg", "disp", "hp", "drat", "wt", "qsec", "gear", "carb")
display_labels <- c("MPG", "Displacement", "Horsepower", "Axle Ratio",
                    "Weight", "1/4 Mile Time", "Gears", "Carburetors")
df <- cor(mtcars[, vars])
dimnames(df) <- list(display_labels, display_labels)
df <- as.data.frame(df, check.names = FALSE)

# Plot: reads only df and the constants above
labels <- rownames(df)
cor_matrix <- as.matrix(df)
cor_matrix[upper.tri(cor_matrix)] <- NA  # mask redundant upper triangle

df_long <- as.data.frame(cor_matrix, check.names = FALSE) %>%
  mutate(row_var = factor(labels, levels = rev(labels))) %>%
  pivot_longer(cols = -row_var, names_to = "col_var", values_to = CORRELATION) %>%
  mutate(col_var = factor(col_var, levels = labels)) %>%
  filter(!is.na(.data[[CORRELATION]]))

title_text <- "heatmap-correlation · r · ggplot2 · anyplot.ai"

p <- ggplot(df_long, aes(x = col_var, y = row_var)) +
  geom_tile(aes(fill = .data[[CORRELATION]]), color = HAIRLINE, linewidth = 0.6) +
  geom_text(
    aes(label = sprintf("%.2f", .data[[CORRELATION]]),
        color = abs(.data[[CORRELATION]]) > LABEL_CONTRAST),
    size = 3.3, show.legend = FALSE
  ) +
  scale_color_manual(values = c(`TRUE` = TEXT_ON_FILL, `FALSE` = INK), guide = "none") +
  scale_fill_gradient2(
    low = IMPRINT_PALETTE[5], mid = MIDPOINT, high = IMPRINT_PALETTE[3],
    midpoint = 0, limits = c(-1, 1), breaks = c(-1, -0.5, 0, 0.5, 1),
    name = CORRELATION
  ) +
  scale_x_discrete(expand = c(0, 0)) +
  scale_y_discrete(expand = c(0, 0)) +
  coord_fixed() +
  labs(title = title_text, x = NULL, y = NULL) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid         = element_blank(),
    axis.title         = element_blank(),
    axis.text.x        = element_text(color = INK_SOFT, size = 9, angle = 35, hjust = 1, vjust = 1),
    axis.text.y        = element_text(color = INK_SOFT, size = 9),
    axis.ticks         = element_blank(),
    plot.title         = element_text(color = INK, size = 12, margin = margin(b = 14)),
    legend.background  = element_rect(fill = PAGE_BG, color = NA),
    legend.text        = element_text(color = INK_SOFT, size = 8),
    legend.title       = element_text(color = INK, size = 10),
    legend.position    = "bottom",
    legend.key.width   = unit(1.5, "cm"),
    legend.key.height  = unit(0.4, "cm"),
    legend.title.position = "top",
    plot.margin        = margin(t = 20, r = 20, b = 20, l = 20)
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
