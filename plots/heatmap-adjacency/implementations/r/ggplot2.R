#' anyplot.ai
#' heatmap-adjacency: Network Adjacency Matrix Heatmap
#' Library: ggplot2 4.0.3 | R 4.6.1
#' Quality: 86/100 | Updated: 2026-12-06

library(ggplot2)
library(dplyr)
library(tidyr)
library(ragg)

# Theme tokens
THEME       <- Sys.getenv("ANYPLOT_THEME", "light")
PAGE_BG     <- if (THEME == "light") "#FAF8F1" else "#1A1A17"
ELEVATED_BG <- if (THEME == "light") "#FFFDF6" else "#242420"
INK         <- if (THEME == "light") "#1A1A17" else "#F0EFE8"
INK_SOFT    <- if (THEME == "light") "#4A4A44" else "#B8B7B0"

# Imprint continuous ramp for fields (colored cells fill the plot), single polarity
SEQ_FIELDS <- if (THEME == "light") {
  list(colours = c("#66E2B2", "#009E73", "#024582", "#351E45"), values = c(0, 0.369, 0.803, 1))
} else {
  list(colours = c("#404C02", "#009E73", "#CDD9FF"), values = c(0, 0.487, 1))
}

# Columns: set these to your table's column names
SOURCE <- "Employee (source)"   # role: source
TARGET <- "Employee (target)"   # role: target
WEIGHT <- "Meetings per month"  # role: weight

# Data: replace this block with your own edge list, for example df <- read.csv("edges.csv", check.names = FALSE)
# Coworker collaboration network: 30 employees in 3 departments, node names carry
# the department prefix. Within-department pairs meet more often and more
# intensely than cross-department pairs, giving block-diagonal structure.
set.seed(42)
departments <- c(Engineering = "ENG", Marketing = "MKT", Sales = "SLS")
node_names  <- sprintf("%s-%02d", rep(departments, each = 10), rep(1:10, times = 3))
n_nodes     <- length(node_names)
weight_mat  <- matrix(NA_real_, n_nodes, n_nodes, dimnames = list(node_names, node_names))
for (i in seq_len(n_nodes)) {
  for (j in seq_len(n_nodes)) {
    if (j <= i) next
    same_dept <- substr(node_names[i], 1, 3) == substr(node_names[j], 1, 3)
    if (runif(1) < if (same_dept) 0.75 else 0.12) {
      weight_mat[i, j] <- weight_mat[j, i] <- if (same_dept) runif(1, 4, 10) else runif(1, 1, 4)
    }
  }
}
present <- which(!is.na(weight_mat), arr.ind = TRUE)
present <- present[order(present[, "row"], present[, "col"]), ]
df <- tibble::tibble(
  !!SOURCE := node_names[present[, "row"]],
  !!TARGET := node_names[present[, "col"]],
  !!WEIGHT := weight_mat[present]
)

# Plot: reads only df and the constants above
node_order <- unique(c(df[[SOURCE]], df[[TARGET]]))
node_group <- sub("-.*$", "", node_order)
boundaries <- which(node_group[-1] != node_group[-length(node_group)]) + 0.5

grid_df <- df |>
  mutate(across(all_of(c(SOURCE, TARGET)), \(v) factor(v, levels = node_order))) |>
  complete(.data[[SOURCE]], .data[[TARGET]])

p <- ggplot(grid_df, aes(x = .data[[TARGET]], y = .data[[SOURCE]], fill = .data[[WEIGHT]])) +
  geom_tile(color = PAGE_BG, linewidth = 0.15) +
  geom_vline(xintercept = boundaries, color = INK_SOFT, linewidth = 0.3, alpha = 0.5) +
  geom_hline(yintercept = boundaries, color = INK_SOFT, linewidth = 0.3, alpha = 0.5) +
  scale_fill_gradientn(
    colours  = SEQ_FIELDS$colours,
    values   = SEQ_FIELDS$values,
    na.value = ELEVATED_BG, # absent edges (incl. diagonal): near-page tone, distinct from data
    guide    = guide_colorbar(barheight = unit(9, "cm"), barwidth = unit(0.4, "cm"))
  ) +
  scale_x_discrete(expand = c(0, 0)) +
  scale_y_discrete(expand = c(0, 0), limits = rev(node_order)) +
  coord_fixed(ratio = 1) +
  labs(
    title    = "heatmap-adjacency · r · ggplot2 · anyplot.ai",
    subtitle = "Color intensity = meetings per month; near-background tiles indicate no regular contact",
    x = TARGET, y = SOURCE, fill = "Meetings\nper month"
  ) +
  theme_minimal(base_size = 8) +
  theme(
    plot.background    = element_rect(fill = PAGE_BG, color = PAGE_BG),
    panel.background   = element_rect(fill = PAGE_BG, color = NA),
    panel.grid         = element_blank(),
    axis.title         = element_text(color = INK, size = 10),
    axis.text.x        = element_text(color = INK_SOFT, size = 8, angle = 90, hjust = 1, vjust = 0.5),
    axis.text.y        = element_text(color = INK_SOFT, size = 8),
    plot.title         = element_text(color = INK, size = 12),
    plot.subtitle      = element_text(color = INK_SOFT, size = 8),
    legend.text        = element_text(color = INK_SOFT, size = 8),
    legend.title       = element_text(color = INK, size = 10),
    legend.background  = element_rect(fill = ELEVATED_BG, color = NA),
    plot.margin        = margin(10, 10, 10, 10)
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
